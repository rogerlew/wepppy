from __future__ import annotations

import errno
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

import wepppy.nodb.core.wepp as wepp_module
from wepppy.nodb.core.wepp import ClimateMode, Wepp

pytestmark = pytest.mark.unit

_RETRYABLE_ERRNOS = [errno.EBUSY, errno.ENOTEMPTY, errno.EACCES]
if hasattr(errno, "ESTALE"):
    _RETRYABLE_ERRNOS.append(errno.ESTALE)


class _DummyLogger:
    def warning(self, *_args: object, **_kwargs: object) -> None:
        return None

    def error(self, *_args: object, **_kwargs: object) -> None:
        return None

    def info(self, *_args: object, **_kwargs: object) -> None:
        return None


@pytest.fixture(autouse=True)
def _disable_cleanup_backoff_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wepp_module, "sleep", lambda _seconds: None)


def _make_detached_wepp(tmp_path: Path) -> Wepp:
    wd = tmp_path / "ab" / "ab-run"
    wd.mkdir(parents=True, exist_ok=True)
    wepp = object.__new__(Wepp)
    wepp.wd = str(wd)
    wepp.logger = _DummyLogger()
    return wepp


def _create_dirty_dirs(wepp: Wepp) -> None:
    for path in (
        Path(wepp.runs_dir),
        Path(wepp.output_dir),
        Path(wepp.plot_dir),
        Path(wepp.stats_dir),
        Path(wepp.fp_runs_dir),
        Path(wepp.fp_output_dir),
    ):
        path.mkdir(parents=True, exist_ok=True)
        (path / "old.txt").write_text("stale", encoding="utf-8")


def _set_climate(
    monkeypatch: pytest.MonkeyPatch,
    *,
    mode: ClimateMode | None,
    storms: list[dict[str, str]] | None = None,
) -> None:
    monkeypatch.setattr(
        Wepp,
        "climate_instance",
        property(
            lambda _self: SimpleNamespace(
                climate_mode=mode,
                ss_batch_storms=list(storms or []),
            )
        ),
    )


def test_clean_uses_rename_fallback_when_rmtree_stays_busy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)

    real_rmtree = shutil.rmtree

    def _flaky_rmtree(path: str) -> None:
        path_text = str(path)
        if path_text == wepp.runs_dir:
            raise OSError(errno.EBUSY, "Device or resource busy")
        if path_text.startswith(f"{wepp.runs_dir}.stale."):
            raise OSError(errno.EBUSY, "stale handle still open")
        real_rmtree(path)

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _flaky_rmtree)

    wepp.clean()

    for path in (
        Path(wepp.runs_dir),
        Path(wepp.output_dir),
        Path(wepp.plot_dir),
        Path(wepp.stats_dir),
        Path(wepp.fp_runs_dir),
        Path(wepp.fp_output_dir),
    ):
        assert path.exists()
        assert not (path / "old.txt").exists()

    stale_dirs = list(Path(wepp.wepp_dir).glob("runs.stale.*"))
    assert len(stale_dirs) == 1


def test_clean_raises_runtime_error_when_rename_fallback_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    Path(wepp.runs_dir).mkdir(parents=True, exist_ok=True)
    _set_climate(monkeypatch, mode=None)

    def _always_busy_rmtree(_path: str) -> None:
        raise OSError(errno.EBUSY, "Device or resource busy")

    def _rename_fails(_src: str, _dst: str) -> None:
        raise OSError(errno.EBUSY, "rename failed")

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _always_busy_rmtree)
    monkeypatch.setattr("wepppy.nodb.core.wepp.os.replace", _rename_fails)

    with pytest.raises(RuntimeError, match="Failed to clean directory"):
        wepp.clean()


def test_clean_fails_fast_on_non_retryable_cleanup_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    Path(wepp.runs_dir).mkdir(parents=True, exist_ok=True)
    _set_climate(monkeypatch, mode=None)

    replace_calls: list[tuple[str, str]] = []

    def _non_retryable_rmtree(_path: str) -> None:
        raise OSError(errno.EIO, "I/O error")

    def _record_replace(src: str, dst: str) -> None:
        replace_calls.append((src, dst))

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _non_retryable_rmtree)
    monkeypatch.setattr("wepppy.nodb.core.wepp.os.replace", _record_replace)

    with pytest.raises(RuntimeError, match="Failed to clean directory"):
        wepp.clean()

    assert replace_calls == []


