import pytest

from nexus_atom_science import (
    DatasetArtifact,
    FieldData,
    ScientificDiagnostic,
    Tolerance,
    ValidationSuite,
    bootstrap_mean,
    calculate_conservation,
    calculate_rmse,
    compare_distributions,
    compare_fields,
    compare_timeseries,
)


def dataset(values=(1.0, 2.0), weights=(2.0, 3.0)):
    return DatasetArtifact(
        fields={"temperature": FieldData(units="K", shape=(2,), values=values, weights=weights)}
    )


def test_numeric_and_weighted_conservation():
    a, b = dataset(), dataset((1.1, 2.0))
    assert calculate_rmse((0.0, 0.0), (3.0, 4.0)) == pytest.approx((12.5) ** 0.5)
    assert calculate_conservation(a.fields["temperature"]) == 8
    assert not compare_fields(a, b, Tolerance()).passed
    assert compare_fields(a, b, Tolerance(atol=0.11)).passed
    suite = ValidationSuite(
        diagnostics=(
            ScientificDiagnostic(field="temperature", metric="conservation", maximum_absolute=0.1),
        )
    )
    assert not suite.evaluate(a, b).passed
    assert suite.evaluate(a, a).passed


def test_fail_closed_alignment_and_missing_weights():
    with pytest.raises(ValueError):
        FieldData(units="K", shape=(1,), values=(float("nan"),))
    with pytest.raises(ValueError):
        compare_fields(dataset(), dataset(weights=(1.0, 1.0)), Tolerance())
    with pytest.raises(ValueError):
        calculate_conservation(dataset(weights=None).fields["temperature"])


def test_statistics():
    estimate = bootstrap_mean([1.0, 2.0, 3.0], seed=42)
    assert estimate.lower <= 2 <= estimate.upper
    assert compare_distributions([1, 2], [1, 2])["ks_distance"] == 0
    assert compare_timeseries([0, 1], [1, 2], [0, 1], [1, 2])["rmse"] == 0
    with pytest.raises(ValueError):
        compare_timeseries([0, 1], [1, 2], [1, 2], [1, 2])


def test_distribution_allows_unequal_sample_counts_and_rejects_overflow():
    assert compare_distributions([1], [1, 1])["ks_distance"] == 0
    a = DatasetArtifact(fields={"x": FieldData(units="1", shape=(1,), values=(1e308,))})
    b = DatasetArtifact(fields={"x": FieldData(units="1", shape=(1,), values=(-1e308,))})
    with pytest.raises(ValueError, match="overflow"):
        compare_fields(a, b, Tolerance(rtol=10))
