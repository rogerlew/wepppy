"""Run the installed pair in temporary project layouts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import time

import pyarrow.parquet as pq
import pytest

from wepp_runner.forest_controls import inspect_controls, make_control, write_control
from wepp_runner.forest_release import RELEASE, verify_pair
from wepp_runner.wepp_rs_runner import STDERR_LIMIT, ForestRunner, _execute
from wepp_runner.wepp_runner import get_linux_wepp_bin_opts

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
PAIR = ROOT / "wepp_runner/bin"
FIXTURES = Path(__file__).parent / "fixtures"


def project(tmp_path, *, leap=False, hourly=True):
    runs = tmp_path / "wepp/runs"
    shutil.copytree(FIXTURES / "forest_121", runs)
    for name in ("p1.slp", "p1.sol", "p1.man", "pmetpara.txt"):
        shutil.copy(FIXTURES / "hillslope_smoke/runs" / name, runs)
    source = (FIXTURES / "hillslope_smoke/runs/p1.cli").read_text()
    lines = source.replace(" 4.3  6.13 0.00   1.01  -1.4 -14.6",
                           "80.0  1.30 0.10   3.10  15.0   8.0", 1).splitlines()
    data = lines[:15]
    year = 2000 if leap else 1
    data[4] = f"40.27 -105.83 2554 40 {year} 1"
    for line in lines[15:380]:
        words = line.split()
        words[2] = str(year)
        data.append(" ".join(words))
        if leap and words[:2] == ["28", "2"]:
            data.append("29 " + " ".join(words[1:]))
    if leap:
        man = runs / "p1.man"
        man.write_text(man.read_text().replace("1.50000 0.75000 330", "0.90000 0.75000 0")
                       .replace("400.00000 0.04000", "0.00000 0.04000"))
    for name in ("p1.cli", "pw0.cli"):
        (runs / name).write_text("\n".join(data))
    for hill in (1, None):
        stem, doc = make_control(years=1, options={"pmetpara": "pmetpara.txt"},
                                 hourly=hourly, hill=hill, ids=[1])
        if leap and hill is None:
            doc["routing"] = {"source_sampling": "interval_average"}
        write_control(runs, stem, doc)
    return runs


def runner(runs):
    return ForestRunner(PAIR, runs, threads=2, deadline=time.monotonic()+120,
                        cancelled=lambda: False)


@pytest.mark.parametrize("leap,hourly", [(False, True), (True, True), (False, False)])
def test_connected_pair(tmp_path, leap, hourly, monkeypatch):
    launched = []
    popen = subprocess.Popen

    def check_command(argv, *args, **kwargs):
        if isinstance(argv, list) and len(argv) > 1 and argv[1] in ("hillslopes", "watershed", "totalwatsed3"):
            assert "--progress-json" not in argv
            assert kwargs["stdout"] == subprocess.DEVNULL
            launched.append(argv[1])
        return popen(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", check_command)
    runs = project(tmp_path, leap=leap, hourly=hourly)
    model = runner(runs)
    controls = inspect_controls(runs, (1,))
    result = model.hillslopes([1], admitted=controls)
    assert result.ids == (1,)
    with ThreadPoolExecutor(2) as pool:
        routing = pool.submit(model.watershed, result, admitted=inspect_controls(runs, (1,), watershed=True))
        full = model.totalwatsed3(result)
        routing.result()
    assert controls == inspect_controls(runs, (1,))
    assert not list(model.output.glob(".interchange-*"))
    assert len(list(full.parent.glob("*.parquet"))) == 23
    daily = pq.read_table(full.parent / "sediment.channel.daily.parquet")
    assert len(daily) == 365 + leap
    assert not (full.parent / "sediment_delivery.hill.parquet").exists()
    for column in ("bed_remobilization_kg", "bed_storage_end_kg"):
        assert daily[column].null_count == (0 if hourly else len(daily))
    saved = full.read_bytes()
    export = runs.parent / "export"
    export.mkdir()
    subset = model.totalwatsed3(result, selection=[1, 1], destination=export / "one.parquet")
    assert sorted(launched) == ["hillslopes", "totalwatsed3", "totalwatsed3", "watershed"]
    assert saved == full.read_bytes() == subset.read_bytes()
    wat = pq.read_table(full.parent / "H.wat.parquet")
    peak = pq.read_table(full.parent / "H.peak.parquet")
    passes = pq.read_table(full.parent / "H.pass.parquet")
    outlet = pq.read_table(full.parent / "ebe_pw0.parquet")
    assert len(wat) == len(passes) == len(peak) == len(outlet) == 365 + leap
    if leap:
        assert wat["day_of_month"][59].as_py() == 29
        assert wat["water_year"][273:275].to_pylist() == [2000, 2001]
    if hourly:
        assert peak["peak_5min_m3_s"][1].as_py() == 0
        assert peak["peak_5min_start_s"][1].as_py() is None
        assert peak["peak_5min_m3_s"][0].as_py() > passes["peakro"][0].as_py()
        assert outlet["sediment_yield"][0].as_py() == (5059.604941379301 if leap else 4816.4867058240525)
    else:
        assert peak["peak_5min_m3_s"].null_count == len(peak)
    (model.output / "H1.hbp").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed Forest"):
        result.verify(model.output)


def test_publication_uses_metadata_and_one_hash_per_output(tmp_path, monkeypatch):
    from wepp_runner import wepp_rs_runner
    from wepppy.wepp.interchange import _rust_interchange

    def forbidden(*args, **kwargs):
        pytest.fail("Forest publication must not decode pass records")

    hashed = []
    digest = wepp_rs_runner.digest

    def capture(path):
        hashed.append(path)
        return digest(path)

    runs = project(tmp_path)
    model = runner(runs)
    admitted = inspect_controls(runs, (1,))
    monkeypatch.setattr(pq.ParquetFile, "iter_batches", forbidden)
    monkeypatch.setattr(pq, "read_table", forbidden)
    monkeypatch.setattr(_rust_interchange, "require_wepppyo3_interchange", forbidden)
    monkeypatch.setattr(wepp_rs_runner, "digest", capture)
    result = model.hillslopes([1], admitted=admitted)
    assert set(hashed) == {model.output / name for name in result.hashes if not name.endswith(".json")}
    assert len(hashed) == len(set(hashed))
    hashed.clear()
    result.verify(model.output)
    assert hashed == [model.output / "interchange/H.reporting.json"]


def test_changed_input_and_escape(tmp_path):
    runs = project(tmp_path)
    admitted = inspect_controls(runs, (1,))
    soil = runs / "p1.sol"
    soil.write_bytes(b"replacement")
    with pytest.raises(ValueError, match="changed since"):
        runner(runs).hillslopes([1], admitted=admitted)
    soil.unlink()
    soil.symlink_to(__file__)
    with pytest.raises(ValueError, match="outside"):
        inspect_controls(runs, (1,))


def test_roles_and_sidecar_trust(tmp_path, monkeypatch):
    from wepp_runner import forest_release

    assert RELEASE in get_linux_wepp_bin_opts()
    files = []
    digest = forest_release.digest

    def capture(path):
        files.append(path)
        return digest(path)

    monkeypatch.setattr(forest_release, "digest", capture)
    verify_pair(PAIR)
    assert files.count(PAIR / RELEASE) == files.count(PAIR / (RELEASE + "_hill")) == 1
    copy = tmp_path / RELEASE
    copy.mkdir()
    for item in PAIR.glob(RELEASE + "*"):
        shutil.copy(item, copy)
    assert forest_release.installed(copy)
    notice = copy / (RELEASE + "_SOURCE.txt")
    notice.write_bytes(notice.read_bytes().replace(b"zenodo", b"forged"))
    assert not forest_release.installed(copy)
    with pytest.raises(ValueError, match="notice"):
        verify_pair(copy)
    shutil.copy(PAIR / notice.name, notice)
    for role, expected in forest_release.MODEL["roles"].items():
        metadata = json.loads((copy / (expected["binary_name"] + ".json")).read_bytes())
        assert metadata["binary_role"] == role
        features = metadata["features"]
        assert features["channel_sediment_daily_supported"] is True
        assert features["hillslope_sediment_tracing_supported"] is True
        assert features["hillslope_sediment_event_threshold_supported"] is True
        assert type(features["hillslope_sediment_tracing_version"]) is int
        assert features["hillslope_sediment_tracing_version"] == 1
        assert expected.items() <= metadata.items()
        assert all(value == metadata[key] for key, value in forest_release.MODEL.items() if key != "roles")
    path = copy / (RELEASE + "_hill.json")
    doc = json.loads(path.read_bytes())
    doc["features"]["hillslope_sediment_tracing_version"] = True
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Unverified"):
        verify_pair(copy)


def test_zero_exit_without_publication_is_rejected(tmp_path, monkeypatch):
    runs = project(tmp_path)
    model = runner(runs)
    monkeypatch.setattr(model, "_run", lambda argv: None)
    with pytest.raises(ValueError, match="receipt"):
        model.hillslopes([1], admitted=inspect_controls(runs, (1,)))


def test_silent_process_failure_and_bounded_diagnostics(tmp_path, capfd):
    def run(script):
        _execute([sys.executable, "-c", script], tmp_path,
                 deadline=time.monotonic() + 10, cancelled=lambda: False)

    run("import sys; print('unexpected stdout'); print('routine diagnostic', file=sys.stderr)")
    assert capfd.readouterr() == ("", "")
    with pytest.raises(RuntimeError, match="exit 7"):
        run("raise SystemExit(7)")
    with pytest.raises(RuntimeError, match="exit 1") as error:
        run(f"import sys; sys.stderr.write('x' * {STDERR_LIMIT * 4}); raise SystemExit('final cause')")
    assert "stderr truncated" in str(error.value)
    assert str(error.value).endswith("final cause")
    assert str(error.value).count("x") <= STDERR_LIMIT
    assert capfd.readouterr() == ("", "")


def test_quiet_process_cancellation(tmp_path):
    checks = iter([False, True])
    with pytest.raises(TimeoutError, match="cancelled"):
        _execute([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path,
                 deadline=time.monotonic() + 10, cancelled=lambda: next(checks))


def test_attempt_all(tmp_path, monkeypatch):
    from wepp_runner import forest_controls

    files = []
    digest = forest_controls.digest

    def capture(path):
        files.append(path)
        return digest(path)

    monkeypatch.setattr(forest_controls, "digest", capture)
    runs = project(tmp_path)
    for hill in (2, 3, 4):
        for suffix in ("cli", "sol", "slp", "man"):
            shutil.copy(runs / f"p1.{suffix}", runs / f"p{hill}.{suffix}")
        write_control(runs, *make_control(years=1, options={"pmetpara": "pmetpara.txt"}, hill=hill, hourly=True))
    for hill in (1, 3):
        (runs / f"p{hill}.sol").write_text("unreadable soil")
    model = runner(runs)
    admitted = inspect_controls(runs, (1, 2, 3, 4))
    assert files.count(runs / "pmetpara.txt") == 1
    with pytest.raises(RuntimeError, match="Forest hillslopes failed") as error:
        model.hillslopes([4, 2, 1, 3], admitted=admitted)
    assert files.count(runs / "pmetpara.txt") == 2
    assert "p1.run.toml" in str(error.value)
    assert "p3.run.toml" in str(error.value)
    assert "selected=4 attempted=4 succeeded=2 failed=2 unattempted=0 published=false" in str(error.value)
    assert not (model.output / "interchange").exists()


@pytest.mark.parametrize("requested,expected", [(1, 1), (3, 3), (32, 16)])
def test_watershed_reuses_hillslope_allocation(tmp_path, monkeypatch, requested, expected):
    from types import SimpleNamespace
    from wepppy.nodb.core import forest, wepp_run_service

    runs = project(tmp_path)
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 41)
    wepp = SimpleNamespace(wepp_bin=RELEASE, runs_dir=str(runs), wd=str(tmp_path),
                           watershed_instance=SimpleNamespace(translator_factory=lambda: translator))
    commands = []
    run = ForestRunner._run

    def capture(self, argv):
        commands.append(argv[1:])
        return run(self, argv)

    monkeypatch.setattr(ForestRunner, "_run", capture)
    forest.run_hills(wepp, requested)
    state = forest._state(tmp_path)
    data = forest._read(state)
    assert data["hillslope_threads"] == expected
    # Routing can run in a different worker and on a later watershed-only job.
    monkeypatch.setenv("WEPPPY_NCPU", "5")
    monkeypatch.setattr(wepp_run_service, "NCPU", 5)
    forest.run_watershed(wepp)
    forest.aggregate(wepp)
    forest.run_watershed(wepp)
    route = [
        "watershed", "pw0.run.toml", "../output",
        "--pass-memory-mib", "6144", "--threads", str(expected),
    ]
    assert commands == [
        ["hillslopes", "../output", "p1.run.toml", "--threads", str(expected)],
        route, ["totalwatsed3", "../output"], route,
    ]
    data = forest._read(state)
    assert data.pop("hillslope_threads") == expected
    if requested == 3:
        for invalid in (True, 0, 17, "3", None):
            forest._write(state, dict(data, hillslope_threads=invalid))
            with pytest.raises(ValueError, match="thread allocation"):
                forest.run_watershed(wepp)
        assert len(commands) == 4
        # Preexisting generations have no recorded thread count.
        forest._write(state, data)
        forest.run_watershed(wepp)
        assert commands[-1] == [*route[:-1], "5"]


def test_generation_requires_verified_join(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import logging
    from wepppy.nodb.core import Wepp, forest

    runs = project(tmp_path)
    output = runs.parent / "output"
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 41)
    wepp = SimpleNamespace(wepp_bin=RELEASE, runs_dir=str(runs), output_dir=str(output),
                           wd=str(tmp_path), islocked=lambda: False, logger=logging.getLogger(__name__),
                           watershed_instance=SimpleNamespace(translator_factory=lambda: translator))
    forest.run_hills(wepp, 2)
    generation = forest.load_generation(tmp_path, wepp=wepp)
    from dataclasses import replace
    with pytest.raises(ValueError, match="inventory"):
        replace(generation, hashes={}).verify(output)
    receipt = output / "interchange/H.reporting.json"
    receipt.rename(tmp_path / "saved")
    receipt.symlink_to(tmp_path / "saved")
    with pytest.raises(ValueError, match="regular"):
        generation.verify(output)
    receipt.unlink()
    (tmp_path / "saved").rename(receipt)
    soil = runs / "p1.sol"
    original = soil.read_bytes()
    soil.write_bytes(original + b" ")
    with pytest.raises(ValueError, match="inputs changed"):
        forest.run_watershed(wepp)
    soil.write_bytes(original)
    assert forest.run_watershed(wepp)[0]
    assert not Wepp.has_run.fget(wepp)
    forest.aggregate(wepp)
    assert not Wepp.has_run.fget(wepp)
    events = receipt.parent / "return_period_events.parquet"
    events.write_bytes(b"previous route")
    forest.complete(wepp)
    assert Wepp.has_run.fget(wepp)
    summary = receipt.parent / "totalwatsed3.parquet"
    original = summary.read_bytes()
    forest.run_watershed(wepp)
    assert not Wepp.has_run.fget(wepp)
    assert not events.exists()
    assert summary.read_bytes() == original
    forest.complete(wepp)
    other = output / "unrelated"
    other.write_text("preserve")
    with pytest.raises(ValueError, match="Unexpected"):
        forest.run_hills(wepp, 1)
    assert other.read_text() == "preserve"
    other.unlink()
    cached = output / "return_periods.json"
    cached.write_text("prior report")
    forest.run_hills(wepp, 1)
    assert cached.read_text() == "prior report"
    forest.run_watershed(wepp)
    forest.aggregate(wepp)
    forest.complete(wepp)
    assert Wepp.has_run.fget(wepp)
    from wepp_runner import wepp_rs_runner

    def only_receipt(path):
        assert path == receipt
        return original_digest(path)

    original_digest = forest.digest
    with monkeypatch.context() as patch:
        patch.setattr(wepp_rs_runner, "digest", only_receipt)
        patch.setattr(forest, "digest", only_receipt)
        assert Wepp.has_run.fget(wepp)
        forest.check_skipped_stage(wepp, routed=True)
        forest.load_generation(tmp_path, wepp=wepp, completed=True)

    # Detect same-size edits even after restoring mtime, and accept a byte-identical restore.
    for path in (output / "H1.hbp", receipt.parent / "ebe_pw0.parquet", summary):
        info = path.stat()
        before = path.read_bytes()
        path.write_bytes(before[:-1] + bytes([before[-1] ^ 1]))
        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
        assert not Wepp.has_run.fget(wepp)
        path.write_bytes(before)
        assert Wepp.has_run.fget(wepp)

    # Old records have digests only. They still check contents.
    state = forest._state(tmp_path)
    data = forest._read(state)
    del data["record"]["identities"], data["routed_identities"], data["summary_identity"]
    del data["input_identities"], data["watershed_identities"]
    forest._write(state, data)
    assert Wepp.has_run.fget(wepp)
    hill = output / "H1.hbp"
    before = hill.read_bytes()
    hill.write_bytes(b"changed")
    assert not Wepp.has_run.fget(wepp)
    hill.write_bytes(before)
    (runs / "phosphorus.txt").touch()
    assert not Wepp.has_phosphorus.fget(wepp)
    original_unlink = Path.unlink

    def interrupt(path, *args, **kwargs):
        if path.name == "loss_pw0.out.parquet":
            assert not Wepp.has_run.fget(wepp)
            assert receipt.is_file()
            raise InterruptedError("interrupted retirement")
        return original_unlink(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "unlink", interrupt)
        with pytest.raises(InterruptedError):
            forest.run_hills(wepp, 1)
    assert not Wepp.has_run.fget(wepp)
    forest.complete(wepp)
    (receipt.parent / "ebe_pw0.parquet").unlink()
    assert not Wepp.has_run.fget(wepp)


def test_cancelled_before_dispatch(tmp_path):
    runs = project(tmp_path)
    model = runner(runs)
    model.cancelled = lambda: True
    with pytest.raises(TimeoutError, match="cancelled"):
        model.hillslopes([1], admitted=inspect_controls(runs, (1,)))
    assert not model.output.exists()


@pytest.mark.parametrize("requested", [None, RELEASE, f"candidates/{RELEASE}/{RELEASE}"])
def test_unavailable_effective_selection(requested, tmp_path, monkeypatch):
    monkeypatch.setattr("wepp_runner.wepp_runner.wepp_bin_dir", str(tmp_path))
    from types import SimpleNamespace
    from wepppy.nodb.wepp_binary_policy import validate_project_wepp_binary_selection
    with pytest.raises(ValueError, match="not installed"):
        validate_project_wepp_binary_selection(SimpleNamespace(wepp_bin=RELEASE), requested)


def test_no_prep_admission_pins_checkout_and_mapping(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from wepppy.nodb.core import forest
    runs = project(tmp_path)
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 11)
    wepp = SimpleNamespace(wepp_bin=RELEASE, runs_dir=str(runs), wd=str(tmp_path), run_wepp_watershed=True,
                           watershed_instance=SimpleNamespace(translator_factory=lambda: translator))
    kwargs = dict(prepared=True, watershed_only=False)
    original = forest.admission(wepp, **kwargs)
    parent = SimpleNamespace(meta={"forest": original}, id="attempt")
    soil = runs / "p1.sol"
    source = soil.read_bytes()
    soil.write_bytes(source + b" ")
    with pytest.raises(ValueError, match="checkout changed"):
        forest.bind_queue(parent, wepp, **kwargs)
    soil.write_bytes(source)
    translator.top = lambda wepp: 21
    with pytest.raises(ValueError, match="checkout changed"):
        forest.bind_queue(parent, wepp, **kwargs)


@pytest.mark.parametrize("binary", [RELEASE + "_hill", "wepp_forest_rs_261221", "wepp_forest_rs_261220", "wepp_unknown", "", "../latest"])
def test_saved_invalid_binary_rejected_before_cleanup(binary):
    from types import SimpleNamespace
    from wepppy.nodb.wepp_binary_policy import require_execution_binary
    wepp = SimpleNamespace(wepp_bin=binary)
    for requested in (None, binary):
        with pytest.raises(ValueError, match="not installed"):
            require_execution_binary(wepp, requested)


@pytest.mark.parametrize("alias", [None, "latest", "wepp"])
def test_missing_alias_binary(tmp_path, monkeypatch, alias):
    from types import SimpleNamespace
    from wepp_runner import wepp_runner
    from wepppy.nodb.wepp_binary_policy import require_execution_binary
    monkeypatch.setattr(wepp_runner, "wepp_bin_dir", str(tmp_path))
    with pytest.raises(ValueError, match="unavailable"):
        require_execution_binary(SimpleNamespace(wepp_bin=alias))

def test_proposed_forest_admission_and_engine_change(tmp_path):
    from types import SimpleNamespace
    from wepppy.nodb.wepp_binary_policy import submission_metadata, verify_submission
    runs = project(tmp_path)
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 11)
    w = SimpleNamespace(wepp_bin="wepp_261210", runs_dir=str(runs), wd=str(tmp_path),
                        run_wepp_watershed=False, watershed_instance=SimpleNamespace(translator_factory=lambda: translator))
    payload = {"wepp_bin": RELEASE, "checkbox_wepp_watershed": True}

    def admit(**changes):
        return submission_metadata(w, dict(payload, **changes), prepared=True, watershed_only=False)

    with pytest.raises(ValueError, match="hillslope-only"):
        admit(checkbox_wepp_watershed=False)
    with pytest.raises(ValueError, match="phosphorus"):
        admit(phosphorus_opts_sediment=1)
    with pytest.raises(ValueError, match="600"):
        admit(dtchr_override=60)
    job = SimpleNamespace(meta=admit())
    with pytest.raises(ValueError, match="changed after submission"):
        verify_submission(w, job, prepared=True)
    w.wepp_bin = RELEASE
    w.run_wepp_watershed = True
    verify_submission(w, job, prepared=True)
    w.climate_instance = SimpleNamespace(is_single_storm=True)
    with pytest.raises(ValueError, match="continuous"):
        verify_submission(w, job, prepared=True)


def test_forest_queue_uses_joined_outputs_once(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock, call
    from wepppy.nodb.core import forest
    from wepppy.rq import wepp_rq_stage_post as stage

    runs = project(tmp_path)
    output = runs.parent / "output"
    interchange = output / "interchange"
    export = tmp_path / "export"
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 41)
    wepp = SimpleNamespace(
        wepp_bin=RELEASE, runs_dir=str(runs), output_dir=str(output), wd=str(tmp_path),
        export_dir=str(export), run_wepp_watershed=True, report_return_periods=Mock(),
        watershed_instance=SimpleNamespace(translator_factory=lambda: translator),
    )
    docs = Mock()
    monkeypatch.setattr(stage, "get_current_job", lambda: SimpleNamespace(id="test"))
    monkeypatch.setattr(stage, "get_wd", lambda _: str(tmp_path))
    monkeypatch.setattr(stage.Wepp, "getInstance", lambda _: wepp)
    monkeypatch.setattr(stage.StatusMessenger, "publish", Mock())
    monkeypatch.setattr(stage, "generate_interchange_documentation", docs)
    monkeypatch.setattr(stage, "request_catalog_refresh", Mock())
    monkeypatch.setattr(stage, "wait_for_paths", Mock(side_effect=AssertionError))
    monkeypatch.setattr(stage, "wait_for_path", Mock(side_effect=AssertionError))

    forest.run_hills(wepp, 2)
    stage._build_totalwatsed3_rq("test")
    docs.assert_not_called()
    forest.run_watershed(wepp)
    ebe = interchange / "ebe_pw0.parquet"
    original = ebe.read_bytes()
    ebe.write_bytes(b"changed")
    with pytest.raises(ValueError, match="watershed publication changed"):
        stage._analyze_return_periods_rq("test")
    wepp.report_return_periods.assert_not_called()
    ebe.write_bytes(original)
    stage._analyze_return_periods_rq("test")
    docs.assert_called_once_with(interchange)
    wepp.report_return_periods.assert_called_once_with(meoization=False, wait_for_inputs=False)
    assert wepp.report_return_periods.return_value.export_tsv_summary.call_args_list == [
        call(export / "return_periods.tsv"),
        call(export / "return_periods_extraneous.tsv", extraneous=True),
    ]


def test_omni_routes_external_pass_once(tmp_path, monkeypatch):
    from wepp_runner.forest_controls import read_watershed

    source = project(tmp_path / "source")
    parent = runner(source)
    parent.hillslopes([1], admitted=inspect_controls(source, (1,)))
    hbp = parent.output / "H1.hbp"
    original = hbp.read_bytes()
    runs = project(tmp_path / "contrast")
    control = read_watershed(runs)
    control["inputs"]["hillslopes_block"][0]["pass_file"] = os.path.relpath(hbp, runs)
    control["outputs"]["outlet_timing"] = True
    control["routing"] = {"trace_hillslope_sediment": True}
    write_control(runs, "pw0", control)
    model = runner(runs)
    launches = []
    run = ForestRunner._run

    def capture(self, args):
        launches.append(args[1:])
        return run(self, args)

    monkeypatch.setattr(ForestRunner, "_run", capture)
    model.contrast()
    with pytest.raises(ValueError, match="fresh"):
        model.contrast()
    assert launches == [
        ["watershed", "pw0.run.toml", "../output", "--pass-memory-mib", "6144", "--threads", "2"],
    ]
    assert hbp.read_bytes() == original
    assert not list(model.output.glob("*.hbp"))
    tables = model.output / "interchange"
    assert pq.read_table(tables / "loss_pw0.out.parquet").num_rows
    assert pq.read_table(tables / "sediment_delivery.hill.parquet").num_rows == 1
    assert not list(tables.glob("*totalwatsed*"))


def tracer(**changes):
    return dict({"id": "TP", "name": 'Total "phosphorus" <P>', "surface_mg_l": 0.003,
                 "lateral_mg_l": 0.004, "baseflow_mg_l": 0.005, "sediment_mg_kg": 1000.0}, **changes)


def write_panel(runs, hill, rows):
    from wepp_runner.pollutants import panel_text

    write_control(runs, *make_control(years=1, hill=hill, options={"pmetpara": "pmetpara.txt"},
                                      hourly=True, pollutants=True))
    (runs / f"p{hill}.pollutants.toml").write_text(panel_text(rows))


@pytest.mark.parametrize("rows", [
    [], [tracer(), tracer()], [tracer(name=" ")], [tracer(id="")], [tracer(extra=1)],
    [tracer(surface_mg_l=True)], [tracer(lateral_mg_l=-1)], [tracer(baseflow_mg_l=float("nan"))],
    [tracer(sediment_mg_kg=float("inf"))], [tracer(surface_mg_l=10**1000)],
])
def test_invalid_pollutant_panel(rows):
    from wepp_runner.pollutants import validate_panel

    with pytest.raises(ValueError):
        validate_panel(rows)


def test_input_panel_scope_and_identity(tmp_path):
    from wepp_runner.pollutants import parse_panel

    runs = project(tmp_path)
    with pytest.raises(ValueError, match="hourly"):
        make_control(years=1, options={}, hill=1, pollutants=True)
    with pytest.raises(ValueError, match="hourly"):
        make_control(years=1, options={}, ids=[1], hourly=True, pollutants=True)
    write_panel(runs, 1, [tracer()])
    source = runs / "p1.pollutants.toml"
    actual = inspect_controls(runs, (1,))
    assert actual["pollutants"] == {1: [tracer()]}
    assert source.name in actual["files"]
    with pytest.raises(ValueError, match="Expected"):
        parse_panel(b"unexpected = true\n" + source.read_bytes())
    source.write_text(source.read_text().replace("0.003", "0.008"))
    with pytest.raises(ValueError, match="changed since admission"):
        runner(runs).hillslopes([1], admitted=actual)
    alias = runs / "alias"
    source.rename(alias)
    source.symlink_to(alias)
    with pytest.raises(ValueError, match="regular pollutant"):
        inspect_controls(runs, (1,))
    source.unlink()
    source.hardlink_to(alias)
    with pytest.raises(ValueError, match="regular pollutant"):
        inspect_controls(runs, (1,))
    source.unlink()
    with pytest.raises(ValueError, match="p1.pollutants.toml"):
        inspect_controls(runs, (1,))
    alias.rename(source)
    soil = runs / "p1.sol"
    soil.unlink()
    soil.symlink_to(source)
    with pytest.raises(ValueError, match="aliases"):
        inspect_controls(runs, (1,))


def test_spatial_pollutants_and_contrast(tmp_path):
    from wepp_runner.forest_controls import read_watershed
    from wepp_runner.wepp_rs_runner import watershed_tables

    runs = project(tmp_path / "source", leap=True)
    for suffix in ("cli", "sol", "slp", "man"):
        shutil.copy(runs / f"p1.{suffix}", runs / f"p2.{suffix}")
    ids = (1, 2)
    other = tracer(id="Cd", name="Cadmium", surface_mg_l=0)
    write_panel(runs, 1, [tracer(), other])
    write_control(runs, *make_control(years=1, hill=2, options={}, hourly=True))
    with pytest.raises(ValueError, match="same pollutant"):
        inspect_controls(runs, ids)
    write_panel(runs, 2, [tracer(name="Other"), other])
    with pytest.raises(ValueError, match="names differ"):
        inspect_controls(runs, ids)
    write_panel(runs, 2, [other, tracer(surface_mg_l=0.006)])
    write_control(runs, *make_control(years=1, ids=ids, options={"pmetpara": "pmetpara.txt"}))
    (runs / "pw0.str").write_text("99.1\n2 2 0 1 0 0 0 0 0 0\n")
    (runs / "chan.inp").write_text("1 600\n0\n1\n3\n")
    model = runner(runs)
    generation = model.hillslopes(ids, admitted=inspect_controls(runs, ids))
    assert generation.pollutants == {"years": [2000], "ids": ["Cd", "TP"]}
    assert "interchange/pollutant.hill.parquet" in generation.hashes
    assert (model.output / "H1.hbp").read_bytes()[:12] == b"WFPHBP01\x02\x00\x03\x00"
    hashes = model.watershed(generation, admitted=inspect_controls(runs, ids, watershed=True))
    assert set(hashes) == watershed_tables(generation.pollutants)
    tables = model.output / "interchange"
    hill = tables / "pollutant.hill.parquet"
    rows = pq.read_table(hill).to_pylist()
    loads = {r["wepp_id"]: r["surface_kg"] for r in rows if r["constituent_id"] == "TP"}
    assert loads[2] == 2 * loads[1] > 0
    contrast = project(tmp_path / "contrast", leap=True)
    for name in ("pw0.str", "chan.inp"):
        shutil.copy(runs / name, contrast / name)
    doc = read_watershed(runs)
    for block in doc["inputs"]["hillslopes_block"]:
        block["pass_file"] = os.path.relpath(runs / block["pass_file"], contrast)
    write_control(contrast, "pw0", doc)
    published = runner(contrast).contrast(pollutants=generation.pollutants)
    assert set(published) == {"pollutant.channel.parquet", "pollutant.outlet.parquet"}
    for name, value in published.items():
        assert value == hashes[name]
    outlet = tables / "pollutant.outlet.parquet"
    days = pq.read_table(outlet)
    assert len(days) == 732
    pq.write_table(days.drop(["dissolved_mg_l"]), outlet)
    with pytest.raises(ValueError, match="schema"):
        model.watershed_hashes(model.output, pollutants=generation.pollutants)
    altered = days.to_pylist()
    altered[0]["wepp_id"] = 99
    pq.write_table(type(days).from_pylist(altered, schema=days.schema), outlet)
    with pytest.raises(ValueError, match="Unknown wepp_id"):
        model.watershed_hashes(model.output, pollutants=generation.pollutants)
    pq.write_table(days.take([0, 0, *range(2, len(days))]), outlet)
    with pytest.raises(ValueError, match="Duplicate"):
        model.watershed_hashes(model.output, pollutants=generation.pollutants)
    pq.write_table(days.slice(1), outlet)
    with pytest.raises(ValueError, match="row count"):
        model.watershed_hashes(model.output, pollutants=generation.pollutants)
    outlet.unlink()
    with pytest.raises(ValueError, match="missing"):
        model.watershed_hashes(model.output, pollutants=generation.pollutants)
    hill.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed Forest source"):
        generation.verify(model.output)


def test_pollutant_outlet_independent_of_reporting_gauges(tmp_path):
    runs = project(tmp_path)
    ids = (1, 2, 3)
    for i in ids:
        if i != 1:
            for ext in ("cli", "slp", "sol", "man"):
                shutil.copy(runs / f"p1.{ext}", runs / f"p{i}.{ext}")
        write_panel(runs, i, [tracer()])
    write_control(
        runs, *make_control(years=1, ids=ids, options={"pmetpara": "pmetpara.txt"})
    )
    # WEPP-Forest tests/parquet.rs::headwaters
    p = runs / "pw0.sol"
    p.write_text(
        "7778.0\ncomments: test\n3 1\n" + p.read_text().split("1 1\n", 1)[1] * 3
    )
    p = runs / "pw0.man"
    p.write_text(
        p.read_text().split("description 3", 1)[0].replace("98.4\n1\n", "98.4\n3\n", 1)
        + "description 3\n3\n"
        + "1\n" * 11
    )
    p = runs / "pw0.chn"
    p.write_text("99.1\n3\n4\n1.5\n" + p.read_text().split("1.5\n", 1)[1] * 3)
    (runs / "pw0.str").write_text(
        "99.1\n2 0 0 1 0 0 0 0 0 0\n2 0 0 2 0 0 0 0 0 0\n2 3 0 0 4 5 0 0 0 0\n"
    )
    (runs / "pw0.slp").write_text(
        "99.1\n3\n66.844 0.7\n2 894.0\n0.0, 0.03 1.0, 0.03\n22.0 1.2\n2 30.0\n0.0, 0.1 1.0, 0.1\n44.0 2.0\n2 50.0\n0.0, 0.05 1.0, 0.05\n"
    )
    (runs / "chan.inp").write_text("1 600\n0\n3\n6 4 5\n")
    model = runner(runs)
    gen = model.hillslopes(ids, admitted=inspect_controls(runs, ids))
    model.watershed(gen, admitted=inspect_controls(runs, ids, watershed=True))
    tables = model.output / "interchange"
    gauges = pq.read_table(tables / "ebe_pw0.parquet")["element_id"]
    outlet = pq.read_table(tables / "pollutant.outlet.parquet")["wepp_id"]
    assert set(gauges.to_pylist()) == {4, 5, 6}
    assert outlet.to_pylist() == [6] * 365


def test_pasted_custom_name_survives_toml_and_native_execution(tmp_path):
    from wepp_runner.pollutants import parse_panel

    runs = project(tmp_path)
    rows = [tracer(id=r"Group\x1", name="Cu\u00a0oxide • µg \x7f")]
    write_panel(runs, 1, rows)
    assert parse_panel((runs / "p1.pollutants.toml").read_bytes()) == rows
    generation = runner(runs).hillslopes([1], admitted=inspect_controls(runs, [1]))
    assert generation.pollutants["ids"] == [rows[0]["id"]]


def test_source_attribution_reroute_and_retirement(tmp_path):
    from types import SimpleNamespace
    from wepp_runner.forest_controls import read_watershed
    from wepp_runner.forest_release import MODEL, MODEL_132, RELEASE_132, recorded_model
    from wepppy.nodb.core import forest
    from wepppy.wepp.interchange.interchange_documentation import generate_interchange_documentation

    runs = project(tmp_path)
    translator = SimpleNamespace(iter_wepp_sub_ids=lambda: [1], top=lambda wepp: 41)
    wepp = SimpleNamespace(wepp_bin=RELEASE, runs_dir=str(runs), wd=str(tmp_path),
                           watershed_instance=SimpleNamespace(translator_factory=lambda: translator))
    state = forest._state(tmp_path)
    tables = runs.parent / "output/interchange"
    daily, annual = tables / forest.DAILY, tables / forest.ANNUAL
    forest.run_hills(wepp, 2)
    forest.aggregate(wepp)
    wepp.run_frost = wepp.run_snow = wepp.run_baseflow = False
    wepp.run_pmet = True
    wepp.climate_instance = SimpleNamespace(is_single_storm=False, input_years=1)
    hill = (runs / "p1.run.toml").read_bytes()
    other = tables / "other.txt"
    other.write_text("keep")
    physical = None
    for cutoff in (None, 0, 20000, None):
        wepp.trace_hillslope_sediment = cutoff is not None
        wepp.hillslope_event_threshold_kg = 100 if cutoff is None else cutoff
        forest.prepare(wepp, watershed=True)
        control = read_watershed(runs)
        assert control.get("routing") == (None if cutoff is None else {
            "trace_hillslope_sediment": True, "hillslope_event_threshold_kg": cutoff,
        })
        assert (runs / "p1.run.toml").read_bytes() == hill
        forest.run_watershed(wepp)
        assert recorded_model(tables) is None
        doc = generate_interchange_documentation(tables)
        assert MODEL["source_url"] in doc and MODEL["source_doi"] in doc and MODEL["source_sha256"] in doc
        assert daily.name in doc and (annual.name in doc) == (cutoff is not None)
        forest.complete(wepp)
        data = forest._read(state)
        assert data["trace_threshold_kg"] == cutoff
        assert recorded_model(tables) == data["model"] == MODEL
        paths = {f["path"] for f in json.loads((tmp_path / "_query_engine/catalog.json").read_bytes())["files"]}
        assert str(daily.relative_to(tmp_path)) in paths
        assert (str(annual.relative_to(tmp_path)) in paths) == (cutoff is not None) == annual.exists()
        routed = {k: v for k, v in data["routed"].items() if k != annual.name}
        if physical is None:
            physical = routed
        assert physical == routed
        assert other.read_text() == "keep"
        if cutoff is not None:
            report = pq.read_table(annual)
            assert float(report.schema.metadata[b"hillslope_event_threshold_kg"]) == cutoff
            assert report["outlet_delivery_kg"].to_pylist() == [pytest.approx(0 if cutoff else 4816.457, abs=0.001)]
            assert report["wepp_id"].to_pylist() == [1]
            # Reconstruct the 1.3.2 receipt over the unchanged sediment products.
            forest._write(state, dict(data, release=RELEASE_132))
            assert recorded_model(tables) is None
            with pytest.raises(ValueError, match="provenance"):
                forest.load_generation(tmp_path, completed=True)
            forest._write(state, dict(data, release=RELEASE_132, model=MODEL_132))
            assert recorded_model(tables) == MODEL_132
            forest.load_generation(tmp_path, completed=True)
            with pytest.raises(ValueError, match="provenance"):
                forest.load_generation(tmp_path, wepp=wepp)
            saved = annual.read_bytes()
            annual.unlink()
            assert recorded_model(tables) is None
            with pytest.raises(ValueError, match="Incomplete"):
                forest.load_generation(tmp_path, completed=True)
            annual.write_bytes(saved)
            assert recorded_model(tables) == MODEL_132
            forest._write(state, data)
            assert recorded_model(tables) == MODEL
            with pytest.raises(ValueError, match="threshold"):
                ForestRunner.watershed_hashes(tables.parent, threshold=cutoff + 1)
    annual.write_bytes(b"unowned")
    assert recorded_model(tables) is None
    with pytest.raises(ValueError, match="annual sediment"):
        forest.run_watershed(wepp)
    assert annual.read_bytes() == b"unowned" and daily.exists()
    annual.unlink()
    original = daily.read_bytes()
    daily.write_bytes(b"malformed")
    assert recorded_model(tables) is None
    with pytest.raises(ValueError):
        forest.run_watershed(wepp)
    daily.unlink()
    with pytest.raises(FileNotFoundError):
        forest.load_generation(tmp_path, completed=True)
    daily.write_bytes(original)
    data["model"]["source_url"] = "https://example.invalid/forged"
    forest._write(state, data)
    assert recorded_model(tables) is None
    with pytest.raises(ValueError, match="provenance"):
        forest.run_watershed(wepp)
    # Reconstruct the previous inventory from unchanged physical results.
    other.unlink()
    daily.unlink()
    data["release"] = "wepp_forest_rs_261220"
    del data["model"], data["trace_threshold_kg"], data["routed"][daily.name], data["routed_identities"][daily.name]
    forest._write(state, data)
    assert forest.has_run(tables.parent)
    assert recorded_model(tables) is None
    with pytest.raises(ValueError, match="release"):
        forest.run_watershed(wepp)
    forest.run_hills(wepp, 1)
    assert forest._read(state)["model"] == MODEL
    assert not (tables / "loss_pw0.out.parquet").exists()


def test_snow_albedo_controls_and_independent_reroute(tmp_path, monkeypatch):
    import tomllib
    from types import SimpleNamespace
    from wepp_runner import forest_release
    from wepppy.nodb.core import forest
    from wepppy.nodb.core.wepp import SnowOpts

    runs = project(tmp_path)
    wepp = SimpleNamespace(
        wd=str(tmp_path), wepp_bin=RELEASE, runs_dir=str(runs), run_frost=False,
        run_baseflow=False, run_pmet=True, run_snow=True, run_wepp_ui=True,
        snow_opts=SnowOpts(), climate_instance=SimpleNamespace(is_single_storm=False, input_years=1),
        watershed_instance=SimpleNamespace(translator_factory=lambda: SimpleNamespace(iter_wepp_sub_ids=lambda: [1])),
    )
    hill, channel = runs / "p1.run.toml", runs / "pw0.run.toml"
    def inputs(path):
        return tomllib.loads(path.read_text())["inputs"]

    del wepp.snow_opts.albedo  # A legacy NoDb record.
    forest.prepare(wepp)
    assert inputs(hill)["snow"] == {"rst": 0., "newsnw": 100., "ssd": 250.}
    wepp.snow_opts.albedo = 0.7
    with pytest.raises(ValueError, match="snow albedo support"):
        forest.prepare(wepp)
    forest.prepare(wepp, snow=False)
    assert "snow" not in inputs(hill)

    # Simulate only the capability of a later release. Keep real TOML writers.
    monkeypatch.setattr(forest_release, "verify_files", lambda directory: {"snow_albedo_supported": True})
    forest.prepare(wepp)
    assert inputs(hill)["snow"]["albedo"] == 0.7
    before = hill.read_bytes()
    wepp.snow_opts.albedo = 0.
    forest.prepare(wepp, watershed=True)
    assert inputs(channel)["snow"]["albedo"] == 0.
    assert hill.read_bytes() == before


def test_sediment_tracing_requires_advertised_sidecar(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from wepp_runner import forest_release
    from wepppy.nodb.core import forest

    wepp = SimpleNamespace(trace_hillslope_sediment=True, hillslope_event_threshold_kg=float("nan"))
    with pytest.raises(ValueError, match="minimum daily export"):
        forest.sediment_routing(wepp, RELEASE)
    assert forest.sediment_routing(wepp, RELEASE, {"trace_hillslope_sediment": False}) is None
    assert forest.sediment_routing(wepp, RELEASE, {"hillslope_event_threshold_kg": 0})["hillslope_event_threshold_kg"] == 0
    monkeypatch.setattr(forest.wepp_runner, "wepp_bin_dir", str(tmp_path))
    assert not forest.tracing_supported(RELEASE)
    path = tmp_path / (RELEASE + ".json")
    path.write_text("malformed")
    assert not forest.tracing_supported(RELEASE)
    metadata = json.loads((PAIR / path.name).read_text())
    for name, value in (("hillslope_sediment_tracing_supported", False),
                        ("hillslope_sediment_event_threshold_supported", False),
                        ("hillslope_sediment_tracing_version", True)):
        path.write_text(json.dumps(dict(metadata, features=dict(metadata["features"], **{name: value}))))
        monkeypatch.setitem(forest_release.SIDECARS, RELEASE, forest_release.digest(path))
        assert not forest.tracing_supported(RELEASE)
        with pytest.raises(ValueError, match="tracing support"):
            forest.sediment_routing(wepp, RELEASE, {"hillslope_event_threshold_kg": 0})
