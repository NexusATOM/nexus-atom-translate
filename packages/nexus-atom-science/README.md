> This package now lives in the [Nexus ATOM platform repository](../../README.md). Use the root installation instructions; historical multi-repository commands below are superseded.

# Nexus ATOM Science

Reusable scientific diagnostics independent of GEOS and agent providers. `DatasetArtifact` contains finite fields with explicit units, shape, coordinates, dimensions and optional cell weights. Field comparisons require matching metadata and layouts.

Exports include `ScientificMetric`, `ScientificDiagnostic`, `ScientificComparison`, `ValidationSuite`, `PlotArtifact`, `DatasetArtifact`, `UncertaintyEstimate`, `compare_fields`, `calculate_bias`, `calculate_rmse`, `calculate_conservation`, `compare_distributions`, `compare_timeseries`, `generate_maps`, `generate_profiles` and `generate_diagnostics`.

```python
from nexus_atom_science import DatasetArtifact, FieldData, ScientificDiagnostic, ValidationSuite
reference = DatasetArtifact(fields={"mass": FieldData(
    units="kg", shape=(2,), values=(1, 2), weights=(1, 1))})
suite = ValidationSuite(diagnostics=(ScientificDiagnostic(
    field="mass", metric="conservation", maximum_absolute=0),))
assert suite.evaluate(reference, reference).passed
```

Conservation always requires explicit weights. Use cell area/volume weights for intensive fields, or unit weights for already extensive quantities. The function computes the supplied weighted sum; the model plugin owns its physical interpretation. Numerical tolerances can be absolute/relative or binary64 bitwise. JSON conversion is not a claim of bitwise equivalence to original NetCDF storage.

The distribution diagnostic reports a two-sample KS distance without a p-value. Time series require exactly aligned increasing coordinates. Seeded bootstrap means report IID percentile intervals; autocorrelated climate time series need an appropriate block/resampling design. Finite datasets fail closed on NaNs; masked-data handling must be an explicit preprocessing decision.

Install `[netcdf]` for xarray/NetCDF input and `[plots]` for Matplotlib artifacts. Map plots show model grid indices, not a geographic projection. Coordinates currently require finite numeric values; convert CF datetime coordinates to a documented numeric representation before ingestion. NetCDF weights are not inferred automatically. Model-specific science approval and threshold selection stay in the plugin/site policy.

## Install

Python 3.12–3.13, Linux or macOS. The six packages are released together; they are not yet published to PyPI. Clone `nexus-atom-controller` and run its `scripts/bootstrap.py --directory ../NexusATOM` to clone the matching release and create a virtual environment. Use `--ref main --dev` for development. Existing checkouts are preserved.

From a workspace containing all six repositories:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ./nexus-atom-core -e ./nexus-atom-controller \
  -e ./nexus-atom-agents -e ./nexus-atom-hpc -e ./nexus-atom-science -e ./nexus-atom-geos
.venv/bin/atom plugins
```

Run package tests with `python -m pytest tests` after installing the `dev` extra and sibling dependencies. The GEOS legacy tests also require the `nooa` extra; GEOS integration tests require the controller. CI tests Python 3.12 and 3.13 and builds wheel/sdist artifacts. See the [architecture and implementation map](https://github.com/NexusATOM/nexus-atom-translate/blob/main/packages/nexus-atom-controller/docs/ARCHITECTURE.md).

Apache-2.0. This is an independent implementation for model orchestration, not an official NASA model distribution or endorsement.

## Documentation

- [Usage and configuration](docs/USAGE.md)
- [Python API reference](docs/API.md)
- [Contributing](CONTRIBUTING.md)
- [Execution boundaries](SECURITY.md)
- [Changes](CHANGELOG.md)

## Independent physical budget closure

`nexus_atom_science.budgets` checks extensive-quantity accounting without assuming
that a reference implementation is physically correct. `BudgetInterval` binds
initial/final inventory to named, time-integrated signed terms: positive adds to
the inventory, negative removes from it. Inventories and terms must use the same
explicit units. Empty terms assert a closed system; rate units must first be
integrated by the model adapter. `BudgetPolicy` supplies an explicit versioned
policy name and absolute/relative thresholds.

The residual is `final - initial - sum(integrated_terms)`. Its threshold is
`atol + rtol * max(abs(initial), abs(final), sum(abs(terms)))`. Duplicate interval
or term identifiers, nonfinite values, mismatched unit labels and overflow fail
closed. Units are checked as labels, not converted or inferred. The caller is
responsible for correct spatial measures, integration, complete forcing terms,
scientifically appropriate tolerances, and provenance of the supplied values.
Do not use an agent-generated residual or pass flag as evidence.

Run `python examples/science/budget_closure.py` from the platform repository for
a **synthetic** water budget with precipitation, evaporation and outflow. It
accepts the correct net change and rejects unaccounted creation and an incorrectly
unchanged inventory. This demonstrates a validation mechanism, not validated GEOS
physics. Model adapters must connect measured inventories and forcing before it
can support a scientific claim. It complements reference comparisons and ensemble
assessment; it does not certify the entire physical model.
