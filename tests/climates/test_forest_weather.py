"""Prepared data and the serial, resumable donor boundary."""

import json
from datetime import date, datetime, timedelta

import pandas as pd
import pytest

from wepppy.climates.era5_land import acquire, stencil
from wepppy.climates.forest_weather import mapped_daily
from wepppy.nodb.core.climate_build_helpers import _MappedForcing

pytestmark = pytest.mark.unit


def test_mapped_sources():
    frame = pd.DataFrame(
        {
            "tn": [-1.0],
            "tx": [5.0],
            "rain": [7.25],
            "td": [-3.0],
            "rad": [2.0],
            "vpdmin": [0.5],
            "vpdmax": [3.0],
            "rhlo": [50.0],
            "rhhi": [90.0],
            "source_observed": [False],
        },
        index=pd.to_datetime(["2020-02-29"]),
    )
    fields = {"tmin_c": "tn", "tmax_c": "tx", "precip_mm": "rain", "tdew_c": "td"}
    daymet = _MappedForcing(frame, "daymet", fields, "daily_tdew_v1")
    with pytest.raises(KeyError):
        mapped_daily(daymet)
    frame["vp(Pa)"] = 450.0
    out = mapped_daily(daymet)
    assert out["vp_pa"][0].as_py() == 450 and "tdew_c" not in out.column_names
    grid = _MappedForcing(
        frame,
        "gridmet",
        dict(fields, rhmin_pct="rhlo", rhmax_pct="rhhi"),
        "melodist_h4_v1",
    )
    assert mapped_daily(grid)["rhmin_pct"][0].as_py() == 50
    prism = _MappedForcing(
        frame,
        "prism800m",
        dict(fields, solar_langley_day={"column": "rad", "unit": "MJ/m2/day"}),
        "daily_tdew_v1",
    )
    with pytest.raises(ValueError):
        mapped_daily(prism)
    out = mapped_daily(prism, deficit_unit="hPa")
    assert out["solar_langley_day"][0].as_py() == pytest.approx(2e6 / 41840)
    assert out["precip_mm"][0].as_py() == 7.25 and not out["source_observed"][0].as_py()


def test_era_blocks(tmp_path):
    def fetch(params):
        start = datetime.fromisoformat(params["start_date"])
        assert params["end_date"] == params["start_date"]
        times = [
            (start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(24)
        ]
        cells = zip(
            params["latitude"].split(","),
            params["longitude"].split(","),
            params["elevation"].split(","),
            strict=True,
        )
        return json.dumps(
            [
                {
                    "latitude": float(y),
                    "longitude": float(x),
                    "utc_offset_seconds": 0,
                    "hourly_units": {"temperature_2m": "°C"},
                    "hourly": {"time": times, "temperature_2m": [float(y)] * 24},
                }
                for y, x, z in cells
                if z == "nan"
            ]
        ).encode()

    args = (
        tmp_path,
        "fixed",
        {"A": (38.85, -119.95), "B": (38.85, -119.95)},
        date(2019, 12, 31),
        date(2020, 1, 1),
    )
    data, stats = acquire(*args, sampling="bilinear", fetch=fetch)
    assert stats["requests"] == 4 and data["A"].equals(data["B"])
    assert data["A"]["t2m_k"].to_pylist() == pytest.approx([312.0] * 48)
    warm, replay = acquire(
        *args, sampling="bilinear", fetch=lambda _: pytest.fail("cache miss")
    )
    assert replay["requests"] == 0 and warm["B"].equals(data["A"])
    assert stencil(38.9, -120.0, "bilinear") == stencil(38.9, -120.0, "nearest")
    damaged = next(tmp_path.glob("*.json"))
    damaged.write_text(json.dumps({"key": "bad", "body": "{}"}))
    with pytest.raises(ValueError, match="Stale"):
        acquire(*args, sampling="bilinear", fetch=fetch)


def test_stage_series(tmp_path, monkeypatch):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from wepppy.climates import era5_land
    from wepppy.climates.forest_weather import stage_series
    from wepppy.climates.observed_reconstruction import prepare_hourly

    idx = pd.date_range("2020-01-01", "2020-12-31")
    frame = pd.DataFrame(
        {
            "tmin_c": -1.0,
            "tmax_c": 4.0,
            "precip_mm": 1.25,
            "rhmin_pct": 50.0,
            "rhmax_pct": 90.0,
        },
        index=idx,
    )
    mapped = _MappedForcing(
        frame, "gridmet", {k: k for k in frame.columns}, "melodist_h4_v1"
    )
    station = tmp_path / "station.par"
    station.write_text("source")

    def request(cache, revision, locations, start, stop, *, sampling):
        assert start == date(2020, 1, 1) and stop == date(2021, 1, 1)
        clock = pd.date_range(start, periods=367 * 24, tz="UTC", freq="h")
        return {
            "x": pa.table({"timestamp_utc": clock, "t2m_k": [273.15] * len(clock)})
        }, {"revision": revision}

    monkeypatch.setattr(era5_land, "acquire", request)
    paths = []
    for choice in ("daily", "hourly"):
        folder = tmp_path / choice
        folder.mkdir()
        donor = {
            "cache": tmp_path,
            "revision": "test",
            "sampling": "nearest",
            "utc_offset_minutes": -480,
        }
        records = stage_series(
            folder,
            {"x": mapped},
            {"x": station},
            {"x": [38.9, -120.0]},
            choice=choice,
            seed=17,
            revision="daily-test",
            era5=donor if choice == "hourly" else None,
        )
        paths.append(folder / records["x"]["daily"])
    assert paths[0].read_bytes() == paths[1].read_bytes()
    air = prepare_hourly(
        pq.read_table(paths[1]), pq.read_table(folder / records["x"]["hourly"]), -480
    )
    assert len(air) == 8784
