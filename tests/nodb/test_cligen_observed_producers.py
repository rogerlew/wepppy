"""Producer contracts against the pinned Rust executable. No network acquisition."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import logging
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace

import netCDF4
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
import yaml
from metpy.calc import dewpoint_from_relative_humidity
from metpy.units import units

from tests.climates.test_edde_cligen import source as edde_source
from tests.nodb.test_climate_prism_build import prepared
from wepppy.climates.cligen import Cligen, CligenStationsManager
from wepppy.climates.cligen.rust_adapter import RustBuild, build_scope
from wepppy.climates.cligen.rust_release import RELEASE_SHA256, _CHECKOUT, verify_pair
from wepppy.climates.daymet import daymet_singlelocation_client as daymet
from wepppy.climates.edde.cligen import build_climate
from wepppy.climates.gridmet import client as grids, gridmet_singlelocation_client as point
from wepppy.climates.prism.wepp_adapter import read_cli
from wepppy.nodb.core import climate_build_helpers as helpers
from wepppy.nodb.core.climate_gridmet_multiple_build_service import ClimateGridmetMultipleBuildService
from wepppy.nodb.core.climate_prism_build import run_prism800m_build

pytestmark = pytest.mark.integration


@pytest.fixture
def release(tmp_path):
    root = tmp_path / "attempt"
    root.mkdir()
    return RustBuild(verify_pair(_CHECKOUT, protected=False), root, True, 43)


@pytest.fixture
def generator(tmp_path):
    station = CligenStationsManager(version="2015").get_station_fromid("or354811")
    return Cligen(station, wd=str(tmp_path))


def _product(release):
    directory, = release.root.glob("series-*")
    assert json.loads((directory / "status.json").read_text())["state"] == "complete"
    observed = yaml.safe_load((directory / "inp.yaml").read_text())["observed"]
    table = pq.read_table(directory / "weather.cli.parquet")
    assert table.schema.metadata[b"cligen.output_schema_version"] == b"2"
    return directory, observed, table.to_pandas()


def _assert_prn_route(release, path, prn_name, count):
    directory, = release.root.glob("series-*")
    assert (directory / "daily.prn").read_bytes() == (path / prn_name).read_bytes()
    assert not (directory / "weather.cli.parquet").exists()
    raw = read_cli(directory / "weather.cli")
    actual = read_cli(path / "wepp.cli")
    assert len(raw) == count
    pd.testing.assert_frame_equal(actual[["prcp", "tmin", "tmax"]], raw[["prcp", "tmin", "tmax"]])
    return actual


def _daymet_csv():
    header = "year,yday,prcp(mm/day),tmax(degc),tmin(degc),dayl(s),srad(W/m^2),vp(Pa)"
    rows = [
        f"{year},{day},{4.123 + day % 7 if day % 4 == 0 else 0},12.35,4.73,36000,{900 if day == 1 else 100},900"
        for year in (2019, 2020, 2021) for day in range(1, 366)
    ]
    return "\n".join([header, *rows])


@pytest.mark.parametrize("interpolated", [False, True])
@pytest.mark.parametrize("mapped", [True, False])
def test_daymet_mask_wind_and_radiation(tmp_path, monkeypatch, release, generator, interpolated, mapped):
    release = replace(release, mapped=mapped)
    monkeypatch.setattr(daymet, "_download_daymet", lambda url: _daymet_csv())
    with build_scope(release):
        if interpolated:
            data = daymet.retrieve_historical_timeseries(-116, 46, 2019, 2021, mapped=mapped)
            data.to_parquet(tmp_path / "daymet_observed_11_2019-2021.parquet")
            speed = pd.Series(2.34, index=data.index)
            direction = pd.Series(180.7, index=data.index)
            args = (generator, "11", -116, 46, 2019, 2021, str(tmp_path), "wepp.cli", "ws.prn")
            if mapped:
                with pytest.raises(ValueError, match="wind"):
                    helpers.build_observed_daymet_interpolated(*args, speed, direction.iloc[::-1])
            else:
                helpers.df_to_prn(data.copy(), str(tmp_path / "ws.prn"), "prcp(mm/day)", "tmax(degc)", "tmin(degc)")
            result = helpers.build_observed_daymet_interpolated(
                *args, speed, direction, randseed=43, silent_pass_observed_quality_guard=True,
            )
            assert result[0] == "11"
        else:
            helpers.build_observed_daymet(
                generator, -116, 46, 2019, 2021, str(tmp_path), "ws.prn", "wepp.cli",
                gridmet_wind=False, randseed=43, silent_pass_observed_quality_guard=True,
            )
            data = pd.read_parquet(tmp_path / "daymet_2019-2021.parquet")
    proof = pd.read_csv(next(tmp_path.glob("daymet_radiation_toa_normalization_*.csv")))
    if not mapped:
        actual = _assert_prn_route(release, tmp_path, "ws.prn", 1096)
        assert actual.iloc[0].rad == proof.iloc[0].normalized_srad_l_day
        np.testing.assert_allclose(actual.tdew, data["tdew(degc)"], atol=0.051)
        if interpolated:
            assert (actual["w-vl"] == 2.3).all() and (actual["w-dir"] == 181).all()
        return
    directory, observed, weather = _product(release)
    assert (directory / "weather.cli").read_bytes() == (tmp_path / "wepp.cli").read_bytes()
    assert not (tmp_path / "ws.prn").exists()
    assert observed["calendar"] == "masked_gregorian_v1"
    assert observed["humidity"] == "daily_tdew_v1"
    assert len(weather) == 1096 and weather.source_observed.sum() == 1095
    weather.index = pd.to_datetime(dict(year=weather.year, month=weather.month, day=weather.day_of_month))
    assert weather.loc["2020-02-29", "source_observed"]
    assert not weather.loc["2020-12-31", "source_observed"]
    assert data.iloc[0]["srad(l/day)"] > weather.iloc[0].solar_langley_day
    assert proof.iloc[0].normalized_srad_l_day == weather.iloc[0].solar_langley_day
    np.testing.assert_array_equal(weather.precip_mm, data["prcp(mm/day)"])
    assert ("wind_velocity_m_s" in observed["columns"]) == interpolated
    if interpolated:
        assert (weather.wind_velocity_m_s == 2.34).all()
        assert (weather.wind_direction_deg == 180.7).all()


def test_daymet_rejects_duplicated_native_dates_before_padding(monkeypatch):
    payload = _daymet_csv().replace("2020,60,", "2020,61,")
    monkeypatch.setattr(daymet, "_download_daymet", lambda url: payload)
    with pytest.raises(ValueError, match="ordered days"):
        daymet.retrieve_historical_timeseries(-116, 46, 2019, 2021, mapped=True)


@pytest.mark.parametrize("mapped", [False, True])
def test_mx_adjustment_records_eligible_months_factors_and_station_bytes(
    tmp_path, release, generator, monkeypatch, mapped,
):
    dates = pd.date_range("2019-01-01", "2021-12-31")
    data = pd.DataFrame({
        "prcp(mm/day)": 0.0, "tmin(degc)": 4.2, "tmax(degc)": 12.3,
        "srad(l/day)": 90.0, "tdew(degc)": 4.9,
    }, index=dates)
    data.loc[dates.month == 1, "prcp(mm/day)"] = 1.0
    data.loc[dates.month == 2, "prcp(mm/day)"] = 16.0
    data.loc[dates.month == 12, "prcp(mm/day)"] = 6.123
    data.loc["2020-12", "prcp(mm/day)"] = 30.678
    monkeypatch.setattr("wepppy.climates.daymet.retrieve_historical_timeseries", lambda *a, **kw: data)
    with build_scope(replace(release, mapped=mapped)):
        helpers.build_observed_daymet(
            generator, -116, 46, 2019, 2021, str(tmp_path), "ws.prn", "wepp.cli",
            gridmet_wind=False, adjust_mx_pt5=True, randseed=43, silent_pass_observed_quality_guard=True,
        )
    directory, = release.root.glob("series-*")
    adjustment = json.loads((directory / "status.json").read_text())["mx_adjustment"]
    assert adjustment["basis"] == ("mapped_complete_months" if mapped else "prn_quantized")
    assert adjustment["eligible_month_counts"] == [3] * 11 + [2 if mapped else 3]
    assert adjustment["factors"][:11] == [0.5, 2.0] + [None] * 9
    # December at OR354811 has mean rain .51 and transition probabilities
    # .82 (wet following wet) and .33 (wet following dry).
    station_inches = 0.51 * 31 * 0.33 / (1 - 0.82 + 0.33)
    rain_inches = 31 * (6.123 / 25.4 if mapped else (0.24 + 1.21 + 0.24) / 3)
    factor = rain_inches / station_inches
    assert adjustment["factors"][-1] == pytest.approx(factor)
    source = Path(generator.station.parpath).read_bytes()
    prepared = (directory / "station.par").read_bytes()
    assert adjustment["source_station_sha256"] == hashlib.sha256(source).hexdigest()
    assert adjustment["adjusted_station_sha256"] == hashlib.sha256(prepared).hexdigest()
    assert float(prepared.splitlines()[14].split()[-1]) == round(0.46 * factor, 2)


@pytest.mark.parametrize("interpolated", [False, True])
@pytest.mark.parametrize("route", ["mapped", "rust_prn", "fortran_prn"])
def test_gridmet_precision(tmp_path, monkeypatch, generator, release, interpolated, route, caplog):
    mapped = route == "mapped"
    release = None if route == "fortran_prn" else replace(release, mapped=mapped)
    prn = "gridmet_observed_ws_2020-2020.prn" if interpolated else "ws.prn"
    dates = pd.date_range("2020-01-01", "2020-12-31")
    data = pd.DataFrame({
        "pr(mm)": np.where(np.arange(len(dates)) % 5, 0.02, 5.123 + dates.day % 7),
        "tmmn(degc)": 3.729, "tmmx(degc)": 12.89, "srad(Wm-2)": 100.0,
        "rmin(%)": 30.13, "rmax(%)": 86.9, "vs(m/s)": 3.27,
        "th(DegreesClockwisefromnorth)": 122.58,
    }, index=dates)
    # PRN rounding hides the second inversion. The dry third one distinguishes
    # the original Tmin dew point floor from the repaired midpoint.
    extrema = ["tmmx(degc)", "tmmn(degc)"]
    data.loc[dates[1:5], extrema] = [[-0.35, -0.25], [5.46, 5.50], [2., 4.], [6., 6.]]
    data.loc["2020-02-29", ["rmin(%)", "rmax(%)"]] = [85.0, 99.0]
    dew = dewpoint_from_relative_humidity(
        data[["tmmn(degc)", "tmmx(degc)"]].mean(axis=1).to_numpy() * units.degC,
        data[["rmin(%)", "rmax(%)"]].mean(axis=1).to_numpy() * units.percent,
    ).magnitude
    assert dew[0] < 3.729 < dew[59]
    with build_scope(release):
        if interpolated:
            # Exercise the production interpolator on a uniform grid at its center.
            offset = np.arange(-2.0, 3.0)
            grids.interpolate_daily_timeseries_for_location(
                "ws", {"longitude": -116, "latitude": 46}, dates, offset - 116, offset + 46,
                {name: np.tile(values.to_numpy(), (5, 5, 1)) for name, values in data.items()},
                ClimateGridmetMultipleBuildService._build_interpolation_spec(), str(tmp_path), 2020, 2020,
                "parquet" if mapped else "prn parquet",
            )
            helpers.build_observed_gridmet_interpolated(
                generator, "ws", -116, 46, 2020, 2020, str(tmp_path), "wepp.cli", prn,
                randseed=43, silent_pass_observed_quality_guard=True,
            )
        else:
            payload = data.to_dict("list")
            for column in ("tmmn", "tmmx"):
                payload[f"{column}(K)"] = np.asarray(payload.pop(f"{column}(degc)")) + 273.15
            payload["yyyy-mm-dd"] = dates.strftime("%Y-%m-%d").tolist()
            monkeypatch.setattr(point, "_request_point", lambda *args, **kwargs: payload)
            args = (generator, -116, 46, 2020, 2020, str(tmp_path), "ws.prn", "wepp.cli")
            helpers.build_observed_gridmet(*args, randseed=43, silent_pass_observed_quality_guard=True)
    acquired = pd.read_parquet(next(tmp_path.glob("gridmet*.parquet")))
    np.testing.assert_allclose(acquired["tdew(degc)"], dew, rtol=0, atol=1e-12)
    assert caplog.text.count("corrected_days=3") == 1
    np.testing.assert_allclose(acquired[extrema], data[extrema], atol=1e-12, rtol=0)
    humidity = ["rmin(%)", "rmax(%)"]
    np.testing.assert_array_equal(acquired[humidity], data[humidity])
    expected = 100 * (2.06362996638 if interpolated else 2.0645)
    if not mapped:
        if release is None:
            actual = read_cli(tmp_path / "wepp.cli")
        else:
            actual = _assert_prn_route(release, tmp_path, prn, 366)
        np.testing.assert_allclose(actual.tdew, np.maximum(dew, data["tmmn(degc)"]), atol=0.051)
        assert (actual.tmax >= actual.tmin).all()
        assert actual.tmax.iloc[1] == actual.tmin.iloc[1] == -0.6
        assert actual.tmax.iloc[2] == actual.tmin.iloc[2] == 5.6
        assert actual.tdew.iloc[3] == 4.0
        assert (actual.rad == round(expected)).all()
        assert (actual["w-vl"] == 3.3).all() and (actual["w-dir"] == 123).all()
        return
    directory, observed, weather = _product(release)
    assert (directory / "weather.cli").read_bytes() == (tmp_path / "wepp.cli").read_bytes()
    assert not list(tmp_path.glob("*.prn"))
    assert observed["humidity"] == "melodist_h4_v1"
    assert observed["columns"]["precip_mm"] == ("pr(mm)" if interpolated else "pr(mm/day)")
    assert weather.source_observed.all() and len(weather) == 366
    staged = pd.read_parquet(directory / observed["parquet"])
    fields = [*humidity, "tdew(degc)", "tmmn(degc)", "tmmx(degc)"]
    expected_forcing = acquired[fields].copy()
    midpoints = acquired.loc[dates[1:4], extrema].mean(axis=1)
    np.testing.assert_allclose(midpoints, [-0.30, 5.48, 3.0], rtol=0, atol=1e-12)
    for column in extrema:
        expected_forcing.loc[dates[1:4], column] = midpoints
    np.testing.assert_array_equal(staged[fields], expected_forcing)
    np.testing.assert_array_equal(staged[extrema], weather[["tmax_c", "tmin_c"]])
    np.testing.assert_array_equal(weather.rhmin_pct, data["rmin(%)"])
    np.testing.assert_array_equal(weather.rhmax_pct, data["rmax(%)"])
    np.testing.assert_array_equal(weather.tdew_c, acquired["tdew(degc)"])
    np.testing.assert_array_equal(weather.precip_mm, data["pr(mm)"])
    np.testing.assert_allclose(weather.solar_langley_day, expected, rtol=0, atol=1e-10)
    assert read_cli(tmp_path / "wepp.cli").iloc[1].prcp == 0


@pytest.mark.parametrize("days", [np.arange(365), np.roll(np.arange(366), 1)])
def test_gridmet_rejects_partial_or_shifted_netcdf_before_interpolation(tmp_path, days):
    path = tmp_path / "daily.nc"
    with netCDF4.Dataset(path, "w") as dataset:
        dataset.createDimension("day", len(days))
        day = dataset.createVariable("day", "i4", ("day",))
        day.units = "days since 2020-01-01"
        day[:] = days
    with pytest.raises(ValueError, match="complete ordered daily dates"):
        grids.read_nc(str(path), grids.GridMetVariable.Precipitation, expected_year=2020)


def test_gridmet_rejects_misaligned_spatial_coordinates(tmp_path, release):
    with build_scope(release), pytest.raises(ValueError, match="coordinates differ"):
        ClimateGridmetMultipleBuildService()._load_raw_gridmet_data(
            read_nc=lambda path, measure, expected_year: (np.ones((366, 1, 1)), measure, "mm"),
            read_nc_longlat=lambda path: ([1.0] if "rain_" in path else [2.0], [2.0]),
            measures=["rain", "wind"], start_year=2020, end_year=2020, cli_dir=str(tmp_path), ndates=366,
        )


def test_mapped_producer_rejects_unpublished_suffix(tmp_path, generator, monkeypatch, release):
    dates = pd.date_range("2020-01-01", "2020-12-30")
    data = pd.DataFrame({"pr(mm/day)": 0.0}, index=dates)
    monkeypatch.setattr(helpers, "gridmet_retrieve_historical_timeseries", lambda *args, **kwargs: data)
    with build_scope(release), pytest.raises(ValueError, match="complete years"):
        helpers.build_observed_gridmet(generator, -116, 46, 2020, 2020, str(tmp_path), "ws.prn", "wepp.cli")
    assert not (tmp_path / "ws.prn").exists()
    assert not list(release.root.iterdir())


def test_daymet_spawned_workers_use_mapped_policy_and_existing_source_files(tmp_path, release, generator):
    dates = pd.date_range("2019-01-01", "2019-12-31")
    data = pd.DataFrame({
        "prcp(mm/day)": np.where(dates.day % 4, 0, dates.day / 3),
        "tmin(degc)": 4.2, "tmax(degc)": 12.3, "srad(l/day)": 90.0, "tdew(degc)": 4.9,
    }, index=dates)
    for name in ("11", "ws"):
        data.to_parquet(tmp_path / f"daymet_observed_{name}_2019-2019.parquet")
    climate = SimpleNamespace(logger=logging.getLogger(__name__))
    watershed = SimpleNamespace(centroid_hillslope_iter=lambda: [("11", (-116, 46))])
    generator.stage_station_parameter_file()
    with build_scope(release), ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
        futures, sources, outputs, ws = helpers._submit_daymet_futures(
            climate, pool, watershed, generator, -116, 46, 2019, 2019, str(tmp_path), None, None,
            adjust_mx_pt5=False, silent_pass_observed_quality_guard=True, randseed=43,
        )
        assert [future.result(timeout=60)[0] for future in futures] == ["11", "ws"]
    assert (tmp_path / sources["11"]).is_file()
    assert (tmp_path / outputs["11"]).read_bytes() == (tmp_path / ws).read_bytes()
    assert len(list(release.root.glob("series-*/weather.cli.parquet"))) == 2


@pytest.mark.parametrize("mapped", [True, False])
def test_prism_uses_native_cells_and_floors_only_active_dewpoint(prepared, release, mapped):
    climate, data, _ = prepared
    release = replace(release, mode=climate.climate_mode, seed=climate.cligen_seed, mapped=mapped)
    data.iloc[0, data.columns.get_loc("ppt")] = 0.02
    with build_scope(release):
        run_prism800m_build(climate)
    active = Path(climate.cli_dir)
    if not mapped:
        final = _assert_prn_route(release, active, climate.sub_par_fns["1"], 366)
        np.testing.assert_allclose(final.tdew, np.maximum(data.tdmean, final.tmin), atol=0.050001)
        return
    directory, observed, weather = _product(release)
    assert observed["columns"]["solar_langley_day"] == {"column": "soltotal", "unit": "MJ/m2/day"}
    np.testing.assert_array_equal(weather.tdew_c, data.tdmean)
    np.testing.assert_array_equal(weather.precip_mm, data.ppt)
    assert not list(active.glob("*.prn"))
    assert all((active / name).is_file() for name in climate.sub_par_fns.values())
    assert all((active / name).read_bytes() == (active / "wepp.cli").read_bytes()
               for name in climate.sub_cli_fns.values())
    raw = read_cli(directory / "weather.cli")
    final = read_cli(active / "wepp.cli")
    pd.testing.assert_frame_equal(raw.drop(columns="tdew"), final.drop(columns="tdew"))
    assert (raw.tdew < raw.tmin).any()
    np.testing.assert_allclose(final.tdew, np.maximum(data.tdmean, final.tmin), atol=0.050001)
    assert final.iloc[0].prcp == 0


def test_edde_records_executed_rust_hash_on_explicit_prn_route(tmp_path, release):
    station = CligenStationsManager().get_station_fromid("wa458928")
    source, manifests = edde_source()
    source.loc[0, "prday"] = 12.3
    with build_scope(RustBuild(release.executable, release.root, False, 1001)):
        result = build_climate(source, manifests, station, tmp_path / "edde", seed=1001)
    assert result["binary_sha256"] == RELEASE_SHA256
    assert result["days"] == 366
    assert (tmp_path / "edde/daily.prn").read_bytes() == next(release.root.glob("series-*/daily.prn")).read_bytes()


def test_future_maca_only_passes_rain_and_temperatures_through_prn(tmp_path, monkeypatch, generator, release):
    dates = pd.date_range("2030-01-01", "2030-12-31")
    rain = np.where(dates.day % 4, 0, dates.day / 3)
    data = pd.DataFrame({
        "pr(mm)": rain, "tasmax(degc)": 16.85, "tasmin(degc)": 6.85,
        "huss": 0.01, "uas": 2.0, "vas": 1.0,
    }, index=dates)
    monkeypatch.setattr(helpers, "retrieve_maca_timeseries", lambda *args, **kwargs: data)
    with build_scope(replace(release, mapped=False)):
        helpers.build_future(generator, -116, 46, 2030, 2030, str(tmp_path), "ws.prn", "wepp.cli", randseed=43)
    actual = _assert_prn_route(release, tmp_path, "ws.prn", 365)
    np.testing.assert_allclose(actual.prcp, np.round(rain / 0.254) * 0.254, atol=0.051)


def test_edde_release_quality_failure_never_publishes_or_falls_back(tmp_path, release):
    # The pinned v6.0.0 quality validator rejects this series with identical
    # wet amounts due to accumulated rounding. Do not disable quality or retry
    # a rejected series through the legacy executable.
    station = CligenStationsManager().get_station_fromid("wa458928")
    with build_scope(replace(release, mapped=False, seed=1001)):
        with pytest.raises(RuntimeError, match="CLIGEN Rust exited"):
            build_climate(*edde_source(), station, tmp_path / "edde", seed=1001)
    assert not (tmp_path / "edde/wepp.cli").exists()
    status, = release.root.glob("series-*/status.json")
    assert json.loads(status.read_text())["state"] == "failed"
    assert "mean cannot exceed" in (status.parent / "process.log").read_text()
