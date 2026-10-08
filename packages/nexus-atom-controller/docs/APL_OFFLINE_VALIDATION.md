# Offline integration validation — 2026-10-07

This checkpoint qualifies the bounded integration, not general scientific translation.

## Local results

- Translation suite with the actual local APL checkout: **18 passed** (15.05 seconds).
- Existing Controller and new translation tests in the original workspace environment: **48 passed, 3 skipped** (8.46 seconds). The skips were the two real JAX cases and the opt-in private APL test; all three ran in the isolated integration environment above. Counts overlap and must not be added.
- Ruff checks and formatting, workspace documentation checks, and source/wheel builds passed.
- APL remained unchanged. No provider calls, Discover access, or APL pushes occurred.

The integration environment used Python 3.13, JAX CPU 0.8.0, Pydantic AI 2.42.0, and GNU Fortran. APL was read at `69623c4e7acaddea2e0f2db56873bf3bd81d621a`.

## Demonstration evidence

The real APL orchestration classes ran against a scripted local FunctionModel. The completion guard rejected one unexecuted success claim, then accepted the delegated and independently validated result. Reopening the completed result returned the same receipt and evidence without another execution.

The original Fortran AXPY reference and emitted JAX float64 CPU candidate matched on all six fixed/seeded cases: maximum absolute error **0.0**, under the configured absolute/relative tolerances of `1e-12`. The run sealed 22 artifacts. The negative-control test emitted subtraction instead of addition and was rejected by numerical validation.

Tests also cover conflicting identities, unsupported model/backend/policy, stale source, artifact corruption, fabricated shared-state results, source grammar rejection, timeout, worker locking, cancellation, explicit bounded recovery, and a crash after evidence was sealed but before the result receipt was finalized.

Run directories are local evidence, not release assets: they include private APL source exports and transcripts. They are deliberately excluded from this repository. Reproduce using [the integration guide](APL_OFFLINE_INTEGRATION.md); its opt-in APL test requires an authorized local checkout. The CI workflow includes the component and real Fortran/JAX cases but does not fetch the private APL repository. Hosted execution currently stops before tests because its sibling-repository clone cannot authenticate to the private Nexus repositories. No repository CI secrets are configured. A narrowly scoped read credential or GitHub App installation must be supplied by the repository owner before hosted results can be qualified; local test results above remain the executed evidence.

## Limits and next gate

This demonstrates a fixture-specific deterministic translator, not an LLM translator or general Fortran compiler. Timings are diagnostic JAX kernel measurements, not an application speedup claim. GEOS/ECCO/ModelE acceptance policies, Julia execution, gradients, GPU performance, and production orchestration remain unqualified.

The next independent milestone should select a real model kernel and scientific acceptance policy with its owner. Paid model evaluation and Discover execution require a new authorized stage.
