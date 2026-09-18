# Using compute backends

## Local execution

```python
import asyncio
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from nexus_atom_core import ResourceRequest
from nexus_atom_hpc import JobSpec, LocalScheduler

async def main():
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        scheduler = LocalScheduler()
        job, status = await scheduler.run(JobSpec(
            argv=(sys.executable, "-c", "print('work completed')"),
            cwd=root, output_directory=root / "job",
            resources=ResourceRequest(walltime="00:01:00")))
        print(status.state, scheduler.stdout(job))

asyncio.run(main())
```

Every job requires a new output directory and an existing working directory. Local jobs are monitored asynchronously for walltime and output size; cancellation terminates the process group. Local execution rejects GPUs, multiple nodes and module-loading requests. CPU/memory fields describe the request but are not OS resource-isolation limits locally. Use a scheduler or container/site controls when such limits are required.

## Slurm

Replace the scheduler with `SlurmScheduler()` and supply real ResourceRequest account/partition/module settings. The process must have access to `sbatch`, `sacct`, `squeue`, `scancel` and the shared working/output directories. `submit()` returns after successful submission, not job completion. `wait()` polls until terminal state or client deadline and cancels when timed out.

The adapter writes an argument-quoted shell script and passes scheduling options as a command argument vector. Memory forms such as `128GB` or `128GiB` normalize to Slurm's `128G`. GPUs use a generic resource request; actual accepted GPU type and partition names are site-specific. GPU accounting is allocation time, not measured kernel utilization.

## Environments and containers

Environment supports:

* `module_init`: optional trusted initialization script sourced before calling `module`;
* `modules`: explicit modules loaded after `module purge`;
* `variables`: named environment variables, validated and quoted in Slurm scripts;
* `container_image`: optional trusted local image path;
* `container_runtime`: `apptainer` or `singularity`.

The adapter does not automatically pull images, discover credentials, choose a compiler/MPI stack or allocate cluster storage. User-configured commands and initialization scripts are executable code. Container execution alone is not a complete security boundary.

## Monitoring, cancellation and recovery

`status(job)` reconciles Slurm accounting state and exit codes/signals. An absent accounting row falls back to queue state, then remains `unknown` if neither establishes the outcome. `COMPLETED` with a nonzero exit or signal is failure. `cancel(job)` calls `scancel`; the site's accounting system establishes final completion. Local cancellation awaits process termination.

`SlurmScheduler.restore(Path(".../job.json"))` reconstructs a job receipt for status/cancel/wait after process restart. A killed controller may leave a cluster job alive. Reconcile those jobs before restarting an interrupted experiment. `stdout`, `stderr` and `usage` return recorded output/accounting. Slurm output files rely on site quotas; `max_output_bytes` is enforced by the local backend only.

See [API](API.md), [scheduler tests](../tests/test_schedulers.py), and [Discover integration](https://github.com/NexusATOM/nexus-atom-geos/blob/main/docs/DISCOVER.md).
