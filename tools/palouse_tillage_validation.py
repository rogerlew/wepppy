"""Queue a matched Palouse case in a private, disposable WEPPcloud instance."""

import argparse
import itertools
import json
import shutil
import sqlite3
from pathlib import Path

from redis import Redis
from rq import Queue

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.core import Climate, Landuse, Ron, Soils, Wepp
from wepppy.nodb.core.soils import SoilsMode
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot
from wepppy.rq.wepp_rq import run_wepp_rq


STATIONS = ("454338", "456789", "106152")
MAP_UNITS = (68497, 68563, 68483, 2487278)
TREATMENTS = ("203", "82", "201")


def submit_case(runid, donor, soil_cache, revision, station, map_unit, treatment):
    """Seed delineation and cover only. Production builds climate, soils and WEPP."""
    root = Path("/wc1/runs")
    if not (root / ".private-palouse-validation").is_file():
        raise RuntimeError("A private validation run-root mount is required.")
    connection = Redis(**redis_connection_kwargs(RedisDB.RQ))
    if connection.get("palouse-validation:instance") != (root / ".private-palouse-validation").read_bytes():
        raise RuntimeError("Validation run root and queue must belong to the same instance.")
    wd = root / runid[:2] / runid
    wd.mkdir(parents=True, exist_ok=False)
    candidate = resolve_preset_snapshot("palouse-agriculture", {}, source_revision=revision)
    cfg, _ = materialize_preset_snapshot(wd, candidate)
    project = Ron(str(wd), cfg.name)
    project.set_map_object(Ron.load_detached(str(donor)).map)
    for name in ("dem", "watershed", "landuse"):
        shutil.copytree(donor / name, wd / name, dirs_exist_ok=True)
    for name in ("watershed.nodb", "landuse.nodb"):
        shutil.copyfile(donor / name, wd / name)

    from wepppy.nodb.base import clear_nodb_file_cache
    clear_nodb_file_cache(runid)
    climate = Climate.getInstance(str(wd))
    climate.parse_inputs(dict(climate_mode=0, climate_spatialmode=0, climatestation_mode=0,
                             input_years=30, cligen_seed=26109))
    climate.climatestation = station
    climate.build()
    soils = Soils.getInstance(str(wd))
    with sqlite3.connect(soil_cache.resolve().as_uri() + "?mode=ro", uri=True) as db:
        binding = json.loads(db.execute("SELECT binding FROM soil_data_source WHERE singleton=1").fetchone()[0])
        soils.configure_soil_data_source(**binding["identity"])
        Path(soils.soils_dir).mkdir(exist_ok=True)
        with sqlite3.connect(soils.ssurgo_cache_db_path) as destination:
            db.backup(destination)
    soils.mode = SoilsMode.Single
    soils.single_selection = map_unit
    soils.build()
    landuse = Landuse.getInstance(str(wd))
    landuse.modify(["22"], treatment)
    wepp = Wepp.getInstance(str(wd))
    wepp.delete_after_interchange = False
    job = Queue(connection=connection).enqueue(run_wepp_rq, runid, job_timeout=3600, result_ttl=86400)
    selection = dict(runid=runid, revision=revision, station=station, map_unit=map_unit,
                     treatment=treatment, job=job.id, binary=wepp.wepp_bin)
    (wd / "validation-selection.json").write_text(json.dumps(selection, indent=2) + "\n")
    return selection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runid", required=True)
    parser.add_argument("--donor", type=Path, required=True)
    parser.add_argument("--soil-cache", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--matrix", action="store_true", help="Submit every case with --runid as a prefix")
    parser.add_argument("--station", choices=STATIONS)
    parser.add_argument("--map-unit", type=int, choices=MAP_UNITS)
    parser.add_argument("--treatment", choices=TREATMENTS)
    args = parser.parse_args()
    if not args.runid.isascii() or not args.runid.replace("-", "").isalnum() or len(args.runid) < 2:
        parser.error("Supply an alphanumeric run ID with optional hyphens.")
    single = (args.station, args.map_unit, args.treatment)
    if args.matrix and any(single) or not args.matrix and not all(single):
        parser.error("Choose either --matrix or one station, map unit and treatment.")
    cases = itertools.product(STATIONS, MAP_UNITS, TREATMENTS) if args.matrix else [single]
    for station, soil, treatment in cases:
        runid = f"{args.runid}-{station}-{soil}-{treatment}" if args.matrix else args.runid
        print(json.dumps(submit_case(runid, args.donor, args.soil_cache, args.revision,
                                     station, soil, treatment)), flush=True)


if __name__ == "__main__":
    main()
