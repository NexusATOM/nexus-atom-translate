"""Finite, aligned scientific fields with explicit units, coordinates and weights."""

from __future__ import annotations

import math
import struct
from typing import Annotated

from nexus_atom_core import Contract, Evaluation
from pydantic import Field, model_validator

Number = Annotated[float, Field(allow_inf_nan=False)]


class FieldData(Contract):
    units: str = Field(min_length=1)
    shape: tuple[Annotated[int, Field(gt=0)], ...] = Field(min_length=1)
    values: tuple[Number, ...] = Field(min_length=1)
    dimensions: tuple[str, ...] = ()
    coordinates: dict[str, tuple[Number, ...]] = Field(default_factory=dict)
    weights: tuple[Annotated[float, Field(ge=0, allow_inf_nan=False)], ...] | None = None

    @model_validator(mode="after")
    def aligned(self):
        if math.prod(self.shape) != len(self.values):
            raise ValueError("Field shape does not match values")
        if self.dimensions and (
            len(self.dimensions) != len(self.shape)
            or len(set(self.dimensions)) != len(self.dimensions)
        ):
            raise ValueError("Dimension names must be unique and match rank")
        if set(self.coordinates) - set(self.dimensions):
            raise ValueError("Unknown coordinate dimension")
        for dim, coords in self.coordinates.items():
            if len(coords) != self.shape[self.dimensions.index(dim)]:
                raise ValueError("Coordinate length mismatch")
        if self.weights is not None and (
            len(self.weights) != len(self.values) or math.fsum(self.weights) <= 0
        ):
            raise ValueError("Weights require one value per cell and positive total")
        return self


class DatasetArtifact(Contract):
    fields: dict[str, FieldData] = Field(min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)


class ScientificMetric(Contract):
    name: str
    value: Number
    units: str
    threshold: Number | None = None
    passed: bool | None = None


class ScientificComparison(Contract):
    passed: bool
    metrics: dict[str, ScientificMetric]
    limitations: tuple[str, ...] = (
        "Configured diagnostics do not establish general scientific validity.",
    )


class Tolerance(Contract):
    atol: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 0
    rtol: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 0
    bitwise: bool = False


def paired(a, b):
    a, b = tuple(a), tuple(b)
    if not a or len(a) != len(b) or any(not math.isfinite(x) for x in (*a, *b)):
        raise ValueError("Nonempty equally sized finite series required")
    return a, b


def calculate_bias(reference, candidate) -> float:
    a, b = paired(reference, candidate)
    result = math.fsum(y - x for x, y in zip(a, b, strict=True)) / len(a)
    if not math.isfinite(result):
        raise ValueError("Bias overflow")
    return result


def calculate_rmse(reference, candidate) -> float:
    a, b = paired(reference, candidate)
    errors = [abs(y - x) for x, y in zip(a, b, strict=True)]
    scale = max(errors)
    result = (
        scale * math.sqrt(math.fsum((e / scale) ** 2 for e in errors) / len(a)) if scale else 0.0
    )
    if not math.isfinite(result):
        raise ValueError("RMSE overflow")
    return result


def calculate_conservation(field: FieldData) -> float:
    if field.weights is None:
        raise ValueError(
            "Conservation requires explicit cell weights (use ones for extensive quantities)"
        )
    total = math.fsum(x * w for x, w in zip(field.values, field.weights, strict=True))
    if not math.isfinite(total):
        raise ValueError("Weighted conservation overflow")
    return total


def compare_fields(
    reference: DatasetArtifact, candidate: DatasetArtifact, tolerance: Tolerance
) -> ScientificComparison:
    if (
        reference.fields.keys() != candidate.fields.keys()
        or reference.metadata != candidate.metadata
    ):
        raise ValueError("Dataset fields and experiment metadata must align exactly")
    metrics = {}
    passed = True
    for name, a in reference.fields.items():
        b = candidate.fields[name]
        if (a.units, a.shape, a.dimensions, a.coordinates, a.weights) != (
            b.units,
            b.shape,
            b.dimensions,
            b.coordinates,
            b.weights,
        ):
            raise ValueError(f"Field layout, units, coordinates or weights differ: {name}")
        checks = []
        for x, y in zip(a.values, b.values, strict=True):
            error = abs(y - x)
            threshold = tolerance.atol + tolerance.rtol * abs(x)
            if not math.isfinite(error) or not math.isfinite(threshold):
                raise ValueError("Numerical comparison overflow")
            checks.append(
                struct.pack("!d", x) == struct.pack("!d", y)
                if tolerance.bitwise
                else error <= threshold
            )
        good = all(checks)
        passed &= good
        metrics[f"{name}.rmse"] = ScientificMetric(
            name=f"{name}.rmse",
            value=calculate_rmse(a.values, b.values),
            units=a.units,
            passed=good,
        )
        metrics[f"{name}.bias"] = ScientificMetric(
            name=f"{name}.bias", value=calculate_bias(a.values, b.values), units=a.units
        )
    return ScientificComparison(passed=passed, metrics=metrics)


class ScientificDiagnostic(Contract):
    field: str
    metric: str = Field(pattern=r"^(rmse|bias|conservation)$")
    maximum_absolute: Annotated[float, Field(ge=0, allow_inf_nan=False)]


class ValidationSuite(Contract):
    diagnostics: tuple[ScientificDiagnostic, ...] = Field(min_length=1)

    def evaluate(self, reference: DatasetArtifact, candidate: DatasetArtifact) -> Evaluation:
        # Validate all alignment even when only a subset of fields has thresholds.
        compare_fields(reference, candidate, Tolerance())
        metrics, failures = {}, []
        for check in self.diagnostics:
            a, b = reference.fields[check.field], candidate.fields[check.field]
            if check.metric == "conservation":
                value = calculate_conservation(b) - calculate_conservation(a)
            else:
                operation = calculate_rmse if check.metric == "rmse" else calculate_bias
                value = operation(a.values, b.values)
            name = f"{check.field}.{check.metric}"
            if name in metrics:
                raise ValueError("Duplicate diagnostic")
            metrics[name] = value
            if abs(value) > check.maximum_absolute:
                failures.append(f"{name}: {value} exceeds {check.maximum_absolute}")
        return Evaluation(
            evaluator="science", passed=not failures, metrics=metrics, reasons=tuple(failures)
        )
