> This package now lives in the [Nexus ATOM platform repository](../../README.md). Use the root installation instructions; historical multi-repository commands below are superseded.

# Nexus ATOM Core

The shared protocol for goal-driven Earth-model orchestration. This package depends only on Pydantic; it has no GEOS, Slurm or agent-runtime knowledge.

`Goal`, `Plan`, `Task`, `TaskGraph`, `Capability`, `CapabilityRegistry`, `Plugin`/`ModelPlugin`, `Experiment`, `Artifact`, `Evaluation`, `Evaluator`, `ResourceRequest`, `Budget`, `Usage`, `Event` and `Provenance` are exported from `nexus_atom_core`. Serializable contracts live together in `contracts.py` so protocol changes remain easy to review.

```python
from nexus_atom_core import Goal, Evaluation

goal = Goal(objective="GPU modernization", target={"speedup": 3},
            constraints=("geos.software", "geos.numerical", "geos.science", "geos.performance"))
assert not goal.satisfied(())  # Missing evidence never passes.
```

Task graphs reject unknown dependencies and cycles. Evaluations reject nonfinite metrics. Goals require named deterministic criteria and reject duplicate or conflicting evaluator evidence. Artifacts use relative paths, size and SHA-256; verification rejects escapes and changed content. Constraints name evaluator registry keys, not agent-generated verdicts. Goal targets are minimum metric thresholds; maximum-error criteria belong in deterministic evaluators.

Frozen Pydantic models prevent attribute reassignment, but nested Python dictionaries are not a security boundary. Serialize records before persistence and treat plugins as trusted installed code.

## Install

Python 3.12–3.13, Linux or macOS. The six packages are released together; they are not yet published to PyPI. Clone `nexus-atom-controller` and run its `scripts/bootstrap.py --directory ../NexusATOM` to clone the matching release and create a virtual environment. Use `--ref main --dev` for development. Existing checkouts are preserved.

From a workspace containing all six repositories:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ./nexus-atom-core -e ./nexus-atom-controller \
  -e ./nexus-atom-agents -e ./nexus-atom-hpc -e ./nexus-atom-science -e ./nexus-atom-geos
.venv/bin/atom plugins
```

Run package tests with `python -m pytest tests` after installing the `dev` extra and sibling dependencies. The GEOS legacy tests also require the `nooa` extra; GEOS integration tests require the controller. CI tests Python 3.12 and 3.13 and builds wheel/sdist artifacts. See the [architecture and implementation map](https://github.com/NexusATOM/nexus-atom-translate/blob/main/packages/nexus-atom-controller/docs/ARCHITECTURE.md).

Apache-2.0. This is an independent implementation for model orchestration, not an official NASA model distribution or endorsement.

## Documentation

- [Usage and configuration](docs/USAGE.md)
- [Python API reference](docs/API.md)
- [Contributing](CONTRIBUTING.md)
- [Execution boundaries](SECURITY.md)
- [Changes](CHANGELOG.md)
