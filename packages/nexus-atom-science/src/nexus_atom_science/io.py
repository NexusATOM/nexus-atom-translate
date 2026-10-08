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


def generate_comparison(
    reference: FieldData, candidate: FieldData, path: Path, *, title: str = "Field comparison"
) -> Artifact:
    """Plot aligned 1-D/2-D fields and their difference without geographic inference."""
    import math

    if (reference.units, reference.shape, reference.dimensions, reference.coordinates) != (
        candidate.units,
        candidate.shape,
        candidate.dimensions,
        candidate.coordinates,
    ):
        raise ValueError(
            "Comparison plots require aligned shape, units, dimensions and coordinates"
        )
    if len(reference.shape) not in {1, 2}:
        raise ValueError("Select a one- or two-dimensional field before plotting")
    difference = [b - a for a, b in zip(reference.values, candidate.values, strict=True)]
    if not all(math.isfinite(value) for value in difference):
        raise ValueError("Field difference overflow")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if len(reference.shape) == 1:
        fig, axes = plt.subplots(2, 1, figsize=(7, 6), constrained_layout=True)
        dimension = reference.dimensions[0] if reference.dimensions else "index"
        coordinates = reference.coordinates.get(dimension, tuple(range(len(reference.values))))
        axes[0].plot(coordinates, reference.values, "o-", label="Reference")
        axes[0].plot(coordinates, candidate.values, "x--", label="Candidate")
        axes[0].legend()
        axes[0].set_ylabel(reference.units)
        axes[1].plot(coordinates, difference, "o-")
        axes[1].axhline(0, color="gray", linewidth=0.6)
        axes[1].set_ylabel(f"Candidate - reference ({reference.units})")
        axes[1].set_xlabel(dimension)
    else:
        fig, axes = plt.subplots(1, 3, figsize=(12, 4), constrained_layout=True)
        rows, cols = reference.shape
        vmin = min(min(reference.values), min(candidate.values))
        vmax = max(max(reference.values), max(candidate.values))
        extent = max(abs(value) for value in difference) or 1
        for axis, values, label, limits in zip(
            axes,
            (reference.values, candidate.values, difference),
            ("Reference", "Candidate", "Candidate - reference"),
            ((vmin, vmax), (vmin, vmax), (-extent, extent)),
            strict=True,
        ):
            data = [values[row * cols : (row + 1) * cols] for row in range(rows)]
            im = axis.imshow(
                data,
                origin="lower",
                vmin=limits[0],
                vmax=limits[1],
                cmap="coolwarm" if label.startswith("Candidate -") else "viridis",
            )
            from matplotlib.ticker import MaxNLocator

            axis.xaxis.set_major_locator(MaxNLocator(integer=True))
            axis.yaxis.set_major_locator(MaxNLocator(integer=True))
            axis.set_title(label)
            axis.set_xlabel("column index")
            axis.set_ylabel("row index")
            fig.colorbar(im, ax=axis, label=reference.units)
        title += " (grid indices; no geographic projection)"
    fig.suptitle(title)
    try:
        fig.savefig(path, dpi=140)
    finally:
        plt.close(fig)
    return Artifact.capture(path, path.parent, kind="plot")
