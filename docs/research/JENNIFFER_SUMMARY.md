# ATOM-Translate: integration and experimental findings

Prepared for discussion with Jenniffer; not sent or submitted. Updated 8 October
2026 from the completed 28-trial comparison and three supplemental audits.

ATOM-Translate is the code translation component of ATOM, the modernization
project developed for the Nexus modeling office. It builds on **State Machine
Structured Agents for Physical Science Reasoning**, developed at the **Johns
Hopkins University Applied Physics Laboratory** and implemented in
`Stateful-Orchestration`. That framework owns project-level coordination;
ATOM-Translate provides a bounded translation capability with independently
executed numerical acceptance and a persistent result.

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
GEOS, ECCO, ModelE and LIS adapters while keeping each model's scientific criteria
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
advantage. The interface defects have subsequent tested fixes, without rewriting
trial outcomes or claiming a new live evaluation.

Before publication, agree on author contributions, attribution and the external
checkout's relationship to the published method, artifact access, and a venue.
Before model deployment, add domain-expert scientific criteria and integrated
model validation. No full GEOS climate result, acceleration result or cross-model
scientific generalization is claimed.

See the [paper](paper.tex), [review PDF](../../output/pdf/atom-translate-paper.pdf),
[claim audit](CLAIM_AUDIT.md) and [data verification](paper-data-verification.json).
