# Nexus ATOM Agents

Runtime-neutral proposal generation and explicit capability routing. `AgentRuntime.execute(task, context, capabilities)` returns an `AgentResult` with proposal, rationale and reported usage. Agents cannot award scientific or software success.

* `LocalRuntime`: a bounded, cancellable JSON-in/JSON-out subprocess for local models or coding tools. No shell interpolation. The subprocess is trusted executable code, not an OS sandbox.
* `CodexRuntime`: experimental native ChatGPT-login Codex CLI transport with bounded subprocess output, failure receipts and explicit model selection. Read the [usage and limitations](docs/CODEX_RUNTIME.md) before use; publication isolation is not yet verified.
* `APIRuntime`: prediction-only LiteLLM provider/model adapter, including custom OpenAI-compatible chat endpoints. Install `[api]` (included transitively by the tutorial's NOOA environment). Supply an API-key environment variable name and optional `api_base`; no Codex login is needed. Use `TransportNOOAClient` with `BudgetedRuntime` for typed, durably budgeted GEOS role calls.
* `OpenAIRuntime`: optional asynchronous Responses API adapter; configure an explicit model and `OPENAI_API_KEY`. Install `[openai]`. Responses must complete and parse as a proposal/rationale JSON object. Network retries are disabled; the controller controls retry policy.
* `NOOARuntime`: optional NVIDIA NOOA structured-prediction adapter; install `[nooa]` and configure the model/provider. NOOA stays a backend rather than the controller's foundation.
* `AgentRouter`: maps capability names to explicit runtime names; unknown routes fail instead of silently choosing a provider.

```python
from nexus_atom_agents import AgentRouter, LocalRuntime
router = AgentRouter({"local": LocalRuntime(("my-local-agent", "--json"))},
                     {"geos.optimize": "local"})
```

The local command reads one JSON request from stdin and returns `{"proposal": {...}, "rationale": "..."}` on stdout. Context includes objective, bounded selected evidence and available capability descriptions. The consuming capability validates proposal schema, allowed targets and source hashes before changes are applied. For hosted providers, only send project data you intend to disclose to that configured provider.

API contract reference: [OpenAI Responses create](https://developers.openai.com/api/reference/python/resources/responses/methods/create). Live provider calls are not required by offline tests and were not used to validate this release. NOOA's reported usage may be incomplete; provider-side quotas are needed for strict monetary enforcement.

## Install

Python 3.12–3.13, Git, and Linux or macOS. These packages are maintained
inside the [ATOM-Translate platform repository](../../README.md), not in
separate active repositories or on PyPI. From a new parent directory:

```bash
git clone https://github.com/NexusATOM/nexus-atom-translate.git
cd nexus-atom-translate
python3 scripts/bootstrap.py --dev
.venv/bin/atom plugins
```

To include GEOS, clone [nexus-atom-geos](https://github.com/NexusATOM/nexus-atom-geos)
beside this checkout and rerun `python3 scripts/bootstrap.py --dev --jax
--geos ../nexus-atom-geos`. Run the platform checks with `.venv/bin/python
scripts/test.py`. See the [current repository map](../../README.md).

Apache-2.0. This is an independent implementation for model orchestration, not an official NASA model distribution or endorsement.

## Documentation

- [Usage and configuration](docs/USAGE.md)
- [Python API reference](docs/API.md)
- [Contributing](CONTRIBUTING.md)
- [Execution boundaries](SECURITY.md)
- [Changes](CHANGELOG.md)

## Model-independent NOOA agents

NOOA owns typed agent methods, role prompts and structured prediction. The
injected `UnifiedLLM` client owns inference. Agent definitions and deterministic
acceptance criteria do not depend on a particular model, provider, or billing
method. Install the `nooa` extra to use this layer.

`NOOARuntime(model, llm=client)` accepts an existing NOOA client. Ordinary
`provider/model` identifiers continue through NOOA's provider registry. The
optional `codex-chatgpt/<model>` route uses `CodexNOOAClient`, retaining NOOA
prediction and parsing while delegating inference to the native Codex CLI:

```python
from pathlib import Path
from nexus_atom_agents import create_nooa_client
from nooa import Agent, PredictStrategy, strategy
from nooa.config import PredictConfig
from pydantic import BaseModel

class Assessment(BaseModel):
    summary: str

class Reviewer(Agent):
    @strategy(PredictStrategy(config=PredictConfig(max_retries=2)))
    async def review(self, source: str) -> Assessment:
        """Assess the supplied source; do not claim to execute it."""
        ...

# Choose an actual configured NOOA provider/model, or opt in to the native
# transport with codex-chatgpt/<available-model>. No model is hard-coded.
llm = create_nooa_client("provider/model", directory=Path("run/inference"))
reviewer = Reviewer(llm=llm)
# result = await reviewer.review(source)
```

The native adapter requires the audited Codex CLI 0.155.1 and native ChatGPT
sign-in. It supports typed prediction, not NOOA tool/code-execution strategies.
It has no API-key fallback. Raw transport requests, responses and receipts are
saved in the supplied directory. Failed inference consumes the client's call
allowance; schema retries are additional calls (NOOA 0.0.10 `max_retries` denotes
maximum attempts). The factory allows eight calls per native client by default;
construct `CodexNOOAClient` directly to set other bounded transport options.
Persistent campaign budgets must be enforced by the outer study ledger. Token
limits are advisory; receipts report observed usage and unknown dollar cost.
Changing a provider requires conformance testing and new experiment metadata;
architectural model independence is not evidence of equal model quality.

## API model configuration

```python
from nexus_atom_agents import APIRuntime
runtime = APIRuntime(
    model="openai/YOUR_MODEL_ID",  # or anthropic/..., gemini/..., etc.
    api_key_env="ATOM_MODEL_API_KEY",
    # api_base="https://your-openai-compatible-gateway.example/v1",
)
```

Set the named variable in your shell or secret manager. Never place the key
itself in a registration. The model receives supplied messages and a JSON schema;
there are no filesystem tools, automatic retries, provider fallback or model-name
allowlist. Truncation, tool calls, and non-JSON responses fail. Models must support
text chat completion and satisfy the role schema. Custom endpoints must support
OpenAI chat completions; HTTPS is required outside localhost. See
[LiteLLM's endpoint contract](https://docs.litellm.ai/docs/providers/openai_compatible).
The GEOS operator tutorial registers this configuration and uses a persistent
physical-call budget. Provider-side spending limits are still needed.
