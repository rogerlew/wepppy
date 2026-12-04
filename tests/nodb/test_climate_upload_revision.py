"""Exercise real monthly rasters, revision writers and serialized weather records."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from wepppy.climates.cligen import ClimateFile
from wepppy.nodb.core import climate_upload_revision as revision

pytestmark = pytest.mark.integration


def make_tiles(paths, precipitation=(10, 40, 60)):
    for path, cells in zip(paths, [precipitation, [10, 8, 5], [4, 2, 1]]):
        bands = np.tile(np.array(cells, dtype="float32"), (12, 1, 1))
        if path.stem == "ppt":
            bands[1] *= 2
            bands[1, 0, -1] = 60
        with rasterio.open(path, "w", driver="GTiff", count=12, width=3, height=1,
                           dtype="float32", crs="EPSG:4326", nodata=-9999,
                           transform=from_origin(-106, 41, .5, 1)) as out:
            out.write(bands)


@pytest.mark.parametrize("breakpoint", [False, True])
@pytest.mark.parametrize("mode,expected", [("watershed_centroid", 15), ("climate_file_location", 60)])
def test_spatial_reference_and_writers(tmp_path, monkeypatch, breakpoint, mode, expected):
    header = (Path(__file__).parents[1] / "wepp_runner/fixtures/hillslope_smoke/runs/p1.cli").read_text().splitlines()[:15]
    if breakpoint:
        header[1] = "1 1 0"
        header[13] = "da mo year nbrkpt tmax tmin rad w-vl w-dir tdew"
    rows = []
    for month in (1, 2):
        if breakpoint:
            rows += [f"1 {month} 2001 3 3 1 100 2 180 0", "0 0", "1 2", "2 10"]
        else:
            rows += [f"1 {month} 2001 10 2 .5 1 3 1 100 2 180 0"]
    src = tmp_path / "uploaded.cli"
    src.write_text("\n".join(header + rows) + "\n")
    cli = ClimateFile(str(src))
    # Real header is in western cell, centroid in middle, hill in eastern.
    watershed = SimpleNamespace(centroid=(-105.25, 40.5),
                                centroid_hillslope_iter=lambda: iter([(11, (-104.75, 40.5))]))
    climate = SimpleNamespace(watershed_instance=watershed, ron_instance=SimpleNamespace(map=None))
    def retrieve(_climate, _map, ppt, low, high):
        make_tiles([Path(ppt), Path(high), Path(low)])
    monkeypatch.setattr(revision.helpers, "_retrieve_prism_revision_tiles", retrieve)
    files, summary = revision.stage_revision(climate, cli, tmp_path, mode)
    output = ClimateFile(str(tmp_path / files["11"]))
    revised = output.as_dataframe()
    np.testing.assert_allclose(revised.prcp, [expected, expected / 2])
    np.testing.assert_allclose(revised.dur, [2, 2])
    if breakpoint:
        points = output.lines[output.data0line + 1:output.data0line + 4]
        np.testing.assert_allclose([list(map(float, line.split())) for line in points],
                                   [[0, 0], [1, expected / 5], [2, expected]])
    report = json.loads((tmp_path / "multiple-scaling-reference.json").read_text())
    assert report["reference_location"] == mode
    assert report["hillslopes"]["11"]["months"][0]["precipitation_ratio"] == expected / 10
    assert "hillslope 11" in summary


def test_strict_raster_sample(tmp_path):
    paths = [tmp_path / name for name in ("ppt.tif", "tmax.tif", "tmin.tif")]
    make_tiles(paths, (-9999, 0, 60))
    for point in ((-105.8, 40.5), (-110, 40.5), (40, -105)):
        with pytest.raises(ValueError):
            revision._sample(paths, point)
    assert revision._sample(paths, (-105.25, 40.5))[0][0] == 0


def test_explicit_zero_breakpoints_remain_finite(tmp_path):
    source = Path(__file__).parents[2] / "wepppy/climates/cligen/tests/data/breakpoint.cli"
    cli = ClimateFile(str(source))
    cli.lines = cli.lines[:cli.data0line] + [
        "1 1 2011 2 3 1 100 2 180 0\n", "0 0\n", "2 0\n",
        "2 1 2011 2 3 1 100 2 180 0\n", "0 0\n", "2 10\n"]
    path = tmp_path / "storm.cli"
    cli.write(str(path))
    out = tmp_path / "revised.cli"
    positive = [10.] * 12
    zero = [0.] * 12
    revision.helpers.revise_with_normals(str(path), True, positive, positive, zero,
                                         zero, positive, zero, str(out))
    result = ClimateFile(str(out))
    revision._validate_breakpoints(result)
    assert result.as_dataframe().prcp.tolist() == [0, 0]
    assert [float(row.split()[1]) for row in result.lines[result.data0line:] if len(row.split()) == 2][-4:] == [0] * 4


def test_exterior_reference_uses_aligned_window_and_variable_revision(tmp_path, monkeypatch):
    from rasterio.warp import transform
    paths = [tmp_path / name for name in ("ppt.tif", "tmax.tif", "tmin.tif")]
    grid = from_origin(500000, 4500000, 30, 30)
    def tile(path, transform_, value):
        with rasterio.open(path, "w", driver="GTiff", count=12, width=3, height=3, dtype="float32",
                           crs="EPSG:32613", transform=transform_) as out:
            out.write(np.full((12, 3, 3), value, dtype="float32"))
    for path in paths:
        tile(path, grid, 1)
    Path(str(paths[0]) + ".meta").write_text('{"wmesque":{"revision":"v1"}}')
    lon, lat = transform("EPSG:32613", "EPSG:4326", [500315], [4499985])
    point = (lon[0], lat[0])
    calls = []
    def fetch(dataset, bbox, path, cellsize, **options):
        calls.append((dataset, options))
        left, bottom, right, top = bbox
        assert (left, bottom, right, top) == (500270, 4499940, 500360, 4500030)
        tile(path, from_origin(left, top, cellsize, cellsize), [10, 8, 2][len(calls) - 1])
    monkeypatch.setattr(revision.helpers, "wmesque_retrieve", fetch)
    climate = SimpleNamespace(wmesque_version=2, wmesque_endpoint="fixture")
    exterior = revision._reference_paths(climate, paths, point)
    assert [v[0] for v in revision._sample(exterior, point)] == [10, 8, 2]
    assert [opts["resample"] for _, opts in calls] == ["bilinear", "cubic", "cubic"]
    assert [opts.get("expected_revision") for _, opts in calls] == ["v1", None, None]


@pytest.mark.parametrize("breakpoint", [False, True])
def test_zero_reference_behavior(tmp_path, monkeypatch, breakpoint):
    source = Path(__file__).parents[1] / "wepp_runner/fixtures/hillslope_smoke/runs/p1.cli"
    cli = ClimateFile(str(source))
    watershed = SimpleNamespace(centroid=(-105.25, 40.5),
                                centroid_hillslope_iter=lambda: iter([(11, (-104.75, 40.5))]))
    climate = SimpleNamespace(watershed_instance=watershed, ron_instance=SimpleNamespace(map=None))

    def retrieve(_climate, _map, ppt, low, high):
        make_tiles([Path(ppt), Path(high), Path(low)], (10, 0, 0))

    monkeypatch.setattr(revision.helpers, "_retrieve_prism_revision_tiles", retrieve)
    if breakpoint:
        cli = ClimateFile(str(Path(__file__).parents[2] / "wepppy/climates/cligen/tests/data/breakpoint.cli"))
        with pytest.raises(ValueError, match="positive reference precipitation"):
            revision.stage_revision(climate, cli, tmp_path, "watershed_centroid")
    else:
        revision.stage_revision(climate, cli, tmp_path, "watershed_centroid")
        report = json.loads((tmp_path / "multiple-scaling-reference.json").read_text())
        january = report["hillslopes"]["11"]["months"][0]
        assert january["reference_floor"] and january["hillslope_floor"]
        assert january["precipitation_ratio"] == 1
