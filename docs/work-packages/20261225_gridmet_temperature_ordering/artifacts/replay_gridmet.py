"""Run explicitly with isolated pytest on Forest. All writes use tmp_path."""
from hashlib import sha256
import json
import logging
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

import numpy as np
import pandas as pd

from wepppy.climates.cligen import Cligen, CligenStationsManager
from wepppy.climates.cligen.rust_adapter import RustBuild, build_scope
from wepppy.climates.cligen.rust_release import verify_pair, _CHECKOUT
from wepppy.climates.gridmet import client, temperature
from wepppy.climates.prism.wepp_adapter import read_cli
from wepppy.nodb.core import Climate, climate_build_helpers as helpers
from wepppy.nodb.core.climate_gridmet_multiple_build_service import ClimateGridmetMultipleBuildService
from wepppy.nodb.core.wepp_prep_service import WeppPrepService
from wepppyo3.climate import cli_revision, cli_revision_rust


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def generator(archive, work):
    station_file, = archive.glob("*.par")
    station = CligenStationsManager(version="2015").get_station_fromid(station_file.stem)
    station.parpath = str(station_file)
    return Cligen(station, wd=str(work))


def check(path, dates, day):
    frame = read_cli(path)
    assert frame.index.equals(dates)
    assert (frame.tmax >= frame.tmin).all()
    print(path.name, len(frame), day, frame.loc[day, ["tmax", "tmin"]].tolist(), digest(path))
    return frame


def test_point(tmp_path, monkeypatch):
    for module in (temperature, cli_revision_rust):
        print(module.__file__, digest(Path(module.__file__)))
    project = Path("/wc1/runs/so/soft-boiled-copying")
    archive = project / "climate"
    name = "gridmet_1986-2010.parquet"
    source = pd.read_parquet(archive / name)
    monkeypatch.setattr(helpers, "gridmet_retrieve_historical_timeseries", lambda *a, **kw: source.copy())
    watershed = json.loads((project / "watershed.nodb").read_text())["py/state"]["_centroid"]["py/tuple"]
    helpers.build_observed_gridmet(generator(archive, tmp_path), *watershed, 1986, 2010,
                                   str(tmp_path), "ws.prn", "wepp.cli")
    pd.testing.assert_frame_equal(source, pd.read_parquet(tmp_path / name))
    day = "2010-12-28"
    old, new = [(root / "ws.prn").read_text().splitlines() for root in (archive, tmp_path)]
    assert [i for i, pair in enumerate(zip(old, new, strict=True)) if pair[0] != pair[1]] == [source.index.get_loc(day)]
    frame = check(tmp_path / "wepp.cli", source.index, day)
    assert frame.loc[day, "tmax"] == frame.loc[day, "tmin"] == -0.6
    hills = pd.read_parquet(project / "watershed/hillslopes.parquet")
    hill = hills[hills.wepp_id == 1].iloc[0]
    assert hill.topaz_id == 22
    normals = []
    for location in (watershed, (hill.centroid_lon, hill.centroid_lat)):
        for field in ("ppt", "tmax", "tmin"):
            raw = subprocess.check_output(["gdallocationinfo", "-wgs84", "-valonly",
                                           archive / f"{field}.tif", *map(str, location)])
            normals.append(list(map(float, raw.split())))
    cli_revision(str(tmp_path / "wepp.cli"), str(tmp_path / "_22.cli"), *normals)
    check(tmp_path / "_22.cli", source.index, day)


def interpolate(project, work, top, start, end):
    archive = project / "climate"
    dates = pd.date_range(f"{start}-01-01", f"{end}-12-31")
    service = ClimateGridmetMultipleBuildService()
    raw, x, y = service._load_raw_gridmet_data(
        read_nc=client.read_nc, read_nc_longlat=client.read_nc_longlat,
        measures=service._build_measures(client.GridMetVariable), start_year=start,
        end_year=end, cli_dir=str(archive), ndates=len(dates),
    )
    hills = pd.read_parquet(project / "watershed/hillslopes.parquet")
    hill = hills[hills.topaz_id == top].iloc[0]
    loc = dict(longitude=hill.centroid_lon, latitude=hill.centroid_lat)
    service._interpolate_hillslope_timeseries(
        interpolate_daily_timeseries_for_location=client.interpolate_daily_timeseries_for_location,
        hillslope_locations={top: loc}, dates=dates, longitudes=x, latitudes=y, raw_data=raw,
        interpolation_spec=service._build_interpolation_spec(),
        climate=SimpleNamespace(logger=logging.getLogger(__name__), cli_dir=str(work)),
        start_year=start, end_year=end, ncpu=1,
    )
    name = f"gridmet_observed_{top}_{start}-{end}"
    source = pd.read_parquet(work / f"{name}.parquet")
    original = pd.read_parquet(next(archive.glob(f"gridmet_observed_{top}_*.parquet"))).loc[dates]
    fields = ["tmmx(degc)", "tmmn(degc)"]
    np.testing.assert_allclose(source[fields], original[fields], rtol=0, atol=1e-10)
    assert (source[fields[0]] < source[fields[1]]).sum() == 1
    helpers.build_observed_gridmet_interpolated(
        generator(archive, work), str(top), hill.centroid_lon, hill.centroid_lat,
        start, end, str(work), f"{name}.cli", f"{name}.prn",
    )
    pd.testing.assert_frame_equal(source, pd.read_parquet(work / f"{name}.parquet"))
    return source, name, int(hill.wepp_id)


