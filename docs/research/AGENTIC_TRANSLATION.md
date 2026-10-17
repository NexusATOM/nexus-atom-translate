# Bounded agent-driven translation backend

`nexus_atom_translation.agentic.AgenticTranslationBackend` adds an asynchronous source-proposal path to the existing `TranslationService` and `APLTranslationAgent` boundary. APL still selects approved request IDs and owns project-level orchestration. This backend owns only a bounded engineering attempt.

The backend requires the controller's `agents` extra and a `BudgetedRuntime`. Operators register the backend and an explicitly split evaluator in `TranslationService`; user/model task text cannot select a provider, relax policy or bypass evaluation.

```python
from nexus_atom_agents import BudgetedRuntime, CallLedger, CodexRuntime
from nexus_atom_translation.agentic import AgenticTranslationBackend

budget = CallLedger(private_run_directory / "calls.sqlite", max_calls=8,
                    configuration={"model": selected_model, "reasoning": "medium"})
backend = AgenticTranslationBackend(
    "jax-agentic-v1",
    BudgetedRuntime(CodexRuntime(selected_model, max_calls=8), budget),
    interface=frozen_target_interface,
    reviewers=("specialist", "adversarial"),  # Or (), or either role alone.
    max_candidates=2,
)
# Register backend with the approved model and pass that service to APLTranslationAgent.
```

This abbreviated example describes configuration, not authorization to launch
calls or a complete isolation profile. Use the GEOS registered launcher for
protected-path configuration, frozen cases and the isolated candidate evaluator.
The eight-trial study has completed with the limitations in the claim audit,
including one protected-path inventory deviation. Do not pass generated Python
to the original unrestricted reviewed-code validator.

## Execution and acceptance

Each candidate round calls the generator with frozen source/interface, previous candidate and development feedback. Optional reviewers independently critique that candidate; their text is advisory. If reviewers are selected, a revision call produces the module to evaluate. Source proposals must contain a bounded `source` string that parses as Python. They are saved without executing them in the parent process.

The model adapter must implement `validate_development(directory, seconds, backend)` and the existing `validate(directory, seconds, backend)`. The former evaluates designated development cases; the latter is called once by the service after a candidate passes development. Keep frozen held-out cases and their outputs outside development validation. Interface separation alone does not prove disjoint data; the study launcher must verify the manifests and case split.

Only development `passed` and at most 20 failed case IDs are forwarded to repair prompts. Full reference arrays, arbitrary evaluator fields and held-out results are not forwarded. Development failure after the configured candidate rounds fails execution without calling held-out validation. A final held-out failure produces a rejected candidate and is not fed back into a repair. Existing deterministic acceptance and APL completion guards remain authoritative.

With no reviewers, each round uses one model call. A round with one reviewer uses three calls (generate, review, revise); both reviewers use four. All consume the same persistent ledger. These modes are implemented, but different raw call counts are not by themselves a matched-resource comparison. The study must allocate equivalent total budgets across conditions and record usage rather than granting reviewers free work.

For a performance objective, configure `optimization_objective`, a measured
`minimum_speedup`, and `max_optimization_attempts` (1–5). After a correct
baseline, the performance reviewer sees its measured development profile.
Each acceleration proposal is checked numerically and benchmarked against the
same baseline. A failed proposal's measured ratio and development outcome are
passed to the next proposal; no held-out evidence is fed back. Every attempt
has a separate candidate, validation, and timing record. The loop stops on a
verified target or when its attempt, model-call, or wall-time budget is spent.
The performance evaluator is an explicit goal constraint: a numerically valid
translation with a missed acceleration target remains available as the
baseline, but `target_met` is false. APL retains ownership of the broader
project goal; this loop is confined to the approved translation request.

## Evidence and recovery

Role results are saved as `agent-<round>-<role>.json`. Development candidates and validation reports use separate directories, and `agentic-history.json` records hashes and outcomes. The service's existing artifact collection seals these files with the experiment. Native Codex receipts add detailed transport evidence; other runtimes retain their own declared provenance. The backend version includes interface, role choices, candidate limits and operator-declared runtime configuration.

Malformed proposals, syntax errors, transport failures, exhausted call budgets and evaluator exceptions fail the current service attempt; they are not silently excluded or automatically retried. Numerical development failures can trigger another candidate within the bound. Completed requests are not replayed. Interrupted execution continues to require explicit service recovery, and old call reservations are never refunded. Failed-call token usage may be unknown; do not treat it as zero measured cost.

## Offline validation status

Scripted runtime and evaluator fixtures exercise all four modes through `APLTranslationAgent` and the real persistent `TranslationService`. They verify numerical repair, shared budget exhaustion, rejection of agent pass claims, no forwarding of hidden evaluator fields, single held-out evaluation, development-failure gating and completed-run idempotency. The translation test group passed 21 tests with three environment-dependent skips in the local base environment.

These fixture tests establish control flow, not source-translation quality.
Separate registered PPM and fillz trials now exercise this backend through the
pinned APL runner with frozen development and held-out suites. Their live model
outcomes, response-contract failures and inspection interventions are retained
in the GEOS repository's `research_artifacts/fv3-exploratory-v1/`. APL dispatch
remains scripted. See the [summary](JENNIFFER_SUMMARY.md) and
[claim audit](CLAIM_AUDIT.md) for the measured scope.
