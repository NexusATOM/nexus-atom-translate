# Using scientific diagnostics

## Dataset contract

A DatasetArtifact contains a nonempty `fields` mapping and explicit experiment `metadata`. Each FieldData has units, positive shape, finite flattened values, optional dimension/coordinate labels and optional nonnegative cell weights with positive total. Metadata and layouts must match exactly when comparing two datasets; silent regridding or unit conversion is intentionally absent.

```python
from nexus_atom_science import (
    DatasetArtifact, FieldData, Tolerance, compare_fields,
    ScientificDiagnostic, ValidationSuite,
)
reference = DatasetArtifact(fields={"mass": FieldData(
    units="kg", shape=(2,), values=(10, 20), weights=(1, 1))})
candidate = DatasetArtifact(fields={"mass": FieldData(
    units="kg", shape=(2,), values=(10.01, 19.99), weights=(1, 1))})
assert compare_fields(reference, candidate, Tolerance(atol=0.02)).passed
suite = ValidationSuite(diagnostics=(ScientificDiagnostic(
    field="mass", metric="conservation", maximum_absolute=1e-10),))
assert suite.evaluate(reference, candidate).passed
```

The fieldwise tolerance and weighted conservation checks answer different questions. Compensating errors may conserve a sum while violating a fieldwise threshold; scientific policy often needs both. Pydantic validates the representation; it does not establish physical correctness.

## Metrics

`calculate_bias` computes candidate minus reference mean error. `calculate_rmse` uses a scaled calculation to avoid unnecessary squaring overflow. `calculate_conservation` computes the explicitly weighted sum; extensive quantities can use unit weights. Unweighted intensive fields must not be called conserved mass or energy.

A ValidationSuite contains one or more named field diagnostics using `rmse`, `bias` or `conservation` with maximum absolute thresholds. Duplicate diagnostic names are rejected. A failed threshold creates an Evaluation with reasons; missing fields, invalid data and mismatched layouts raise errors that the Controller treats as failed evaluation.

`compare_distributions` returns a two-sample KS distance and difference in means, including unequal sample counts. It does not provide a significance test. `compare_timeseries` requires identical, strictly increasing time coordinates. `bootstrap_mean` reports a deterministic seeded IID percentile interval; it does not account for temporal/spatial autocorrelation. Use domain-appropriate estimators before drawing scientific conclusions.

## Files and plots

`load_dataset(Path("fields.json"))` reads the JSON contract directly. With `[netcdf]`, it can read NetCDF via xarray, select variables explicitly and require their units. Numeric coordinates are supported; convert datetimes and masked/nonfinite data through an explicit preprocessing policy. It does not infer cell weights; supply them in JSON for weighted conservation.

With `[plots]`, `generate_profiles(field, path)` plots a one-dimensional field and `generate_maps(field, path)` plots a two-dimensional array using model-grid indices. These are not geographic projections. Both return hashed PlotArtifacts. `generate_diagnostics` evaluates a configured suite; it does not select scientific thresholds automatically.

NetCDF/NumPy binary wheels are platform-dependent. The initial macOS test environment emitted a NetCDF4 binary-size warning while round-trip tests passed. Validate your Discover scientific-data stack before production use; ATOM does not suppress dependency warnings.

See [API](API.md), [numeric tests](../tests/test_science.py), [I/O tests](../tests/test_io.py) and the [main example](https://github.com/NexusATOM/nexus-atom-translate/blob/main/packages/nexus-atom-controller/docs/QUICKSTART.md).

## Comparing fields visually

Install the `plots` extra to use `generate_comparison(reference, candidate, path,
title="Field comparison")`. It returns a hash-verifiable `Artifact` with kind
`plot`. Inputs are `FieldData` with identical units, shapes, dimension names, and
coordinates. Select a one- or two-dimensional field before calling it; it does
not silently slice, regrid, or convert units.

One-dimensional plots overlay both fields and show candidate minus reference,
using supplied dimension coordinates when present. Two-dimensional plots show
reference, candidate, and difference in grid-index space, with a shared scale
for the first two and a symmetric difference scale. They do not imply a
geographic projection. A plot is evidence for inspection, not an acceptance
criterion; use the configured validation suite for numerical decisions.
