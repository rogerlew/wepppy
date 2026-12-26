"""CLIGEN project boundaries with real project files, Linux programs and WEPP inputs."""
import json
import logging
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from tests.microservices.test_browse_routes import load_browse, load_run_browse, TestClient
from tests.nodb.test_climate_edde_build import prepared as edde_project
from tests.nodb.test_climate_prism_build import prepared as prism_project
from tests.rq.test_rq212_lifecycle import lifecycle
from tests.rq.test_project_rq_archive import archive_rq_environment
from tests.nodb.test_climate_catalog import climate_factory
from tests.nodb.test_single_input_artifacts import _prepare_independent_sources
from wepppy.cligen_selection import project_selection
from wepppy.climates.cligen import ClimateFile, rust_adapter
from wepppy.climates.cligen.rust_release import RELEASE_ID
from wepppy.climates.gridmet import gridmet_singlelocation_client
from wepppy.nodb.core.climate import Climate, ClimateMode
from wepppy.nodb.core.wepp import Wepp
from wepppy.nodb.core.wepp_prep_service import WeppPrepService
from wepp_runner.wepp_runner import make_hillslope_run, run_hillslope

pytestmark = pytest.mark.integration


def _project(climate_factory, monkeypatch, policy, mode):
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "true")
    monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "test")
    climate = climate_factory(cligen_db="2015")
    path = Path(climate.wd) / "0.cfg"
    if policy is not None:
        selection = ('cligen_binary = "cligen532"\n' if policy == "jimf" else
                     f'cligen_binary = "{RELEASE_ID}"\ncligen_observed_input = "{policy}"\n')
        with path.open("a") as config:
            config.write(selection + '[config]\nflattened = true\nschema_version = 1\nresolver_version = 1\n')
    with climate.locked():
        climate._climatestation = "or354811"
        climate._climate_mode = mode
        climate._cligen_seed_override = 17
        climate._observed_start_year = 2019
        climate._observed_end_year = 2020
        climate._input_years = 2
        climate._silent_pass_observed_quality_guard = True
    watershed = SimpleNamespace(is_abstracted=True, require_centroid=lambda: (-116, 46),
                                sub_n=1, _subs_summary={"101": {}})
    monkeypatch.setattr(Climate, "watershed_instance", property(lambda _: watershed))
    monkeypatch.setattr(Climate, "_download_noaa_atlas14_intensity", lambda _: None)
    monkeypatch.setattr(Climate, "trigger", lambda *_: None)
    return climate


def _gridmet():
    dates = pd.date_range("2019-01-01", "2020-12-31")
    i = np.arange(len(dates))
    return {
        "yyyy-mm-dd": dates.strftime("%Y-%m-%d").tolist(),
        "pr(mm)": np.where(i % 4, 0, (i % 19) + 2.015).tolist(),
        **{name: [value] * len(i) for name, value in (
            ("tmmn(K)", 275.5), ("tmmx(K)", 289.3), ("srad(Wm-2)", 122.2),
            ("rmin(%)", 35.1), ("rmax(%)", 90.0), ("vs(m/s)", 2.55),
            ("th(DegreesClockwisefromnorth)", 127.3),
        )},
    }


