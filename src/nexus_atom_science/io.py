"""Optional NetCDF ingestion and plot artifacts; imports are lazy."""

from pathlib import Path

from nexus_atom_core import Artifact

from .fields import DatasetArtifact, FieldData


def load_dataset(path: Path, *, variables: tuple[str, ...] = ()) -> DatasetArtifact:
    if path.suffix == ".json":
        return DatasetArtifact.model_validate_json(path.read_text())
    import xarray as xr

    with xr.open_dataset(path) as dataset:
        names = variables or tuple(dataset.data_vars)
        fields = {}
        for name in names:
            data = dataset[name]
            if not data.attrs.get("units"):
                raise ValueError(f"Missing units: {name}")
            fields[name] = FieldData(
                units=data.attrs["units"],
                shape=data.shape,
                dimensions=data.dims,
                values=tuple(data.values.flatten().tolist()),
                coordinates={
                    d: tuple(dataset[d].values.tolist()) for d in data.dims if d in dataset.coords
                },
            )
        return DatasetArtifact(
            fields=fields, metadata={k: str(v) for k, v in dataset.attrs.items()}
        )


def generate_profiles(field: FieldData, path: Path) -> Artifact:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if len(field.shape) != 1:
        raise ValueError("Profile plotting requires a one-dimensional field")
    fig, ax = plt.subplots()
    ax.plot(field.values)
    ax.set_ylabel(field.units)
    ax.set_xlabel(field.dimensions[0] if field.dimensions else "index")
    fig.savefig(path)
    plt.close(fig)
    return Artifact.capture(path, path.parent, kind="plot")


def generate_maps(field: FieldData, path: Path) -> Artifact:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if len(field.shape) != 2:
        raise ValueError("Map plotting requires a two-dimensional field")
    rows, cols = field.shape
    fig, ax = plt.subplots()
    im = ax.imshow([field.values[r * cols : (r + 1) * cols] for r in range(rows)], origin="lower")
    fig.colorbar(im, label=field.units)
    ax.set_title("Model grid indices; no geographic projection implied")
    fig.savefig(path)
    plt.close(fig)
    return Artifact.capture(path, path.parent, kind="plot")


PlotArtifact = Artifact


def generate_diagnostics(reference, candidate, suite):
    return suite.evaluate(reference, candidate)
