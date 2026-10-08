> This package now lives in the [Nexus ATOM platform repository](../../README.md). Use the root installation instructions; historical multi-repository commands below are superseded.

# Nexus ATOM HPC

First-class compute execution for local development and Slurm systems such as Discover. `Scheduler` provides allocation/submission, status, wait, cancellation, run, stdout/stderr, typed asynchronous resource discovery and usage. `JobSpec` carries argument vectors, working directory, resources, module/environment/container settings, output directory and local output limits.

```python
from pathlib import Path
from nexus_atom_core import ResourceRequest
from nexus_atom_hpc import JobSpec, LocalScheduler

# Within an async function:
# job, status = await LocalScheduler().run(JobSpec(
#     argv=("python3", "validate.py"), cwd=Path("/work/experiment"),
#     output_directory=Path("/work/evidence/job-001"),
#     resources=ResourceRequest(cpus=1, walltime="00:05:00")))
```

Local execution rejects GPU reservations and multiple nodes, supervises process groups, enforces walltime/output limits, and kills descendants on cancellation. Slurm uses `sbatch --parsable`, `sacct` allocation rows with exit code/signal checks, `squeue` during accounting lag, and `scancel`. Submission writes `job.sh` and `job.json`; `SlurmScheduler.restore()` reconnects to a job after process restart. Missing accounting remains unknown, never successful. Slurm GPU usage is allocated GPUs × nodes × elapsed seconds.

Arguments and environment values are quoted when generating batch scripts. User-selected modules and container paths are executable configuration, not untrusted agent suggestions. Output files must reside on storage visible to the controller and compute node. Slurm memory accepts the portable K/M/G/T form after normalizing GB-style requests. Site Slurm policy governs remote output/storage limits; the local byte cap is not a cluster storage quota.

Use [the GEOS Discover configuration](https://github.com/NexusATOM/nexus-atom-geos/tree/main/examples/discover) for a complete integration. Actual partitions, allocation names, GPU types and modules are deliberately not guessed. Offline transport tests validate scheduler protocol and failure cases; real Discover submission remains a site acceptance test.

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