@pytest.mark.parametrize("mode,policy,route", [
    (ClimateMode.Vanilla, "parquet", "continuous"),
    (ClimateMode.GridMetPRISM, "prn", "prn"),
    (ClimateMode.GridMetPRISM, "parquet", "parquet"),
    (ClimateMode.GridMetPRISM, "parquet", "scaled"),
])
def test_project_to_model(climate_factory, monkeypatch, mode, policy, route):
    climate = _project(climate_factory, monkeypatch, policy, mode)
    climate.clip_dewpoint_to_tmin = False
    assert not climate.uses_jimf_cligen
    source = _gridmet()
    source["rmax(%)"][0] = 60.0  # Dry day with TD below Tmin.
    monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: source)
    if route == "scaled":
        from wepppy.nodb.core.climate import ClimatePrecipScalingMode

        with climate.locked():
            climate._precip_scaling_mode = ClimatePrecipScalingMode.Scalar
            climate._precip_scale_factor = 1.3
    root = Path(climate.wd)
    assert project_selection(climate)["cligen_observed_input"] == policy
    climate.build()
    climate = Climate.getInstance(str(root))
    directory = root / "climate"
    attempt, = directory.glob("cligen-build-*")
    receipt = json.loads((attempt / "build-status.json").read_text())
    assert receipt["state"] == "complete" and receipt["route"] == ("parquet" if route == "scaled" else route)
    series, = attempt.glob("series-*")
    raw = json.loads((series / "status.json").read_text())
    assert raw["effective_burn"] == raw["requested_seed"] == 17
    assert raw["cli_sha256"] == rust_adapter.digest(series / "weather.cli")
    active = Path(climate.cli_path)
    assert receipt["active_sha256"][active.name] == rust_adapter.digest(active)
    report = pq.read_table(directory / "wepp_cli.parquet")
    assert b"wepppy_cli_source" in report.schema.metadata
    np.testing.assert_array_equal(report["tdew"], ClimateFile(str(active)).as_dataframe().tdew)
    if route == "scaled":
        assert active.name.startswith("scale_") and active.read_bytes() != (series / "weather.cli").read_bytes()
    if route in ("scaled", "parquet"):
        v2 = pq.read_table(series / "weather.cli.parquet")
        assert v2.num_rows == report.num_rows == 731
        assert v2["precip_mm"][0].as_py() == 2.015
        assert v2["rhmin_pct"][0].as_py() == 35.1
        assert v2["rhmax_pct"][0].as_py() == 60.0
        td = v2["tdew_c"][0].as_py()
        assert td < v2["tmin_c"][0].as_py()
        assert ClimateFile(str(active)).as_dataframe().iloc[0].tdew == pytest.approx(td, abs=0.051)
    elif route == "prn":
        assert (series / "daily.prn").is_file()
        original_min = source["tmmn(K)"][0] - 273.15
        assert ClimateFile(str(active)).as_dataframe().iloc[0].tdew == pytest.approx(original_min, abs=0.051)
    _run_wepp(climate, monkeypatch)


def _run_wepp(climate, monkeypatch):
    root = Path(climate.wd)
    active = Path(climate.cli_path)
    _prepare_independent_sources(root, monkeypatch, True, "Forest/Forest loam.sol", True, (1,))
    runs = root / "wepp/runs"
    (root / "wepp/output").mkdir()
    wepp = SimpleNamespace(wd=str(root), class_name="Wepp", runs_dir=str(runs),
                           climate_instance=climate, watershed_instance=climate.watershed_instance,
                           logger=logging.getLogger(__name__))
    translator = SimpleNamespace(wepp=lambda top: 1)
    WeppPrepService().prep_climates(wepp, translator)
    Wepp._prep_channel_climate(wepp, translator)
    assert (runs / "p1.cli").read_bytes() == (runs / "pw0.cli").read_bytes() == active.read_bytes()
    make_hillslope_run(1, climate.input_years, str(runs), reveg=False, wepp_bin="wepp_260803")
    assert run_hillslope(1, str(runs), wepp_bin="wepp_260803")[0]
    loss = (root / "wepp/output/H1.loss.dat").read_text()
    assert "Mean annual runoff" in loss and not re.search(r"\b(?:nan|inf(?:inity)?)\b", loss, re.I)


def test_reject_runtime_override_and_preserve_prior_climate(climate_factory, monkeypatch):
    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    for name in ["cligen_binary", "_cligen_observed_input", "climate:cligen_binary", "CLIMATE.CLIGEN_BINARY"]:
        with pytest.raises(ValueError, match="project creation"):
            climate.parse_inputs({name: "cligen532"})
        with pytest.raises(ValueError, match="project creation"):
            climate.set_attrs({name: "cligen532"})
    climate.build()
    prior = Path(climate.cli_path)
    old = prior.read_bytes()

    def corrupt(cmd, directory, timeout):
        run(cmd, directory, timeout)
        (directory / "weather.cli").write_bytes(b"truncated")

    run = rust_adapter._execute
    monkeypatch.setattr(rust_adapter, "_execute", corrupt)
    with pytest.raises(ValueError, match="Mismatched"):
        climate.build()
    assert Path(Climate.getInstance(climate.wd).cli_path).read_bytes() == old
    states = [json.loads(p.read_text())["state"] for p in prior.parent.glob("cligen-build-*/build-status.json")]
    assert sorted(states) == ["complete", "failed"]
    assert rust_adapter.current_build() is None


