"""Exercise real HBP and Parquet files across the NoDb publication boundary."""
from pathlib import Path
import json
import shutil
import subprocess
from types import SimpleNamespace

import pyarrow.parquet as pq
import pytest

from tests.rq.test_rq212_lifecycle import lifecycle, state  # noqa: F401
from tests.wepp_runner.test_forest_runner import project
from wepp_runner.forest_release import RELEASE
from wepp_runner.pollutants import parse_panel, panel_text
from wepppy.nodb.core import forest, pollutant_results

pytestmark = pytest.mark.integration


def setup_pair(root, *, existing=False):
    runs = root / "wepp/runs" if existing else project(root)
    if not existing:
        for ext in ("cli", "slp", "sol", "man"):
            shutil.copy(runs / f"p1.{ext}", runs / f"p2.{ext}")
        (runs / "pw0.str").write_text("99.1\n2 2 0 1 0 0 0 0 0 0\n")
        (runs / "chan.inp").write_text("1 600\n0\n1\n3\n")
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: (1, 2), top=lambda wepp: 10 * wepp + 1)
    row = dict(id="TP", name="Total phosphorus as P", surface_mg_l=0.003,
               lateral_mg_l=0.004, baseflow_mg_l=0.005, sediment_mg_kg=1000., example="TP")
    return SimpleNamespace(
        wepp_bin=RELEASE, wd=str(root), runs_dir=str(runs), run_wepp_ui=True, run_frost=False,
        run_baseflow=False, run_pmet=True, run_snow=False,
        climate_instance=SimpleNamespace(input_years=1, is_single_storm=False),
        watershed_instance=SimpleNamespace(translator_factory=lambda: translator),
        phosphorus_opts=SimpleNamespace(sediment=10, surf_runoff=2),
        pollutants=dict(enabled=True, constituents=[row]))


def finish(w):
    forest.run_hills(w, 1)
    assert pollutant_results.current(w.wd) is None
    forest.run_watershed(w)
    forest.aggregate(w)
    assert pollutant_results.current(w.wd) is None
    forest.complete(w)
    return pollutant_results.current(w.wd)


def double_second(w):
    path = Path(w.runs_dir) / "p2.pollutants.toml"
    rows = parse_panel(path.read_bytes())
    for key in ("surface_mg_l", "lateral_mg_l", "baseflow_mg_l", "sediment_mg_kg"):
        rows[0][key] *= 2
    path.write_text(panel_text(rows))


def catalog_tracers(wd):
    catalog = json.loads((Path(wd) / "_query_engine/catalog.json").read_bytes())
    return {entry["path"] for entry in catalog["files"]
            if entry["path"].startswith("wepp/output/interchange/pollutant.")}


def test_reuse_and_publication(tmp_path):
    w = setup_pair(tmp_path)
    forest.prepare(w)
    forest.prepare(w, watershed=True)
    first = finish(w)
    assert first and not first["spatial"]
    assert catalog_tracers(w.wd) == {str(p.relative_to(w.wd)) for p in first["tables"].values()}
    double_second(w)
    with pytest.raises(ValueError):
        forest.admission(w, prepared=True, watershed_only=True)
    edited = finish(w)
    assert edited["spatial"] and edited["generation"] != first["generation"]
    mass = pq.read_table(edited["tables"]["hill"]).sort_by("wepp_id")["total_kg"].to_pylist()
    assert mass[0] > 0 and mass[1] == pytest.approx(2 * mass[0])
    forest.run_watershed(w)
    assert pollutant_results.current(w.wd) is None
    forest.complete(w)
    routed = pollutant_results.current(w.wd)
    assert routed["generation"] != edited["generation"]
    (tmp_path / "watershed").mkdir()
    (tmp_path / "watershed/hillslopes.parquet").touch()
    assert pollutant_results.current(w.wd) is None
    w.pollutants["enabled"] = False
    with pytest.raises(ValueError, match="Regenerate"):
        forest.admission(w, prepared=False, watershed_only=True)
    forest.prepare(w)
    assert not list(Path(w.runs_dir).glob("*.pollutants.toml"))
    assert finish(w) is None
    assert catalog_tracers(w.wd) == set()
    assert not list(first["tables"]["hill"].parent.glob("pollutant.*.parquet"))


