"""Experimental subscription-backed Codex proposal transport (not an isolation boundary)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import platform
import shutil
import signal
import tempfile
import time
import uuid
from pathlib import Path

from nexus_atom_core import Usage

from .runtime import AgentResult, AgentRuntime, payload

SCHEMA = {
    "type": "object",
    "properties": {"proposal_json": {"type": "string"}, "rationale": {"type": "string"}},
    "required": ["proposal_json", "rationale"],
    "additionalProperties": False,
}
DISABLED_CODE_MODE_WARNING = (
    "Code Mode is unavailable because code-mode host is disabled. "
    "Code mode will fail closed; enable `features.code_mode_host` and install `codex-code-mode-host`."
)
# Version-pinned flags: configuration alone does not establish research isolation.
DISABLED_FEATURES = (
    "shell_tool",
    "unified_exec",
    "apps",
    "plugins",
    "hooks",
    "multi_agent",
    "multi_agent_v2",
    "browser_use",
    "browser_use_external",
    "computer_use",
    "in_app_browser",
    "image_generation",
    "view_image",
    "memories",
    "goals",
    "code_mode",
    "code_mode_host",
    "skill_search",
    "skill_mcp_dependency_install",
    "workspace_dependencies",
    "remote_plugin",
    "unbounded_connection_retries",
)


def parse_events(raw: bytes, *, typed_response=False) -> tuple[dict, dict]:
    """Accept a terminal JSON response after prose; reject ambiguous payloads/tools.

    The pinned CLI may emit progress prose before its schema-bound final message.
    Only the final message supplies data. Earlier JSON or fenced/partial JSON
    remains ambiguous and is rejected; all raw messages stay in the receipt.
    """
    messages, completions = [], []
    for line in raw.splitlines():
        if not line.strip():
            continue
        if completions:
            raise ValueError("Unexpected event after turn completion")
        event = json.loads(line)
        kind = event.get("type")
        if kind in {"error", "turn.failed"}:
            raise ValueError("Codex reported failure")
        if kind in {"item.started", "item.updated", "item.completed"}:
            item = event["item"]
            # Observed in pinned CLI 0.155.1 with our deliberate host-disable flag.
            # Permit only this exact nonfatal configuration warning, not errors
            # in general and never tool events. The raw warning stays in evidence.
            if item.get("type") == "error":
                if kind == "item.completed" and item.get("message") == DISABLED_CODE_MODE_WARNING:
                    continue
                raise ValueError("Codex reported an unrecognized error item")
            if item.get("type") not in {"agent_message", "reasoning"}:
                raise ValueError("Unexpected tool activity in proposal-only run")
            if kind == "item.completed" and item["type"] == "agent_message":
                messages.append(item["text"])
        elif kind == "turn.completed":
            completions.append(event["usage"])
        elif kind not in {"thread.started", "turn.started"}:
            raise ValueError(f"Unsupported Codex event: {kind}")
    if not messages or len(completions) != 1:
        raise ValueError("Expected one final response and one completed turn")
    for earlier in messages[:-1]:
        if not isinstance(earlier, str) or earlier.lstrip().startswith(("{", "[", "```")):
            raise ValueError("Ambiguous structured response before final message")
        try:
            json.loads(earlier)
        except json.JSONDecodeError:
            continue
        raise ValueError("Ambiguous structured response before final message")
    usage = completions[0]
    for key in ("input_tokens", "cached_input_tokens", "output_tokens"):
        if type(usage.get(key)) is not int or usage[key] < 0:
            raise ValueError("Missing or invalid Codex usage")
    if usage["cached_input_tokens"] > usage["input_tokens"]:
        raise ValueError("Invalid cached token count")
    data = json.loads(messages[-1])
    if typed_response:
        if not isinstance(data, dict):
            raise ValueError("Typed response must be a JSON object")
        return {
            "proposal": data,
            "rationale": "Schema-bound response; typed validation belongs to the caller",
        }, usage
    if set(data) != {"proposal_json", "rationale"} or not isinstance(data["rationale"], str):
        raise ValueError("Invalid Codex response envelope")
    proposal = json.loads(data["proposal_json"])
    if not isinstance(proposal, dict):
        raise ValueError("Proposal must be a JSON object")
    return {"proposal": proposal, "rationale": data["rationale"]}, usage


class CodexRuntime(AgentRuntime):
    """Local ChatGPT-login CLI adapter. No API fallback or candidate execution.

    Call limits are per instance, not durable study budgets. Token counts are
    reported after completion; max_output_tokens is advisory with this CLI.
    Read-only execution and tool flags are NOT proof against context leakage.
    """

    def __init__(
        self,
        model: str,
        *,
        executable="codex",
        reasoning="medium",
        timeout=180,
        max_bytes=2_000_000,
        max_calls=2,
        protected_paths: tuple[Path, ...] = (),
    ):
        if not model or reasoning not in {"low", "medium", "high", "xhigh", "max"}:
            raise ValueError("Explicit model and supported reasoning required")
        if (timeout is not None and (not math.isfinite(timeout) or timeout <= 0)) or max_bytes <= 0 or max_calls <= 0:
            raise ValueError("Invalid runtime limits")
        self.model, self.executable, self.reasoning = model, executable, reasoning
        self.timeout, self.max_bytes, self.max_calls = timeout, max_bytes, max_calls
        self.calls = 0
        self.protected_paths = tuple(Path(p).resolve() for p in protected_paths)
        if self.protected_paths and platform.system() not in {"Darwin", "Linux"}:
            raise RuntimeError("Protected-path Codex launcher requires Linux/bubblewrap or macOS")

    def isolation_prefix(self):
        if not self.protected_paths:
            return []
        if platform.system() == "Linux":
            bwrap = shutil.which("bwrap")
            if bwrap is None:
                raise RuntimeError("Protected-path Codex launcher requires bubblewrap (bwrap)")
            # Network/auth access is intentional for the model transport. This
            # is separate from the candidate's network-disabled allowlist.
            argv = [
                bwrap,
                "--bind",
                "/",
                "/",
                "--unshare-user",
                "--unshare-pid",
                "--unshare-ipc",
                "--unshare-uts",
                "--die-with-parent",
                "--new-session",
                "--cap-drop",
                "ALL",
                "--proc",
                "/proc",
            ]
            for path in sorted(self.protected_paths, key=lambda p: len(p.parts)):
                if any(
                    path != other and path.is_relative_to(other) for other in self.protected_paths
                ):
                    continue
                if path.is_file():
                    argv += ["--ro-bind", "/dev/null", str(path)]
                else:
                    argv += ["--tmpfs", str(path), "--remount-ro", str(path)]
            return [*argv, "--"]
        profile = "(version 1)\n(allow default)\n" + "\n".join(
            f"(deny file-read* file-write* (subpath {json.dumps(str(path))}))"
            for path in self.protected_paths
        )
        return ["/usr/bin/sandbox-exec", "-p", profile]

    async def _process(self, argv, cwd, request=b"", capture=None):
        # Keep native login locations, never inject an API key or dump credentials.
        env = {
            k: v
            for k, v in os.environ.items()
            if k in {"HOME", "PATH", "TMPDIR", "LANG", "LC_ALL", "CODEX_HOME"}
        }
        process = await asyncio.create_subprocess_exec(
            *self.isolation_prefix(),
            *argv,
            cwd=cwd,
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
        capture = capture if capture is not None else [bytearray(), bytearray()]

        async def read(stream, output):
            while chunk := await stream.read(65536):
                remaining = self.max_bytes - len(output)
                output.extend(chunk[:remaining])
                if len(chunk) > remaining:
                    raise ValueError("Codex output limit exceeded")

        async def write():
            process.stdin.write(request)
            await process.stdin.drain()
            process.stdin.close()

        tasks = [
            asyncio.create_task(read(process.stdout, capture[0])),
            asyncio.create_task(read(process.stderr, capture[1])),
            asyncio.create_task(write()),
            asyncio.create_task(process.wait()),
        ]
        try:
            await asyncio.wait_for(asyncio.gather(*tasks), self.timeout)
            if process.returncode:
                raise RuntimeError(f"Codex exited with status {process.returncode}")
            return bytes(capture[0]), bytes(capture[1])
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await process.wait()

    async def execute(self, task, context, capabilities):
        if self.calls >= self.max_calls:
            raise RuntimeError("Codex runtime call limit reached")
        self.calls += 1  # Reserve before the first await; failed attempts also consume it.
        record = Path(context.directory) / f"codex-{uuid.uuid4().hex}"
        record.mkdir(mode=0o700, parents=True, exist_ok=False)
        request = payload(task, context, capabilities)
        typed_response = context.response_schema is not None
        schema_value = context.response_schema if typed_response else SCHEMA
        request["contract"] = (
            schema_value
            if typed_response
            else {"proposal_json": "JSON-encoded object", "rationale": "string"}
        )
        request["instruction"] += (
            " Use only supplied evidence; do not call tools. Return exactly the required JSON object."
        )
        request["advisory_max_output_tokens"] = context.max_output_tokens
        encoded = json.dumps(request, sort_keys=True).encode()
        (record / "request.json").write_bytes(encoded)
        receipt = {
            "schema_version": 1,
            "response_contract": "typed-object" if typed_response else "legacy-json-string",
            "response_schema_sha256": hashlib.sha256(
                json.dumps(schema_value, sort_keys=True).encode()
            ).hexdigest(),
            "task_id": task.id,
            "runtime": "codex-chatgpt",
            "status": "started",
            "requested_model": self.model,
            "returned_model": None,
            "reasoning": self.reasoning,
            "billing": "subscription",
            "cost_usd": None,
            "request_sha256": hashlib.sha256(encoded).hexdigest(),
            "started_unix": time.time(),
            "timeout_seconds": self.timeout,
            "max_bytes_per_stream": self.max_bytes,
            "call_number": self.calls,
            "token_limit_enforced": False,
            "isolation_verified": False,
            "isolation_mode": f"{platform.system().lower()}-protected-paths"
            if self.protected_paths
            else "none",
            "protected_paths": [str(p) for p in self.protected_paths],
            "isolation_profile_sha256": hashlib.sha256(
                json.dumps(self.isolation_prefix()).encode()
            ).hexdigest()
            if self.protected_paths
            else None,
        }
        receipt_path = record / "receipt.json"
        receipt_path.write_text(json.dumps(receipt, indent=2))
        capture = [bytearray(), bytearray()]
        start = time.monotonic()
        try:
            # An empty directory avoids accidentally providing the source repository
            # as the agent's working root. It is NOT a filesystem access restriction.
            with tempfile.TemporaryDirectory(prefix="atom-codex-") as scratch:
                version, _ = await self._process([self.executable, "--version"], scratch)
                receipt["cli_version"] = version.decode().strip()
                if receipt["cli_version"] != "codex-cli 0.155.1":
                    raise RuntimeError("Unaudited Codex CLI version; expected 0.155.1")
                auth, auth_err = await self._process([self.executable, "login", "status"], scratch)
                if b"Logged in using ChatGPT" not in auth + auth_err:
                    raise RuntimeError("Codex ChatGPT subscription login required")
                schema = Path(scratch) / "response.schema.json"
                schema.write_text(json.dumps(schema_value))
                argv = [
                    self.executable,
                    "exec",
                    "--ignore-user-config",
                    "--ephemeral",
                    "--skip-git-repo-check",
                    "--sandbox",
                    "read-only",
                    "--json",
                    "--color",
                    "never",
                    "--model",
                    self.model,
                    "--output-schema",
                    str(schema),
                    "-c",
                    'forced_login_method="chatgpt"',
                    "-c",
                    'approval_policy="never"',
                    "-c",
                    'web_search="disabled"',
                    "-c",
                    "project_doc_max_bytes=0",
                    "-c",
                    f'model_reasoning_effort="{self.reasoning}"',
                ]
                for feature in DISABLED_FEATURES:
                    argv.extend(["--disable", feature])
                argv.append("-")
                receipt["argv"] = argv
                receipt_path.write_text(json.dumps(receipt, indent=2))
                raw, _ = await self._process(argv, scratch, encoded, capture)
            data, usage = parse_events(raw, typed_response=typed_response)
            elapsed = time.monotonic() - start
            result = AgentResult(
                **data,
                runtime="codex-chatgpt",
                usage=Usage(
                    tokens=usage["input_tokens"] + usage["output_tokens"], wall_seconds=elapsed
                ),
            )
            (record / "result.json").write_text(result.model_dump_json(indent=2))
            receipt.update(status="completed", usage=usage)
            return result
        except BaseException as exc:
            receipt.update(
                status="cancelled" if isinstance(exc, asyncio.CancelledError) else "failed",
                error_type=type(exc).__name__,
                error=str(exc),
            )
            raise
        finally:
            (record / "events.jsonl").write_bytes(bytes(capture[0]))
            (record / "stderr.txt").write_bytes(bytes(capture[1]))
            receipt["wall_seconds"] = time.monotonic() - start
            receipt_path.write_text(json.dumps(receipt, indent=2))
