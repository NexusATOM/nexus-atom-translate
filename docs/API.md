# nexus-atom-hpc Python API

Public definitions below are generated from the shipped source. See USAGE.md and the README for runnable setup, semantics and limits. Contracts inherit strict extra-field rejection and finite-number validation where declared. Source links include the implementation for details.

## `nexus_atom_hpc.jobs`

### `Environment`

[Source](../src/nexus_atom_hpc/jobs.py#L10)

```python
class Environment(Contract):
    modules: tuple[str, ...] = ()
    module_init: Path | None = None
    variables: dict[str, str] = Field(default_factory=dict)
    container_image: Path | None = None
    container_runtime: Literal['apptainer', 'singularity'] = 'apptainer'
```

### `JobSpec`

[Source](../src/nexus_atom_hpc/jobs.py#L18)

```python
class JobSpec(Contract):
    argv: tuple[str, ...] = Field(min_length=1)
    cwd: Path
    output_directory: Path
    resources: ResourceRequest = Field(default_factory=ResourceRequest)
    environment: Environment = Field(default_factory=Environment)
    max_output_bytes: int = Field(default=10000000, gt=0)
```

### `Job`

[Source](../src/nexus_atom_hpc/jobs.py#L27)

```python
class Job(Contract):
    id: str
    backend: str
    stdout_path: Path
    stderr_path: Path
    submitted_at: str
    resources: ResourceRequest
```

### `JobStatus`

[Source](../src/nexus_atom_hpc/jobs.py#L36)

```python
class JobStatus(Contract):
    state: Literal['pending', 'running', 'succeeded', 'failed', 'cancelled', 'timed_out', 'unknown']
    returncode: int | None = None
    elapsed_seconds: float = Field(default=0, ge=0)
    gpu_seconds: float = Field(default=0, ge=0)
    detail: str = ''
    def terminal(self): ...
```

## `nexus_atom_hpc.resources`

Descriptive compute inventory; discovery does not reserve resources.

### `ResourcePool`

[Source](../src/nexus_atom_hpc/resources.py#L7)

```python
class ResourcePool(Contract):
    name: str = Field(min_length=1)
    nodes: int = Field(ge=0)
    cpus_per_node: int | None = Field(default=None, ge=1)
    partition_state: str | None = None
    max_walltime: str | None = None
    generic_resources: str | None = None
    default: bool = False
```

### `ResourceInventory`

[Source](../src/nexus_atom_hpc/resources.py#L17)

```python
class ResourceInventory(Contract):
    backend: str = Field(min_length=1)
    pools: tuple[ResourcePool, ...] = ()
    observed_at: str = Field(default_factory=now)
```

### `parse_slurm_resources`

[Source](../src/nexus_atom_hpc/resources.py#L23)

Parse sinfo %P|%a|%l|%D|%G without inventing free GPU counts.

```python
def parse_slurm_resources(output: str) -> ResourceInventory: ...
```

## `nexus_atom_hpc.scheduler`

Job lifecycle shared by local and Slurm execution.

### `Scheduler`

[Source](../src/nexus_atom_hpc/scheduler.py#L17)

```python
class Scheduler(ABC):
    async def submit(self, spec: JobSpec) -> Job: ...
    async def status(self, job: Job) -> JobStatus: ...
    async def cancel(self, job: Job) -> None: ...
    async def resources(self) -> ResourceInventory: ...
    async def wait(self, job: Job, *, timeout: float | None=None, poll_seconds: float=1) -> JobStatus: ...
    async def run(self, spec: JobSpec) -> tuple[Job, JobStatus]: ...
    async def allocate(self, spec: JobSpec) -> Job: ...
    def stdout(self, job: Job) -> str: ...
    def stderr(self, job: Job) -> str: ...
    async def usage(self, job: Job) -> dict: ...
```

### `LocalScheduler`

[Source](../src/nexus_atom_hpc/scheduler.py#L67)

```python
class LocalScheduler(Scheduler):
    def __init__(self): ...
    async def submit(self, spec: JobSpec) -> Job: ...
    async def status(self, job): ...
    async def cancel(self, job): ...
    async def resources(self) -> ResourceInventory: ...
```

## `nexus_atom_hpc.slurm`

Slurm CLI adapter with injectable transport and durable job receipts.

### `command`

[Source](../src/nexus_atom_hpc/slurm.py#L17)

```python
async def command(argv: list[str]) -> str: ...
```

### `job_id`

[Source](../src/nexus_atom_hpc/slurm.py#L33)

```python
def job_id(value): ...
```

### `render_script`

[Source](../src/nexus_atom_hpc/slurm.py#L39)

```python
def render_script(spec: JobSpec) -> str: ...
```

### `SlurmScheduler`

[Source](../src/nexus_atom_hpc/slurm.py#L61)

```python
class SlurmScheduler(Scheduler):
    def __init__(self, transport=command): ...
    async def submit(self, spec: JobSpec) -> Job: ...
    async def status(self, job: Job) -> JobStatus: ...
    async def cancel(self, job): ...
    async def resources(self) -> ResourceInventory: ...
    def restore(receipt: Path) -> Job: ...
```
