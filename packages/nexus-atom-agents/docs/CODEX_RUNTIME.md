# Subscription-backed Codex runtime (experimental)

`CodexRuntime` implements the existing `AgentRuntime` proposal interface through the locally installed Codex CLI. It uses the user's native ChatGPT login. No credential extraction, API-key fallback, credit purchase, login modification, candidate execution or automatic retry is performed by this adapter.

This transport has offline subprocess/protocol tests. **No live inference through the adapter or publication trial has yet been validated.** Codex configuration changes can alter tool availability; read-only mode is not a source-isolation boundary. Do not use this adapter for leakage-controlled results until the study launcher verifies a separate isolation boundary and the actual model context/tools.

## Setup and use

Install an independently trusted Codex CLI. The current adapter requires exactly `codex-cli 0.155.1`, matching the locally inspected flags; another version fails before inference and needs an adapter audit. Check `codex --version` and `codex login status`. Use `codex login` yourself if needed. Never put credentials in experiment manifests.

Install the platform packages using the [root instructions](../../../README.md). Within an async application:

```python
from pathlib import Path
from nexus_atom_core import Task
from nexus_atom_agents import AgentContext, CodexRuntime

runtime = CodexRuntime(
    model="YOUR_SUBSCRIPTION_AVAILABLE_MODEL",  # Explicit; no inferred entitlement.
    reasoning="medium", timeout=180, max_calls=2,
)
result = await runtime.execute(
    Task(capability="translate"),
    AgentContext(
        objective="Translate the supplied routine into the specified JAX interface",
        evidence={"source": selected_source, "interface": target_interface},
        directory=Path("local-private-run-records"),
    ),
    [],
)
# result.proposal is untrusted data. Validate it and use a separate isolated evaluator.
```

No live call is part of installation or unit tests. Choose the same available model and reasoning setting for all comparison conditions. Fresh empty working directories, ephemeral CLI sessions, ignored user configuration, disabled shell/web/app/plugin/agent features and zero project-document allowance reduce accidental context inheritance. Managed configuration and host-discovered context still require inspection. Tool events cause the result to be rejected, but rejecting an event afterward does not undo a tool action or prove it never read a withheld file.

## Records and limits

Each invocation creates a unique owner-only `codex-<id>` directory under `AgentContext.directory` containing the exact `request.json`, bounded `events.jsonl` and `stderr.txt`, `receipt.json`, and a `result.json` only on success. Keep these private: requests may contain nonpublic source, outputs may quote it, and CLI diagnostics may contain local details. Review and sanitize before publishing. The receipt records the request hash, requested model, CLI version, settings, timestamps, elapsed time, status and available token usage. The current JSONL protocol does not establish the returned model version; the receipt leaves it null. A crashed host may leave a `started` receipt; there is no automatic replay or inference that the call was free.

- `max_calls` is an in-memory per-instance guard, counting failures too. Restarting the process resets it. A durable study-wide reservation ledger remains required.
- The timeout applies separately to CLI version, login-status and inference processes. Output byte limits apply per stream. All subprocess groups are terminated on timeout/cancellation/overflow; partial inference output is retained.
- `AgentContext.max_output_tokens` is advisory here. It is not an enforced CLI generation limit. Token usage is available after completion, and may be unknown on failures. Cached input is included in input token totals rather than added a second time.
- `cost_usd` is null because subscription usage is not a measured marginal API charge. The legacy `Usage.cost` default of zero must not be treated as a measured cost; use the receipt's billing fields for publication tables.
- CLI/account limits are shared with other Codex work. Stop on rate-limit failures. Do not infer available calls from a percentage, automatically reset limits, buy credits or switch to an API provider.
- Receipt files are local evidence, not cryptographically sealed experiment records. Study integration must ingest them into the existing authoritative artifact store.

## Offline verification

From the platform checkout, with the development environment installed:

```sh
python -m pytest packages/nexus-atom-agents/tests -q
```

Tests launch a fake local CLI (no model/network usage) and exercise protocol parsing, native-login enforcement, unsupported versions, process errors, malformed output, tool-activity rejection, timeouts, cancellation, output overflow and per-instance call accounting. Actual CLI inference compatibility and isolated source-generation quality are separate validation gates.

Official references: [authentication](https://learn.chatgpt.com/docs/auth), [developer commands](https://learn.chatgpt.com/docs/developer-commands), [configuration](https://learn.chatgpt.com/docs/config-file/config-reference). Inspected 2026-10-07.