@pytest.mark.parametrize("policy", [None, "continuous", "prn", "parquet"])
def test_admitted_worker_rechecks_selection(climate_factory, lifecycle, monkeypatch, tmp_path, policy):
    from fastapi import FastAPI
    from redis.client import Redis
    from rq import SimpleWorker
    from rq.job import Job
    from tests.nodb.test_climate_catalog import _baseline_form
    from tests.microservices.test_rq_engine_climate_routes import _stub_auth
    from wepppy.microservices.rq_engine import climate_routes as api
    from wepppy.rq import project_rq, submission_recovery

    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    from tests.nodb.test_project_config_builder_snapshot import _payload
    from wepppy.nodb.config_builder.snapshot import parse_builder_selections, resolve_builder_candidate
    from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot

    choices = _payload()
    expected = {}
    if policy:
        expected = {"cligen_binary": RELEASE_ID,
                    "cligen_observed_input": "prn" if policy == "continuous" else policy}
        choices.update(expected)
    candidate = resolve_builder_candidate(parse_builder_selections(choices))
    config, manifest = materialize_preset_snapshot(climate.wd, candidate.artifact)
    selections = json.loads(manifest.read_bytes())["selections"]
    assert {k: selections[k] for k in ("cligen_binary", "cligen_observed_input") if k in selections} == expected
    with climate.locked():
        climate._config = config.name
    assert project_selection(climate) == expected
    connection = lifecycle.connection
    queue = lifecycle.queue
    receipts = {}
    _stub_auth(monkeypatch)
    monkeypatch.setattr(submission_recovery, "_LIFECYCLE_LOCK_DIR", str(tmp_path / "leases"))
    prep = SimpleNamespace(get_rq_job_id=receipts.get, set_rq_job_id=receipts.__setitem__,
                           remove_timestamp=lambda *a: None, timestamp=lambda *a: None)
    from wepppy.weppcloud.utils import helpers

    monkeypatch.setattr(helpers, "get_wd", lambda runid: climate.wd)
    for module in (api, project_rq):
        monkeypatch.setattr(module, "get_wd", lambda runid: climate.wd)
        monkeypatch.setattr(module.RedisPrep, "getInstance", lambda wd: prep)
    monkeypatch.setattr(project_rq.StatusMessenger, "publish", lambda *a: None)
    monkeypatch.setattr(api, "redis", SimpleNamespace(Redis=lambda **kw: Redis(connection_pool=connection.connection_pool)))
    monkeypatch.setattr(api, "Queue", lambda **kw: queue)
    app = FastAPI()
    app.include_router(api.router, prefix="/api")
    payload = dict(_baseline_form(), climate_mode="0", climate_spatialmode="0", input_years="2")
    if policy in ("prn", "parquet"):
        payload.update(climate_mode="11", observed_start_year="2019", observed_end_year="2020")
        monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: _gridmet())
    endpoint = f"/api/runs/{lifecycle.prefix}/cfg/build-climate"
    with TestClient(app) as client:
        denied = client.post(endpoint, json=dict(payload, cligen_binary="cligen532"))
        assert denied.status_code == 400 and queue.count == 0
        query = client.post(endpoint, params={"climate:cligen_binary": "cligen532"}, json=payload)
        assert query.status_code == 400 and queue.count == 0
        response = client.post(endpoint, json=payload)
        assert response.status_code == 200, response.text
        job = Job.fetch(response.json()["job_id"], connection=connection)
        assert job.meta.get("cligen_selection", {}) == expected
        worker = SimpleWorker([queue], connection=connection)
        worker.work(burst=True)
        job.refresh()
        assert job.is_finished, job.exc_info
        from datetime import datetime, timezone
        from wepppy.rq.job_info import recursive_get_job_details
        tree = recursive_get_job_details(job, connection, datetime.now(timezone.utc), include_batch=False)
        assert tree["job_id"] == job.id and tree["status"] == "finished" and not tree["children"]
        current = Climate.getInstance(climate.wd)
        active = Path(current.cli_path)
        previous = active.read_bytes()
        from wepppy.nodb.core.climate_generator import report_generation
        attribution = report_generation(current)
        if policy is None:
            assert attribution is None and not list(active.parent.glob("cligen-build-*"))
        else:
            assert attribution["route"] == policy
        assert pq.read_table(active.parent / "wepp_cli.parquet").num_rows >= 730
        _run_wepp(current, monkeypatch)
        if not policy:
            return
        stale = queue.enqueue(project_rq.build_climate_rq, lifecycle.prefix,
                              meta={"build_payload": payload, "cligen_selection": {}})
        SimpleWorker([queue], connection=connection).work(burst=True)
        stale.refresh()
        assert stale.is_failed and "CLIGEN selection is stale" in stale.exc_info
        lost = queue.enqueue(project_rq.build_climate_rq, lifecycle.prefix,
                             meta={"cligen_selection": project_selection(climate)})
        SimpleWorker([queue], connection=connection).work(burst=True)
        lost.refresh()
        assert lost.is_failed and "CLIGEN selection is stale" in lost.exc_info
        assert active.read_bytes() == previous


