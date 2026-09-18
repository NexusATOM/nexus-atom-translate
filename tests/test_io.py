import pytest

from nexus_atom_science import FieldData, generate_maps, generate_profiles, load_dataset


def test_netcdf_and_plot_artifacts(tmp_path, monkeypatch):
    xr = pytest.importorskip("xarray")
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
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
