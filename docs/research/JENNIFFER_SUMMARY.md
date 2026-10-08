# ATOM-Translate: integration and experimental findings

Prepared for discussion with Jenniffer; not sent or submitted. Updated 8 October
2026 from the completed comparison, supplemental audits and registered follow-ups.

ATOM-Translate is the code translation component of ATOM, the modernization
project exploring technologies for the **NASA Earth Modeling Nexus**, an
integrated modeling community including GEOS, ModelE, ECCO, LIS and ISSM. It builds on **State Machine
Structured Agents for Physical Science Reasoning**, developed at the **Johns
Hopkins University Applied Physics Laboratory** and implemented in
`Stateful-Orchestration`. That framework owns project-level coordination;
ATOM-Translate provides a bounded translation capability with independently
executed numerical acceptance and a persistent result.

ATOM aims to implement AI agents for translation of GEOS dynamical-core model
elements and orchestration of translation agents, a GEOS CF emulator and a
Noah-MP emulator. The intended impact is an assessment of science quality and
explainability of new outputs, reducing risk and building confidence before larger
refactoring investments for other Nexus models. The present paper evaluates the
translation component; it does not report completed emulator integration or a
systematic project-wide assessment of explainability.

## What we integrated

The state-machine runner delegates a typed request binding source revision/hash,
backend, model adapter, validation policy, limits and idempotency identity. The
translation component generates a JAX candidate through NOOA, optionally reviews
and repairs it using development evidence, runs independent held-out checks, and
returns an authoritative result. The adapter rejects an unexecuted success claim;
a completed evaluation can explicitly return a rejected candidate. Terminal
receipts support replay without repeating completed inference.

The actual pinned state-machine runner is exercised, with scripted coordinator
decisions and live translation/review inference. This demonstrates the component
integration; it does not measure a live autonomous planner or establish a causal
benefit of the state-machine framework against a non-stateful baseline. No changes
have been pushed to the external orchestration repository.

| Repository | Responsibility |
| --- | --- |
| External Stateful-Orchestration | Project coordination and shared state |
| NexusATOM/nexus-atom-translate | Shared contracts, runtime adapters, translation lifecycle, orchestration adapter, execution controls and science utilities |
| NexusATOM/nexus-atom-geos | GEOS expertise, source references, JAX interfaces, model-specific checks and experimental evidence |

The other support repositories remain archived. Seven GEOS roles organize
knowledge: GEOSAgent coordinates Repository, Architecture, Acceleration,
Performance, Validation and Adversarial agents. They are optional role selections,
not seven mandatory model calls. The experiments test specified subsets, not the
entire seven-role architecture. NOOA is current infrastructure; model transport
and authentication remain interchangeable below it.

## Main findings

Across five related FV3 tasks and 28 registered trials, numerical repair,
self-review and specialist review each accepted seven of seven candidates.
One-shot generation accepted three of seven, with one numerical rejection, one
runtime failure and two supervision timeouts. The timed-out sources both passed
unchanged in separate audits; the original timeouts remain in the main results.

Numerical repair used nine calls and 265,961 reported tokens; self-review used
28 calls and 755,827 tokens; specialist review used 32 calls and 916,640 tokens.
There are seven matched specialist/self-review ties and no specialist wins or
losses. The study does not support a specialist-superiority claim. Six additional
before/after review audits found every version already passed, so no numerical
correctness rescue was observed in those review steps.

Executed development feedback did support three repairs: 96 PPM failures, 160
PPM failures and two coupled-transport failures were each reduced to zero, followed
by independent acceptance. A controlled transport audit also found that changing
two algebraically equivalent update expressions preserved tested conservation
properties while violating the numerical reference policy in six held-out cases.
That is a practical argument for combining local reference checks and independent
physical invariants, not a claim of discovering new physics.

## Scientific and architectural implications

The reusable contribution is a scientific acceptance boundary: the orchestrator
receives code together with the evidence needed to judge it. This supports future
GEOS, ModelE, ECCO, LIS and ISSM adapters while keeping each model's scientific criteria
explicit. Only the FV3/JAX routine cases are numerically qualified here; other
model/backend combinations remain prospective or synthetic demonstrations.

Specialization should next be tested through concrete work products—dependency
contracts, executable counterexamples and evidence-driven repairs—with the same
tools and budgets available to single-agent baselines. A separately registered
eight-trial shared-proposal pilot is complete and remains separate from the
comparison above. Three workflows correct an authored mutation; five trials stop
at interface contracts. The team provides one concrete trace: a requested probe
fails despite passing smoke and physical checks, a later role repairs the source,
and all 128 final checks pass. General repair and independent proposals also
correct the mutation. This demonstrates executable collaboration, not a team
advantage. A separately registered replication with the corrected interfaces accepts 7/8
trials. The earlier Courant-domain and source-retention errors do not recur.
The remaining failure exposed a transport parser that rejected a progress message
before the final structured response. That parser was fixed and checked against
the recorded stream; the failed outcome remains failed. Focused checks pass
42 tests, with one pre-existing opt-in isolation test skipped. This establishes
live qualification of the corrected scientific interfaces, not a causal estimate
of one fix or a guarantee of error-free future execution.

Before publication, agree on author contributions, attribution and the external
checkout's relationship to the published method, artifact access, and a venue.
Before model deployment, add domain-expert scientific criteria and integrated
model validation. No full GEOS climate result, acceleration result or cross-model
scientific generalization is claimed.

See the [paper](paper.tex), [review PDF](../../output/pdf/atom-translate-paper.pdf),
[claim audit](CLAIM_AUDIT.md) and [data verification](paper-data-verification.json).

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