def test_missing_release_preserves_linked_prior_climate(climate_factory, monkeypatch, tmp_path):
    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    parent = tmp_path / "parent"
    parent.mkdir()
    (parent / "prior.cli").write_text("original")
    directory = Path(climate.cli_dir)
    if directory.exists():
        directory.rmdir()
    directory.symlink_to(parent, target_is_directory=True)
    monkeypatch.setattr("wepppy.climates.cligen.rust_release._CHECKOUT", tmp_path / "missing")
    with pytest.raises(RuntimeError, match="missing"):
        climate.build()
    assert directory.is_symlink()
    assert (directory / "prior.cli").read_text() == "original"


def test_modified_failure_preserves_prior_mapping(climate_factory, monkeypatch):
    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.PRISM)
    with climate.locked():
        climate.sub_cli_fns = {"101": "old.cli"}
        climate.sub_par_fns = {"101": "old.par"}
        climate._cligen_seed = None

    def fail(**kwargs):
        raise ValueError("Acquisition failed")

    monkeypatch.setattr("wepppy.nodb.core.climate.prism_mod", fail)
    with pytest.raises(ValueError, match="Acquisition failed"):
        climate.build()
    restored = Climate.load_detached(climate.wd)
    assert restored.sub_cli_fns == {"101": "old.cli"}
    assert restored.sub_par_fns == {"101": "old.par"}


@pytest.mark.parametrize("mode,dataset,station", [
    (ClimateMode.PRISM, "prism", "or354811"),
    (ClimateMode.EOBS, "eobs", "FR000007130"),
    (ClimateMode.AGDC, "agdc", "ASN00001001"),
])
def test_modified_automatic_burn(climate_factory, monkeypatch, mode, dataset, station):
    climate = _project(climate_factory, monkeypatch, "prn", mode)
    climate.watershed_instance.centroid = (-116., 46.)
    with climate.locked():
        climate._climatestation = station
        climate._cligen_seed_override = None
    # WEPP exited with SIGFPE for the original constant monthly temperatures.
    seasonal = np.array([-15, -10, -7, -2, 6, 11, 16, 15, 9, 0, -8, -13])
    if mode == ClimateMode.AGDC:
        seasonal = np.roll(seasonal, 6)
    for parameter, values in (("ppt", np.full(12, 2.5)), ("tmax", 62. + seasonal), ("tmin", 37. + seasonal)):
        monkeypatch.setattr(f"wepppy.climates.cligen.cligen.get_{dataset}_monthly_{parameter}",
                            lambda *a, v=values, **kw: v.copy())
    climate.build()
    folder = Path(climate.cli_dir)
    series, = folder.glob("cligen-build-*/series-*")
    status = json.loads((series / "status.json").read_text())
    assert status["effective_burn"] == 12345 and status["requested_seed"] is None
    assert (series / "original.par").read_bytes() == (folder / climate.par_fn).read_bytes()
    assert (series / "station.par").read_bytes() == (folder / climate.par_fn).read_bytes().replace(b"\r\n", b"\n")
    assert Path(climate.cli_path).read_bytes() == (series / "weather.cli").read_bytes()
    _run_wepp(climate, monkeypatch)


