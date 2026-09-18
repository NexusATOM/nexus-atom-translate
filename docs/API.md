# nexus-atom-core Python API

Public definitions below are generated from the shipped source. See USAGE.md and the README for runnable setup, semantics and limits. Contracts inherit strict extra-field rejection and finite-number validation where declared. Source links include the implementation for details.

## `nexus_atom_core.contracts`

Serializable protocol. No model, agent vendor or scheduler dependencies.

### `uid`

[Source](../src/nexus_atom_core/contracts.py#L21)

```python
def uid() -> str: ...
```

### `now`

[Source](../src/nexus_atom_core/contracts.py#L25)

```python
def now() -> str: ...
```

### `canonical`

[Source](../src/nexus_atom_core/contracts.py#L29)

```python
def canonical(value: Any) -> bytes: ...
```

### `Contract`

[Source](../src/nexus_atom_core/contracts.py#L35)

```python
class Contract(BaseModel):
```

### `Evaluation`

[Source](../src/nexus_atom_core/contracts.py#L39)

```python
class Evaluation(Contract):
    evaluator: Identifier
    passed: bool
    metrics: dict[str, Finite] = Field(default_factory=dict)
    reasons: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
```

### `Goal`

[Source](../src/nexus_atom_core/contracts.py#L47)

```python
class Goal(Contract):
    id: Identifier = Field(default_factory=uid)
    objective: str = Field(min_length=1)
    target: dict[str, Finite] = Field(default_factory=dict)
    constraints: tuple[Identifier, ...] = ('software', 'numerical', 'science')
    system: Identifier | None = None
    def requires_criteria(self): ...
    def satisfied(self, evaluations: tuple[Evaluation, ...]) -> bool: ...
```

### `ResourceRequest`

[Source](../src/nexus_atom_core/contracts.py#L79)

```python
class ResourceRequest(Contract):
    nodes: int = Field(default=1, gt=0)
    cpus: int = Field(default=1, gt=0)
    gpus: int = Field(default=0, ge=0)
    gpu_type: Identifier | None = None
    memory: str = Field(default='1GB', pattern='^\\d+(?:[KMGT](?:i?B)?)?$')
    walltime: str = Field(default='00:10:00', pattern='^\\d{2,3}:[0-5]\\d:[0-5]\\d$')
    account: Identifier | None = None
    partition: Identifier | None = None
    def seconds(self) -> int: ...
    def valid_time(self): ...
```

### `Budget`

[Source](../src/nexus_atom_core/contracts.py#L101)

```python
class Budget(Contract):
    max_experiments: int = Field(default=3, gt=0)
    max_tasks: int = Field(default=100, gt=0)
    wall_seconds: float = Field(default=3600, gt=0, allow_inf_nan=False)
    max_tokens: int = Field(default=100000, gt=0)
    max_cost: Nonnegative = 100
    max_gpu_seconds: Nonnegative = 3600
    def exhausted(self, usage: Usage) -> bool: ...
```

### `Usage`

[Source](../src/nexus_atom_core/contracts.py#L120)

```python
class Usage(Contract):
    experiments: int = Field(default=0, ge=0)
    tasks: int = Field(default=0, ge=0)
    wall_seconds: Nonnegative = 0
    tokens: int = Field(default=0, ge=0)
    cost: Nonnegative = 0
    gpu_seconds: Nonnegative = 0
```

### `Task`

[Source](../src/nexus_atom_core/contracts.py#L129)

```python
class Task(Contract):
    id: Identifier = Field(default_factory=uid)
    capability: Identifier
    parameters: dict[str, Any] = Field(default_factory=dict)
    depends_on: tuple[Identifier, ...] = ()
    resources: ResourceRequest = Field(default_factory=ResourceRequest)
    timeout_seconds: float = Field(default=600, gt=0, allow_inf_nan=False)
    max_retries: int = Field(default=0, ge=0, le=5)
```

### `TaskGraph`

[Source](../src/nexus_atom_core/contracts.py#L139)

```python
class TaskGraph(Contract):
    tasks: tuple[Task, ...] = Field(min_length=1)
    def valid_dag(self): ...
    def ready(self, completed: set[str]) -> tuple[Task, ...]: ...
```

### `Plan`

[Source](../src/nexus_atom_core/contracts.py#L163)

```python
class Plan(Contract):
    id: Identifier = Field(default_factory=uid)
    hypothesis: str = Field(min_length=1)
    graph: TaskGraph
```

### `Provenance`

[Source](../src/nexus_atom_core/contracts.py#L169)

```python
class Provenance(Contract):
    commits: dict[str, str] = Field(default_factory=dict)
    environment: dict[str, str] = Field(default_factory=dict)
    datasets: dict[str, str] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)
```

### `Artifact`

[Source](../src/nexus_atom_core/contracts.py#L176)

```python
class Artifact(Contract):
    path: str
    sha256: str = Field(pattern='^[a-f0-9]{64}$')
    size: int = Field(ge=0)
    kind: str = 'file'
    def capture(cls, path: Path, root: Path, kind: str='file') -> Artifact: ...
    def verify(self, root: Path) -> bool: ...
```

### `TaskResult`

[Source](../src/nexus_atom_core/contracts.py#L199)

```python
class TaskResult(Contract):
    task_id: Identifier
    status: Literal['succeeded', 'failed', 'cancelled']
    outputs: dict[str, Any] = Field(default_factory=dict)
    artifacts: tuple[Artifact, ...] = ()
    usage: Usage = Field(default_factory=Usage)
    error: str | None = None
```

### `Experiment`

[Source](../src/nexus_atom_core/contracts.py#L208)

```python
class Experiment(Contract):
    id: Identifier = Field(default_factory=uid)
    goal: Identifier
    parent: Identifier | None = None
    hypothesis: str
    tasks: tuple[Task, ...]
    results: tuple[TaskResult, ...]
    artifacts: tuple[Artifact, ...] = ()
    evaluations: tuple[Evaluation, ...] = ()
    provenance: Provenance = Field(default_factory=Provenance)
    code_changes: tuple[str, ...] = ()
    status: Literal['baseline', 'valid', 'promoted', 'rejected', 'interrupted']
    created_at: str = Field(default_factory=now)
```

### `Event`

[Source](../src/nexus_atom_core/contracts.py#L223)

```python
class Event(Contract):
    kind: Identifier
    time: str = Field(default_factory=now)
    goal_id: Identifier
    experiment_id: Identifier | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
```

### `ExecutionContext`

[Source](../src/nexus_atom_core/contracts.py#L231)

```python
class ExecutionContext(Contract):
    goal: Goal
    experiment_id: Identifier
    directory: Path
    parent_experiment: Experiment | None = None
    history: tuple[Experiment, ...] = ()
    previous_results: dict[str, TaskResult] = Field(default_factory=dict)
    remaining: Budget = Field(default_factory=Budget)
```

### `Capability`

[Source](../src/nexus_atom_core/contracts.py#L241)

```python
class Capability(ABC):
    name: str
    description: str = ''
    async def execute(self, task: Task, context: ExecutionContext) -> TaskResult: ...
```

### `Evaluator`

[Source](../src/nexus_atom_core/contracts.py#L250)

```python
class Evaluator(ABC):
    name: str
    async def evaluate(self, goal: Goal, results: tuple[TaskResult, ...], directory: Path) -> Evaluation: ...
```

### `Plugin`

[Source](../src/nexus_atom_core/contracts.py#L260)

```python
class Plugin(ABC):
    name: str
    def capabilities(self) -> list[Capability]: ...
    def evaluators(self) -> list[Evaluator]: ...
```

### `CapabilityRegistry`

[Source](../src/nexus_atom_core/contracts.py#L274)

```python
class CapabilityRegistry():
    def __init__(self): ...
    def register(self, plugin: Plugin) -> None: ...
    def capabilities(self) -> tuple[Capability, ...]: ...
    def get(self, name: str) -> Capability: ...
    def evaluator(self, name: str) -> Evaluator: ...
```
