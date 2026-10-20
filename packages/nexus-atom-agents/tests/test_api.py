import json
from types import SimpleNamespace

import pytest
from nexus_atom_core import Task
from pydantic import BaseModel

from nexus_atom_agents.api import APIRuntime, api_configuration
from nexus_atom_agents.budget import BudgetedRuntime, CallLedger
from nexus_atom_agents.nooa_codex import TransportNOOAClient


class Proposal(BaseModel):
    source: str


@pytest.mark.asyncio
async def test_api_typed_transport_and_budget(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_MODEL_KEY", "secret-never-record")
    requests = []

    async def complete(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason="stop",
                    message=SimpleNamespace(
                        content='{"source":"def compute(): pass"}', tool_calls=None
                    ),
                )
            ],
            usage=SimpleNamespace(total_tokens=42),
        )

    runtime = APIRuntime(
        model="openai/my-custom-model",
        api_key_env="TEST_MODEL_KEY",
        api_base="http://localhost:8000/v1",
        completion=complete,
    )
    ledger = CallLedger(tmp_path / "calls.sqlite", max_calls=2, configuration=runtime.configuration)
    client = TransportNOOAClient(
        "my-custom-model", directory=tmp_path, transport=BudgetedRuntime(runtime, ledger)
    )
    response = await client.acall([{"role": "user", "content": "Translate"}], output_model=Proposal)
    assert Proposal.model_validate_json(response.content).source == "def compute(): pass"
    assert requests[0]["api_key"] == "secret-never-record"
    assert requests[0]["num_retries"] == 0
    assert "tools" not in requests[0]
    assert ledger.snapshot()["consumed_calls"] == 1
    assert client.tokens == 42
    assert "secret-never-record" not in json.dumps(ledger.snapshot())

    async def fail(**kwargs):
        raise RuntimeError("Authorization: secret-never-record")

    runtime.completion = fail
    with pytest.raises(RuntimeError, match="Model API request failed") as error:
        await client.acall([], output_model=Proposal)
    assert "secret-never-record" not in str(error.value)
    assert ledger.snapshot()["consumed_calls"] == 2


def test_config_rejects_secrets_and_missing_credentials(monkeypatch):
    for url in [
        "https://user:secret@api.example/v1",
        "https://api.example/v1?key=secret",
        "http://api.example/v1",
    ]:
        with pytest.raises(ValueError):
            api_configuration(model="openai/custom", api_base=url)
    monkeypatch.delenv("ATOM_MODEL_API_KEY", raising=False)
    with pytest.raises(ValueError, match="environment variable"):
        APIRuntime(model="anthropic/custom")


@pytest.mark.asyncio
@pytest.mark.parametrize("content,finish", [("not json", "stop"), ("[]", "stop"), ("{}", "length")])
async def test_bad_model_responses_rejected(tmp_path, monkeypatch, content, finish):
    from nexus_atom_agents.runtime import AgentContext

    monkeypatch.setenv("ATOM_MODEL_API_KEY", "test")

    async def complete(**kwargs):
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    finish_reason=finish, message=SimpleNamespace(content=content, tool_calls=None)
                )
            ],
            usage=SimpleNamespace(total_tokens=1),
        )

    runtime = APIRuntime(model="openai/custom", completion=complete)
    with pytest.raises(ValueError):
        await runtime.execute(
            Task(capability="predict"), AgentContext(objective="test", directory=tmp_path), []
        )


@pytest.mark.asyncio
async def test_real_openai_compatible_http_endpoint(tmp_path, monkeypatch):
    """Exercise LiteLLM and its HTTP client, without a model account or spend."""
    import asyncio

    from nexus_atom_agents.runtime import AgentContext

    monkeypatch.setenv("ATOM_MODEL_API_KEY", "local-test-key")
    received = []

    async def respond(reader, writer):
        header = await reader.readuntil(b"\r\n\r\n")
        length = next(
            int(line.split(b":", 1)[1])
            for line in header.split(b"\r\n")
            if line.lower().startswith(b"content-length:")
        )
        body = json.loads(await reader.readexactly(length))
        received.append((header, body))
        response = json.dumps(
            {
                "id": "test",
                "object": "chat.completion",
                "created": 0,
                "model": "custom-test",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": '{"source":"pass"}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
            }
        ).encode()
        writer.write(
            b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
            + str(len(response)).encode()
            + b"\r\nConnection: close\r\n\r\n"
            + response
        )
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(respond, "127.0.0.1", 0)
    try:
        port = server.sockets[0].getsockname()[1]
        runtime = APIRuntime(model="openai/custom-test", api_base=f"http://127.0.0.1:{port}/v1")
        result = await runtime.execute(
            Task(capability="predict"), AgentContext(objective="test", directory=tmp_path), []
        )
        assert result.proposal == {"source": "pass"}
        assert result.usage.tokens == 8
        assert len(received) == 1
        assert b"POST /v1/chat/completions" in received[0][0]
        assert b"Bearer local-test-key" in received[0][0]
        assert received[0][1]["model"] == "custom-test"
    finally:
        server.close()
        await server.wait_closed()
