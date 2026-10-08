# Research prototype completion audit

> Historical audit of `fv3-exploratory-v1`. This is not a completion audit of
> the revised NOOA architecture or the current manuscript. See
> [the active goal](ATOM_TRANSLATE_GOAL.md) and
> [the separate pilot analysis](nooa-pilot-analysis.json).

Audit date: 8 October 2026. This checks the agreed research-prototype objective,
not the original production target architecture. Tests are evidence for their
specific assertions; finite numerical checks do not establish universal fidelity.

## Requirements and inspected evidence

| Requirement | Evidence inspected and result | Boundary |
| --- | --- | --- |
| APL invokes the translation component | `packages/nexus-atom-controller/tests/translation/test_apl_integration.py` executed against the pinned local APL checkout, plus all eight trial summaries identify revision `69623c4e7acaddea2e0f2db56873bf3bd81d621a`. | Real APL runner, scripted coordinator. No live APL planning claim. |
| Live source-to-candidate generation | Eight terminal exports in GEOS `research_artifacts/fv3-exploratory-v1/`, with requests, exact responses and recorded native subscription runtime. All four accepted candidates were compared directly with their original final-response proposal strings and matched exactly. | Alias `gpt-6-sol`; returned immutable model ID unavailable. |
| Bounded repair and optional reviews | `test_agentic.py` covers all four role configurations, shared budget exhaustion and terminal replay. PPM single retained an initial 12-case development failure and an unchanged second model proposal that passed both splits. | One observed repair; review superiority is not established. |
| Independent acceptance | `test_component.py` rejects unexecuted success claims and corrupted artifacts; real APL integration checks the authoritative completion gate. | Agent prose and mutable conversational state cannot award acceptance. |
| Two actual algorithms | Frozen original-Fortran PPM and fillz source/evaluator hashes in GEOS `docs/fv3-study-registration.json`; separate split hashes and source provenance inspected. | Two FV3 algorithms, not two Earth-system models. |
| Development/held-out separation | `test_agentic.py` asserts only development feedback enters requests, hidden oracle fields never enter requests, development failure prevents held-out execution, and final held-out rejection is terminal. Frozen split checks reject renamed duplicate inputs. | This tests the feedback path and frozen cases; it does not rule out training contamination. |
| Candidate isolation and negative controls | Actual macOS sandbox tests deny direct/symlink reads, writes, networking and spawning; CPU, wall and output limits tested. Actual isolated PPM tests reject a zero-output candidate and oracle read. Fillz clipping violates conservation in ten cases and is rejected. | Hard RAM bound unverified; supervising-assistant inspection retained. No hostile multi-tenant security certification. |
| Model-context withholding | Source-only prompts, disabled tools and recorded protected-path profile hashes inspected. PPM combined has a hashed protocol note describing a transient copy outside denied roots. | The inventory deviation remains part of the result. Exhaustive withholding is not claimed. |
| Matched experimental ceilings and all outcomes | Frozen registration has two kernels, four conditions, one repeat, eight calls/two candidates/600 seconds per trial. Regenerated table verifies every exported artifact hash and accepted held-out split/count. | Equal ceilings, not equal tokens; one observation per condition prevents statistical ranking. |
| Persistent state, recovery and budgets | `test_component.py` exercises process restart, cancellation/recovery, duplicate worker rejection and receipt-commit crash reconciliation without rerunning evaluation. `test_budget.py` checks reserve-before-dispatch, concurrent limits, unchanged configuration and no refund/replay after failure. | Single-host component recovery; study generation is not automatically resumed. |
| Usage, failures and intervention | All eight summaries and response failures inspected. Total: 20 role calls, 458,829 input-plus-output tokens; four numerical passes and four contract failures. Inspections identify the supervising assistant; exact accepted source matches responses. | Supervising/development usage excluded, dollar cost unknown. Workflow latency is not acceleration. |
| Reproduction without inference | GEOS `examples/research/replay_candidate.py` verifies registration/evaluator identity and candidate hash before isolated original-Fortran comparison. Retained PPM replay reproduces 1,368 held-out passes and the recorded precision errors. | Fixed-candidate replay, not an independent generated trial; documented macOS environment required. |
| Tables, figures, diagrams and manuscript | GEOS result table regenerated from verified exports; corresponding scientific figure retained in PNG/SVG/PDF. Platform architecture documents external APL and two active Nexus repositories. IEEE source compiles with the native editor; all three PDF pages visually inspected. | The exported PDF is a research draft; authorship/venue unassigned. |
| Related work and collaborator update | `RELATED_WORK.md` records primary sources and bounded positioning; `JENNIFFER_SUMMARY.md` describes ownership, results and next steps. | Novelty and publication acceptance not claimed; collaborator provenance/authorship review precedes submission. Nothing sent. |
| Git and repository restrictions | Nexus changes are on existing PR branches. Local APL checkout remains clean at its pinned revision. Archived repositories and upstream GEOS were not modified by this audit. | Final Nexus PR merge status must be checked separately. |

## Executed verification in this final audit

- Platform control-flow, recovery and call-budget group: **27 passed, 2 skipped**
  in the base environment. The skips were numerical tests requiring JAX.
- Real APL integration, component tests (including those numerical controls),
  and opt-in macOS sandbox group: **22 passed, no skips** in the JAX environment.
- GEOS isolated PPM/fillz controls, replay integrity, table integrity, exporter and
  registration group: **16 passed, no skips** in the JAX environment.
- Regenerated all eight table rows; four accepted candidates each match one exact
  final model response. The first fillz export was supplemented from its retained
  original response, without editing candidate bytes or rerunning inference.
- Native LaTeX compilation succeeded. A locally available Tectonic 0.17.0 binary
  and the supplied template class provided a PDF export for three-page visual QA;
  no TeX installation or provider inference was required.

These are targeted checks after reading the assertions, not a claim that every
test suite ran in this audit. Earlier trial evidence retains its own environments
and commits. The final platform PR had successful Python 3.12/3.13 CI before the
latest documentation updates. GEOS hosted CI failed before tests because
`ATOM_PLATFORM_READ_TOKEN` is absent; local test results do not turn it green.

## Release and scientific boundaries

The evidence supports an auditable exploratory research prototype and a manuscript
for collaborator review. It does not support production readiness, autonomous
APL planning, a reviewer-effect ranking, speedup, full GEOS science acceptance,
or qualified ECCO/ModelE/Julia/CUDA execution. The latter need separate reference
cases, execution environments and acceptance policies.

Before external submission, collaborators must confirm authorship, APL provenance,
venue requirements and artifact access. That editorial/scientific approval is
outside this implementation's authority. The private-dependency CI credential
is an operational follow-up; do not copy a broad personal credential into CI.
Any contract improvement or additional live comparison requires a new protocol
version preserving these original outcomes and the documented deviation.
