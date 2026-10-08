# Scientific-paper revision from the supplied ATOM text

The current manuscript uses the supplied “ATOM: An Agentic AI Framework for Earth
System Model Modernization” text as its conceptual and narrative foundation.
The earlier three-page implementation report remains available through Git history.
The new version is eight IEEE-format pages with six embedded vector figures and
12 references. No new inference experiments were run for this revision.

## Substantive changes

- Retained and developed the supplied argument that modernization is a scientific
  workflow involving domain knowledge, numerical behavior and staged acceptance.
- Centered the paper on Nexus ATOM's translation component, explicitly built on
  the APL Stateful Agent orchestration foundation. The real APL runner and its
  scripted experimental dispatch are distinguished from live translation calls.
- Organized the contribution around three research questions, a reproducible
  methods section, formal numerical/mass acceptance criteria, results and discussion.
- Preserved the supplied distinction between advisory reasoning, executed evidence
  and scientific expert acceptance. Skills/profiles communicate knowledge; they
  do not provide the guarantees of a DSL compiler.
- Explained the broader GEOS specialist catalog while identifying the two optional
  review roles actually measured. NOOA remains an available specialist interface;
  the recorded study used native Codex inference and JAX CPU.
- Replaced historical synthetic-test-only results with the eight retained actual
  FV3 outcomes, keeping negative controls and reviewed ports separate.
- Added architecture, repair/evaluation and state/provenance diagrams. Added graphs
  of repair failures, token consumption and workflow elapsed time. The graphs are
  verified against original exported evidence with `verify_paper_data.py`.
- Retained the protocol deviation, inspection intervention, single-trial design and
  finite scientific scope in Methods and Threats to Validity. Removed operational
  PR/CI status from the scientific narrative.

## Citation and attribution decisions

Primary records were checked for Fortran2CPP, Fortran-to-C++ cross-platform work,
Fortran-to-Kokkos, Fortran-to-JAX land-surface translation, ICON-exclaim, climate
reproducibility, PROV-AGENT, APL state-machine scientific agents, and Held–Suarez.
The existing verified AiiDA, OpenHands and KernelBench references were retained.

The supplied GEOS line-count claim pointed to an ISSM paper; that claim was omitted.
Held–Suarez now cites Held and Suarez (1994) directly rather than the E3SM overview.
The supplied broad assertion that independent LLMs are required to establish trust
was replaced with a distinction between critique and independent executed checks.
Claims of being among the first frameworks and replacing DSL guarantees with skills
were not supported by the available evidence and were not retained.

The supplied tool/author disclosure asserted specific Claude model use and completed
human verification. The revision does not certify those unverified historical claims.
It describes the recorded Codex experimental runtime and AI assistance while leaving
final author contributions and scientific approval to the researchers.

## Figure provenance

Figures 1–3 describe the implemented architecture. Figures 4–6 use the frozen
`fv3-exploratory-v1` artifacts: PPM single development/held-out reports, all eight
trial summaries, and reported input/output tokens. Workflow elapsed time includes
inspection and evaluation; it is not kernel performance. One trial per condition
provides no statistical ranking. No artificial confidence intervals or new
performance numbers were introduced.

The built-in LaTeX compiler successfully compiles the standalone source. The PDF
was exported with the existing Tectonic binary and the supplied IEEEtran class;
all eight final pages were rendered and inspected. The current source/PDF hashes
are recorded in `output/pdf/research-build.json`. The prior completion audit's
three-page visual-review entry refers to the earlier manuscript version.


## ATOM-Translate architecture revision (2026-10-08)

The current in-editor source supersedes the naming and architecture wording above.
Nexus is the modeling office; ATOM is the project; ATOM-Translate is the translation
component. The foundation is cited by its published name, State Machine Structured
Agents for Physical Science Reasoning, with institutional attribution to Johns
Hopkins University Applied Physics Laboratory. NOOA is the active typed reasoning
layer and model clients are interchangeable. Subscription authentication is an
optional implementation detail, not a research contribution.

A seven-role table and a fourth vector diagram describe GEOS specialization. The
code audit identified and supplied the missing named AdversarialAgent. ECCO,
ModelE and LIS are described as model-adapter extension paths with synthetic
examples, not as validated ports. The recorded FV3 experiments still represent
their original direct inference path; no experimental history has been relabeled.
New experiments belong to a separate preregistered study. The existing PDF export
and its eight-page layout audit describe the previous revision only. This revision
uses the open source and native editor preview; it does not export a separate PDF.
