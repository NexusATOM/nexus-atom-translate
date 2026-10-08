# Publication claim audit

> Historical audit of `fv3-exploratory-v1`. This is not a completion audit of
> the revised NOOA architecture or the current manuscript. See
> [the active goal](ATOM_TRANSLATE_GOAL.md) and
> [the separate pilot analysis](nooa-pilot-analysis.json).

This is a claim boundary, not a completion certificate. Actual trial results live
in the GEOS repository under `research_artifacts/fv3-exploratory-v1/`; the frozen
registration is `docs/fv3-study-registration.json`. All eight registered trials
have terminal exports; the result table has been regenerated from their verified
artifact hashes. This does not establish that every publication deliverable is complete.

| Proposed claim | Evidence required | Current defensible wording |
| --- | --- | --- |
| APL orchestrates Nexus translation | Execution through the pinned APL runner, request identity, authoritative terminal result | Scripted FunctionModel dispatch through APL invokes a bounded Nexus translation component. This does not establish a live-model APL planner. |
| Agents translate real scientific source | Exact pinned Fortran input, recorded live prompt/output, unchanged candidate, executed reference comparison | Actual source-to-JAX inference has been run. Report individual numerical outcomes; reviewed ports and scripted controls are separate. |
| Specialist/adversarial review improves translation | Repeated matched trials, uncertainty at trial/kernel level, retained failures, comparable resource accounting | Not established. The current exploratory design has one trial per kernel/condition and equal ceilings, not equal consumed tokens. |
| Numerical fidelity | Development and held-out reference checks, fixed tolerances, independent invariants | Finite CPU kernel checks for the tested domains; not universal equivalence, gradient fidelity, long-horizon stability or full GEOS science acceptance. |
| Generalization | Independent kernels and ultimately separate models with real references | PPM and fillz exercise different algorithms within FV3. xppm/yppm are related axes, not independent model replications. ECCO/ModelE support is not established. |
| Reliable rejection | Wrong-code and false-success controls; authoritative evidence gate | Tested controls reject deliberate wrong candidates and unexecuted success claims. No quantified general false-acceptance probability follows from a small control set. |
| Recovery without duplicate work | Interrupted-process tests, call reservations, terminal replay, verified artifacts | Component recovery and terminal replay are tested within documented single-host limits. The study launcher does not resume interrupted generation; reservations stay consumed. |
| Safe unattended execution | Verified isolation, resource limits and a reviewed threat model | Not established. macOS path/network/process restrictions are tested; hard RAM limits remain unverified. Source inspections are recorded interventions. |
| Reproducibility | Source/manifest/environment hashes, exact prompts and candidates, commands, original reference available | Artifacts enable audit and replay of the numerical checks. Stochastic model aliases and unavailable returned snapshot IDs prevent a promise of identical regenerated candidates. |
| Cost efficiency | Actual usage, failures included, measured billing and comparable workloads | Report observed input/output tokens and calls. Subscription dollar cost is unknown; generic ledger cost defaults must not be interpreted as measured zero cost. |
| Performance acceleration | Equivalent native/JAX timing scopes, warmup/compile separation, synchronization, repeated measurements | No GEOS, GPU or kernel speedup claim is currently supported by the live translation study. Trial latency is workflow time, including inspection and evaluation. |
| Novel research contribution | Related-work comparison and evidence of a specific distinction | Candidate contribution: the integrated, auditable boundary between APL coordination and reference-checked scientific translation. Novelty and publication acceptance are not established. |

## Failure taxonomy

Keep response-contract failures, syntax errors, candidate execution failures,
numerical rejections, timeouts, budget exhaustion and interrupted/unknown runs
separate. A reviewed proposal that fails parsing has not been numerically tested;
it must not be described as scientifically incorrect. Conversely, successful
JSON parsing does not establish numerical correctness.

The initial registered fillz review trials exposed the distinction between the
outer response schema and the inner proposal object: a syntactically valid outer
JSON envelope can contain raw Python where JSON-encoded proposal data is required.
Retain those failures in the frozen study. Any subsequent contract improvement
requires a new protocol version for comparative experiments; do not reinterpret
or silently repair previous responses and count them as successful original runs.

## Required disclosures in the manuscript

- Selection of FV3 kernels, branch coverage and finite test domains; only two
  algorithms from one model family.
- Requested model alias, reasoning level, CLI version, execution dates and call
  ledger; returned snapshot identifier unavailable where applicable.
- Public upstream source and residual training-data contamination risk; protected
  paths cover known local copies, not an exhaustive proof of no contamination.
- Scripted APL dispatch versus live candidate inference; no use of NOOA inference
  in the registered native Codex conditions.
- Exact reviewer prompts and role routing. Named role differences alone do not
  establish independent expert knowledge or diversity of model errors.
- Supervising-assistant versus human inspection; no edits to accepted generated
  candidates; inspection time included in workflow latency.
- All registered outcomes, unknown usage and intervention, plus failures from
  preparatory pilots reported separately rather than pooled as matched trials.
- No claim of production readiness, Discover qualification, GPU acceleration,
  external-model support or publication novelty based on architecture alone.