@pytest.mark.parametrize("policy", ["prn", "parquet"])
def test_archive_and_historical_attribution(climate_factory, monkeypatch, archive_rq_environment,
                                            load_run_browse, tmp_path, policy):
    import zipfile
    import yaml
    from wepppy.nodb.core.climate_generator import report_generation

    climate = _project(climate_factory, monkeypatch, policy, ClimateMode.GridMetPRISM)
    monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: _gridmet())
    climate.build()
    directory = Path(climate.cli_dir)
    filename = "weather.cli.parquet" if policy == "parquet" else "daily.prn"
    product, = directory.glob(f"cligen-build-*/series-*/{filename}")
    original = product.read_bytes()
    relative = product.relative_to(climate.wd).as_posix()
    browse = load_run_browse({"demo": Path(climate.wd)}, SITE_PREFIX="/weppcloud")
    with TestClient(browse.create_app()) as client:
        download = client.get(f"/weppcloud/runs/demo/cfg/browse/{relative}?download")
        assert download.status_code == 200 and download.content == original

    project, _, _, _ = archive_rq_environment
    monkeypatch.setattr(project, "get_wd", lambda _: climate.wd)
    project.archive_rq("demo", comment="CLIGEN " + policy)
    archive, = Path(climate.wd, "archives").glob("*.zip")
    with zipfile.ZipFile(archive) as z:
        assert z.read(relative) == original
    if policy == "parquet":
        table = pq.read_table(product)
        metadata = pq.read_metadata(product).metadata
        metadata.pop(b"ARROW:schema", None)
        header = json.loads(metadata[b"cligen.climate_header"])
        header["begin_year"] += 1
        metadata[b"cligen.climate_header"] = json.dumps(header).encode()
        pq.write_table(table.replace_schema_metadata(metadata), product)
        with pytest.raises(ValueError, match="Mismatched"):
            rust_adapter._check_products(product.parent, yaml.safe_load((product.parent / "inp.yaml").read_bytes()))
    else:
        product.write_bytes(b"edited")
    monkeypatch.setattr("wepppy.climates.cligen.rust_release._CHECKOUT", tmp_path / "retired")
    project.restore_archive_rq("demo", archive.name)
    assert product.read_bytes() == original
    climate = Climate.load_detached(climate.wd)
    assert report_generation(climate)["route"] == policy
    receipt = product.parent.parent / "build-status.json"
    complete = receipt.read_bytes()
    receipt.write_text(json.dumps(dict(json.loads(complete), state="failed")))
    assert report_generation(climate) is None
    receipt.write_bytes(complete)
    climate._climate_mode = ClimateMode.UserDefined
    assert report_generation(climate) is None
    climate._climate_mode = ClimateMode.GridMetPRISM
    Path(climate.cli_path).write_bytes(b"edited")
    assert report_generation(climate) is None
    (directory / "cligen-active.json").write_bytes(b"[" * 1600 + b"]" * 1600)
    assert report_generation(climate) is None
    (directory / "cligen-active.json").write_bytes(b"{")
    assert report_generation(climate) is None


def test_station_normalization_preserves_fixed_fields():
    path = Path(rust_adapter.__file__).parent / "tenerife_par_files/Estacion_13_VILAFLOR.par"
    original = path.read_bytes().replace(b"\r\n", b"\n")
    prepared = rust_adapter._station_bytes(path.read_bytes())
    assert prepared.isascii() and prepared[41:] == original[41:]
    assert b"VILAFLOR" in prepared


def test_refuse_to_detach_parent_on_rust_build(climate_factory, monkeypatch, tmp_path):
    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    parent = tmp_path / "shared"
    parent.mkdir()
    directory = Path(climate.cli_dir)
    if directory.exists():
        directory.rmdir()
    directory.symlink_to(parent, target_is_directory=True)
    with pytest.raises(ValueError, match="outside|Unmanaged"):
        climate.build()
    assert directory.is_symlink() and not list(parent.iterdir())


@pytest.mark.parametrize("mode", [ClimateMode.Undefined, ClimateMode.SingleStorm, ClimateMode.UserDefined])
def test_reject_unsupported_build_before_cleanup(climate_factory, monkeypatch, mode):
    from wepppy.nodb.core.climate import ClimateModeIsUndefinedError

    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    climate.build()
    prior = Path(climate.cli_path)
    original = prior.read_bytes()
    climate._climate_mode = mode
    with pytest.raises((ValueError, ClimateModeIsUndefinedError)):
        climate.build()
    assert prior.read_bytes() == original


@pytest.mark.parametrize("policy", ["prn", "parquet"])
def test_exhaustion_project_policy(climate_factory, monkeypatch, policy):
    climate = _project(climate_factory, monkeypatch, policy, ClimateMode.GridMetPRISM)
    monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: _gridmet())
    with climate.locked():
        climate._silent_pass_observed_quality_guard = False
    climate.build()
    active = Path(climate.cli_path)
    previous = active.read_bytes()
    execute = rust_adapter._execute

    def exhausted(cmd, directory, timeout):
        execute(cmd, directory, timeout)
        quality = directory / "weather.cli.quality.json"
        report = json.loads(quality.read_bytes())
        report["process"]["cap_give_ups"] = 1
        quality.write_text(json.dumps(report))

    monkeypatch.setattr(rust_adapter, "_execute", exhausted)
    with climate.locked():
        climate._cligen_seed_override = 42
    with pytest.raises(RuntimeError, match="failed to converge"):
        climate.build()
    assert active.read_bytes() == previous
    with climate.locked():
        climate._silent_pass_observed_quality_guard = True
    climate.build()
    assert active.read_bytes() != previous
    assert Climate.load_detached(climate.wd).observed_quality_guard_summary_warning