def test_mapped(tmp_path, monkeypatch):
    monkeypatch.setenv("WEPPPY_NCPU", "1")
    project = Path("/wc1/runs/mi/misty-eyed-divorcee")
    attempt = tmp_path / "attempt"
    attempt.mkdir()
    with build_scope(RustBuild(verify_pair(_CHECKOUT, protected=False), attempt, True, 0)):
        source, name, hill = interpolate(project, tmp_path, 132, 2002, 2002)
    assert hill == 29
    assert not list(tmp_path.glob("*.prn"))
    day = "2002-11-09"
    expected = source.loc[day, ["tmmx(degc)", "tmmn(degc)"]].mean()
    series, = attempt.glob("series-*")
    staged = pd.read_parquet(series / "daily.prn.parquet")
    v2 = pd.read_parquet(series / "weather.cli.parquet")
    print("Mapped midpoint", expected)
    for key, output in (("tmmx(degc)", "tmax_c"), ("tmmn(degc)", "tmin_c")):
        original = source[key].copy()
        original.loc[day] = expected
        np.testing.assert_array_equal(staged[key], original)
        np.testing.assert_array_equal(v2[output], original)
    frame = check(tmp_path / f"{name}.cli", source.index, day)
    assert frame.loc[day, "tmax"] == frame.loc[day, "tmin"] == 5.5


def test_prepared(tmp_path, monkeypatch):
    monkeypatch.setenv("WEPPPY_NCPU", "1")
    project = Path("/wc1/runs/md/mdobre-undimmed-cellulite")
    work = tmp_path / "climate"
    work.mkdir()
    source, name, hill = interpolate(project, work, 11751, 2008, 2024)
    assert hill == 2785
    runs = tmp_path / "wepp/runs"
    runs.mkdir(parents=True)
    output = tmp_path / "wepp/output"
    output.mkdir()
    # Restrict the preparation service to this one archived hillslope.
    state = json.loads((project / "climate.nodb").read_text())["py/state"]
    climate = SimpleNamespace(has_climate=True, climate_mode=11, sub_cli_fns=state["sub_cli_fns"],
                              sub_par_fns=None, cli_fn="wepp.cli")
    climate.sub_summary = lambda top: Climate.sub_summary(climate, top)
    wepp = SimpleNamespace(climate_instance=climate, logger=logging.getLogger(__name__),
                           class_name="Wepp", runs_dir=str(runs), wd=str(tmp_path),
                           watershed_instance=SimpleNamespace(sub_n=1, _subs_summary=["11751"]))
    WeppPrepService().prep_climates(wepp, SimpleNamespace(wepp=lambda top: {11751: hill}[top]))
    prepared = runs / "p2785.cli"
    assert digest(prepared) == digest(work / f"{name}.cli")
    old = read_cli(project / "wepp/runs/p2785.cli")
    day = "2023-08-30"
    frame = check(prepared, source.index, day)
    assert frame.loc[day, "tmax"] == frame.loc[day, "tmin"] == 13.9
    assert old.loc[day, ["tmax", "tmin"]].tolist() == [13.3, 13.9]
    for col in ("tmax", "tmin"):
        np.testing.assert_array_equal(old[col].drop(day), frame[col].drop(day))
    for ext in ("run", "man", "slp", "sol"):
        shutil.copy(project / f"wepp/runs/p2785.{ext}", runs)
    binary = Path("wepp_runner/bin/wepp_260803_hill").resolve()
    result = subprocess.run([binary], cwd=runs, input=(runs / "p2785.run").read_bytes(),
                            capture_output=True, timeout=180, check=True)
    assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in result.stdout
    water = output / "H2785.wat.dat"
    rows = np.array([list(map(float, fields)) for line in water.read_text().splitlines()
                     if len(fields := line.split()) == 25 and fields[0].isdigit()])
    print("Water", rows.shape, digest(water), "WEPP", digest(binary))
    assert rows.shape == (6210, 25) and np.isfinite(rows).all()
    np.testing.assert_array_equal(rows[:, 1], frame.index.dayofyear)
    np.testing.assert_array_equal(rows[:, 2], frame.index.year)
    np.testing.assert_allclose(rows[:, 3], frame.prcp, atol=.011, rtol=0)
