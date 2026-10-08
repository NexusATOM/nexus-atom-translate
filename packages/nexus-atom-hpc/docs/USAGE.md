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

## Resource discovery

Both backends implement the same asynchronous API:

```python
inventory = await scheduler.resources()
for pool in inventory.pools:
    print(pool.name, pool.nodes, pool.cpus_per_node, pool.partition_state)
print(inventory.model_dump_json(indent=2))
```

`ResourceInventory` contains `backend`, `observed_at` (UTC timestamp) and a tuple
of `ResourcePool` entries. Each pool has a name, node count, optional CPUs per
node, optional partition state, optional maximum walltime, optional generic
resource description, and a default-partition flag. Unknown values are `None`,
not zero. Local discovery reports one local node and `os.cpu_count()`; that count
is not a promise of CPU affinity, quota, or availability. Local execution remains
CPU-only even when the host has GPU hardware.

Slurm uses `sinfo --noheader --format=%P|%a|%l|%D|%G`. It preserves partition state,
walltime and GRES descriptions, strips the default partition's trailing `*`, and
retains separate rows rather than aggregating overlapping partitions. Slurm CPU
counts are currently unknown in this query. Node counts describe reported rows,
not idle or available nodes; GRES strings are not parsed into free GPU counts.
See the [official sinfo format definitions](https://slurm.schedmd.com/sinfo.html).

Empty successful output returns an empty inventory. Transport errors (including
missing `sinfo`) and malformed rows raise exceptions instead of pretending that
no resources exist. Discovery neither submits jobs nor reserves resources. Use
`submit`/`allocate` and subsequent job status for allocation decisions. Actual
Discover behavior remains covered by the separate site-qualification issue.

**Compatibility:** this changes the pre-release API: local callers must now
`await resources()` rather than use a synchronous dictionary. Slurm callers now
receive the same typed inventory instead of raw text. Read fields through
`inventory.pools` or serialize with `model_dump()`. Custom `Scheduler` subclasses
must implement `async resources() -> ResourceInventory`.
