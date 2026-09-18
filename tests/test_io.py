import pytest

from nexus_atom_science import FieldData, generate_maps, generate_profiles, load_dataset


def test_netcdf_and_plot_artifacts(tmp_path, monkeypatch):
    xr = pytest.importorskip("xarray")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    pytest.importorskip("matplotlib")
    path = tmp_path / "data.nc"
    xr.Dataset(
        {"temperature": (("x",), [1.0, 2.0], {"units": "K"})}, coords={"x": [0.0, 1.0]}
    ).to_netcdf(path)
    data = load_dataset(path)
    assert data.fields["temperature"].coordinates == {"x": (0.0, 1.0)}
    assert generate_profiles(data.fields["temperature"], tmp_path / "profile.png").verify(tmp_path)
    assert generate_maps(
        FieldData(units="K", shape=(2, 2), values=(1, 2, 3, 4)), tmp_path / "map.png"
    ).verify(tmp_path)


def test_comparison_plots_and_alignment(tmp_path, monkeypatch):
    from nexus_atom_science import generate_comparison

    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    pytest.importorskip("matplotlib")
    a = FieldData(
        units="K",
        shape=(3,),
        dimensions=("level",),
        coordinates={"level": (100, 500, 1000)},
        values=(1, 2, 3),
    )
    b = a.model_copy(update={"values": (1, 2.2, 3)})
    assert generate_comparison(a, b, tmp_path / "comparison.png").verify(tmp_path)
    map_a = FieldData(units="K", shape=(2, 2), values=(1, 2, 3, 4))
    map_b = map_a.model_copy(update={"values": (1, 2, 3.2, 4)})
    assert generate_comparison(map_a, map_b, tmp_path / "comparison-map.png").verify(tmp_path)
    with pytest.raises(ValueError, match="aligned"):
        generate_comparison(a, b.model_copy(update={"units": "Pa"}), tmp_path / "bad.png")
    assert not (tmp_path / "bad.png").exists()
