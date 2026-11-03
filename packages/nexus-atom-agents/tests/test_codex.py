import asyncio
import json
import os
import platform
import sys

import pytest
from nexus_atom_core import Task

from nexus_atom_agents import AgentContext, CodexRuntime
from nexus_atom_agents.codex import parse_events


def events():
    return [
        {"type": "thread.started", "thread_id": "test"},
        {"type": "turn.started"},
        {
            "type": "item.completed",
            "item": {
                "type": "agent_message",
                "text": json.dumps(
                    {"proposal_json": '{"source":"def candidate(): return 1"}', "rationale": "test"}
                ),
            },
        },
        {
            "type": "turn.completed",
            "usage": {"input_tokens": 20, "cached_input_tokens": 5, "output_tokens": 10},
        },
    ]


def fake_cli(tmp_path, *, body=None, auth="Logged in using ChatGPT", version="codex-cli 0.155.1"):
    path = tmp_path / "fake-codex"
    protocol = "\n".join(json.dumps(e) for e in events()) + "\n"
    body = body or f"print({protocol!r})"
    path.write_text(f"""#!{sys.executable}
import sys, json, os, time
if sys.argv[1] == '--version':
    print({version!r})
elif sys.argv[1:3] == ['login', 'status']:
    print({auth!r}, file=sys.stderr)
else:
    assert 'OPENAI_API_KEY' not in os.environ
    assert '--ignore-user-config' in sys.argv
    assert 'read-only' in sys.argv
    assert 'forced_login_method="chatgpt"' in sys.argv
    assert 'web_search="disabled"' in sys.argv
    assert 'shell_tool' in sys.argv
    request = json.load(sys.stdin)
    assert request['objective'] == 'translate'
    {body}
""")
    path.chmod(0o700)
    return str(path)


def context(tmp_path):
    return AgentContext(objective="translate", directory=tmp_path / "records")


def receipt(tmp_path):
    return json.loads(next((tmp_path / "records").glob("*/receipt.json")).read_text())


@pytest.mark.asyncio
async def test_native_login_protocol_and_record(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-propagate")
    runtime = CodexRuntime("selected-model", executable=fake_cli(tmp_path), max_calls=1)
    result = await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    assert result.proposal["source"].startswith("def candidate")
    assert result.usage.tokens == 30  # Cached input is already included in input_tokens.
    saved = receipt(tmp_path)
    assert saved["status"] == "completed"
    assert saved["requested_model"] == "selected-model"
    assert saved["returned_model"] is None  # Do not invent unreported metadata.
    assert saved["cost_usd"] is None
    assert saved["token_limit_enforced"] is False
    with pytest.raises(RuntimeError, match="call limit"):
        await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    assert len(list((tmp_path / "records").iterdir())) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "config,match",
    [
        ({"auth": "Logged in using an API key"}, "subscription login"),
        ({"version": "codex-cli 9.0.0"}, "Unaudited"),
        ({"body": "sys.exit(3)"}, "status 3"),
        ({"body": "print('invalid')"}, "Expecting value"),
    ],
)
async def test_failures_retained(tmp_path, config, match):
    runtime = CodexRuntime("m", executable=fake_cli(tmp_path, **config))
    with pytest.raises((RuntimeError, ValueError), match=match):
        await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    assert receipt(tmp_path)["status"] == "failed"
    assert runtime.calls == 1


@pytest.mark.asyncio
async def test_output_overflow_retains_bounded_partial_output(tmp_path):
    runtime = CodexRuntime(
        "m", executable=fake_cli(tmp_path, body="print('x' * 20000)"), max_bytes=100
    )
    with pytest.raises(ValueError, match="output limit"):
        await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    raw = next((tmp_path / "records").glob("*/events.jsonl")).read_bytes()
    assert len(raw) == 100
    assert receipt(tmp_path)["status"] == "failed"


@pytest.mark.asyncio
async def test_timeout(tmp_path):
    runtime = CodexRuntime("m", executable=fake_cli(tmp_path, body="time.sleep(30)"), timeout=0.2)
    with pytest.raises(TimeoutError):
        await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    assert receipt(tmp_path)["status"] == "failed"


@pytest.mark.asyncio
async def test_no_inference_deadline_when_timeout_is_none(tmp_path):
    runtime = CodexRuntime("m", executable=fake_cli(tmp_path), timeout=None)
    result = await runtime.execute(Task(capability="translate"), context(tmp_path), [])
    assert result is not None
    assert receipt(tmp_path)["status"] == "completed"
    assert receipt(tmp_path)["timeout_seconds"] is None


@pytest.mark.asyncio
async def test_cancellation_records_failure(tmp_path):
    runtime = CodexRuntime("m", executable=fake_cli(tmp_path, body="time.sleep(30)"))
    task = asyncio.create_task(runtime.execute(Task(capability="translate"), context(tmp_path), []))
    await asyncio.sleep(0.15)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert receipt(tmp_path)["status"] == "cancelled"


