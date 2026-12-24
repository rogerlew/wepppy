"""Read-only map and report data for the active watershed."""

from collections import Counter
import json
import logging
import math
from statistics import mean, median

from flask import jsonify, send_file
import pyarrow.parquet as pq

from wepppy.nodb.base import NoDbAlreadyLockedError
from wepppy.nodb.core import Ron, Watershed
from wepppy.runtime_paths.parquet_sidecars import pick_existing_parquet_path

logger = logging.getLogger(__name__)


def map_geojson(path: str, *, wd: str, runid: str, stream: bool = False):
    """Only a missing vector itself can signal delayed visibility to the map."""
    try:
        if stream:
            return send_file(path, mimetype="application/json")
        with open(path, encoding="utf-8") as source:
            data = json.load(source)
    except FileNotFoundError:
        response = jsonify(error={
            "code": "delineation_map_unavailable",
            "message": "The delineation map file is unavailable. Reload the page to check again.",
        })
        response.status_code = 404
        response.cache_control.no_store = True
        return response

    name = Ron.getInstance(wd).name
    data["name"] = name if name.strip() else runid
    return jsonify(data)


def _hillslopes(wd: str, watershed: Watershed):
    path = pick_existing_parquet_path(wd, "watershed/hillslopes.parquet")
    if path is not None:
        with pq.ParquetFile(path) as source:
            return source.read(columns=["topaz_id", "length", "slope_scalar"]).to_pylist()
    # Older projects store summaries in watershed.nodb.
    return [dict(row, topaz_id=hill) for hill, row in watershed.subs_summary.items()]


def _measurements(rows, key):
    values = [row.get(key) for row in rows]
    if all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in values):
        return values
    return None


def _distribution(counts):
    total = sum(counts.values())
    return [(key, count, f"{100 * count / total:.1f}%") for key, count in sorted(counts.items())]


def hillslope_statistics(wd: str, watershed: Watershed) -> dict | None:
    """A missing or incomplete optional metric must not suppress the run summary."""
    try:
        rows = _hillslopes(wd, watershed)
        if not rows:
            return None
        lengths = _measurements(rows, "length")
        slopes = _measurements(rows, "slope_scalar")
        result = {}
        if lengths:
            result["lengths"] = (mean(lengths), median(lengths), sum(x > 300 for x in lengths))
        if slopes:
            result["slopes"] = _distribution(Counter(math.floor(x * 10) for x in slopes))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError):
        logger.warning("Cannot read hillslope statistics for %s", wd, exc_info=True)
        return None

    try:
        if watershed.multi_ofe:
            segments = watershed.mofe_nsegments or {}
            counts = [segments.get(str(row["topaz_id"])) for row in rows]
            if all(type(n) is int and n > 0 for n in counts):
                result["ofes"] = _distribution(Counter(counts))
            else:
                result["ofes"] = None
    except (OSError, ValueError, TypeError, AttributeError, KeyError, NoDbAlreadyLockedError):
        logger.warning("Cannot read hillslope segment counts for %s", wd, exc_info=True)
        result["ofes"] = None
    return result if any(result.values()) else None