@pytest.mark.parametrize("policy,clip", [("parquet", True), ("jimf", True), ("jimf", False)])
def test_revised_hill_uses_parent_station(climate_factory, monkeypatch, policy, clip):
    from wepppy.nodb.core import climate_build_helpers as helpers
    from wepppy.nodb.core.climate import ClimateSpatialMode

    climate = _project(climate_factory, monkeypatch, policy, ClimateMode.GridMetPRISM)
    climate.clip_dewpoint_to_tmin = clip
    source = _gridmet()
    source["rmax(%)"][0] = 60.
    monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: source)
    with climate.locked():
        climate._climate_spatialmode = ClimateSpatialMode.Multiple
    climate.watershed_instance.centroid_hillslope_iter = lambda: iter([("101", (-116, 46))])
    climate.watershed_instance.hillslope_centroid_lnglat = lambda _: (-116, 46)
    ron = SimpleNamespace(map=SimpleNamespace(extent=(0., 1., 2., 3.), cellsize=30))
    monkeypatch.setattr(Climate, "ron_instance", property(lambda _: ron))
    monkeypatch.setattr(helpers, "_retrieve_prism_revision_tiles", lambda *a: None)
    monkeypatch.setattr(helpers, "_collect_prism_revision_monthlies",
                        lambda *a: ([10.] * 12, [5.] * 12, [16.] * 12))
    monkeypatch.setattr(helpers, "get_monthlies",
                        lambda path, *a: [{"ppt": 12., "tmin": 6., "tmax": 17.}[Path(path).stem]] * 12)
    monkeypatch.setattr(helpers, "request_catalog_refresh", lambda *a: None)
    climate.build()
    root = Path(climate.cli_dir)
    if policy == "parquet":
        assert climate.sub_par_fns == {"101": climate.par_fn}
    assert (root / climate.par_fn).is_file()
    hill = root / climate.sub_cli_fns["101"]
    assert hill.read_bytes() != Path(climate.cli_path).read_bytes()
    centroid_td = ClimateFile(climate.cli_path).as_dataframe().tdew
    np.testing.assert_array_equal(ClimateFile(str(hill)).as_dataframe().tdew, centroid_td)
    if policy == "parquet":
        receipt, = root.glob("cligen-build-*/build-status.json")
        assert json.loads(receipt.read_bytes())["active_sha256"][hill.name] == rust_adapter.digest(hill)
    elif clip:
        assert centroid_td.iloc[0] == pytest.approx(2.35, abs=0.051)
    else:
        assert centroid_td.iloc[0] < 2.


def test_rust_managed_mount_skips_legacy_detach(climate_factory, monkeypatch):
    climate = _project(climate_factory, monkeypatch, "prn", ClimateMode.Vanilla)
    directory = Path(climate.cli_dir)
    if directory.exists():
        directory.rmdir()
    projection = Path(climate.wd) / ".nodir/upper/climate"
    projection.mkdir(parents=True)
    directory.symlink_to(projection, target_is_directory=True)
    monkeypatch.setattr("wepppy.nodb.core.climate_build_router._clear_directory_preserving_symlink_mount",
                        lambda *a, **k: pytest.fail("Rust must not detach a validated projection"))
    climate.build()
    assert directory.is_symlink() and (projection / climate.cli_fn).is_file()


@pytest.mark.parametrize("mode", [ClimateMode.Observed, ClimateMode.ObservedPRISM, ClimateMode.Future])
def test_other_point_sources_reach_wepp(climate_factory, monkeypatch, mode):
    from tests.nodb.test_cligen_observed_producers import _daymet_csv
    from wepppy.climates.daymet import daymet_singlelocation_client as daymet
    from wepppy.nodb.core import climate_build_helpers as helpers

    climate = _project(climate_factory, monkeypatch, "parquet", mode)
    with climate.locked():
        climate._use_gridmet_wind_when_applicable = False
        climate._observed_end_year = 2021
        climate._future_start_year = 2030
        climate._future_end_year = 2031
    dates = pd.date_range("2030-01-01", "2031-12-31")
    data = pd.DataFrame({
        "pr(mm)": np.where(dates.day % 4, 0, dates.day / 3),
        "tasmax(degc)": 16.85, "tasmin(degc)": 6.85,
        "huss": 0.01, "uas": 2.0, "vas": 1.0,
    }, index=dates)
    monkeypatch.setattr(helpers, "retrieve_maca_timeseries", lambda *a, **k: data)
    monkeypatch.setattr(daymet, "_download_daymet", lambda url: _daymet_csv())
    climate.build()
    _assert_model_route(climate, monkeypatch, "prn" if mode == ClimateMode.Future else "parquet")


