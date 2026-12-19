"""Read-only, generation-bound pollutant projections for the report and maps."""
from __future__ import annotations

from pathlib import Path

import duckdb
from redis.exceptions import RedisError

from wepppy.nodb.core.pollutant_results import current
from wepppy.nodb.redis_prep import RedisPrep, RedisPrepSnapshotError

from wepppy.weppcloud.utils.helpers import get_wd, url_for_run


DAILY = {
    "delivery": "total_kg, dissolved_kg, particulate_kg",
    "concentration": "total_mg_l, dissolved_mg_l",
}
_LOADS = {"total_kg", "dissolved_kg", "particulate_kg"}
_CHANGE = "hillslope_sediment_change_kg"
_MEASURES = {
    "hill": _LOADS | {"surface_kg", "lateral_kg", "baseflow_kg", "yield_kg_ha"},
    "channel": _LOADS | {"hillslope_sediment_end_kg", _CHANGE, "discharge_m3"},
}
_STATS = {"mean": "avg(v)", "p90": "quantile_disc(v, 0.9)", "sd": "stddev_samp(v)",
          "cv": "100 * stddev_samp(v) / nullif(avg(v), 0)"}


def project_root(wd):
    """Omni uses the parent's watershed delineation, including in a contrast."""
    root = Path(wd)
    return root.parents[3] if root.parts[-4:-2] == ("_pups", "omni") else root


def publication(wd):
    """Use the same invalidation as Run Reports, including for bookmarked URLs."""
    from .wepp_bp import _wepp_results_invalidated

    data = current(wd)
    if data is None:
        return None
    # Omni children share inputs. Their basenames do not identify RedisPrep
    # namespaces. The Omni publication validates child-specific dependencies.
    parent = project_root(wd)
    try:
        prep = RedisPrep.tryGetInstance(str(parent))
        if prep is not None:
            # Admission clears completion while retaining upstream timestamps.
            # Only children with no parent history can rely on Omni alone.
            if parent != Path(wd) and all(
                prep.redis.hget(prep.run_id, field) is None for field in (
                    "timestamps:run_wepp_watershed", "timestamps:run_wepp",
                    "timestamps:build_landuse", "timestamps:build_soils", "timestamps:build_climate",
                )
            ):
                return data
            if _wepp_results_invalidated(prep):
                return None
    except (RedisError, RedisPrepSnapshotError, OSError, ValueError):
        return None
    return data


def active(ctx):
    """Never allow a child path to resolve to the parent or a different child."""
    root = Path(ctx.active_root)
    pup = getattr(ctx, "pup_relpath", None)
    if pup:
        if Path(pup).parts[:2] not in (("omni", "scenarios"), ("omni", "contrasts")):
            return None
        if len(Path(pup).parts) != 3 or ".." in Path(pup).parts or root != Path(ctx.run_root) / "_pups" / pup:
            return None
    elif getattr(ctx, "runid", "").split(";;")[-2:-1] in (["omni"], ["omni-contrast"]):
        if root != Path(get_wd(ctx.runid, prefer_active=False, read_only=True)):
            return None
    return publication(root)


def map_targets(ctx, scenarios, contrasts, scope):
    if scope != "baseline":
        return {}
    targets = {}
    for path in ["", *(s["path"] for s in scenarios or []), *(s["path"] for s in contrasts or [])]:
        if path:
            relative = Path(path)
            if (relative.parts[:3] not in (("_pups", "omni", "scenarios"), ("_pups", "omni", "contrasts"))
                    or len(relative.parts) != 4 or ".." in relative.parts):
                continue
            child = Path(ctx.active_root) / relative
            try:
                if child.resolve() != child:
                    continue
            except (RuntimeError, OSError):
                continue
            data = publication(child)
        else:
            data = active(ctx)
        if data:
            target = {"runid": ctx.runid, "config": ctx.config}
            if path:
                if ctx.runid.startswith("batch;;"):
                    kind = "omni" if relative.parts[2] == "scenarios" else "omni-contrast"
                    target["runid"] = f"{ctx.runid};;{kind};;{relative.name}"
                else:
                    target["pup"] = path.removeprefix("_pups/")
            targets[path] = {
                "url": url_for_run("wepp.query_pollutants", **target),
                "report": url_for_run("wepp.report_pollutants", **target),
                "generation": data["generation"], "years": data["years"],
                "constituents": [{"id": row["id"], "name": row["name"]} for row in data["constituents"]],
            }
    return targets


def summary(data):
    # The publisher checked complete, unique calendar coverage, including dry days.
    with duckdb.connect() as db:
        rows = db.execute("""
            SELECT constituent_id, fsum(dissolved_kg), fsum(particulate_kg), fsum(total_kg)
            FROM read_parquet(?) GROUP BY constituent_id
        """, [str(data["tables"]["outlet"])]).fetchall()
    return {key: (water, sediment, total) for key, water, sediment, total in rows}


def daily(data, key, mode):
    with duckdb.connect() as db:
        return db.execute(f"""
            SELECT year, julian, {DAILY[mode]} FROM read_parquet(?)
            WHERE constituent_id = ? ORDER BY year, julian
        """, [str(data["tables"]["outlet"]), key]).fetchall()


def annual(data, key, wd, args):
    """Return one mapped statistic per feature. Only fixed expressions enter SQL."""
    kind, field = args.get("mode"), args.get("measure")
    stat, year = args.get("statistic"), args.get("year")
    if field not in _MEASURES.get(kind, ()) or stat not in _STATS or (field == _CHANGE and stat == "cv"):
        raise ValueError("Invalid measure or statistic")
    years = data["years"]
    if year != "all":
        if year not in {str(y) for y in years} or stat != "mean":
            raise ValueError("Invalid annual period")
        years = [int(year)]
    table = "channels" if kind == "channel" else "hillslopes"
    mapping = project_root(wd) / "watershed" / f"{table}.parquet"
    if mapping.resolve() != mapping:
        raise ValueError("Invalid watershed mapping")
    with duckdb.connect() as db:
        return db.execute(f"""
            WITH annual AS (
                SELECT wepp_id, {field} AS v FROM read_parquet(?)
                WHERE constituent_id = ? AND year IN (SELECT unnest(?))
            )
            SELECT m.topaz_id, m.wepp_id, {_STATS[stat]}
            FROM annual JOIN read_parquet(?) AS m USING (wepp_id)
            GROUP BY m.topaz_id, m.wepp_id HAVING count(v) = ?
        """, [str(data["tables"][kind]), key, years, str(mapping), len(years)]).fetchall()
