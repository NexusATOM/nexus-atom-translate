"""Serializable protocol. No model, agent vendor or scheduler dependencies."""

from __future__ import annotations

import hashlib
import json
import re
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")]
Finite = Annotated[float, Field(allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def uid() -> str:
    return uuid4().hex


def now() -> str:
    return datetime.now(UTC).isoformat()


def canonical(value: Any) -> bytes:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Evaluation(Contract):
    evaluator: Identifier
    passed: bool
    metrics: dict[str, Finite] = Field(default_factory=dict)
    reasons: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()


class Goal(Contract):
    id: Identifier = Field(default_factory=uid)
    objective: str = Field(min_length=1)
    target: dict[str, Finite] = Field(default_factory=dict)
    constraints: tuple[Identifier, ...] = ("software", "numerical", "science")
    system: Identifier | None = None

    @model_validator(mode="after")
    def requires_criteria(self):
        if not self.constraints:
            raise ValueError("A goal requires deterministic evaluator constraints")
        if len(set(self.constraints)) != len(self.constraints):
            raise ValueError("Duplicate constraints")
        return self

    def satisfied(self, evaluations: tuple[Evaluation, ...]) -> bool:
        by_name = {e.evaluator: e for e in evaluations}
        if len(by_name) != len(evaluations):
            return False
        if any(c not in by_name or not by_name[c].passed for c in self.constraints):
            return False
        metrics: dict[str, float] = {}
        for e in evaluations:
            if not e.passed:
                return False
            for key, value in e.metrics.items():
                if key in metrics and metrics[key] != value:
                    return False
                metrics[key] = value
        return all(key in metrics and metrics[key] >= value for key, value in self.target.items())


class ResourceRequest(Contract):
    nodes: int = Field(default=1, gt=0)
    cpus: int = Field(default=1, gt=0)
    gpus: int = Field(default=0, ge=0)
    gpu_type: Identifier | None = None
    memory: str = Field(default="1GB", pattern=r"^\d+(?:[KMGT](?:i?B)?)?$")
    walltime: str = Field(default="00:10:00", pattern=r"^\d{2,3}:[0-5]\d:[0-5]\d$")
    account: Identifier | None = None
    partition: Identifier | None = None

    @property
    def seconds(self) -> int:
        hours, minutes, seconds = map(int, self.walltime.split(":"))
        return hours * 3600 + minutes * 60 + seconds

    @model_validator(mode="after")
    def valid_time(self):
        if self.seconds <= 0:
            raise ValueError("Walltime must be positive")
        return self


class Budget(Contract):
    max_experiments: int = Field(default=3, gt=0)
    max_tasks: int = Field(default=100, gt=0)
    wall_seconds: float | None = Field(default=3600, gt=0, allow_inf_nan=False)
    max_tokens: int = Field(default=100000, gt=0)
    max_cost: Nonnegative = 100
    max_gpu_seconds: Nonnegative = 3600

    def exhausted(self, usage: Usage) -> bool:
        return (
            usage.experiments >= self.max_experiments
            or usage.tasks >= self.max_tasks
            or (self.wall_seconds is not None and usage.wall_seconds >= self.wall_seconds)
            or usage.tokens >= self.max_tokens
            or usage.cost >= self.max_cost
            or usage.gpu_seconds >= self.max_gpu_seconds
        )


class Usage(Contract):
    experiments: int = Field(default=0, ge=0)
    tasks: int = Field(default=0, ge=0)
    wall_seconds: Nonnegative = 0
    tokens: int = Field(default=0, ge=0)
    cost: Nonnegative = 0
    gpu_seconds: Nonnegative = 0


class Task(Contract):
    id: Identifier = Field(default_factory=uid)
    capability: Identifier
    parameters: dict[str, Any] = Field(default_factory=dict)
    depends_on: tuple[Identifier, ...] = ()
    resources: ResourceRequest = Field(default_factory=ResourceRequest)
    timeout_seconds: float | None = Field(default=600, gt=0, allow_inf_nan=False)
    max_retries: int = Field(default=0, ge=0, le=5)


class TaskGraph(Contract):
    tasks: tuple[Task, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def valid_dag(self):
        ids = {t.id for t in self.tasks}
        if len(ids) != len(self.tasks):
            raise ValueError("Duplicate task IDs")
        if any(set(t.depends_on) - ids for t in self.tasks):
            raise ValueError("Unknown task dependency")
        done: set[str] = set()
        while len(done) < len(ids):
            ready = {t.id for t in self.tasks if t.id not in done and set(t.depends_on) <= done}
            if not ready:
                raise ValueError("Task graph contains a cycle")
            done |= ready
        return self

    def ready(self, completed: set[str]) -> tuple[Task, ...]:
        return tuple(
            t for t in self.tasks if t.id not in completed and set(t.depends_on) <= completed
        )


class Plan(Contract):
    id: Identifier = Field(default_factory=uid)
    hypothesis: str = Field(min_length=1)
    graph: TaskGraph


class Provenance(Contract):
    commits: dict[str, str] = Field(default_factory=dict)
    environment: dict[str, str] = Field(default_factory=dict)
    datasets: dict[str, str] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)


class Artifact(Contract):
    path: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    size: int = Field(ge=0)
    kind: str = "file"

    @classmethod
    def capture(cls, path: Path, root: Path, kind: str = "file") -> Artifact:
        resolved = path.resolve()
        relative = resolved.relative_to(root.resolve())
        data = resolved.read_bytes()
        return cls(
            path=str(relative), sha256=hashlib.sha256(data).hexdigest(), size=len(data), kind=kind
        )

    def verify(self, root: Path) -> bool:
        path = (root / self.path).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            return False
        data = path.read_bytes()
        return len(data) == self.size and hashlib.sha256(data).hexdigest() == self.sha256


class TaskResult(Contract):
    task_id: Identifier
    status: Literal["succeeded", "failed", "cancelled"]
    outputs: dict[str, Any] = Field(default_factory=dict)
    artifacts: tuple[Artifact, ...] = ()
    usage: Usage = Field(default_factory=Usage)
    error: str | None = None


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
    status: Literal["baseline", "valid", "promoted", "rejected", "interrupted"]
    created_at: str = Field(default_factory=now)


class Event(Contract):
    kind: Identifier
    time: str = Field(default_factory=now)
    goal_id: Identifier
    experiment_id: Identifier | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class ExecutionContext(Contract):
    goal: Goal
    experiment_id: Identifier
    directory: Path
    parent_experiment: Experiment | None = None
    history: tuple[Experiment, ...] = ()
    previous_results: dict[str, TaskResult] = Field(default_factory=dict)
    remaining: Budget = Field(default_factory=Budget)


class Capability(ABC):
    name: str
    description: str = ""

    @abstractmethod
    async def execute(self, task: Task, context: ExecutionContext) -> TaskResult:
        """Execute a capability; results are not evaluator approval."""


class Evaluator(ABC):
    name: str

    @abstractmethod
    async def evaluate(
        self, goal: Goal, results: tuple[TaskResult, ...], directory: Path
    ) -> Evaluation:
        """Evaluate persisted evidence deterministically."""


class Plugin(ABC):
    name: str

    @abstractmethod
    def capabilities(self) -> list[Capability]:
        """Expose deterministic, workflow, service or agent capabilities."""

    def evaluators(self) -> list[Evaluator]:
        return []


ModelPlugin = Plugin


class CapabilityRegistry:
    def __init__(self):
        self._capabilities: dict[str, Capability] = {}
        self._evaluators: dict[str, Evaluator] = {}

    def register(self, plugin: Plugin) -> None:
        capabilities, evaluators = plugin.capabilities(), plugin.evaluators()
        names = [c.name for c in capabilities]
        keys = [f"{plugin.name}.{e.name}" for e in evaluators]
        if len(set(names)) != len(names) or set(names) & self._capabilities.keys():
            raise ValueError("Duplicate capability")
        if len(set(keys)) != len(keys) or set(keys) & self._evaluators.keys():
            raise ValueError("Duplicate evaluator")
        if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", n) for n in names + keys):
            raise ValueError("Invalid capability/evaluator identifier")
        self._capabilities.update(zip(names, capabilities, strict=True))
        self._evaluators.update(zip(keys, evaluators, strict=True))

    def capabilities(self) -> tuple[Capability, ...]:
        return tuple(self._capabilities.values())

    def get(self, name: str) -> Capability:
        return self._capabilities[name]

    def evaluator(self, name: str) -> Evaluator:
        return self._evaluators[name]
