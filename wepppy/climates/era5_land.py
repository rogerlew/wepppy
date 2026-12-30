"""Acquire pinned ERA5-Land cell blocks for the offline observed builder.

Batch one tile at a time. Retain each raw response and verify its request and
checksum on resume. Sampling weights are fixed across the entire series.
"""

import json
import math
import time
from datetime import UTC, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pyarrow as pa

from wepppy.soils.forest_rs.evidence import digest, publish

URL = "https://archive-api.open-meteo.com/v1/archive"


def _fetch(params):
    with urlopen(URL + "?" + urlencode(params), timeout=120) as response:
        return response.read()


def stencil(lat, lon, sampling):
    """Native 0.1 degree donor grid. The supported project domain is CONUS."""
    if not (-90 < lat < 90 and -180 < lon < 180):
        raise ValueError("Invalid donor target")

    def axis(x):
        lo = math.floor(10 * x)
        a = 10 * x - lo
        if sampling == "nearest":
            return [(lo + int(a >= 0.5), 1.0)]
        if sampling != "bilinear":
            raise ValueError("Unknown donor sampling")
        return [(lo, 1 - a), (lo + 1, a)]

    return {(i, j): a * b for i, a in axis(lat) for j, b in axis(lon) if a * b}


def _decode(body, cells, hours):
    data = json.loads(body)
    if isinstance(data, dict):
        data = [data]
    result = {}
    expected = [t.strftime("%Y-%m-%dT%H:%M") for t in hours]
    for cell, row in zip(cells, data, strict=True):
        xy = row["latitude"], row["longitude"]
        if (
            tuple(round(10 * x) for x in xy) != cell
            or row["utc_offset_seconds"] != 0
            or row["hourly_units"]["temperature_2m"] != "°C"
            or row["hourly"]["time"] != expected
        ):
            raise ValueError("ERA5-Land donor, unit or UTC clock mismatch")
        values = row["hourly"]["temperature_2m"]
        if len(values) != len(hours) or any(
            type(v) not in (int, float) or not math.isfinite(v) for v in values
        ):
            raise ValueError("Incomplete ERA5-Land cell")
        result[cell] = values
    return result


def acquire(cache, revision, points, start, stop, *, sampling, fetch=_fetch):
    """Inclusive UTC dates already padded for the project's standard offsets."""
    if not revision or not points or stop < start:
        raise ValueError("Need donor revision, target points and a UTC date span")
    clock = time.monotonic()
    stencils = {name: stencil(*xy, sampling) for name, xy in points.items()}
    tiles = {}
    for i, j in sorted(set().union(*stencils.values())):
        # One degree tiles, split into up to ten nearby cells per request.
        tiles.setdefault((i, j // 10), []).append((i, j))
    blocks = []
    times = []
    values = {cell: [] for cells in tiles.values() for cell in cells}
    requests = transferred = 0
    cursor = start
    while cursor <= stop:
        end = min(stop, cursor.replace(month=12, day=31))
        hours = [
            datetime.combine(cursor, datetime.min.time(), tzinfo=UTC)
            + timedelta(hours=i)
            for i in range(24 * ((end - cursor).days + 1))
        ]
        times.extend(hours)
        for cells in tiles.values():
            params = {
                "latitude": ",".join(str(i / 10) for i, j in cells),
                "longitude": ",".join(str(j / 10) for i, j in cells),
                "start_date": str(cursor),
                "end_date": str(end),
                "hourly": "temperature_2m",
                "models": "era5_land",
                "timezone": "GMT",
                "elevation": ",".join(["nan"] * len(cells)),
                "cell_selection": "nearest",
            }
            key = digest([URL, revision, params])
            path = Path(cache) / (key + ".json")
            if path.exists():
                record = json.loads(path.read_bytes())
                raw = record["body"].encode()
                if record["key"] != key or sha256(raw).hexdigest() != record["sha256"]:
                    raise ValueError("Stale ERA5-Land block")
            else:
                raw = fetch(params)
                requests += 1
                transferred += len(raw)
            result = _decode(raw, cells, hours)
            checksum = sha256(raw).hexdigest()
            if not path.exists():
                publish(path, {"key": key, "body": raw.decode(), "sha256": checksum})
            blocks.append(
                {"params": params, "key": key, "sha256": checksum, "bytes": len(raw)}
            )
            for cell in cells:
                values[cell].extend(result[cell])
        cursor = end + timedelta(days=1)
    series = {}
    locations = {}
    for name, weights in stencils.items():
        air = [
            273.15 + math.fsum(w * values[c][t] for c, w in weights.items())
            for t in range(len(times))
        ]
        series[name] = pa.table(
            {
                "timestamp_utc": pa.array(times, type=pa.timestamp("us", tz="UTC")),
                "t2m_k": air,
            }
        )
        locations[name] = {
            "target": points[name],
            "cells": [[i / 10, j / 10, w] for (i, j), w in weights.items()],
        }
    return series, {
        "provider": URL,
        "revision": revision,
        "product": "era5_land",
        "unit": "°C",
        "elevation": "native",
        "locations": locations,
        "sampling": sampling,
        "blocks": blocks,
        "requests": requests,
        "transferred": transferred,
        "seconds": time.monotonic() - clock,
    }