def test_clean_retries_then_succeeds_without_rename_fallback(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)

    real_rmtree = shutil.rmtree
    runs_rmtree_calls = {"count": 0}
    replace_calls: list[tuple[str, str]] = []

    def _rmtree_one_retry(path: str) -> None:
        path_text = str(path)
        if path_text == wepp.runs_dir:
            runs_rmtree_calls["count"] += 1
            if runs_rmtree_calls["count"] == 1:
                raise OSError(errno.EBUSY, "Device or resource busy")
        real_rmtree(path)

    def _record_replace(src: str, dst: str) -> None:
        replace_calls.append((src, dst))

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _rmtree_one_retry)
    monkeypatch.setattr("wepppy.nodb.core.wepp.os.replace", _record_replace)

    wepp.clean()

    assert runs_rmtree_calls["count"] == 2
    assert replace_calls == []
    assert list(Path(wepp.wepp_dir).glob("runs.stale.*")) == []


def test_clean_handles_rmtree_filenotfound_race(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)

    real_rmtree = shutil.rmtree

    def _rmtree_with_disappearing_dir(path: str) -> None:
        if str(path) == wepp.runs_dir:
            real_rmtree(path)
            raise FileNotFoundError(path)
        real_rmtree(path)

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _rmtree_with_disappearing_dir)

    wepp.clean()

    assert Path(wepp.runs_dir).exists()
    assert not Path(wepp.runs_dir, "old.txt").exists()
    assert list(Path(wepp.wepp_dir).glob("runs.stale.*")) == []


def test_clean_handles_replace_filenotfound_race(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)

    real_rmtree = shutil.rmtree
    real_replace = os.replace

    def _always_busy_runs_dir(path: str) -> None:
        if str(path) == wepp.runs_dir:
            raise OSError(errno.EBUSY, "Device or resource busy")
        real_rmtree(path)

    def _replace_disappearing_src(src: str, dst: str) -> None:
        if src == wepp.runs_dir:
            if Path(src).exists():
                real_rmtree(src)
            raise FileNotFoundError(src)
        real_replace(src, dst)

    monkeypatch.setattr("wepppy.nodb.core.wepp.shutil.rmtree", _always_busy_runs_dir)
    monkeypatch.setattr("wepppy.nodb.core.wepp.os.replace", _replace_disappearing_src)

    wepp.clean()

    assert Path(wepp.runs_dir).exists()
    assert not Path(wepp.runs_dir, "old.txt").exists()
    assert list(Path(wepp.wepp_dir).glob("runs.stale.*")) == []


def test_clean_propagates_makedirs_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)

    real_makedirs = os.makedirs

    def _failing_makedirs(path: str, mode: int = 0o777, exist_ok: bool = False) -> None:
        if str(path) == wepp.runs_dir:
            raise OSError(errno.EACCES, "Permission denied")
        real_makedirs(path, mode=mode, exist_ok=exist_ok)

    monkeypatch.setattr("wepppy.nodb.core.wepp.os.makedirs", _failing_makedirs)

    with pytest.raises(OSError) as exc_info:
        wepp.clean()

    assert exc_info.value.errno == errno.EACCES


