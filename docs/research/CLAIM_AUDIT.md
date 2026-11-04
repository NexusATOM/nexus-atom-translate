# Current publication claim audit

Evidence snapshot: 28 trials in `fv3-role-comparison-v2` and `fv3-complexity-v1`,
plus three explicitly separate audits and separately registered follow-ups. Earlier studies remain historical records.
This is a claim boundary, not a publication acceptance certificate.

| Claim | Evidence and defensible interpretation |
| --- | --- |
| Translation integrates with stateful orchestration | Pinned actual runner, scripted coordinator dispatch, typed requests, authoritative completion checks. No measured autonomous-planner benefit or non-stateful ablation. |
| Real Fortran-to-JAX translation | Live NOOA generation, exact retained candidates and original Fortran references for five related FV3 tasks. Not five independent Earth-system models. |
| Numerical feedback enables repair | Three observed within-trial trajectories reduce 96, 160 and two development failures to zero, followed by held-out acceptance. Not a population treatment-effect estimate. |
| Specialists outperform a single agent | **Not established.** Numerical repair, self-review and team each accept 7/7; repair uses 9 calls, self-review 28 and team 32. Six paired replays find no review-induced correctness rescue. |
| One-shot is numerically wrong in 4/7 | **Incorrect wording.** It has one numerical rejection, one runtime failure and two supervision timeouts; both delayed candidates pass unchanged. Workflow completion and numerical fidelity differ. |
| Conservation establishes correctness | **False in the controlled audit.** A two-expression mutation passes physical checks but fails two development and six held-out reference checks. |
| New physics was discovered | **Not established.** Arithmetic sensitivity is a numerical finding; no new parameterization or model-level physical benefit was demonstrated. |
| Full GEOS scientific validity | **Not established.** Frozen routine-level CPU tests cover specified domains and precisions; climate, coupling, gradients and long-horizon checks remain. |
| All seven roles are empirically validated | **Not established.** The broader architecture contains seven roles; experiments exercise explicitly configured subsets. |
| Model independence | Interfaces separate NOOA roles, inference clients, model adapters and backends. Experiments use one mutable model alias; no cross-provider quality claim. |
| ECCO, ModelE, LIS, Julia or CUDA qualification | **Not established.** Extension interfaces and synthetic fixtures are not model-specific scientific results. |
| Reproducibility | Exact source and artifact hashes permit numerical replay and audit. Mutable inference aliases prevent identical-generation guarantees. |
| Recovery and authoritative state | Tested terminal replay and persistent reservations; interrupted generation is not automatically resumed. No universal distributed exactly-once claim. |
| Safe unattended execution | **Not established.** Source inspection and tested isolation controls support supervised research; a hard RAM limit is unverified. |
| Cost and speedup | Report calls/tokens, including failed trials. A selected larger CPU PPM component exceeded compiled Fortran by at least 1.526× after measured revision; smaller tiles did not. No full-GEOS, GPU, or dollar-cost claim. |
| Compounding agent improvement | **Not established.** In a two-task, 21-trial sequential pilot, the second lesson saved calls over the first-lesson snapshot once and tied twice. After both curator calls and both tasks, expanded memory cost two more calls and 95,057 more reported tokens than neutral guidance. Neither lesson is qualified for ordinary agent use. |
| State of the art | **Not established by this study.** Position as an implemented evidence-producing integration and an empirical workflow comparison with bounded scientific lessons. |

The current data check verifies all 28 exported candidates, artifact hashes, plot
coordinates and supplemental audit sets. Arrays are test cases within trials,
not independent agent-study observations. Equal ceilings do not mean equal
consumed compute. Extension tasks were selected after the principal comparison;
post-hoc audits are labeled and never replace registered outcomes.

The separate `fv3-mechanism-v1` pilot completed all eight trials: three accepted
repairs, four probe-contract failures and one proposal-contract failure. It used
28 calls and 986,000 reported tokens. Its team mutation trial demonstrates one
executed counterexample-to-repair trace with 128 final passes. General repair and
independent proposals also correct the mutation; this is not team superiority.
The same unique failing probe persists across two actions and must not be counted
as two discoveries. The corrected-interface replication accepts 7/8, with no recurrence of the earlier
Courant/null-retention errors. Its remaining transport-contract failure is retained;
the recorded response passes offline replay after a parser fix. Forty-two focused
tests pass, with one existing opt-in sandbox test skipped. The original frozen
results remain unchanged; improved rates across registrations do not isolate a
causal effect of a single software fix.

## Completed compound-defect comparison

A separate prospective eight-trial comparison repairs four authored mutations of
one FV3 transport implementation. General repair and the role team each accept
4/4, with four paired ties. General repair uses 597,235 reported tokens and the
team 598,351; each uses 16 calls. All eight final accepted source hashes are
already present after action one, so later actions do not correct the source.
This does not support multi-agent superiority or a complexity-dependent benefit.

All four starting mutations pass the existing physical-invariant checks while
failing 64, 16, 72 and 75 of 128 numerical reference cases. This strengthens the
case for complementary local-reference and physical checks. The mutations are
correlated, the final split is reused, and each workflow has one observation per
case; these are repair challenges, not eight new GEOS translations.

## Project scope and intended impact

NASA Earth Modeling Nexus is an integrated modeling community including GEOS,
ModelE, ECCO, LIS and ISSM. ATOM explores relevant technologies, develops agents
for GEOS dynamical-core code translation, and aims to orchestrate translation
agents with GEOS CF and Noah-MP emulators. Science-quality and explainability
assessment and risk reduction for larger model-refactoring investments are
intended project impacts. This paper supplies bounded translation evidence; it
does not demonstrate emulator integration, ISSM translation, or a systematic
project-wide explainability assessment.
