"""Offline R7 input preparation from one daily series and a selected ERA5-Land cell."""

import math
from datetime import datetime, timedelta, timezone

import pyarrow as pa


def _saturation(c):
    if not math.isfinite(c) or c <= -237.3:
        raise ValueError("invalid temperature")
    return 611 * math.exp(17.3 * c / (237.3 + c))


def prepare_daily(table, source, *, deficit_unit=None):
    """Preserve daily forcing and masks and return the generic CLIGEN humidity binding."""
    if source not in ("PRISM", "Daymet", "gridMET"):
        raise ValueError("unsupported daily provider")
    if source == "PRISM" and deficit_unit not in ("Pa", "hPa"):
        raise ValueError("declare PRISM deficit units")
    if not len(table) or not pa.types.is_date32(table.schema.field("date").type):
        raise ValueError("expected a daily date32 series")
    dates = table["date"].to_pylist()
    if any(
        day is None or day != dates[0] + timedelta(days=i)
        for i, day in enumerate(dates)
    ):
        raise ValueError("noncontiguous forcing dates")
    method = "daily_vp_v1" if source == "Daymet" else "melodist_h4_v1"
    low, high, events = [], [], []
    for day in table.to_pylist():

        def value(key):
            v = day.get(key)
            if type(v) not in (int, float) or not math.isfinite(v):
                raise ValueError(f"{day['date']}: invalid {key}")
            return v

        tmin, tmax = value("tmin_c"), value("tmax_c")
        cold, warm = _saturation(tmin), _saturation(tmax)
        if (
            tmin > tmax
            or type(day.get("source_observed")) is not bool
            or value("precip_mm") < 0
        ):
            raise ValueError(f"{day['date']}: invalid daily forcing")
        if source == "Daymet":
            vp = value("vp_pa")
            if vp <= 0:
                raise ValueError("nonpositive Daymet vapor pressure")
            if vp > cold:
                events.append(
                    {"date": str(day["date"]), "reason": "capped", "vp_pa": vp}
                )
            continue
        if source == "gridMET":
            a, b = value("rhmin_pct"), value("rhmax_pct")
            if "tdew_c" in day:
                value("tdew_c")
        else:
            td = value("tdew_c")
            scale = 100 if deficit_unit == "hPa" else 1
            x, y = scale * value("vpdmin"), scale * value("vpdmax")
            if min(x, y) < 0:
                raise ValueError("negative PRISM vapor pressure deficit")
            a, b = 100 * (1 - y / warm), 100 * (1 - x / cold)
            if x > y or not 0 < a <= b <= 100:
                vp = _saturation(td)
                a, b = min(100.0, 100 * vp / warm), min(100.0, 100 * vp / cold)
                events.append(
                    {
                        "date": str(day["date"]),
                        "reason": "reversed" if x > y else "invalid_pair",
                        "vpd_pa": [x, y],
                        "tdew_c": td,
                        "rh_pct": [a, b],
                    }
                )
        if not 0 < a <= b <= 100:
            raise ValueError(f"{day['date']}: invalid RH extrema")
        low.append(a)
        high.append(b)
    if source == "PRISM":
        if {"rhmin_pct", "rhmax_pct"} & set(table.column_names):
            raise ValueError("ambiguous PRISM bindings")
        table = table.append_column("rhmin_pct", pa.array(low)).append_column(
            "rhmax_pct", pa.array(high)
        )
    return table, method, events


def prepare_hourly(daily, donor, utc_offset_minutes):
    """Select UTC hour starts for exact local standard days, without resampling."""
    if (
        type(utc_offset_minutes) is not int
        or utc_offset_minutes % 60
        or not -720 <= utc_offset_minutes <= 840
    ):
        raise ValueError("ERA5-Land needs a fixed whole-hour offset")
    if not len(daily) or donor.schema.field("timestamp_utc").type.tz != "UTC":
        raise ValueError("expected UTC donor and prepared daily dates")
    start = datetime.combine(
        daily["date"][0].as_py(), datetime.min.time(), tzinfo=timezone.utc
    ) - timedelta(minutes=utc_offset_minutes)
    count = 24 * len(daily)
    stamps = donor["timestamp_utc"].to_pylist()
    if not stamps or any(
        t != stamps[0] + timedelta(hours=i) for i, t in enumerate(stamps)
    ):
        raise ValueError("noncontiguous hourly timestamps")
    try:
        first = stamps.index(start)
    except ValueError as e:
        raise ValueError("missing leading UTC padding") from e
    selected = donor.slice(first, count).select(["timestamp_utc", "t2m_k"])
    if len(selected) != count or any(
        t is None or not math.isfinite(t) or t <= 0
        for t in selected["t2m_k"].to_pylist()
    ):
        raise ValueError("incomplete ERA5-Land air series")
    return selected
