# APL scientific translation integration: offline milestone

APL owns project orchestration. Nexus supplies a bounded scientific translation component with separate model and target-backend interfaces. The new `nexus_atom_translation` namespace ships in the existing Controller distribution for now; no repository migration or existing API removal is required.

This milestone implements a versioned request/result boundary, idempotent local receipts, controlled recovery, independent numerical evaluation, an APL agent wrapper, and an offline Fortran-to-JAX demonstration. It does **not** implement a general Fortran compiler/transpiler, production GEOS/ECCO/ModelE adapters, Julia translation, hosted model reasoning or Discover execution.

## Architecture

```mermaid
flowchart TB
  A[APL Stateful-Orchestration: project coordination] --> B[APLTranslationAgent: approved request ID]
  B --> S[TranslationService: receipts and bounded execution]
  M[Model adapter: reference inputs and acceptance policy] --> S
  T[Target backend: translation and target runner] --> S
  S --> E[Existing Nexus Controller and LocalScheduler]
  E --> V[Deterministic numerical evaluator]
  E --> D[(Verified experiment store)]
  V --> D
  D --> R[Structured result and artifact references]
  R --> B
  B --> A
```

The model adapter owns reference execution and acceptance. The backend owns emission and a target runner. Both are operator-trusted Python plugins, not model-selected executables. APL receives a concise outcome, not every source file and log. The request's model/backend identifiers must be in explicit registries; unknown identifiers fail, with no fallback to a toy example.

## What works now

| Area | Evidence / supported scope |
|---|---|
| Contract | `TranslationRequest`, `Receipt`, `TranslationResult`, schema version 1; published JSON schemas in `schemas/translation/` |
| Request identity | Unique request ID and idempotency key; canonical digest; changed request/policy cannot reuse the identity |
| Source | Operator-approved relative path, no traversal/symlinks, 256 KiB bound, SHA-256 pin, saved source copy; source revision is an operator label, not automatic Git verification |
| Execution | One attempt at a time per service directory; one bounded local engineering task per attempt; no model/API/HPC allocation calls |
| Results | Execution completion differs from candidate validation; validated means only the configured numerical fixture policy passed |
| Evidence | Existing Nexus sealed metadata, artifact hashes, verified reads/resume and crash reconciliation |
| Recovery | Explicit confirmation that abandoned local processes stopped; seal unfinished attempts or reconcile an already sealed result without re-executing |
| Cancellation | Cancel queued receipts; cancel the owning asyncio task for active local work, then explicitly recover |
| APL | Public `async run(task)` interface; task is exactly an approved request ID; completion guard reads authoritative stored results |
| Backend | `jax-axpy-v1`: recognizes only the documented AXPY subroutine, allowing case/whitespace/comments, emits JAX JIT float64 CPU code |
| Reference | Original Fortran compiled with GNU Fortran; target compared on six fixed/seeded cases |
| Timing | First-call and five subsequent completed JAX timings per case; **no CPU/GPU or application speedup claim** |

No pretense of broad grammar support: additional statements, renamed interfaces, altered expressions, other declarations, modules, MPI and general Fortran constructs are rejected. This backend is a fixture-specific deterministic translation baseline for the integration, not a learned translator. The input fixture is original project code; no GEOS/ECCO/ModelE source is distributed with it.

## Installation

Use Python 3.12 or 3.13, GNU Fortran (`gfortran` on PATH), and this
consolidated platform checkout. From `nexus-atom-translate`:

```bash
python3 scripts/bootstrap.py --dev --jax
```

The JAX CPU baseline is pinned to 0.8.0 and the APL example uses Pydantic AI 2.42.0. The private APL checkout is required only for the actual orchestration example/test. No APL source is included in this repository, and no credential is read or created by our demo.

The APL example uses commit `69623c4e7acaddea2e0f2db56873bf3bd81d621a`. It reads that Git revision into an isolated output directory with its original license files. APL's own event/transcript writers therefore write in that output copy, never in the supplied APL checkout. Do not commit or upload the exported private source or generated APL transcripts to a public repository.

## Run the actual APL integration without a model service

From `nexus-atom-translate`, with the authorized APL checkout beside it,
select a fresh output directory:

```bash
.venv/bin/python packages/nexus-atom-controller/examples/translation/apl_demo.py \
  --apl-checkout ../Stateful-Orchestration \
  --output /tmp/nexus-apl-jax-example
```

