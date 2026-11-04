# ATOM-Translate research artifacts

The current manuscript is [paper.tex](paper.tex), a standalone IEEE-format paper.
Authorship is unassigned at the user's request; no venue or page limit is
imposed. The existing LaTeX editor compiles this file directly. The exported
[review PDF](../../output/pdf/atom-translate-paper.pdf) and its adjacent receipt
are an **earlier source snapshot**: the receipt's source hash does not match
the current `paper.tex`. Re-export and inspect a PDF before distributing it as
the current manuscript. The [Word export](../../output/docx/atom-translate-paper.docx)
was produced with that earlier PDF and should likewise be regenerated before
being described as the current paper. Nothing has been submitted or sent.

The current preprint introduces a reusable translation component: external
orchestration delegates tasks, configurable agents contribute code and review,
and evaluation tools return recorded results. GEOS-to-JAX provides the first
evaluated application. Detailed workflow comparisons remain supporting evidence. The
paper describes ATOM-Translate within ATOM for the NASA Earth Modeling Nexus,
an integrated modeling community including GEOS, ModelE, ECCO, LIS and ISSM,
its integration with **State Machine Structured Agents for Physical Science
Reasoning**, NOOA's interchangeable inference interface, and the seven GEOS roles.
ATOM explores relevant technologies, implements agents for GEOS dynamical-core
code translation, and aims to orchestrate those agents with GEOS CF and Noah-MP
emulators. Its intended impact is assessment of science quality and explainability
and reduced risk in larger refactoring investments for other Nexus models. The
paper evaluates the translation component; emulator orchestration and the full
project-level impact are not reported as completed results.
The external framework is from the **Johns Hopkins University Applied Physics
Laboratory**. Tested coordinator dispatch is scripted through its actual runner;
the translation and review calls use live inference.

## Current evidence

The two main cohorts contain all 28 registered trials over five related FV3
translation tasks. Numerical repair, self-review and specialist review each
accept 7/7; one-shot generation accepts 3/7. The remaining one-shot outcomes are
one numerical rejection, one runtime failure and two supervision timeouts.
Total measured effort is 76 physical calls and 2,128,983 reported tokens.
Numerical repair uses nine calls, self-review 28, and specialist review 32.
These observations do not establish specialist superiority or equivalence.

Three separate audits retain their own identities: both timed-out candidates
pass unchanged after delayed inspection; all six paired pre/post-review extension
proposals pass; and an explicitly authored two-expression transport mutation
passes the physical invariants while failing two development and six held-out
numerical checks. This last result illustrates why conservation and reference
fidelity are complementary checks. It is not a new physical parameterization.

Exact sources, trial exports and supplemental audits are indexed in the GEOS
repository's `research_artifacts/TRANSLATION_EXPERIMENTS.md`. The principal cohort
is `fv3-role-comparison-v2`; the extension is `fv3-complexity-v1`. The older
`fv3-exploratory-v1` and `fv3-nooa-pilot-v1` records are historical, separately
registered studies and are not pooled into the current paper.

The separate eight-trial `fv3-mechanism-v1` executable-probe pilot is complete:
three accepted the authored mutation after repair; five stopped at tool contracts.
Its team trace turns one executed counterexample into a passing repair, but the
general and independent workflows also correct the mutation. The paper describes
this pilot separately, including every failure; it is not pooled with the 28
fresh-translation trials. The corrected-interface replication completed 7/8 acceptances; a new transport
parsing defect was repaired and verified without changing that failed outcome.
The compound study completed all eight trials: both workflows repair all four
starting implementations, with four paired ties, 32 calls and 1,195,586 reported
tokens. Every final accepted source is already present after action one. These
correlated authored mutations do not establish multi-agent superiority or
complexity-dependent benefit. See [experiment checkpoint](EXPERIMENT_CHECKPOINT.md).


The main text now follows one complete orchestration-to-result example. Detailed
protocols and workflow comparisons appear in appendices.

The latest sequential-memory pilot adds 21 accepted GEOS translations on two
fresh routines, with a staged lesson curated between them. Its two-lesson arm
saved calls over the frozen one-lesson snapshot in one of three matched
repeats, but tied in two. After both targets and both curator calls, it used
two more calls and 95,057 more reported tokens than neutral guidance. The
lessons remain unapproved. The [GEOS protocol and source-free evidence](../../../nexus-atom-geos/research_artifacts/sequential-memory-20261103/README.md)
include the registrations, paired summaries, private-file inventories, and
curator-inclusive accounting.

## Verify the manuscript data

With the workspace Python packages installed:

```sh
python docs/research/verify_paper_data.py --geos ../nexus-atom-geos
python docs/research/verify_sequential_paper.py --geos ../nexus-atom-geos
```

This checks exact generated sources and artifact hashes for all 28 trials,
measured calls/tokens, outcome and effort plot coordinates, the six review pairs,
delayed audits, the archived arithmetic-audit values, the separate pilot trace,
both eight-trial follow-ups, paired outcomes and first-action source identity. It writes
[paper-data-verification.json](paper-data-verification.json). These are explicit
data checks, not automatic verification of every prose claim. No inference runs.
The second command checks the new sequential-study counts, all held-out
acceptances, curator-inclusive arithmetic, and corresponding manuscript claims.
The raw private orchestration output and oracle arrays are not publication assets.

## Reading guide

- [Summary for Jenniffer](JENNIFFER_SUMMARY.md): integration, ownership and findings;
  prepared for discussion but not sent.
- [Preprint readiness](PREPRINT_READINESS.md): completed checks and publication
  decisions still needed.
- [Preprint reproduction](PREPRINT_REPRODUCTION.md): exact access requirements,
  evidence audit and offline integration example.
- [Claim audit](CLAIM_AUDIT.md): claims supported by current evidence.
- [Architecture](../ARCHITECTURE.md): two active Nexus repositories and external orchestration.
- [Related work](RELATED_WORK.md): source-backed context; the paper contains current citations.
- [Candidate isolation](CANDIDATE_ISOLATION.md): tested execution controls and limits.
- [Earlier completion audit](COMPLETION_AUDIT.md) and [original plan](PUBLICATION_PLAN.md):
  historical development records, not the current numerical results.

No full-model GEOS climate validation, CUDA/Discover result, full-model speedup,
ECCO/ModelE/LIS scientific translation, Julia qualification or novel physics is
claimed. The paper is a collaborator-review research draft; authorship, scientific
review, artifact accessibility and venue requirements still precede submission.

The current preprint foregrounds orchestration integration and configurable agent
roles. Handoff and reuse diagrams replace the earlier flux-field and compound
effort charts; their underlying results remain in the text and archived evidence.
