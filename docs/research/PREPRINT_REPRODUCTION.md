# Reproducing the ATOM-Translate preprint evidence

This guide separates checking **retained results** from asking a model to generate
new code. The commands below make no inference requests. Run from a checkout of
`NexusATOM/nexus-atom-translate` with its sibling `NexusATOM/nexus-atom-geos`.
Both repositories were private when this preprint draft was prepared, so readers
need access or a reviewed public artifact release. The state-machine checkout is
separately maintained by Johns Hopkins University Applied Physics Laboratory.
Its revision for the integration example is
`69623c4e7acaddea2e0f2db56873bf3bd81d621a`. Obtain it from its maintainers;
ATOM-Translate does not redistribute that source.

## 1. Check the reported evidence without inference

Use Python 3.12 or 3.13 and install the platform and GEOS packages in a virtual
environment. The dependencies are declared in each package's `pyproject.toml`;
the recorded local numerical environment used Python 3.13, JAX 0.8.0 and NOOA
0.0.10. From the platform checkout:

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -e './packages/nexus-atom-core[dev]' \
  -e './packages/nexus-atom-agents[dev,nooa,openai]' \
  -e './packages/nexus-atom-hpc[dev]' \
  -e './packages/nexus-atom-science[dev,netcdf,plots]' \
  -e './packages/nexus-atom-controller[dev,translation,apl-test]' \
  -e '../nexus-atom-geos[dev,nooa]' 'jax[cpu]==0.8.0'
.venv/bin/python docs/research/verify_paper_data.py --geos ../nexus-atom-geos
```

The verifier checks the 28 fresh translation records, the separate eight-trial
studies, retained failures, source and artifact hashes, actual calls and reported
tokens, paired outcomes, and the values appearing in the manuscript. It writes
`docs/research/paper-data-verification.json`. This is an audit of archived data,
not a rerun of inference, independent science approval, or a proof that every
statement in the paper is correct. Do not pool the related studies as independent
model translations.

The new Fortran-parity analysis is also reproducible without inference. From
the GEOS checkout, the following command verifies the saved artifact hashes
and derives the eight case-by-case, four-block ratios used in the new figure:

```sh
../nexus-atom/.venv/bin/python examples/research/summarize_fortran_goal.py \
  --export research_artifacts/ppm-fresh-fortran-precision-20261017c \
  --output /tmp/ppm-fortran-parity-metrics.json
```

Compare this output with
[`ppm-fresh-fortran-precision-20261017c-metrics.json`](../../../nexus-atom-geos/docs/ppm-fresh-fortran-precision-20261017c-metrics.json).
The [interactive handoff view](../../../nexus-atom-geos/docs/ppm-fresh-fortran-precision-20261017c-handoffs.html)
names each agent actually invoked and shows its recorded GEOS class and method.
APL coordination and deterministic evaluations appear separately. The
[operator tutorial](../../../nexus-atom-geos/docs/PPM_FORTRAN_TO_JAX_MANUAL_TUTORIAL.md)
explains how to register and inspect a *new* no-seed run through the same
orchestration; new inference cannot reproduce the archived responses exactly.
The initial failed trial and interrupted
profiler dispatch have separate exports and are not folded into the accepted
result. The 1.526× result is limited to the registered 512×128 resident-input
CPU component cases; the smaller cases did not exceed Fortran.

The successful run also saved a [curator proposal](../../../nexus-atom-geos/research_artifacts/ppm-fresh-fortran-precision-20261017c/curation/staged-lesson.json)
about unkinded Fortran constants and float64 JAX precision. It cites the
completed optimization and numerical-validation records by hash. It remains
unapproved; the archived experiment did not activate it or demonstrate a
benefit in a later translation. The verifier checks the lesson's citations,
staged status and recorded agent-method sequence.

## 2. Run the offline orchestration example

With access to a sibling checkout of `Stateful-Orchestration` that contains the
pinned revision, from the platform checkout run:

```sh
.venv/bin/python packages/nexus-atom-controller/examples/translation/apl_demo.py \
  --apl-checkout ../Stateful-Orchestration \
  --output /tmp/atom-translate-offline-example
```

Choose a new output directory for each run. The program extracts the pinned Git
revision into that directory, uses the actual state-machine runner and a scripted
coordinator, and evaluates a fixed Fortran/JAX vector-operation fixture. It
first rejects a claimed success that has no execution record, then delegates a
request and checks the completed result. `report.json` should show one rejected
unsupported claim, a validated candidate, a passing numerical check and an
unchanged terminal result on replay. The recorded outcome from this manuscript
revision is retained in
[`offline-integration-reproduction.json`](offline-integration-reproduction.json).
The fixture makes **zero** language-model calls. It checks integration behavior;
it is not a GEOS science result or an autonomous-planning comparison.

## 3. Inspect the GEOS evidence

The GEOS repository's
[`research_artifacts/TRANSLATION_EXPERIMENTS.md`](../../../nexus-atom-geos/research_artifacts/TRANSLATION_EXPERIMENTS.md)
indexes registrations, exact candidate bytes, responses, numerical reports and
failures. The example in the paper is
`fv3-mechanism-v1/mechanism-v1-B-team/evidence-history.json`: four sequential
role-conditioned actions, one unique failing probe retained across the first
two actions, and a final accepted result on 128 cases. Its initial mutation was
explicitly authored for a controlled repair study. The exported data permit
source-hash and outcome checks without calling an inference provider.

Fixed-candidate numerical replay requires a compiler, JAX and the documented
execution environment, and should be conducted in an approved isolated workspace
after inspecting the exact candidate. The repository supplies
`examples/research/replay_candidate.py` for the original PPM and `fillz` study
exports. The new compound-study cases use their own evaluator and should not be
passed to that narrower replay command. New model generation needs a separately
configured inference client and is not a prerequisite for auditing the paper.

## Scope of public release

The paper and this guide can be shared for collaborator review. Public
reproduction from the linked repositories requires an access or distribution
decision by their owners. Do not publish the external orchestration checkout,
private oracle arrays, credentials or raw local execution logs as supplements.
Authorship, contributions and final scientific approval are still unassigned in
the draft and must be resolved before preprint submission.