def test_mixed_contrast_inherits_spatial_configuration(tmp_path, monkeypatch):
    from tests.nodb.mods.test_omni_forest import Workspace
    from wepppy.nodb.core import Wepp
    from wepppy.nodb.mods.omni import omni_forest as native
    from wepppy.nodb.mods.omni.omni import Omni

    w = setup_pair(tmp_path)
    forest.prepare(w)
    forest.prepare(w, watershed=True)
    double_second(w)
    baseline = finish(w)
    ws = Workspace(tmp_path)
    ws.base_scenario = "base"
    ws.rq_job_pool_max_worker_per_scenario_task = 1
    ws._scenarios = [{"type": "agriculture", "treatment_key": "1"}]
    name = "agriculture_1"
    ws._normalize_scenario_key = str
    ws._scenario_dependency_target = lambda *args: "base"
    ws._contrast_names = ["mixed"]
    ws._contrast_selection_mode = "cumulative"
    ws._contrast_scenario_keys = lambda _: ("base", name)
    monkeypatch.setattr(Wepp, "getInstance", staticmethod(lambda _: w))
    for cls in (Workspace, Omni):
        monkeypatch.setattr(cls, "getInstance", staticmethod(lambda _: ws), raising=False)
    child = native.child_root(tmp_path, "scenarios", name)
    s = setup_pair(child)
    s.pollutants = {"enabled": False, "constituents": []}
    for i in (1, 2):
        slope = Path(s.runs_dir) / f"p{i}.slp"
        slope.write_text(slope.read_text().replace("1.0000, 0.0742", "1.0000, 0.2000"))
    s.prep_hillslopes = lambda max_workers: forest.prepare(s)
    s.run_hillslopes = lambda max_workers: forest.run_hills(s, max_workers)
    s.prep_watershed = lambda: forest.prepare(s, watershed=True)
    s.run_watershed = lambda: forest.run_watershed(s)
    native.run_scenario(ws, s)
    forest.aggregate(s)
    forest.complete(s)
    receipt = dict(native.scenario_binding(ws, "base"), child=native.source_token(child))
    forest._write(child / "wepp/forest-scenario.json", receipt)
    scenario = pollutant_results.current(child)
    assert scenario["spatial"] and not s.pollutants["enabled"]
    mixed = native.child_root(tmp_path, "contrasts", "1")
    mapping = {11: str(tmp_path / "wepp/output/H1"), 21: str(child / "wepp/output/H2")}
    ws._write_contrast_sidecar(1, mapping)
    bound = native.binding(ws, 1, "mixed")
    prepared = native.prepare_contrast(ws, ("base", name), mapping, {})
    target = SimpleNamespace(**vars(w))
    target.wd, target.runs_dir = str(mixed), str(mixed / "wepp/runs")
    native.route_contrast(target, prepared, {}, 1)
    entry = native.contrast_entry(ws, 1, "mixed", bound, mixed)
    native.publish_contrast(mixed, entry)
    ws._contrast_dependency_tree = {"mixed": entry}
    contrast = pollutant_results.current(mixed)
    assert contrast["spatial"]
    assert catalog_tracers(child) == catalog_tracers(mixed) == catalog_tracers(tmp_path)

    def masses(result):
        return pq.read_table(result["tables"]["hill"]).sort_by("wepp_id")["total_kg"].to_pylist()
    assert masses(baseline) != masses(scenario)
    assert masses(contrast) == [masses(baseline)[0], masses(scenario)[1]]
    fresh = setup_pair(tmp_path / "fresh")
    shutil.copy(Path(s.runs_dir) / "p2.slp", Path(fresh.runs_dir) / "p2.slp")
    forest.prepare(fresh)
    forest.prepare(fresh, watershed=True)
    double_second(fresh)
    replay = finish(fresh)
    for table in ("outlet", "channel", "hill"):
        expected = pq.read_table(replay["tables"][table])
        assert pq.read_table(contrast["tables"][table]).equals(expected)
    baseline["tables"]["hill"].write_bytes(b"damaged")
    assert pollutant_results.current(tmp_path) is None
    with pytest.raises(ValueError, match="Changed pollutant"):
        native.prepare_contrast(ws, ("base", name), mapping, {})
    forest._write(forest._state(tmp_path), {"attempt": "new"})
    assert pollutant_results.current(child) is None
    assert pollutant_results.current(mixed) is None


