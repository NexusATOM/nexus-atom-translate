# ATOM-Translate evidence audit

Audit: 8 October 2026. This supersedes the historical prototype audit for the
current NOOA implementation and manuscript, without changing either registration.

| Goal requirement | Evidence inspected | Conclusion and scope |
| --- | --- | --- |
| Naming, attribution and ownership | `paper.tex` title, abstract, introduction, architecture and conclusion; citation to Millison et al., DOI 10.1609/aaaiss.v8i1.42579 | ATOM-Translate is the translation component for ATOM/Nexus; the Johns Hopkins University Applied Physics Laboratory foundation retains orchestration ownership. |
| Seven GEOS roles | `geos_agents/agents.py` defines GEOSAgent and Repository, Architecture, CUDA, Performance, Validation and Adversarial agents; role diagram/table in paper | Implemented roles; the live pilot exercises Repository, Validation and Adversarial methods, not a seven-role efficacy comparison. |
| NOOA with interchangeable inference | `nooa_codex.py`, runtime/factory routing and `test_nooa_codex.py`; `nooa_translation.py` and typed role tests | Actual NOOA dispatch supports injected clients and native transport. Offline client substitution, schema failure, retry/call accounting, provider-route preservation and no API-key propagation are asserted. Cross-provider scientific quality is unmeasured. |
| Live integration | Eight `fv3-nooa-pilot-v1` exports, registered hashes and actual role records | Live generation/review through NOOA, with scripted coordinator dispatch through the pinned state-machine runner. Not live autonomous project planning. |
| Deterministic acceptance and physical checks | Development/held-out reports, fillz weighted mass/nonnegativity policies, wrong-code controls and independent budget evaluator tests | Six accepted trials, two timeouts; 216-case PPM repair and 402-case precision failure retained. Synthetic general budgets are not GEOS water/energy validation. |
| State and accounting | Physical call ledgers/receipts, persistent translation service, response/candidate identities, terminal outcomes | 24 consumed physical calls; 615,940 reported tokens plus two unknown interrupted-call usages. No inferred zero billing cost. Component recovery is distinct from resuming the frozen trial launcher. |
| Preserve prior evidence | `verify_paper_data.py` verifies all eight old exports, historical repair counts and the new spatial plot; no historical candidates edited | Four accepted and four response-contract failures remain attributed to the original direct runtime. No pooled accuracy claim. |
| Reproducible new evidence | `analyze_nooa_pilot.py` verifies manifests, artifact hashes, accepted held-out identity, physical usage and source identity; `update_nooa_results.py` requires all eight exports and checks stated repair/precision counts | Final results table and two new graphs derive from retained evidence. Exact candidate regeneration from a stochastic alias is not promised. |
| Model portfolio | Model-adapter section/table covers GEOS, ECCO, ModelE and LIS; backend discussion covers JAX, Julia and CUDA | GEOS/FV3 CPU JAX is evaluated; other model examples remain synthetic and other backends require qualification. |
| Scientific manuscript | Current IEEE source contains scientific argument, methods, two distinct studies, discussion, nine inline vector figures and references; native compilation succeeds | Suitable for collaborator scientific review; the user subsequently requested PDF export. All 12 pages were rendered and visually inspected, including the redesigned spatial repair and physical-conservation figures. See `output/pdf/atom-translate-paper.json` for source/PDF hashes. |
| Verification and repository boundaries | Full local GEOS log: 158 passed, 2 skipped; source/tests unchanged since that run. Platform tests and budget tests retained; Git changes restricted to two active NexusATOM repositories | Hosted platform CI tracked in PR #18; GEOS CI fails before tests without a private-platform credential (issue #20). Local APL checkout remains clean. No APL/upstream push, paid API fallback, purchase, Discover/CUDA execution or submission. |

## External decisions and follow-on science

Authorship, contributions, artifact access and submission venue require collaborator
confirmation. The framework does not establish new physics, full-model scientific
equivalence, GPU acceleration or state-of-the-art comparative superiority.
Representative GEOS and coupled-model validation require selected configurations,
baseline datasets, site access and domain-approved criteria. These are the explicit
next science campaign, not hidden qualifications attached to a claimed completed
production system.

GitHub merge/check state must be inspected separately at release time. A passing
local suite does not change the status of the hosted GEOS credential failure.
