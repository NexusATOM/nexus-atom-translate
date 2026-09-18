# nexus-atom-science Python API

Public definitions below are generated from the shipped source. See USAGE.md and the README for runnable setup, semantics and limits. Contracts inherit strict extra-field rejection and finite-number validation where declared. Source links include the implementation for details.

## `nexus_atom_science.fields`

Finite, aligned scientific fields with explicit units, coordinates and weights.

### `FieldData`

[Source](../src/nexus_atom_science/fields.py#L15)

```python
class FieldData(Contract):
    units: str = Field(min_length=1)
    shape: tuple[Annotated[int, Field(gt=0)], ...] = Field(min_length=1)
    values: tuple[Number, ...] = Field(min_length=1)
    dimensions: tuple[str, ...] = ()
    coordinates: dict[str, tuple[Number, ...]] = Field(default_factory=dict)
    weights: tuple[Annotated[float, Field(ge=0, allow_inf_nan=False)], ...] | None = None
    def aligned(self): ...
```

### `DatasetArtifact`

[Source](../src/nexus_atom_science/fields.py#L44)

```python
class DatasetArtifact(Contract):
    fields: dict[str, FieldData] = Field(min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)
```

### `ScientificMetric`

[Source](../src/nexus_atom_science/fields.py#L49)

```python
class ScientificMetric(Contract):
    name: str
    value: Number
    units: str
    threshold: Number | None = None
    passed: bool | None = None
```

### `ScientificComparison`

[Source](../src/nexus_atom_science/fields.py#L57)

```python
class ScientificComparison(Contract):
    passed: bool
    metrics: dict[str, ScientificMetric]
    limitations: tuple[str, ...] = ('Configured diagnostics do not establish general scientific validity.',)
```

### `Tolerance`

[Source](../src/nexus_atom_science/fields.py#L65)

```python
class Tolerance(Contract):
    atol: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 0
    rtol: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 0
    bitwise: bool = False
```

### `paired`

[Source](../src/nexus_atom_science/fields.py#L71)

```python
def paired(a, b): ...
```

### `calculate_bias`

[Source](../src/nexus_atom_science/fields.py#L78)

```python
def calculate_bias(reference, candidate) -> float: ...
```

### `calculate_rmse`

[Source](../src/nexus_atom_science/fields.py#L86)

```python
def calculate_rmse(reference, candidate) -> float: ...
```

### `calculate_conservation`

[Source](../src/nexus_atom_science/fields.py#L98)

```python
def calculate_conservation(field: FieldData) -> float: ...
```

### `compare_fields`

[Source](../src/nexus_atom_science/fields.py#L109)

```python
def compare_fields(reference: DatasetArtifact, candidate: DatasetArtifact, tolerance: Tolerance) -> ScientificComparison: ...
```

### `ScientificDiagnostic`

[Source](../src/nexus_atom_science/fields.py#L154)

```python
class ScientificDiagnostic(Contract):
    field: str
    metric: str = Field(pattern='^(rmse|bias|conservation)$')
    maximum_absolute: Annotated[float, Field(ge=0, allow_inf_nan=False)]
```

### `ValidationSuite`

[Source](../src/nexus_atom_science/fields.py#L160)

```python
class ValidationSuite(Contract):
    diagnostics: tuple[ScientificDiagnostic, ...] = Field(min_length=1)
    def evaluate(self, reference: DatasetArtifact, candidate: DatasetArtifact) -> Evaluation: ...
```

## `nexus_atom_science.io`

Optional NetCDF ingestion and plot artifacts; imports are lazy.

### `load_dataset`

[Source](../src/nexus_atom_science/io.py#L10)

```python
def load_dataset(path: Path, *, variables: tuple[str, ...]=()) -> DatasetArtifact: ...
```

### `generate_profiles`

[Source](../src/nexus_atom_science/io.py#L36)

```python
def generate_profiles(field: FieldData, path: Path) -> Artifact: ...
```

### `generate_maps`

[Source](../src/nexus_atom_science/io.py#L53)

```python
def generate_maps(field: FieldData, path: Path) -> Artifact: ...
```

### `generate_diagnostics`

[Source](../src/nexus_atom_science/io.py#L74)

```python
def generate_diagnostics(reference, candidate, suite): ...
```

### `generate_comparison`

[Source](../src/nexus_atom_science/io.py#L78)

Plot aligned 1-D/2-D fields and their difference without geographic inference.

```python
def generate_comparison(reference: FieldData, candidate: FieldData, path: Path, *, title: str='Field comparison') -> Artifact: ...
```

## `nexus_atom_science.statistics`

Small dependency-free distribution, time-series and uncertainty diagnostics.

### `UncertaintyEstimate`

[Source](../src/nexus_atom_science/statistics.py#L13)

```python
class UncertaintyEstimate(Contract):
    estimate: float
    lower: float
    upper: float
    confidence: float = Field(gt=0, lt=1)
    method: str
    samples: int
```

### `compare_distributions`

[Source](../src/nexus_atom_science/statistics.py#L22)

```python
def compare_distributions(reference, candidate) -> dict[str, float]: ...
```

### `compare_timeseries`

[Source](../src/nexus_atom_science/statistics.py#L39)

```python
def compare_timeseries(reference_times, reference, candidate_times, candidate): ...
```

### `bootstrap_mean`

[Source](../src/nexus_atom_science/statistics.py#L50)

```python
def bootstrap_mean(values, *, confidence=0.95, repeats=1000, seed=0): ...
```
