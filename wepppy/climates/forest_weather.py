"""Prepare one observed series and verify the standalone climate Forest will read."""

import math
import shutil
import subprocess
from datetime import date

import pyarrow.parquet as pq
import yaml

from wepp_runner.forest_release import digest
from wepppy.forest_inventory import METHOD, PROFILES

from .observed_reconstruction import prepare_daily, prepare_hourly


def generate(directory, inputs, series, choice, executable):
    directory.mkdir()
    source = series["source"]
    raw = pq.read_table(inputs["daily"])
    daily, method, changes = prepare_daily(
        raw, source, deficit_unit=series.get("deficit_unit")
    )
    begin, end = daily["date"][0].as_py(), daily["date"][-1].as_py()
    if begin != date(begin.year, 1, 1) or end != date(end.year, 12, 31):
        raise ValueError("Expected complete Gregorian forcing years")
    profile, version = PROFILES[choice]
    fields = ["date", "precip_mm", "tmin_c", "tmax_c", "source_observed"]
    if source == "Daymet":
        fields.append("vp_pa")
    else:
        fields.extend(["rhmin_pct", "rhmax_pct"])
        if "tdew_c" in daily.column_names:
            fields.append("tdew_c")
    for key in ("solar_langley_day", "wind_velocity_m_s", "wind_direction_deg"):
        if key in daily.column_names:
            fields.append(key)
    observed = {
        "location": "station",
        "parquet": "daily.prn.parquet",
        "source": source,
        "calendar": "masked_gregorian_v1",
        "humidity": method,
        "columns": {k: k for k in fields},
    }
    pq.write_table(daily, directory / observed["parquet"])
    if choice == "hourly":
        offset = series["utc_offset_minutes"]
        hourly = prepare_hourly(daily, pq.read_table(inputs["hourly"]), offset)
        pq.write_table(hourly, directory / "hourly.parquet")
        observed["hourly"] = {
            "parquet": "hourly.parquet",
            "source": "ERA5-Land",
            "timestamp_utc": "timestamp_utc",
            "utc_offset_minutes": offset,
            "air_temperature": {"column": "t2m_k", "unit": "K"},
            "method": METHOD,
        }
    shutil.copyfile(inputs["station"], directory / "station.par")
    simulation = {
        "begin_year": begin.year,
        "years": end.year - begin.year + 1,
        "interpolation": "fourier",
    }
    spec = {
        "cligen_runspec": 1,
        "station": {"par": "station.par"},
        "mode": "observed",
        "generation_profile": profile,
        "simulation": simulation,
        "rng": {"burn": series["burn"]},
        "observed": observed,
        "output": {"cli": "site.cli", "parquet": "site.cli.parquet"},
    }
    (directory / "inp.yaml").write_text(yaml.safe_dump(spec, sort_keys=False))
    subprocess.run(
        [executable, "run", "inp.yaml"],
        cwd=directory,
        check=True,
        env={},
        stdout=subprocess.DEVNULL,
        timeout=600,
    )
    target = directory / "site.cli.parquet"
    out = pq.read_table(target)
    meta = out.schema.metadata or {}
    if (
        meta.get(b"cligen.output_schema") != b"org.openwepp.cligen.cli.parquet"
        or meta.get(b"cligen.output_schema_version") != str(version).encode()
        or ("hourly_air_c" in out.column_names) != (version == 3)
        or len(out) != len(daily)
    ):
        raise ValueError("Wrong generated climate schema or length")
    for i, (original, result) in enumerate(
        zip(daily.to_pylist(), out.to_pylist(), strict=True)
    ):
        if (
            result["generation_profile"] != profile
            or result["humidity_method"] != "melodist_h4_v1"
            or result["source_observed"] != original["source_observed"]
            or date(result["year"], result["month"], result["day_of_month"])
            != original["date"]
            or not 0 < result["rhmin_pct"] <= result["rhmax_pct"] <= 100
        ):
            raise ValueError(f"Invalid generated forcing at row {i}")
        if version == 3:
            air = result["hourly_air_c"]
            if len(air) != 24 or any(not math.isfinite(t) for t in air):
                raise ValueError(f"Incomplete hourly series at row {i}")
    return dict(
        **simulation,
        days=len(out),
        observed=sum(out["source_observed"].to_pylist()),
        profile=profile,
        schema=version,
        input_method=method,
        humidity_method="melodist_h4_v1",
        adjustments=changes,
        climate_sha256=digest(target),
    )