def _assert_model_route(climate, monkeypatch, route):
    from wepppy.nodb.core.climate_generator import report_generation

    assert report_generation(climate)["route"] == route
    folder = Path(climate.cli_dir)
    assert pq.read_table(folder / "wepp_cli.parquet").num_rows >= 365
    _run_wepp(climate, monkeypatch)


def _configure_project(climate, monkeypatch):
    from tests.nodb.test_project_config_builder_snapshot import _payload
    from wepppy.nodb.config_builder.snapshot import parse_builder_selections, resolve_builder_candidate
    from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot

    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "true")
    monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "test")
    choices = _payload(cligen_binary=RELEASE_ID, cligen_observed_input="parquet")
    candidate = resolve_builder_candidate(parse_builder_selections(choices))
    config, _ = materialize_preset_snapshot(climate.wd, candidate.artifact)
    with climate.locked():
        climate._config = config.name
    watershed = SimpleNamespace(is_abstracted=True, require_centroid=lambda: (-118., 46.),
                                centroid_hillslope_iter=lambda: [], sub_n=1, _subs_summary={"101": {}})
    monkeypatch.setattr(Climate, "watershed_instance", property(lambda _: watershed))
    monkeypatch.setattr(Climate, "_download_noaa_atlas14_intensity", lambda _: None)
    monkeypatch.setattr(Climate, "trigger", lambda *_: None)


def test_edde_prn_reaches_wepp(edde_project, monkeypatch):
    from tests.nodb import test_climate_edde_build as fixture

    _configure_project(edde_project, monkeypatch)
    source = fixture.source

    def variable_rain():
        table, metadata = source()
        table.loc[0, "prday"] = 12.3
        return table, metadata

    monkeypatch.setattr(fixture, "source", variable_rain)
    edde_project.build()
    _assert_model_route(edde_project, monkeypatch, "prn")


def test_prism800m_reaches_wepp(prism_project, monkeypatch):
    from wepppy.nodb.core.climate import ClimateSpatialMode

    climate, _, _ = prism_project
    _configure_project(climate, monkeypatch)
    with climate.locked():
        climate._climate_spatialmode = ClimateSpatialMode.Single
    climate.build()
    _assert_model_route(climate, monkeypatch, "parquet")


@pytest.mark.parametrize("policy", [None, "jimf"])
def test_jimf_dewpoint_rebuild(climate_factory, monkeypatch, policy, archive_rq_environment):
    from wepppy.nodb.core.climate import ClimatePrecipScalingMode

    climate = _project(climate_factory, monkeypatch, policy, ClimateMode.GridMetPRISM)
    assert climate.uses_jimf_cligen
    data = _gridmet()
    for key, value in [("tmmn(K)", 276.879), ("tmmx(K)", 286.04), ("rmin(%)", 30.13), ("rmax(%)", 86.9)]:
        data[key][0] = value
    monkeypatch.setattr(gridmet_singlelocation_client, "_request_point", lambda *a, **k: data)
    with climate.locked():
        climate._precip_scaling_mode = ClimatePrecipScalingMode.Scalar
        climate._precip_scale_factor = 1.3
    climate.build()
    directory = Path(climate.cli_dir)
    active = Path(climate.cli_path)
    assert active.name.startswith("scale_")
    previous = active.read_bytes()
    prn = (directory / "ws.prn").read_bytes()
    clipped = ClimateFile(str(active)).as_dataframe()
    assert clipped.iloc[0].tdew == 3.7
    climate.clip_dewpoint_to_tmin = True
    climate.build()
    assert active.read_bytes() == previous
    climate.clip_dewpoint_to_tmin = False
    assert active.read_bytes() == previous
    assert Climate.load_detached(climate.wd).clip_dewpoint_to_tmin is False
    climate.build()
    assert (directory / "ws.prn").read_bytes() == prn
    raw = ClimateFile(str(active)).as_dataframe()
    assert raw.iloc[0].tdew == 0.7
    pd.testing.assert_frame_equal(raw.drop(columns="tdew"), clipped.drop(columns="tdew"))
    np.testing.assert_array_equal(pq.read_table(directory / "wepp_cli.parquet")["tdew"], raw.tdew)
    _run_wepp(climate, monkeypatch)

    project, _, _, _ = archive_rq_environment
    monkeypatch.setattr(project, "get_wd", lambda _: climate.wd)
    project.archive_rq("demo", comment="Jimf gridMET")
    archive, = Path(climate.wd, "archives").glob("*.zip")
    accepted = active.read_bytes()
    active.write_bytes(b"edited")
    climate.clip_dewpoint_to_tmin = True
    project.restore_archive_rq("demo", archive.name)
    assert active.read_bytes() == accepted
    assert Climate.load_detached(climate.wd).clip_dewpoint_to_tmin is False