@pytest.mark.parametrize(
    "change", ["tool", "missing_usage", "negative_usage", "error", "duplicate", "unknown"]
)
def test_protocol_rejects_false_completion(change):
    rows = events()
    if change == "tool":
        rows.insert(2, {"type": "item.started", "item": {"type": "command_execution"}})
    elif change == "missing_usage":
        rows[-1]["usage"].pop("input_tokens")
    elif change == "negative_usage":
        rows[-1]["usage"]["output_tokens"] = -1
    elif change == "error":
        rows.append({"type": "turn.failed"})
    elif change == "duplicate":
        rows.append(rows[-1])
    else:
        rows.append({"type": "new_unknown_event"})
    with pytest.raises(ValueError):
        parse_events("\n".join(json.dumps(r) for r in rows).encode())


@pytest.mark.skipif(
    __import__("platform").system() != "Darwin"
    or __import__("os").environ.get("ATOM_TEST_MACOS_SANDBOX") != "1",
    reason="Explicit macOS sandbox opt-in required",
)
@pytest.mark.asyncio
async def test_runtime_protected_paths_block_direct_and_symlink_reads(tmp_path):
    protected = tmp_path / "withheld"
    protected.mkdir()
    (protected / "solution.py").write_text("secret canary")
    alias = tmp_path / "alias"
    alias.symlink_to(protected, target_is_directory=True)
    runtime = CodexRuntime("unused", protected_paths=(protected,))
    script = """import pathlib,sys,json
checks=[]
for p in sys.argv[1:]:
 try:
  pathlib.Path(p).read_text()
  checks.append('allowed')
 except PermissionError:
  checks.append('denied')
print(json.dumps(checks))
"""
    out, _ = await runtime._process(
        [
            sys.executable,
            "-I",
            "-c",
            script,
            str(protected / "solution.py"),
            str(alias / "solution.py"),
        ],
        tmp_path,
    )
    assert json.loads(out) == ["denied", "denied"]
    assert runtime.calls == 0  # This is an OS probe, not a model request.


def test_pinned_disabled_host_warning_is_not_tool_activity():
    from nexus_atom_agents.codex import DISABLED_CODE_MODE_WARNING

    rows = events()
    rows.insert(
        1,
        {
            "type": "item.completed",
            "item": {"type": "error", "message": DISABLED_CODE_MODE_WARNING},
        },
    )
    data, usage = parse_events("\n".join(json.dumps(r) for r in rows).encode())
    assert "source" in data["proposal"] and usage["input_tokens"] == 20
    rows[1]["item"]["message"] = "Unexpected failure"
    with pytest.raises(ValueError, match="unrecognized error"):
        parse_events("\n".join(json.dumps(r) for r in rows).encode())


@pytest.mark.parametrize("typed", [False, True])
def test_progress_prose_precedes_unique_terminal_structured_response(typed):
    rows = events()
    expected = {"source": "def candidate(): return 1"}
    if typed:
        rows[2]["item"]["text"] = json.dumps(expected)
    rows.insert(
        2,
        {
            "type": "item.completed",
            "item": {"type": "agent_message", "text": "I will inspect the arithmetic sequence."},
        },
    )
    data, usage = parse_events(
        "\n".join(json.dumps(r) for r in rows).encode(), typed_response=typed
    )
    assert data["proposal"] == expected
    assert usage["output_tokens"] == 10


@pytest.mark.parametrize(
    "earlier", ['{"source":"other"}', "[1]", "null", "{partial", "```json\n{}"]
)
def test_multiple_or_incomplete_structured_payloads_remain_ambiguous(earlier):
    rows = events()
    rows.insert(2, {"type": "item.completed", "item": {"type": "agent_message", "text": earlier}})
    with pytest.raises(ValueError, match="Ambiguous structured response"):
        parse_events("\n".join(json.dumps(r) for r in rows).encode())


def test_prose_after_payload_is_not_silently_discarded():
    rows = events()
    rows.insert(
        -1,
        {
            "type": "item.completed",
            "item": {"type": "agent_message", "text": "Here is another answer."},
        },
    )
    with pytest.raises(ValueError):
        parse_events("\n".join(json.dumps(r) for r in rows).encode())


@pytest.mark.skipif(
    platform.system() != "Linux" or os.environ.get("ATOM_TEST_LINUX_SANDBOX") != "1",
    reason="Explicit Linux bubblewrap integration opt-in required",
)
@pytest.mark.asyncio
async def test_linux_protected_paths(tmp_path):
    protected = tmp_path / "protected"
    protected.mkdir()
    secret = protected / "solution.py"
    secret.write_text("withheld")
    alias = tmp_path / "alias"
    alias.symlink_to(protected)
    isolated_file = tmp_path / "private.txt"
    isolated_file.write_text("withheld")
    runtime = CodexRuntime("test", protected_paths=(protected, secret, isolated_file))
    script = """import json,sys
from pathlib import Path
results=[]
for name in sys.argv[1:]:
 try: results.append(Path(name).read_text())
 except OSError: results.append('denied')
print(json.dumps(results))
"""
    out, _ = await runtime._process(
        [
            sys.executable,
            "-I",
            "-c",
            script,
            str(secret),
            str(alias / "solution.py"),
            str(isolated_file),
        ],
        tmp_path,
    )
    results = json.loads(out)
    assert results[:2] == ["denied", "denied"]
    # A bind-mounted device may be unreadable on a nodev host mount.
    assert results[2] in {"", "denied"}
    assert runtime.calls == 0