def mapped_daily(forcing, *, deficit_unit=None):
    """Bind the existing centroid or distributed frame before CLIGEN projection.

    Require additional measured fields on the original frame. A dew-point-only
    projection cannot reproduce VP or VPD. Solar, wind and precipitation are
    already prepared upstream, with the exception of the declared MJ binding.
    """
    import pyarrow as pa

    from wepppy.climates.prism.wepp_adapter import MJ_TO_LANGLEYS

    source = {"daymet": "Daymet", "prism800m": "PRISM", "gridmet": "gridMET"}[
        forcing.source
    ]
    fields = dict(forcing.columns)
    if source == "Daymet":
        fields.pop("tdew_c", None)
        fields["vp_pa"] = "vp(Pa)"
    if source == "PRISM":
        fields.update(vpdmin="vpdmin", vpdmax="vpdmax")
    frame = forcing.frame
    values = {"date": pa.array(frame.index.date, type=pa.date32())}
    for key, binding in fields.items():
        if isinstance(binding, dict):
            if key != "solar_langley_day" or binding.get("unit") != "MJ/m2/day":
                raise ValueError("Unsupported source units")
            values[key] = frame[binding["column"]] * MJ_TO_LANGLEYS
        else:
            values[key] = frame[binding]
    if "source_observed" not in values:
        values["source_observed"] = (
            frame["source_observed"]
            if "source_observed" in frame
            else [True] * len(frame)
        )
    raw = pa.table(values)
    # Validate here so acquisition can fail before requesting any hourly blocks.
    prepare_daily(raw, source, deficit_unit=deficit_unit)
    return raw


def stage_series(
    directory,
    frames,
    stations,
    locations,
    *,
    choice,
    seed,
    revision,
    deficit_unit=None,
    era5=None,
):
    """Prepare a private forest-source directory from distinct mapped daily cells.

    The caller owns publication. Reuse the returned records for every hill and
    channel assigned to that series. The daily job needs no donor or credentials.
    """
    import re
    from datetime import datetime, timedelta

    from wepppy.soils.forest_rs.evidence import publish

    from .era5_land import acquire

    if choice not in PROFILES or (choice == "hourly") != (era5 is not None):
        raise ValueError("Hourly reconstruction alone requires a donor request")
    if (
        not frames
        or not revision
        or set(frames) != set(stations)
        or set(frames) != set(locations)
    ):
        raise ValueError("Incomplete weather sources")
    records = {}
    spans = set()
    for name, forcing in frames.items():
        if not re.fullmatch("[a-zA-Z0-9_-]+", name):
            raise ValueError("Invalid climate series name")
        daily = mapped_daily(forcing, deficit_unit=deficit_unit)
        spans.add((daily["date"][0].as_py(), daily["date"][-1].as_py()))
        source = {"daymet": "Daymet", "prism800m": "PRISM", "gridmet": "gridMET"}[
            forcing.source
        ]
        record = {
            "source": source,
            "daily": name + ".daily.parquet",
            "station": name + ".par",
            "burn": seed,
            "revision": revision,
            "location": locations[name],
            "columns": forcing.columns,
        }
        if source == "PRISM":
            record["deficit_unit"] = deficit_unit
        pq.write_table(daily, directory / record["daily"])
        shutil.copyfile(stations[name], directory / record["station"])
        records[name] = record
    if len(spans) != 1:
        raise ValueError("Weather cells must share a time span")
    if era5 is not None:
        first, last = spans.pop()
        offset = era5["utc_offset_minutes"]
        if type(offset) is not int or offset % 60 or not -720 <= offset <= 840:
            raise ValueError("Expected a fixed local standard offset")
        shift = timedelta(minutes=offset)
        start = (datetime.combine(first, datetime.min.time()) - shift).date()
        stop = (datetime.combine(last, datetime.max.time()) - shift).date()
        donors, meta = acquire(
            era5["cache"],
            era5["revision"],
            locations,
            start,
            stop,
            sampling=era5["sampling"],
        )
        publish(directory / "donors.json", meta)
        for name, table in donors.items():
            records[name].update(
                hourly=name + ".hourly.parquet", utc_offset_minutes=offset
            )
            pq.write_table(table, directory / records[name]["hourly"])
    return records
