"""Run in the disposable WEPPpy CI service only. See the adjacent qualification record."""
import runpy
import shutil
import tempfile
import uuid
from pathlib import Path

import redis
import rq
from rq.job import Job

from wepp_runner import wepp_binary_capabilities as caps
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.core import Climate, Landuse, Ron, Watershed, Wepp, forest
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot
from wepppy.rq import wepp_rq as tasks
from wepppy.rq.job_info import get_wepppy_rq_job_info
from wepppy.wepp.management.managements import get_management_summary
from wepppy.wepp.management.pmetpara import pmetpara_prep
from wepppy.wepp.reports.agriculture_chemistry import chemistry_series
from wepppy.wepp.soils.utils.multi_ofe import SoilMultipleOfeSynth
from wepppy.weppcloud.utils.helpers import get_wd


def new_project(preset):
    root = Path(get_wd("wfr-" + uuid.uuid4().hex[:12]))
    root.mkdir(parents=True)
    cfg = "0.cfg"
    if preset:
        snapshot = resolve_preset_snapshot(preset, {}, source_revision="test")
        cfg = materialize_preset_snapshot(root, snapshot)[0].name
    Ron(str(root), cfg)
    return root


def prepare(root, fixture, *, count, palouse):
    wd = str(root)
    wepp = Wepp.getInstance(wd)
    if not palouse:
        wepp.multi_ofe = count > 1
    assert wepp.multi_ofe == (count > 1)
    wepp.parse_inputs({"wepp_bin": forest.RELEASE})
    saved = Wepp.load_detached(wd)
    assert saved.wepp_bin == forest.RELEASE and saved.pass_family == "hbp"
    watershed = Watershed.getInstance(wd)
    with watershed.locked():
        watershed._subs_summary = {"11": {}}
        watershed._chns_summary = {"14": {}}
        if palouse:
            watershed._mofe_nsegments = {"11": count}
    runs = root / "wepp/runs"
    with tempfile.TemporaryDirectory() as scratch:
        shutil.copytree(fixture(Path(scratch)), runs, dirs_exist_ok=True)
    climate = Climate.getInstance(wd)
    with climate.locked():
        climate._input_years = 1
        if palouse:
            climate.cli_fn = "p1.cli"
            Path(climate.cli_dir).mkdir(exist_ok=True, parents=True)
            shutil.copy(runs / "p1.cli", climate.cli_dir)
    with wepp.locked():
        wepp._arc_export_on_run_completion = False
    if count > 1:
        shutil.copy("/tmp/mofe/p11.slp", runs / "p1.slp")
    if palouse:
        land = Landuse.getInstance(wd)
        with land.locked():
            land.domlc_d = {"11": "82"}
            land.domlc_mofe_d = {"11": {str(i+1): "82" for i in range(count)}}
        man = get_management_summary(82, "palouse-agriculture").get_management().build_multiple_year_man(1)
        if count > 1:
            man.make_multiple_ofe(count)
            soil = SoilMultipleOfeSynth([str(runs / "p1.sol")] * count)
            soil.write(str(runs / "soil.sol"), ksflag=1, preserve_input_format=True)
            (runs / "soil.sol").replace(runs / "p1.sol")
        (runs / "p1.man").write_text(str(man))
        pmetpara_prep(str(runs), 0.95, 0.8)
    elif count > 1:
        for suffix in ("man", "sol"):
            shutil.copy("/tmp/mofe/p11." + suffix, runs / ("p1." + suffix))
    for watershed_role, name in ((False, "p1.run.toml"), (True, "pw0.run.toml")):
        path = runs / name
        expected = path.read_bytes()
        path.unlink()
        forest.prepare(wepp, watershed=watershed_role, frost=False, baseflow=False,
                       pmet=True, snow=False, wepp_ui=True)
        if not palouse:
            assert path.read_bytes() == expected
    return wepp


def execute(controller, *, watershed_only):
    runid = Path(controller.wd).name
    task = tasks.run_wepp_noprep_rq
    if watershed_only:
        forest.run_hills(controller, 2)
        forest.aggregate(controller)
        task = tasks.run_wepp_watershed_noprep_rq
    connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
    queue = rq.Queue(runid, connection=connection)
    tasks.Queue = lambda *, connection: rq.Queue(runid, connection=connection)
    meta = {"forest": forest.admission(controller, prepared=True, watershed_only=watershed_only)}
    parent = queue.enqueue_call(task, args=(runid,), meta=meta, timeout=300)
    worker = rq.Worker if watershed_only else rq.SimpleWorker
    worker([queue], connection=connection).work(burst=True)
    parent.refresh()
    for key, value in parent.meta.items():
        if key.startswith("jobs:"):
            job = Job.fetch(value, connection=connection)
            print("EDGE", key, value, job.get_status(), job.timeout, job.dependency_ids, job.meta)
    tree = get_wepppy_rq_job_info(parent.id)
    print("TREE", parent.id, tree["status"], len(tree["children"]))
    assert parent.is_finished and controller.has_run


def main(watershed_only=False):
    if not Path("/tmp/test-forest-121").is_file():
        raise RuntimeError("Requires disposable CI service and private Redis")
    test = runpy.run_path("tests/wepp_runner/test_forest_runner.py")
    tasks.send_discord_message = None
    presets = [None, None]
    if not watershed_only:
        presets += ["palouse-agriculture", "palouse-agriculture-mofe"]
    roots = [new_project(preset) for preset in presets]
    # Test inventory is private to this interpreter and its forked workers.
    forest.wepp_runner.wepp_bin_dir = str(test["PAIR"])
    caps.get_linux_wepp_bin_opts = forest.wepp_runner.get_linux_wepp_bin_opts = lambda: [forest.RELEASE]
    for index, root in enumerate(roots):
        print("PROJECT", root, flush=True)
        palouse = bool(presets[index])
        count = (1, 3)[index % 2]
        controller = prepare(root, test["project"], count=count, palouse=palouse)
        execute(controller, watershed_only=watershed_only)
        if palouse:
            result = chemistry_series(root / "wepp/output/interchange/H.wq.daily.parquet", {1})
            print("RESULT", count, result)
            assert len(result[1][1]) == 7


if __name__ == "__main__":
    import sys
    main("--watershed-only" in sys.argv)
