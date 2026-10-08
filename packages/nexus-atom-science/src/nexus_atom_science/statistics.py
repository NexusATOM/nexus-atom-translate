"""Small dependency-free distribution, time-series and uncertainty diagnostics."""

import math
import random
import statistics

from nexus_atom_core import Contract
from pydantic import Field

from .fields import calculate_bias, calculate_rmse, paired


class UncertaintyEstimate(Contract):
    estimate: float
    lower: float
    upper: float
    confidence: float = Field(gt=0, lt=1)
    method: str
    samples: int


def compare_distributions(reference, candidate) -> dict[str, float]:
    # Two-sample Kolmogorov-Smirnov distance; no p-value or independence claim.
    a, b = tuple(reference), tuple(candidate)
    paired(a, a)
    paired(b, b)
    a, b = sorted(a), sorted(b)
    i = j = 0
    distance = 0.0
    for value in sorted(set(a + b)):
        while i < len(a) and a[i] <= value:
            i += 1
        while j < len(b) and b[j] <= value:
            j += 1
        distance = max(distance, abs(i / len(a) - j / len(b)))
    return {"ks_distance": distance, "mean_difference": statistics.mean(b) - statistics.mean(a)}


def compare_timeseries(reference_times, reference, candidate_times, candidate):
    if tuple(reference_times) != tuple(candidate_times) or len(reference_times) != len(reference):
        raise ValueError("Time coordinates must align exactly")
    if any(b <= a for a, b in zip(reference_times, reference_times[1:], strict=False)):
        raise ValueError("Time coordinates must increase strictly")
    return {
        "bias": calculate_bias(reference, candidate),
        "rmse": calculate_rmse(reference, candidate),
    }


def bootstrap_mean(values, *, confidence=0.95, repeats=1000, seed=0):
    values, _ = paired(values, values)
    if len(values) < 2 or not 0 < confidence < 1 or repeats < 100:
        raise ValueError(
            "Bootstrap requires at least two values, valid confidence and 100 replicates"
        )
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(values, k=len(values))) for _ in range(repeats))
    tail = (1 - confidence) / 2
    return UncertaintyEstimate(
        estimate=statistics.mean(values),
        lower=means[int(tail * repeats)],
        upper=means[min(repeats - 1, math.ceil((1 - tail) * repeats) - 1)],
        confidence=confidence,
        method="IID percentile bootstrap; autocorrelation requires a block estimator",
        samples=len(values),
    )