def test_jimf_dewpoint_interpolated_workers_and_stale_edit(
    climate_factory, monkeypatch, load_run_browse, archive_rq_environment,
):
    import zipfile

    from wepppy.nodb.core.climate import ClimateSpatialMode
    from wepppy.nodb.core.climate_gridmet_multiple_build_service import ClimateGridmetMultipleBuildService as Service

    climate = _project(climate_factory, monkeypatch, None, ClimateMode.GridMetPRISM)
    with climate.locked():
        climate._climate_spatialmode = ClimateSpatialMode.MultipleInterpolated
    climate.clip_dewpoint_to_tmin = False
    climate = Climate.getInstance(climate.wd)
    climate.ron_instance.extent = [-116.1, 45.9, -115.9, 46.1]
    watershed = climate.watershed_instance
    watershed.centroid = (-116, 46)
    watershed.centroid_hillslope_iter = lambda: iter([("101", watershed.centroid)])
    watershed.hillslope_centroid_lnglat = lambda _: watershed.centroid
    monkeypatch.setenv("WEPPPY_NCPU", "2")
    monkeypatch.setattr("wepppy.nodb.core.climate.NCPU", 2)
    monkeypatch.setattr(Service, "_retrieve_gridmet_netcdfs", lambda *a, **k: None)
    data = _gridmet()
    del data["yyyy-mm-dd"]
    data["tmmn(degc)"] = np.asarray(data.pop("tmmn(K)")) - 273.15
    data["tmmx(degc)"] = np.asarray(data.pop("tmmx(K)")) - 273.15
    data["rmax(%)"][0] = 60.0
    grid = {name: np.tile(values, (5, 5, 1)) for name, values in data.items()}
    offset = np.arange(-2., 3.)
    monkeypatch.setattr(Service, "_load_raw_gridmet_data", lambda *a, **k: (grid, offset - 116, offset + 46))
    climate.build()
    root = Path(climate.cli_dir)
    files = [Path(climate.cli_path), root / climate.sub_cli_fns["101"]]
    for path in files:
        assert ClimateFile(str(path)).as_dataframe().iloc[0].tdew < 2.0
    files.append(root / "wepp_cli.parquet")
    accepted = [path.read_bytes() for path in files]
    climate.clip_dewpoint_to_tmin = True
    build = Service.build

    def edit_after_collection(self, controller, **kwargs):
        result = build(self, controller, **kwargs)
        stage = Path(kwargs["inputs"].cli_dir)
        assert json.loads((stage / "build-status.json").read_bytes())["state"] == "working"
        for path in files[:2]:
            assert ClimateFile(str(stage / path.name)).as_dataframe().iloc[0].tdew == pytest.approx(2.35, abs=0.051)
        controller.clip_dewpoint_to_tmin = False
        return result

    monkeypatch.setattr(Service, "build", edit_after_collection)
    with pytest.raises(RuntimeError, match="superseded"):
        climate.build()
    assert [path.read_bytes() for path in files] == accepted

    failed, = root.glob("gridmet-build-*")
    status = failed / "build-status.json"
    assert json.loads(status.read_bytes())["state"] == "failed"
    acquisition = failed / "gridmet_observed_101_2019-2020.parquet"
    assert pd.read_parquet(acquisition)["tdew(degc)"].iloc[0] < 2.
    records = {path: path.read_bytes() for path in [status, acquisition, failed / files[1].name, *files]}
    browse = load_run_browse({"demo": Path(climate.wd)}, SITE_PREFIX="/weppcloud")
    with TestClient(browse.create_app()) as client:
        for path, expected in records.items():
            relative = path.relative_to(climate.wd)
            response = client.get(f"/weppcloud/runs/demo/cfg/browse/{relative}?download")
            assert response.status_code == 200 and response.content == expected
    project, _, _, _ = archive_rq_environment
    monkeypatch.setattr(project, "get_wd", lambda _: climate.wd)
    project.archive_rq("demo", comment="Failed gridMET attempt")
    archive, = Path(climate.wd, "archives").glob("*.zip")
    with zipfile.ZipFile(archive) as content:
        for path, expected in records.items():
            assert content.read(path.relative_to(climate.wd).as_posix()) == expected
            path.unlink()
    project.restore_archive_rq("demo", archive.name)
    for path, expected in records.items():
        assert path.read_bytes() == expected