The local Pydantic AI `FunctionModel` scripts coordinator decisions. The demonstration first emits an unexecuted success claim; an added async output validator rejects it. The coordinator then delegates the approved request, reads shared state, and returns. GNU Fortran compiles/runs the original fixture, JAX executes the generated candidate, and the component computes numerical acceptance. The script verifies completed-result resume and writes `report.json`.

No paid provider call occurs. This proves the APL integration and the restricted transformation; it does not evaluate real LLM planning or translation ability. A synchronous Pydantic AI output validator may run in a worker thread: use an **async** validator to access this thread-confined SQLite service, as the example does.

For the separate GEOS PPM study, the caller may pass its
`GEOSTranslationRuntime` as `geos_handoff_runtime` to `apl_demo.main`. The
example attaches a content-free role-event sink after constructing APL's
runner; each actual GEOS role completion is written to APL's native event
publisher as `geos.agent.handoff`. The GEOS runtime also retains its own
hash-chained JSONL record with task/capability, role/method, UTC times,
status, reported usage, and input/output hashes. This records who executed a
role while leaving translation acceptance with the deterministic evaluators.
The AXPY command above has no GEOS roles and therefore emits no such events.

The GEOS backend can require a passing numerical check and nonempty measured
development timings before requesting an acceleration proposal with
`require_measured_profile=True`. The option is bound into the backend version;
unprofiled revisions cannot silently enter the measured optimization loop.

To use a real coordinator later, retain the same adapter and deterministic completion validator, but select a model only after the project's explicit budget authorization. Do not remove the completion check: APL's existing read-after-delegation barrier does not require a delegation to occur.

## Component API

```python
from pathlib import Path
from nexus_atom_translation import TranslationService, FortranAxpyFixture, JaxAxpyBackend

service = TranslationService(
    Path("/tmp/component-state"),
    source_root=Path("approved-source-directory"),
    models={"fortran-axpy-fixture": FortranAxpyFixture()},
    backends={"jax-axpy-v1": JaxAxpyBackend()},
)
# request = TranslationRequest.model_validate_json(...)
# receipt = service.submit(request)       # persists without starting work
# result = await service.run(receipt.job_id)
# same = await service.run(receipt.job_id)  # completed work is verified and reused
# service.status(receipt.job_id)
# service.result(receipt.job_id)
# service.close()
```

An APL state can inherit both `TranslationState` and `OrchestrationState`. Populate `translation_requests` outside the LLM with approved requests. Register `APLTranslationAgent(state, service)`. Its text task must equal a request ID; free-form instructions cannot change the approved source, policy or budget.

Call `adapter.require_completed(required_ids)` before accepting the workflow's final answer. This allows honest terminal failures/rejections to be reported. Use `require_validated=True` only where the application specifically requires successful acceptance. The guard never accepts a model-written `translation_results` boolean as evidence; it verifies the component receipt and sealed artifacts.

The boundary is currently in-process, not a remotely authenticated HTTP service. `atom serve` remains the existing read-only inspector. Do not expose this worker directly as a multi-tenant server.

## State and failure semantics

- `queued`: accepted source snapshot and request, no work started.
- `running`: an attempt was reserved; a process crash can leave this status behind.
- `completed`: the pipeline ran; candidate may be `validated` or `rejected`.
- `failed`: execution failed, such as unsupported source, compiler error or timeout.
- `cancelled`: a queued job was cancelled before execution.
- `interrupted`: execution/receipt publication was interrupted and explicit recovery is required.

`target_met` means the registered numerical acceptance policy passed. There is no performance target, gradient requirement or full-model science target in this milestone; those require future contracts/policies.

`wall_seconds` is a per-attempt deadline when positive. Set it to `null` to
disable orchestration and task wall deadlines for a long-running research
translation. `max_attempts` still caps all attempts for a request (1–3); only
explicit interruption recovery can enable another attempt. There are no
automatic quality retries or repair loops. With a finite deadline, nominal
execution time is bounded by `max_attempts × wall_seconds`, excluding caller
idle time and final persistence overhead. Candidate execution sandboxes may
retain independent resource limits; their timeouts must be reported as
execution outcomes rather than numerical disagreements. No token/cost
allowance is exposed because this component makes no model calls.

Completed/failed/cancelled results are terminal and reused. To attempt a different translation/policy or retry a failed candidate, submit a new approved request. A changed model/backend implementation version requires a new request before fresh execution. Adapter authors must bump versions when their implementation/configuration changes; versions are not cryptographic attestations of arbitrary Python plugin code.

For an abandoned attempt:

```python
await service.recover(job_id, previous_processes_stopped=True)
```

