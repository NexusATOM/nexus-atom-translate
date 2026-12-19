# ATOM-Translate

[![DOI](https://zenodo.org/badge/github/1409626836.svg)](https://doi.org/10.5281/zenodo.25418815)

ATOM-Translate provides scientific code translation, local/HPC execution, deterministic validation and persistent evidence for ATOM, the modernization project serving the Nexus modeling office. **APL Stateful-Orchestration owns project orchestration.** The included Controller supplies bounded engineering execution and a standalone compatibility CLI.

## Repositories to keep

| Repository | Ownership |
|---|---|
| **[nexus-atom-translate](https://github.com/NexusATOM/nexus-atom-translate)** | Shared platform, contracts, runtimes, execution, diagnostics, translation service, main documentation and roadmap |
| **[nexus-atom-geos](https://github.com/NexusATOM/nexus-atom-geos)** | Canonical GEOS agents, model integration, reference harnesses and GEOS acceptance cases, including FV3 PPM → JAX |
| **APL Stateful-Orchestration** (external) | Jennifer/APL's planning, coordination and shared workflow state; no ownership transfer or upstream pushes |

The five former shared repositories are archived by owner decision; their code, history, discussions and transferred issue map are preserved here.

For collaborators at Johns Hopkins University Applied Physics Laboratory, the
[GEOS/APL handoff](https://github.com/NexusATOM/nexus-atom-geos/blob/main/docs/APL_HANDOFF.md)
provides a short recorded-demo walkthrough, the exact offline integration
command, ownership boundaries, and the prerequisites for a new model-backed
translation.

Five shared distributions retain their package names and import APIs under `packages/`: `nexus-atom-core`, `nexus-atom-agents`, `nexus-atom-hpc`, `nexus-atom-science`, and `nexus-atom-controller`. Repository consolidation does not remove functionality or combine state databases. See [architecture](docs/ARCHITECTURE.md), [migration](docs/MIGRATION.md), and [production readiness](docs/PRODUCTION_READINESS.md).

## Repository layout

| Location | Contents |
|---|---|
| `packages/` | Five installable shared distributions; see the package map below |
| `packages/nexus-atom-controller/src/nexus_atom_translation/` | Translation request/result contracts, bounded generation/repair service, and APL adapter |
| `packages/nexus-atom-controller/examples/translation/apl_demo.py` | Offline APL delegation demo using compiled Fortran and JAX |
| `scripts/` | Bootstrap installation and per-package test runner |
| `examples/` | Shared platform examples |
| `docs/` | Architecture, deployment limits, migration, and research manuscript source |
| `migration/` | Historical repository bundles and issue/PR records; preserved provenance, not runtime dependencies |
| `output/` | Earlier manuscript exports; consult `docs/research/README.md` before distributing them |

GEOS specialist classes, source harnesses, acceptance cases, and study evidence
live in the [GEOS repository](https://github.com/NexusATOM/nexus-atom-geos), not
in the shared platform. Its `geos_agents` package supplies agent tools and its
`nexus_atom_geos` package integrates them with ATOM and translation studies.
Do not install the retired standalone GEOS Agent distribution alongside it.

## Start locally

Python 3.12/3.13, Git, and Linux or macOS. GNU Fortran is needed for the
Fortran/JAX demos. Start in a new parent directory:

```bash
git clone https://github.com/NexusATOM/nexus-atom-translate.git
cd nexus-atom-translate
python3 scripts/bootstrap.py --dev
.venv/bin/atom demo --state /tmp/atom-demo
```

The `--dev` bootstrap installs the optional agent and science test dependencies
and applies [tested dependency constraints](scripts/development-constraints.txt),
including the explicit LiteLLM prerelease required by the APL combination.
The demo uses prepared candidates and no model API. The platform libraries are not published to PyPI; install the local packages together. Repository access requires your existing GitHub authorization.

For GEOS, clone its canonical repository alongside this one and install it explicitly:

```bash
git clone https://github.com/NexusATOM/nexus-atom-geos.git ../nexus-atom-geos
python3 scripts/bootstrap.py --dev --jax --geos ../nexus-atom-geos
JAX_ENABLE_X64=1 JAX_PLATFORMS=cpu .venv/bin/python -m nexus_atom_geos.ppm.demo --output /tmp/fv3-ppm
```

GNU Fortran is required for the independent PPM reference. The [GEOS guide](https://github.com/NexusATOM/nexus-atom-geos/blob/main/docs/PPM_JAX.md) describes its 2,736-case CPU qualification and limitations. The optional APL example uses `packages/nexus-atom-controller/examples/translation/apl_demo.py` and an authorized local APL checkout. It uses a scripted model, not a paid provider.

## Package map

| Directory | Responsibility |
|---|---|
| [Core](packages/nexus-atom-core) | Typed goals, capabilities, artifacts, budgets and contracts |
| [Agents](packages/nexus-atom-agents) | Optional NOOA/OpenAI/local proposal runtimes and routing |
| [HPC](packages/nexus-atom-hpc) | Local/Slurm execution, logs, receipts and resource accounting |
| [Science](packages/nexus-atom-science) | Reusable numerical comparisons and diagnostics |
| [Controller](packages/nexus-atom-controller) | Bounded execution, evidence store, recovery, CLI and translation/APL boundary |

Useful detail: [translation integration](packages/nexus-atom-controller/docs/APL_OFFLINE_INTEGRATION.md), [APL comparison](packages/nexus-atom-controller/docs/APL_INTEGRATION_ANALYSIS.md), [original plan](packages/nexus-atom-controller/docs/NexusATOM-Plan.md). Historical package documents may describe the old six-repository layout; this README and the migration guide define current installation and ownership.

Run `python scripts/test.py` after installing the test extras. Root CI installs all platform packages from one checkout. GEOS integration remains a separate test job requiring access to this private repository. No package extraction or repo split is needed until an independent owner/release lifecycle justifies it.

**Status:** supervised research prototype, not production autonomous translation. Live from-source GEOS PPM trials now include a numerically accepted JAX acceleration revision that passes a registered 512×128 CPU Fortran-performance gate; smaller tiles, full GEOS science, GPU performance and cross-model transfer remain unqualified. See the [GEOS trial evidence](https://github.com/NexusATOM/nexus-atom-geos/blob/main/research_artifacts/ppm-fresh-fortran-precision-20261017c/README.md) and the [ATOM-Translate preprint source](docs/research/paper.tex).