def _worker_run(root, prepared):
    from rq import get_current_job
    from wepppy.nodb.wepp_binary_policy import verify_submission

    w = setup_pair(Path(root), existing=True)
    job = get_current_job()
    verify_submission(w, job, prepared=prepared)
    forest.bind_queue(job, w, prepared=prepared, watershed_only=False)
    if not prepared:
        forest.prepare(w)
        forest.prepare(w, watershed=True)
    return finish(w)["generation"]


@pytest.mark.slow
def test_worker_round_trip(lifecycle, tmp_path):
    from wepppy.nodb.wepp_binary_policy import submission_metadata, verify_submission

    w = setup_pair(tmp_path)
    first = None
    for prepared in (False, True):
        if prepared:
            double_second(w)
        meta = submission_metadata(w, {}, prepared=prepared, watershed_only=False)
        if not prepared:
            row = w.pollutants["constituents"][0]
            row["surface_mg_l"] *= 2
            with pytest.raises(ValueError, match="changed"):
                verify_submission(w, SimpleNamespace(meta=meta))
            row["surface_mg_l"] /= 2
        job = lifecycle.queue.enqueue("tests.nodb.test_pollutant_workflow._worker_run", w.wd, prepared, meta=meta)
        with lifecycle.worker(burst=True) as process:
            assert process.wait(timeout=90) == 0
        assert state(job) == "finished", job.latest_result().exc_string
        report = pollutant_results.current(w.wd)
        assert report["generation"] == job.return_value() != first
        assert report["spatial"] is prepared
        first = report["generation"]


def test_selected_history_and_restored_mapping(tmp_path):
    root = tmp_path / "original"
    w = setup_pair(root)

    def git(*args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost", *args],
                       cwd=root, check=True, capture_output=True)
    git("init", "-b", "main")
    for name in ["TP", "Other"]:
        if name == "Other":
            w.pollutants["constituents"][0].update(id="Other", name="custom", example=None)
        forest.prepare(w)
        forest.prepare(w, watershed=True)
        git("add", "-f", "wepp/runs")
        git("commit", "-m", name)
    git("checkout", "--detach", "HEAD~1")
    (root / "watershed").mkdir()
    (root / "watershed/hillslopes.parquet").write_bytes(b"unchanged")
    out = finish(w)
    assert out["constituents"][0]["id"] == "TP"
    assert out["constituents"][0]["example"] is None
    clone = tmp_path / "restored"
    shutil.copytree(root, clone)
    assert pollutant_results.current(clone)
    (clone / "watershed/hillslopes.parquet").write_bytes(b"changed")
    assert pollutant_results.current(clone) is None


def test_switch_to_legacy_clears_pollutant_catalog(tmp_path, monkeypatch):
    from tests.nodb.test_wepp_clean import _make_detached_wepp, _set_climate

    controller = _make_detached_wepp(tmp_path)
    _set_climate(monkeypatch, mode=None)
    w = setup_pair(Path(controller.wd))
    forest.prepare(w)
    forest.prepare(w, watershed=True)
    finish(w)
    assert len(catalog_tracers(w.wd)) == 3
    (Path(w.runs_dir) / "chan.inp").write_text("invalid\n")
    with pytest.raises(RuntimeError, match="CHN-E-002"):
        forest.run_watershed(w)
    assert not pollutant_results.current(w.wd)
    assert catalog_tracers(w.wd) == {"wepp/output/interchange/pollutant.hill.parquet"}
    (Path(controller.output_dir) / "interchange/pollutant.hill.parquet").unlink()
    controller._wepp_bin = "wepp_261210"
    controller.clean()
    assert not catalog_tracers(w.wd)