def test_clean_single_storm_batch_creates_ss_batch_output_dirs(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wepp = _make_detached_wepp(tmp_path)
    _create_dirty_dirs(wepp)
    _set_climate(
        monkeypatch,
        mode=ClimateMode.SingleStormBatch,
        storms=[
            {"ss_batch_key": "storm-a"},
            {"ss_batch_key": "storm-b"},
        ],
    )

    wepp.clean()

    assert Path(wepp.output_dir, "storm-a").is_dir()
    assert Path(wepp.output_dir, "storm-b").is_dir()


@pytest.mark.parametrize("err_no", _RETRYABLE_ERRNOS)
def test_cleanup_retryable_errno_matrix(err_no: int) -> None:
    assert wepp_module._is_cleanup_retryable(OSError(err_no, "retryable"))


def test_cleanup_retryable_errno_matrix_excludes_non_retryable() -> None:
    assert not wepp_module._is_cleanup_retryable(OSError(errno.EIO, "non-retryable"))


@pytest.fixture
def manual_forest(tmp_path, monkeypatch):
    from wepppy.nodb.core import forest
    from wepppy.nodb.mods.weppwq import WeppWq

    wepp = _make_detached_wepp(tmp_path)
    wepp._wepp_bin = forest.RELEASE
    _create_dirty_dirs(wepp)
    _set_climate(monkeypatch, mode=None)
    runs = Path(wepp.runs_dir)
    (runs / "chem").mkdir()
    inputs = ["crop", "cropReferenceNumbers.dat", "fert", "pest", "air", "chem/p2.chm", "p2.chmmgt"]
    for name in inputs:
        (runs / name).write_text(name)
    controls = {"2": """schema_version = 1
[files]
crop_database = "crop"
pesticide_database = "pest"
fertilizer_database = "fert"
atmospheric_deposition = "air"
[[ofe]]
id = 1
soil_chemistry = "chem/p2.chm"
management = "p2.chmmgt"
"""}
    Path(wepp.wd, WeppWq.filename).touch()
    wq = SimpleNamespace(controls=controls, config_get_str=lambda *args: "manual")
    monkeypatch.setattr(WeppWq, "for_run", lambda wd: wq)
    monkeypatch.setattr(forest, "hill_ids", lambda model: (1, 2, 3))
    return wepp, runs, inputs, controls


def test_forest_manual_cleanup_preserves_only_declared_files(manual_forest):
    wepp, runs, inputs, _ = manual_forest
    for _ in range(2):
        for name in ("p2.run.toml", "p2.wq.csv", "chem/stale", "p2.wq"):
            (runs / name).write_text("stale")
        (runs / "other").symlink_to(runs / "chem")
        wepp.clean()
        assert {str(p.relative_to(runs)) for p in runs.rglob("*") if p.is_file()} == set(inputs)
        assert all((runs / name).read_text() == name for name in inputs)
        assert not (runs / "other").is_symlink()
        assert not list(Path(wepp.output_dir).iterdir())


@pytest.mark.parametrize("bad", ["missing", "../air", "/tmp/air", "p2.sol", "p2.run.toml", "p2.wq.csv",
                                 "chan.inp", "link", "hardlink", "dir/p2.chm", "tcr.txt", "cancov.txt", "simfire.txt", "firedate.txt"])
def test_forest_manual_invalid_staging_does_not_clean(manual_forest, bad):
    wepp, runs, _, controls = manual_forest
    (runs / "link").symlink_to("pest")
    (runs / "dir").symlink_to("chem")
    (runs / "hardlink").hardlink_to(runs / "old.txt")
    for name in ("p2.sol", "p2.run.toml", "p2.wq.csv", "chan.inp", "tcr.txt", "cancov.txt", "simfire.txt", "firedate.txt"):
        (runs / name).touch()
    controls["2"] = controls["2"].replace('"air"', f'"{bad}"')
    with pytest.raises(ValueError, match="WEPP-WQ"):
        wepp.clean()
    assert (runs / "old.txt").is_file()
    assert Path(wepp.output_dir, "old.txt").is_file()


def test_saved_manual_inputs_block_incompatible_full_run_before_cleanup(manual_forest, monkeypatch):
    from wepppy.nodb import wepp_binary_policy as policy

    wepp, runs, inputs, _ = manual_forest
    wepp._wepp_bin = "wepp_261210"
    monkeypatch.setattr(policy, "require_execution_binary", lambda *a, **k: wepp.wepp_bin)
    with pytest.raises(ValueError, match="Saved WEPP-WQ"):
        policy.submission_metadata(wepp, {}, prepared=False, watershed_only=False)
    with pytest.raises(ValueError, match="Saved WEPP-WQ"):
        policy.verify_submission(wepp, SimpleNamespace(meta={}))
    with pytest.raises(ValueError, match="Saved WEPP-WQ"):
        wepp.clean()
    assert all((runs / name).read_text() == name for name in inputs)


def test_submitted_manual_deck_must_match_staged_controls(manual_forest):
    from wepppy.nodb.core import forest
    from wepppy.nodb.mods.weppwq import WeppWq

    wepp, runs, _, controls = manual_forest
    expected = forest._fingerprint(forest._manual_inputs(wepp, (2,)))
    (runs / "p2.wq").write_text(WeppWq.forest_manifest(controls["2"]))
    control = {"water_quality": {"config": "p2.wq"}}
    admitted = {"controls": {"p2": control}, "files": {"p2.wq": ["p2.wq", forest.digest(runs / "p2.wq")]}}
    forest._verify_manual_deck(wepp, (2,), expected, admitted)
    admitted["files"]["p2.wq"][1] = "changed"
    with pytest.raises(ValueError, match="manifest changed"):
        forest._verify_manual_deck(wepp, (2,), expected, admitted)
    control.clear()
    with pytest.raises(ValueError, match="selection changed"):
        forest._verify_manual_deck(wepp, (2,), expected, admitted)
    (runs / "air").write_text("changed")
    with pytest.raises(ValueError, match="changed after submission"):
        forest._verify_manual_deck(wepp, (2,), expected, admitted)
