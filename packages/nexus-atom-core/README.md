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

- [Usage and configuration](docs/USAGE.md)
- [Python API reference](docs/API.md)
- [Contributing](CONTRIBUTING.md)
- [Execution boundaries](SECURITY.md)
- [Changes](CHANGELOG.md)
