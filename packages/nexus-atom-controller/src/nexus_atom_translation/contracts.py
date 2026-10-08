"""Versioned, provider-neutral component boundary; no natural-language authority."""

from typing import Literal

from nexus_atom_core import Artifact, Contract, Evaluation
from pydantic import Field


class Source(Contract):
    path: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    revision: str = Field(
        min_length=1, description="Operator's source revision; digest is authoritative"
    )


class TranslationRequest(Contract):
    schema_version: Literal[1] = 1
    request_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
    idempotency_key: str = Field(min_length=1, max_length=128)
    apl_run_id: str = Field(min_length=1, max_length=128)
    model: str = Field(min_length=1)
    backend: str = Field(min_length=1)
    source: Source
    validation_policy: str = Field(min_length=1)
    wall_seconds: float = Field(
        default=120,
        gt=0,
        le=1800,
        allow_inf_nan=False,
        description="Per-attempt wall deadline; no automatic retries",
    )
    max_attempts: int = Field(default=1, ge=1, le=3)


class Receipt(Contract):
    job_id: str
    request_id: str
    request_sha256: str
    execution_status: Literal[
        "queued", "running", "completed", "failed", "cancelled", "interrupted"
    ]
    attempt: int = 0


class TranslationResult(Contract):
    schema_version: Literal[1] = 1
    receipt: Receipt
    candidate_status: Literal["not_proposed", "rejected", "validated"]
    target_met: bool
    experiment_id: str | None = None
    evaluations: tuple[Evaluation, ...] = ()
    artifacts: tuple[Artifact, ...] = ()
    artifact_root: str | None = None
    error: str | None = None
    limitations: tuple[str, ...] = (
        "Offline CPU fixture qualification only; not GEOS/ECCO/ModelE science certification.",
        "No speedup or gradient correctness target was evaluated.",
    )
