from __future__ import annotations

from pathlib import Path
from typing import Literal

from nexus_atom_core import Contract, ResourceRequest
from pydantic import Field


class Environment(Contract):
    modules: tuple[str, ...] = ()
    module_init: Path | None = None
    variables: dict[str, str] = Field(default_factory=dict)
    container_image: Path | None = None
    container_runtime: Literal["apptainer", "singularity"] = "apptainer"


class JobSpec(Contract):
    argv: tuple[str, ...] = Field(min_length=1)
    cwd: Path
    output_directory: Path
    resources: ResourceRequest = Field(default_factory=ResourceRequest)
    environment: Environment = Field(default_factory=Environment)
    max_output_bytes: int = Field(default=10_000_000, gt=0)


class Job(Contract):
    id: str
    backend: str
    stdout_path: Path
    stderr_path: Path
    submitted_at: str
    resources: ResourceRequest


class JobStatus(Contract):
    state: Literal["pending", "running", "succeeded", "failed", "cancelled", "timed_out", "unknown"]
    returncode: int | None = None
    elapsed_seconds: float = Field(default=0, ge=0)
    gpu_seconds: float = Field(default=0, ge=0)
    detail: str = ""

    @property
    def terminal(self):
        return self.state in {"succeeded", "failed", "cancelled", "timed_out"}
