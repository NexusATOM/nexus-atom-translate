"""NOOA structured reasoning over the native ChatGPT-authenticated Codex CLI.

NOOA owns prompting, typed method dispatch and schema retries. Codex is only
an inference transport; tool execution and API-key fallback remain disabled.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from nexus_atom_core import Task
from nooa.unifiedllm import LLMResponse, UnifiedLLM

from .codex import CodexRuntime
from .runtime import AgentContext


class TransportNOOAClient(UnifiedLLM):
    """Prediction-only NOOA client with one shared, bounded Codex transport.

    All retries consume the transport's call allowance. The allowance is per
    client instance; persistent campaign budgets belong to the outer ledger.
    ``max_tokens`` remains advisory, as in the underlying CLI transport.
    """

    def __init__(self, model: str, *, directory: Path, transport=None, **transport_options):
        super().__init__(model=model)
        self.directory = Path(directory)
        self.transport = transport or CodexRuntime(model, **transport_options)
        self.tokens = 0
        self.wall_seconds = 0.0
        self._lock = asyncio.Lock()

    @property
    def context_window(self):
        # Unknown for a mutable model alias; do not invent a provider limit.
        return None

    def count_tokens(self, text):
        # Conservative local estimate for NOOA context management, not billing.
        return len(text.encode("utf-8"))

    def call(self, messages, tools=None, output_model=None, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.acall(messages, tools, output_model, **kwargs))
        raise RuntimeError("Use await acall inside an active event loop")

    async def acall(self, messages, tools=None, output_model=None, **kwargs):
        if tools:
            raise ValueError("NOOA transport supports prediction only, not tool calls")
        if output_model is None:
            raise ValueError("NOOA transport requires a typed output_model")
        if kwargs.get("stream"):
            raise ValueError("Streaming is not supported")
        async with self._lock:
            result = await self.transport.execute(
                Task(capability="nooa.predict"),
                AgentContext(
                    objective="Satisfy the supplied NOOA prediction messages and response schema. "
                    "Return the typed response object directly; do not wrap or JSON-encode it as a string.",
                    directory=self.directory,
                    response_schema=output_model.model_json_schema(),
                    max_output_tokens=kwargs.get("max_tokens") or 4096,
                    evidence={
                        "messages": messages,
                        "response_schema": output_model.model_json_schema(),
                    },
                ),
                [],
            )
            # Account for completed inference even if typed parsing fails.
            self.tokens += result.usage.tokens
            self.wall_seconds += result.usage.wall_seconds
            # NOOA performs typed parsing/retry. Preserve the exact object content.
            content = json.dumps(result.proposal)
            return LLMResponse(
                raw_response=result.model_dump(mode="json"),
                content=content,
                tool_calls=[],
                finish_reason="stop",
                assistant_message={"role": "assistant", "content": content},
                usage={"total_tokens": result.usage.tokens},
            )


class CodexNOOAClient(TransportNOOAClient):
    """Backward-compatible name for the subscription-backed typed client."""
