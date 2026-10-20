"""Prediction-only API transport; credentials never enter run configuration."""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from urllib.parse import urlsplit

from nexus_atom_core import Usage

from .runtime import AgentResult, AgentRuntime


def api_configuration(*, model, api_key_env="ATOM_MODEL_API_KEY", api_base=None):
    """Return serializable, credential-free settings for a registered run."""
    if not isinstance(model, str) or not model.strip() or "/" not in model:
        raise ValueError("Use an explicit LiteLLM provider/model identifier")
    if not isinstance(api_key_env, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", api_key_env):
        raise ValueError("api_key_env must name an environment variable, not contain a key")
    if api_base is not None:
        url = urlsplit(api_base)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError(
                "api_base must be an HTTP(S) URL without credentials, query or fragment"
            )
        if url.scheme == "http" and url.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Use HTTPS for remote model endpoints")
    return {"model": model, "api_key_env": api_key_env, "api_base": api_base}


class APIRuntime(AgentRuntime):
    """LiteLLM chat providers and custom OpenAI-compatible endpoints.

    No model tools, filesystem access, automatic fallback or SDK retries. JSON
    is requested in the prompt and checked locally, avoiding a requirement for
    provider-specific structured-output support. Each attempt is budgeted by
    the caller, including malformed responses and provider failures.
    """

    def __init__(
        self,
        *,
        model,
        api_key_env="ATOM_MODEL_API_KEY",
        api_base=None,
        timeout=300,
        completion=None,
    ):
        self.configuration = api_configuration(
            model=model, api_key_env=api_key_env, api_base=api_base
        )
        if timeout <= 0:
            raise ValueError("Positive API timeout required")
        self.timeout = timeout
        self.completion = completion
        if not os.environ.get(api_key_env):
            raise ValueError(f"Set the credential environment variable {api_key_env}")

    async def execute(self, task, context, capabilities):
        completion = self.completion
        if completion is None:
            import litellm

            litellm.suppress_debug_info = True
            completion = litellm.acompletion
        schema = context.response_schema or {"type": "object"}
        messages = context.evidence.get("messages", [])
        request = {"objective": context.objective, "messages": messages, "response_schema": schema}
        start = time.monotonic()
        try:
            response = await asyncio.wait_for(
                completion(
                    model=self.configuration["model"],
                    api_key=os.environ[self.configuration["api_key_env"]],
                    **(
                        {"api_base": self.configuration["api_base"]}
                        if self.configuration["api_base"]
                        else {}
                    ),
                    messages=[
                        {
                            "role": "user",
                            "content": "Return only one JSON object satisfying response_schema. Do not use tools or claim execution.\n"
                            + json.dumps(request),
                        }
                    ],
                    max_tokens=context.max_output_tokens,
                    timeout=self.timeout,
                    num_retries=0,
                    stream=False,
                ),
                self.timeout,
            )
        except Exception:
            # Provider exceptions can contain authorization headers or request
            # URLs. Do not put them into tracebacks, ledgers or trial artifacts.
            raise RuntimeError(
                "Model API request failed; check credentials, endpoint, model access and timeout"
            ) from None
        choice = response.choices[0]
        if choice.finish_reason != "stop" or getattr(choice.message, "tool_calls", None):
            raise ValueError("Model response was incomplete or attempted tool calls")
        content = choice.message.content
        if not isinstance(content, str) or len(content.encode()) > 1_000_000:
            raise ValueError("Model response is missing or exceeds output limit")
        try:
            proposal = json.loads(content)
        except (ValueError, TypeError):
            raise ValueError("Model must return a JSON object without Markdown fences") from None
        if not isinstance(proposal, dict):
            raise ValueError("Model must return a JSON object")
        return AgentResult(
            proposal=proposal,
            rationale="API prediction; external evaluators decide acceptance",
            runtime="api/litellm",
            usage=Usage(
                tokens=getattr(getattr(response, "usage", None), "total_tokens", 0) or 0,
                wall_seconds=time.monotonic() - start,
            ),
        )
