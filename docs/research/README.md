# Research and publication artifacts

The canonical current manuscript is [paper.tex](paper.tex), a standalone IEEE
conference-format draft. It uses the IEEEtran class specified by the supplied
conference template and compiles with the Codex desktop editor's built-in
compiler. References and all nine vector figures (TikZ/PGFPlots) are embedded; no project
bibliography or image files are required. Authorship and venue remain unassigned.

This draft supersedes the workspace's September architecture briefing for
current implementation descriptions. The older briefing remains a historical
snapshot; its six-repository structure and test counts are not current evidence.

The manuscript is an **exploratory research draft for collaborator review**.
All eight previously registered trials are complete. Their evidence audit is
retained; it does not establish publication approval. The current source has
additional architecture material and is being revised under the ATOM-Translate goal.
Collaborators must confirm authorship, APL provenance, artifact access and venue
requirements before submission. The prior revision's PDF (not updated by the current in-editor revision) is retained in
[`output/pdf/nexus-atom-research.pdf`](../../output/pdf/nexus-atom-research.pdf).

- [Architecture and ownership](../ARCHITECTURE.md): two active Nexus repositories,
  external APL coordination, and candidate/evaluator boundaries.
- [Active research goal](ATOM_TRANSLATE_GOAL.md) and [same-day closure](SAME_DAY_PUBLICATION_PLAN.md): current scope and acceptance criteria.
- [Original publication plan](PUBLICATION_PLAN.md): historical scope; dated progress statements should be read alongside actual trial exports.
- [Claim audit](CLAIM_AUDIT.md): what the evidence can and cannot support.
- [Completion audit](COMPLETION_AUDIT.md): requirement-level evidence and exact
  scope of the executed checks.
- [Summary for Jenniffer](JENNIFFER_SUMMARY.md): current implementation, ownership,
  observed outcomes and proposed collaboration steps; prepared but not sent.
- [Primary related work](RELATED_WORK.md): verified sources and bounded positioning.
- [Agentic translation](AGENTIC_TRANSLATION.md): bounded review and repair implementation.
- [Candidate isolation](CANDIDATE_ISOLATION.md): tested controls and open limits.

Actual scientific trial evidence belongs in the GEOS repository:
`docs/FV3_STUDY.md`, `docs/FV3_RESULTS.md`, and
`research_artifacts/fv3-exploratory-v1/`. Keep exact generated source unchanged;
private APL exports and oracle arrays must not be copied into this repository.
The separately registered NOOA pilot is retained under
`research_artifacts/fv3-nooa-pilot-v1/`. Run
`python docs/research/analyze_nooa_pilot.py --geos ../nexus-atom-geos` to verify
registration, artifact hashes, exact generated source and physical-call usage.
The resulting [analysis](nooa-pilot-analysis.json) explicitly identifies unexported
trials; these must not be counted as failures or successes.
No manuscript has been submitted or sent to anyone by this workflow.

## Scientific-paper revision

The current manuscript expands the supplied ATOM text into an
Introduction, Background and Related Work, Translation Component Design,
Materials and Methods, Results, Discussion, and Conclusion. State Machine Structured Agents for Physical Science Reasoning
is explicitly the orchestration foundation. Five diagrams explain architecture, seven GEOS roles, repair/evaluation flow,
state/provenance, and conservation-based rejection. Four graphs show historical
PPM repair, the spatial localization and correction of NOOA PPM errors,
NOOA trial resource use, and the precision-specific failure. All graphics are editable
vector elements in the standalone source. See [revision notes](REVISION_NOTES.md).

Verify the graph data without inference:

```sh
python docs/research/verify_paper_data.py --geos ../nexus-atom-geos
```

This verifies the eight historical exported artifact sets and the spatial graph
coordinates against `repair-spatial-evidence.json`, and writes
`paper-data-verification.json`. The spatial aggregate can be recomputed with
`derive_spatial_repair.py --experiment <retained-private-experiment-directory>`;
its receipt records hashes of the four input files. Raw reference arrays remain
private. The conservation diagram is illustrative arithmetic, explicitly distinct
from executed trials. These operations do not alter the frozen experiments.

The active [ATOM-Translate goal](ATOM_TRANSLATE_GOAL.md) defines the
model-independent architecture and separates new NOOA experiments from the
frozen earlier study. Nexus is the modeling office; ATOM is the project.

## Current review PDF

At the user's request on 8 October 2026, the current source was exported to
[the 12-page ATOM-Translate review PDF](../../output/pdf/atom-translate-paper.pdf).
All pages were rendered and visually inspected. The adjacent JSON receipt records
source and PDF hashes. This explicitly requested export supersedes the earlier
no-export restriction for this deliverable; the LaTeX editor remains open.
Authorship remains a placeholder and nothing was sent to a collaborator.
