# Subscription-backed Codex runtime (experimental)

`CodexRuntime` implements the existing `AgentRuntime` proposal interface through the locally installed Codex CLI. It uses the user's native ChatGPT login. No credential extraction, API-key fallback, credit purchase, login modification, candidate execution or automatic retry is performed by this adapter.

This transport has offline subprocess/protocol tests. **A native-subscription transport response has been observed (see the failure/reparse record below); no publication trial has yet been validated.** Codex configuration changes can alter tool availability; read-only mode is not a source-isolation boundary. Do not use this adapter for leakage-controlled results until the study launcher verifies a separate isolation boundary and the actual model context/tools.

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

- `max_calls` is an in-memory per-instance guard, counting failures too. Restarting the process resets it. Use the durable `CallLedger` wrapper below for study-wide call reservations.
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

## Durable call budget

Wrap the runtime with `BudgetedRuntime` and a `CallLedger` shared by every process in the pilot. The ledger freezes its maximum call count and operator-supplied configuration when first created. Reopening with changed settings fails. Reserve unique, stable task IDs for each trial/role/attempt; replaying an existing ID fails before runtime dispatch, regardless of its prior status. A deliberate repair uses a new ID and consumes another call.

```python
from nexus_atom_agents import BudgetedRuntime, CallLedger

ledger = CallLedger(
    Path("local-private-run-records/pilot.sqlite"),
    max_calls=2,
    configuration={"model": selected_model, "reasoning": "medium", "study": "pilot-v1"},
)
runtime = BudgetedRuntime(
    CodexRuntime(model=selected_model, reasoning="medium", max_calls=2), ledger,
)
# Task(id="pilot1.translate", capability="translate") supplies the reservation key.
# Execute through this wrapper, not the underlying runtime.
```

`ledger.snapshot()` reports all consumed slots and outcomes. Failed/cancelled calls retain their slots. A process crash leaves a `reserved` entry and never triggers an automatic retry. Once an operator has verified that its process stopped, `mark_interrupted(reservation_id, confirmed_process_stopped=True)` classifies the unknown outcome without refunding it. This explicit acknowledgment does not itself inspect a PID.

A request digest covers the abstract task, supplied evidence, capabilities and advisory output allowance; the Codex receipt separately hashes the exact transport prompt and records `task_id` for correlation. Successful results and reported usage are hashed/recorded in the ledger. Failed-call usage is null, not zero. Context directories are deliberately excluded from request hashes. Protect the ledger and receipts in private storage; the filesystem owner can still edit/delete them, and writing them into the sealed experiment store is separate work.

This is a **call-count** budget. It does not provide hard in-flight token or dollar enforcement, validate the actual runtime against operator-declared configuration, or establish a statistically matched study. Reviewers, generators and repairs must share the intended study/trial budget. The study launcher is responsible for binding the selected configuration, controlling trial allocations, retaining failures and enforcing the isolation gates before invoking this wrapper.

## Blocking known solution and evidence paths

On macOS, `CodexRuntime(..., protected_paths=(...))` wraps the native CLI in a Seatbelt profile that denies reads and writes under the selected canonical paths. Include all source checkouts containing target implementations, installed copies, prior run/oracle directories, and any saved session/memory trees containing solutions. The runtime records paths and the profile digest in its receipt. Existing tool-disable flags remain in effect.

The opt-in test `ATOM_TEST_MACOS_SANDBOX=1 python -m pytest packages/nexus-atom-agents/tests/test_codex.py -q` verifies direct and symlink canary reads are denied. A real CLI preflight also confirmed native ChatGPT login and version discovery under the profile without inference. This is an explicit path-denial boundary, not a blanket claim that every possible copy or previously trained solution is inaccessible. The receipt conservatively leaves `isolation_verified` false; study manifests must identify the tested scope, copied artifacts and remaining limitations.

The model process still needs network access and its native credentials to contact the subscription service. This profile is not the no-network candidate sandbox. Never extract the native login into a custom HTTP client. Unsupported platforms fail when protected paths are requested; there is no silent unprotected fallback.

## First native-subscription transport observation

A real `gpt-6-sol` call using native ChatGPT login completed under the protected-path profile. It returned structured Python source for a small synthetic scaling interface. The original adapter incorrectly classified the pinned CLI's exact disabled-Code-Mode-host warning as tool activity. No tool events occurred. The parser now permits only that exact warning and still rejects unknown errors/tool activity.

The initial failed adapter receipt and consumed ledger reservation were preserved. Its saved JSONL was reparsed offline with the corrected parser; no repeat inference was used. The response reported 8,556 input tokens and 363 output tokens (including 264 reasoning output tokens). Generated code was not executed. See the [sanitized transport record](../../../docs/research/subscription-transport-evidence.json). This confirms a subscription-backed transport response, not PPM translation accuracy or a completed publication experiment.
