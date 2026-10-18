# Nexus ATOM Controller

The model-independent control plane for **Autonomous Technology for Orchestrated Modeling**. A structured goal drives observe → plan → execute → evaluate → learn/replan until deterministic criteria pass or an explicit stopping condition is reached.

Start with the [small runnable example](docs/QUICKSTART.md). It needs no GEOS, GPU or API key:

```bash
atom demo --state .atom/toy
# Or pause after the baseline and demonstrate saved-state resume:
atom demo --state .atom/toy-resume --pause-after 1
atom demo --state .atom/toy-resume --resume
```

The example measures three prepared candidates: a correct baseline, a faster but incorrect formula that gets rejected, and a correct formula that gets promoted when the 3× target passes. It saves source, logs, raw timings, evaluator decisions and an experiment ledger.

**The consolidated platform repository is the project entry point.** See [the current repository map](../../README.md) for what Core, Controller, Agents, HPC, Science and GEOS each do and how they connect.

Pydantic defines and validates structured contracts. NOOA is an optional LLM agent backend for proposing changes. ATOM orchestrates work and invokes deterministic acceptance checks. The small demo uses prepared candidates, so it does not call NOOA or any hosted model.

These demonstrations use synthetic data. They do not run the upstream Earth-system models or establish GEOS GPU acceleration. For actual GEOS execution use the [Discover guide](https://github.com/NexusATOM/nexus-atom-geos/blob/main/docs/DISCOVER.md).

The objective text records intent. Numeric acceptance criteria are supplied explicitly through `--target`; model plugins provide deterministic constraints and workflow planning. A configured agent runtime proposes source changes during GEOS optimization. Arbitrary natural-language Earth-science experiment design is not inferred from text alone.

```bash
atom status GOAL_ID --state .atom/geos-demo
atom ledger GOAL_ID --state .atom/geos-demo
atom events --state .atom/geos-demo
atom resume GOAL_ID --system geos --config .atom/geos-demo/demo/geos.yaml --state .atom/geos-demo
atom serve --state .atom/geos-demo --port 8765
```

The read-only loopback service exposes `/health`, `/goals/GOAL_ID` and `/goals/GOAL_ID/experiments`. Keep one active controller per state directory. SQLite stores goal state and append-only events; sealed experiment metadata and artifacts carry integrity hashes. Journaled sealing recovers interrupted file/ledger writes, and interrupted experiments retain recorded results and partial logs. The ledger is planner memory. Resume verifies historical evidence before skipping completed work. Interrupted work requires `--recover-interrupted`, which seals the abandoned experiment and starts a new attempt; inspect/cancel outstanding scheduler jobs first.

Use `--plans plans.json` for explicit serialized task graphs spanning multiple capabilities, or the Python `Controller` API with a registry containing multiple plugins and a custom `Planner`. CLI execution selects one plugin; cross-model workflows use the Python API. Policy allowlists, task deadlines/retries and experiment/task/wall/token/cost/GPU budgets are enforced by the controller and cooperating capabilities. Cost/token reporting from third-party runtimes is only as complete as their adapter; configure external provider limits too. `--budget budget.json` accepts the complete Core Budget schema.

Candidates are promoted only after all configured evaluators pass and target metrics weakly improve. Promotion is a durable pointer, not an upstream Git merge. No agent-generated boolean can replace a registered evaluator.

See [architecture](docs/ARCHITECTURE.md), [implementation status](docs/IMPLEMENTATION.md), [original specification](docs/NexusATOM-Plan.md), and [release verification](docs/RELEASE.md).

## Install

Python 3.12–3.13, Git, and Linux or macOS. These packages are maintained
inside the [ATOM-Translate platform repository](../../README.md), not in
separate active repositories or on PyPI. From a new parent directory:

```bash
git clone https://github.com/NexusATOM/nexus-atom-translate.git
cd nexus-atom-translate
python3 scripts/bootstrap.py --dev
.venv/bin/atom plugins
```

To include GEOS, clone [nexus-atom-geos](https://github.com/NexusATOM/nexus-atom-geos)
beside this checkout and rerun `python3 scripts/bootstrap.py --dev --jax
--geos ../nexus-atom-geos`. Run the platform checks with `.venv/bin/python
scripts/test.py`. See the [current repository map](../../README.md).

Apache-2.0. This is an independent implementation for model orchestration, not an official NASA model distribution or endorsement.

## Documentation

- [Small runnable example](docs/QUICKSTART.md)
- [Current repositories and responsibilities](../../README.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Add a plugin](docs/EXTENDING.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Implementation and acceptance status](docs/IMPLEMENTATION.md)
- [Usage and configuration](docs/USAGE.md)
- [Python API reference](docs/API.md)
- [Contributing](CONTRIBUTING.md)
- [Execution boundaries](SECURITY.md)
- [Changes](CHANGELOG.md)

Agent-driven task graph planning is available through the optional
[`RuntimePlanner` Python API](docs/USAGE.md#agent-driven-planning-python-api).
It supplies prior evaluation feedback to NOOA or another configured runtime;
ATOM validates the graph, executes registered capabilities and records planning
usage. The CLI accepts `--planner-config` and restores that configuration on resume. Its default and the offline demo retain predefined workflows.

## APL integration and scientific translation

The new [offline APL integration](docs/APL_OFFLINE_INTEGRATION.md) exposes a bounded, model-independent translation component to APL Stateful-Orchestration. Its first qualified fixture is a restricted Fortran AXPY routine translated to JAX CPU, checked against compiled Fortran. ECCO, ModelE and Julia extension scaffolds are explicitly unimplemented. Existing Controller and GEOS APIs remain available; APL owns project-level coordination in this deployment.