Only pass that flag after confirming the old local processes are stopped. Recovery never runs a new capability: it reconciles sealed results or seals the abandoned attempt. If another attempt is permitted, it returns the receipt to `queued`; otherwise it stays interrupted. A subsequent explicit `run` starts a new attempt.

The service does not claim exactly-once OS side effects after SIGKILL. A hard process death can orphan local children; there is no remote job reattachment service here. An active writer lock prevents concurrent execution/recovery in the same directory; read-only status queries remain available. Graceful task cancellation propagates through LocalScheduler process cleanup. This is deliberately narrower than Discover/Slurm recovery.

Source isolation is a copied input and generated output inside an experiment directory for this single-file fixture. Existing GEOS detached-worktree support remains available separately and is unchanged. Plugins/executables are trusted code, not an OS security sandbox.

## Model/backend extensions

[Extension scaffolds](../examples/translation/extensions.py) illustrate ECCO and ModelE model adapters and a Julia backend. They raise `NotImplementedError` and are **not registered**. Their purpose is to make the boundaries concrete without claiming production support.

A new model adapter supplies its source filename, versioned policy, representative cases, reference build/run process and deterministic numerical/scientific checks. A backend supplies a supported transformation, generated filename, environment and target runner. For this initial AXPY protocol the runner reads `cases.json` and writes `observations.json` containing case IDs, candidate arrays and precision, plus optional timing information. A broader model will need an agreed data protocol; simply adding an identifier is not sufficient.

To qualify ECCO/ModelE or Julia, first add a small real case and independent checks, then add an explicitly tested model/backend pair. Do not use these placeholders as aliases for the AXPY fixture. Validate JAX gradients separately if differentiability becomes an explicit requirement. Julia must establish its own precision, interoperability, compilation and allocation behavior.

## Benchmarks and tests

```bash
# From nexus-atom-translate: fixture, failure, state and compiled-reference tests.
.venv/bin/python -m pytest packages/nexus-atom-controller/tests/translation -q

# Opt in to the private APL integration test with your existing checkout.
NEXUS_APL_CHECKOUT="$(cd ../Stateful-Orchestration && pwd)" \
.venv/bin/python -m pytest packages/nexus-atom-controller/tests/translation -q
```

Without `NEXUS_APL_CHECKOUT`, only the private integration test skips. Without JAX or GNU Fortran the two real translation cases skip; such a run is not full fixture qualification. Nexus CI installs JAX and GNU Fortran, so it exercises correct and deliberately wrong compiled-reference cases. It cannot access the private APL repository by default. Local opt-in execution supplies that integration evidence without exporting APL source.

The negative control changes addition to subtraction in the emitted candidate and must be rejected by the same reference policy. Other tests cover identity conflicts, unsupported models/backends, unauthorized policy/path/source, source/artifact corruption, fabricated shared-state success, timeout, concurrent workers, cancellation, explicit recovery, receipt-publication crash and implementation version drift.

For the AXPY fixture, acceptance is `abs(candidate - reference) <= 1e-12 + 1e-12 * abs(reference)`, with finite float64 values, exact case identity and matching lengths. The six cases cover zeros, signs, scale changes, and seeded arrays of lengths 7, 31 and 257. No held-out scientific task corpus or independent model-generated attempts are claimed. JAX code generation receives only source text, not the reference output.

Timing records separate the first completed call from five subsequent calls, use float64, force CPU, and wait for completion. They measure JAX dispatch plus execution, not GPU acceleration, pure device-kernel time, application speedup or engineering cost. The first call of a later same-shaped case may reuse compiled code; it is not guaranteed to be a fresh compilation measurement. See [JAX benchmarking guidance](https://docs.jax.dev/en/latest/201/profiling.html) and [precision configuration](https://docs.jax.dev/en/latest/101/default_dtypes.html).

## Stop boundary and next decisions

This release stops at the offline milestone. No APL repository changes, paid model calls, Discover jobs, repository consolidation or breaking migrations are included. Next work needs a chosen real model routine, target requirements and expert-approved acceptance policy. Provider quality evaluation and Discover qualification remain separate, explicitly authorized milestones.

The [earlier audit](APL_INTEGRATION_ANALYSIS.md) describes the pre-integration snapshot and broader gaps. It remains historical evidence; this guide describes the new offline component.

## Recorded validation

See [the offline validation checkpoint](APL_OFFLINE_VALIDATION.md) for executed test counts, numerical results, and qualification limits.

Hosted CI currently cannot clone private Nexus sibling repositories without a scoped read credential. See the validation checkpoint; do not interpret the configured workflow as a successful hosted run.
