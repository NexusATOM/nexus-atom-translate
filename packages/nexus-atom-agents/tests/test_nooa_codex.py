"""Exercise actual NOOA prediction dispatch with offline inference transports."""

import json

import pytest
from nexus_atom_core import Task, Usage
from pydantic import BaseModel

from nexus_atom_agents import AgentContext, AgentResult, NOOARuntime, create_nooa_client

pytest.importorskip("nooa")
from nooa import Agent, PredictStrategy, strategy
from nooa.config import PredictConfig
from nooa.unifiedllm import FakeLLMClient

from nexus_atom_agents.nooa_codex import CodexNOOAClient


class Answer(BaseModel):
    value: int


class Reasoner(Agent):
    @strategy(PredictStrategy(config=PredictConfig(max_retries=2)))
    async def solve(self, question: str) -> Answer:
        """Return the integer answer."""
        ...


class Transport:
    def __init__(self, answers):
        self.answers = iter(answers)
        self.calls = []

    async def execute(self, task, context, capabilities):
        self.calls.append((task, context))
        return AgentResult(
            proposal=next(self.answers), rationale="test", runtime="fixture", usage=Usage(tokens=11)
        )


@pytest.mark.asyncio
async def test_same_nooa_agent_accepts_interchangeable_clients(tmp_path):
    transport = Transport([{"value": 42}])
    bridge = CodexNOOAClient("chosen-model", directory=tmp_path, transport=transport)
    clients = [bridge, FakeLLMClient.with_code_responses(['{"value":42}'])]
    for client in clients:
        assert (await Reasoner(llm=client).solve("six times seven")).value == 42
    evidence = transport.calls[0][1].evidence
    assert evidence["response_schema"]["properties"]["value"]["type"] == "integer"
    assert "six times seven" in json.dumps(evidence["messages"])
    assert bridge.tokens == 11


@pytest.mark.asyncio
async def test_nooa_retries_and_accounts_for_invalid_typed_response(tmp_path):
    transport = Transport([{"value": "bad"}, {"value": 42}])
    bridge = CodexNOOAClient("m", directory=tmp_path, transport=transport)
    assert (await Reasoner(llm=bridge).solve("six times seven")).value == 42
    assert len(transport.calls) == 2
    assert bridge.tokens == 22


@pytest.mark.asyncio
async def test_platform_nooa_runtime_uses_bridge_usage_not_generated_usage(tmp_path):
    transport = Transport(
        [
            {
                "proposal": {"change": "x"},
                "rationale": "bounded",
                "runtime": "nooa",
                "usage": {"tokens": 99999},
            }
        ]
    )
    bridge = CodexNOOAClient("m", directory=tmp_path, transport=transport)
    result = await NOOARuntime("codex-chatgpt/m", llm=bridge).execute(
        Task(capability="translate"), AgentContext(objective="translate", directory=tmp_path), []
    )
    assert result.runtime == "nooa/codex-chatgpt"
    assert result.proposal == {"change": "x"}
    assert result.usage.tokens == 11


@pytest.mark.asyncio
async def test_prediction_only_contract(tmp_path):
    bridge = CodexNOOAClient("m", directory=tmp_path, transport=Transport([]))
    with pytest.raises(ValueError, match="tool calls"):
        await bridge.acall([], tools=[object()], output_model=Answer)
    with pytest.raises(ValueError, match="output_model"):
        await bridge.acall([])
    with pytest.raises(ValueError, match="Streaming"):
        await bridge.acall([], output_model=Answer, stream=True)
    with pytest.raises(RuntimeError, match="await acall"):
        bridge.call([], output_model=Answer)


def test_factory_keeps_native_nooa_provider_route(tmp_path, monkeypatch):
    from nooa.unifiedllm import registry

    sentinel = object()
    monkeypatch.setattr(
        registry, "get_llm_client", lambda model: sentinel if model == "provider/model" else None
    )
    assert create_nooa_client("provider/model", directory=tmp_path) is sentinel
    client = create_nooa_client("codex-chatgpt/chosen", directory=tmp_path, max_calls=3)
    assert client.transport.model == "chosen"
    assert client.transport.max_calls == 3
    with pytest.raises(ValueError):
        create_nooa_client("codex-chatgpt/", directory=tmp_path)


@pytest.mark.asyncio
async def test_nooa_through_cli_protocol_and_call_ceiling(tmp_path, monkeypatch):
    """Real NOOA -> real transport -> offline executable; no provider calls."""
    import sys

    from nexus_atom_agents import CodexRuntime

    executable = tmp_path / "codex-fixture"
    executable.write_text(f"""#!{sys.executable}
import json, os, sys
if sys.argv[1] == "--version":
    print("codex-cli 0.155.1")
elif sys.argv[1:3] == ["login", "status"]:
    print("Logged in using ChatGPT")
else:
    assert "OPENAI_API_KEY" not in os.environ
    assert "forced_login_method=\\"chatgpt\\"" in sys.argv
    request = json.load(sys.stdin)
    assert request["evidence"]["response_schema"]["properties"]["value"]["type"] == "integer"
    schema = json.load(open(sys.argv[sys.argv.index("--output-schema") + 1]))
    assert schema["properties"]["value"]["type"] == "integer"
    assert "proposal_json" not in schema["properties"]
    answer = json.dumps({{"value": 42}})
    print(json.dumps({{"type": "item.completed", "item": {{"type": "agent_message", "text": answer}}}}))
    print(json.dumps({{"type": "turn.completed", "usage": {{"input_tokens": 30, "cached_input_tokens": 0, "output_tokens": 7}}}}))
""")
    executable.chmod(0o700)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-propagate")
    transport = CodexRuntime("chosen", executable=str(executable), max_calls=1)
    bridge = CodexNOOAClient("chosen", directory=tmp_path / "records", transport=transport)
    assert (await Reasoner(llm=bridge).solve("six times seven")).value == 42
    receipt = json.loads(next((tmp_path / "records").glob("*/receipt.json")).read_text())
    assert receipt["status"] == "completed"
    assert receipt["usage"]["output_tokens"] == 7
    assert bridge.tokens == 37
    with pytest.raises(Exception, match="call limit"):
        await Reasoner(llm=bridge).solve("eight times eight")
    assert transport.calls == 1
    assert len(list((tmp_path / "records").glob("*/receipt.json"))) == 1
