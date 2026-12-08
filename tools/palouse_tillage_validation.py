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
from wepppy.nodb.base import clear_nodb_file_cache
from wepppy.nodb.core import Climate, Landuse, Ron, Soils, Wepp
from wepppy.nodb.core.soils import SoilsMode
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot
from wepppy.rq.wepp_rq import run_wepp_rq


STATIONS = ("454338", "456789", "106152")
MAP_UNITS = (68497, 68563, 68483, 2487278)
TREATMENTS = ("203", "82", "201")
# Within each row, no-till, mulch and conventional each have Reference and Reduced N.
FALLOW_TREATMENTS = {
    2: (("231", "232"), ("241", "242"), ("243", "244")),
    3: (("233", "234"), ("245", "246"), ("247", "248")),
    5: (("235", "236"), ("249", "250"), ("251", "252")),
}
FALLOW_PAIRS = tuple(pair for treatments in FALLOW_TREATMENTS.values() for pair in treatments)
FREQUENCY_PAIRS = (("222", "221"), *FALLOW_PAIRS)
FALLOW_KEYS = tuple(itertools.chain.from_iterable(FALLOW_PAIRS))



def create_study_project(runid, donor, revision):
    """Create a private snapshot with the donor geometry and fresh controllers."""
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
    for name in ("dem", "watershed"):
        shutil.copytree(donor / name, wd / name, dirs_exist_ok=True)
    shutil.copyfile(donor / "watershed.nodb", wd / "watershed.nodb")
    clear_nodb_file_cache(runid)
    return wd, Queue(connection=connection)


def prepare_case_forcing(wd, soil_cache, station, map_unit, years=30):
    """Build the study climate and SSURGO soil through the normal project controllers."""
    climate = Climate.getInstance(str(wd))
    climate.parse_inputs(dict(climate_mode=0, climate_spatialmode=0, climatestation_mode=0,
                             input_years=years, cligen_seed=26109))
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


def submit_case(runid, donor, soil_cache, revision, station, map_unit, treatment):
    """Replicate the fixed tillage validation footprint and queue a production run."""
    wd, queue = create_study_project(runid, donor, revision)
    shutil.copytree(donor / "landuse", wd / "landuse", dirs_exist_ok=True)
    shutil.copyfile(donor / "landuse.nodb", wd / "landuse.nodb")
    clear_nodb_file_cache(runid)
    prepare_case_forcing(wd, soil_cache, station, map_unit)
    landuse = Landuse.getInstance(str(wd))
    landuse.modify(["22"], treatment)
    wepp = Wepp.getInstance(str(wd))
    wepp.delete_after_interchange = False
    job = queue.enqueue(run_wepp_rq, runid, job_timeout=3600, result_ttl=86400)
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
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--matrix", action="store_true", help="Submit the regional tillage matrix")
    group.add_argument("--fallow-tillage-matrix", action="store_true",
                       help="Submit all 216 regional fallow/tillage/fertilizer cases")
    group.add_argument("--frequency-matrix", action="store_true", help="Submit the 20 Pullman rotation cases")
    parser.add_argument("--station", choices=STATIONS)
    parser.add_argument("--map-unit", type=int, choices=MAP_UNITS)
    parser.add_argument("--treatment", choices=TREATMENTS + tuple(itertools.chain.from_iterable(FREQUENCY_PAIRS)))
    args = parser.parse_args()
    if not args.runid.isascii() or not args.runid.replace("-", "").isalnum() or len(args.runid) < 2:
        parser.error("Supply an alphanumeric run ID with optional hyphens.")
    single = (args.station, args.map_unit, args.treatment)
    matrix = args.matrix or args.frequency_matrix or args.fallow_tillage_matrix
    if (matrix and any(single)) or (not matrix and not all(single)):
        parser.error("Choose either a matrix or one station, map unit and treatment.")
    if args.matrix:
        cases = itertools.product(STATIONS, MAP_UNITS, TREATMENTS)
    elif args.fallow_tillage_matrix:
        cases = itertools.product(STATIONS, MAP_UNITS, FALLOW_KEYS)
    elif args.frequency_matrix:
        cases = itertools.product(("456789",), (68563,), itertools.chain.from_iterable(FREQUENCY_PAIRS))
    else:
        cases = [single]
    for station, soil, treatment in cases:
        runid = f"{args.runid}-{station}-{soil}-{treatment}" if matrix else args.runid
        print(json.dumps(submit_case(runid, args.donor, args.soil_cache, args.revision,
                                     station, soil, treatment)), flush=True)


if __name__ == "__main__":
    main()
