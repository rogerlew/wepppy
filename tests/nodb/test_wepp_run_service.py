from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

import wepppy.nodb.core.wepp as wepp_module
from wepppy.nodb.core.climate import ClimateMode
from wepppy.nodb.core.wepp_run_service import WeppRunService

pytestmark = pytest.mark.unit


@contextmanager
def _noop_timed(*_args, **_kwargs):
    yield


class _DummyTranslator:
    def wepp(self, top: int) -> int:
        return top


class _DummyWatershed:
    def __init__(self, topaz_ids: list[str]) -> None:
        self._subs_summary = topaz_ids
        self.sub_n = len(topaz_ids)

    def translator_factory(self) -> _DummyTranslator:
        return _DummyTranslator()


def _build_landuse(topaz_ids: list[str], disturbed_class: str) -> SimpleNamespace:
    domlc_d: dict[str, str] = {}
    managements: dict[str, SimpleNamespace] = {}
    for topaz_id in topaz_ids:
        dom = f"dom-{topaz_id}"
        domlc_d[topaz_id] = dom
        managements[dom] = SimpleNamespace(disturbed_class=disturbed_class)
    return SimpleNamespace(domlc_d=domlc_d, managements=managements)


def test_run_hillslopes_keeps_configured_bin_for_agriculture_crops(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    topaz_ids = ["1271", "3507"]
    landuse = _build_landuse(topaz_ids, disturbed_class="agriculture crops")
    climate = SimpleNamespace(climate_mode=ClimateMode.Observed, ss_batch_storms=[])
    wepp = SimpleNamespace(
        class_name="Wepp",
        logger=logging.getLogger("tests.nodb.wepp_run_service.hillslopes"),
        watershed_instance=_DummyWatershed(topaz_ids),
        climate_instance=climate,
        landuse_instance=landuse,
        runs_dir=str(tmp_path / "runs"),
        wepp_bin="wepp_260421b",
        wd=str(tmp_path),
    )

    captured_bins: list[str | None] = []

    def _fake_run_hillslope(**kwargs):
        captured_bins.append(kwargs["wepp_bin"])
        return True, kwargs["wepp_id"], 0.01

    monkeypatch.setattr("wepppy.nodb.core.wepp_run_service.run_hillslope", _fake_run_hillslope)
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )

    WeppRunService().run_hillslopes(wepp)

    assert captured_bins == ["wepp_260421b", "wepp_260421b"]


@pytest.mark.parametrize(
    ("multi_ofe", "expected_timeout_s"),
    [
        (False, 120),
        (True, 300),
    ],
)
def test_run_hillslopes_uses_mofe_timeout_for_continuous_hillslopes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    multi_ofe: bool,
    expected_timeout_s: int,
) -> None:
    topaz_ids = ["627"]
    landuse = _build_landuse(topaz_ids, disturbed_class="agriculture crops")
    climate = SimpleNamespace(climate_mode=ClimateMode.Observed, ss_batch_storms=[])
    wepp = SimpleNamespace(
        class_name="Wepp",
        logger=logging.getLogger("tests.nodb.wepp_run_service.hillslope_timeout"),
        watershed_instance=_DummyWatershed(topaz_ids),
        climate_instance=climate,
        landuse_instance=landuse,
        multi_ofe=multi_ofe,
        runs_dir=str(tmp_path / "runs"),
        wepp_bin="wepp_260426_hill",
        wd=str(tmp_path),
    )

    captured_timeouts: list[int] = []

    def _fake_run_hillslope(**kwargs):
        captured_timeouts.append(kwargs["timeout"])
        return True, kwargs["wepp_id"], 0.01

    monkeypatch.setattr("wepppy.nodb.core.wepp_run_service.run_hillslope", _fake_run_hillslope)
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )

    WeppRunService().run_hillslopes(wepp)

    assert captured_timeouts == [expected_timeout_s]


def test_run_hillslopes_ss_batch_keeps_configured_bin_for_agriculture_crops(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    topaz_ids = ["1271", "3507"]
    landuse = _build_landuse(topaz_ids, disturbed_class="agriculture crops")
    climate = SimpleNamespace(
        climate_mode=ClimateMode.SingleStormBatch,
        ss_batch_storms=[{"ss_batch_id": "ss1"}, {"ss_batch_id": "ss2"}],
    )
    wepp = SimpleNamespace(
        class_name="Wepp",
        logger=logging.getLogger("tests.nodb.wepp_run_service.hillslopes_ss_batch"),
        watershed_instance=_DummyWatershed(topaz_ids),
        climate_instance=climate,
        landuse_instance=landuse,
        runs_dir=str(tmp_path / "runs"),
        wepp_bin="wepp_260421b",
        wd=str(tmp_path),
    )

    captured_bins: list[str | None] = []

    def _fake_run_ss_batch_hillslope(**kwargs):
        captured_bins.append(kwargs["wepp_bin"])
        return True, kwargs["wepp_id"], 0.01

    monkeypatch.setattr(
        "wepppy.nodb.core.wepp_run_service.run_ss_batch_hillslope",
        _fake_run_ss_batch_hillslope,
    )
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )

    WeppRunService().run_hillslopes(wepp)

    assert captured_bins == [
        "wepp_260421b",
        "wepp_260421b",
        "wepp_260421b",
        "wepp_260421b",
    ]


def test_run_hillslopes_removes_stale_hillslope_outputs_before_rerun(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    topaz_ids = ["1271"]
    landuse = _build_landuse(topaz_ids, disturbed_class="agriculture crops")
    climate = SimpleNamespace(climate_mode=ClimateMode.Observed, ss_batch_storms=[])
    output_dir = tmp_path / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    stale_files = [
        output_dir / "H1.hbp",
        output_dir / "H1.pass.dat",
        output_dir / "H1.ebe.dat",
        output_dir / "H1.element.dat",
        output_dir / "H1.loss.dat",
        output_dir / "H1.soil.dat",
        output_dir / "H1.wat.dat",
    ]
    for stale_file in stale_files:
        stale_file.write_text("stale\n", encoding="ascii")
    keep_file = output_dir / "pass_pw0.txt"
    keep_file.write_text("retain\n", encoding="ascii")

    wepp = SimpleNamespace(
        class_name="Wepp",
        logger=logging.getLogger("tests.nodb.wepp_run_service.stale_cleanup"),
        watershed_instance=_DummyWatershed(topaz_ids),
        climate_instance=climate,
        landuse_instance=landuse,
        runs_dir=str(tmp_path / "runs"),
        output_dir=str(output_dir),
        wepp_bin="wepp_260506fc2",
        wd=str(tmp_path),
    )

    def _fake_run_hillslope(**kwargs):
        for stale_file in stale_files:
            assert not stale_file.exists()
        assert keep_file.exists()
        return True, kwargs["wepp_id"], 0.01

    monkeypatch.setattr("wepppy.nodb.core.wepp_run_service.run_hillslope", _fake_run_hillslope)
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )

    WeppRunService().run_hillslopes(wepp)


def test_run_hillslopes_ss_batch_removes_stale_outputs_in_batch_subdirs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    topaz_ids = ["1271"]
    landuse = _build_landuse(topaz_ids, disturbed_class="agriculture crops")
    climate = SimpleNamespace(
        climate_mode=ClimateMode.SingleStormBatch,
        ss_batch_storms=[{"ss_batch_id": "ss1", "ss_batch_key": "storm_ss1"}],
    )
    output_dir = tmp_path / "output"
    batch_dir = output_dir / "storm_ss1"
    batch_dir.mkdir(parents=True, exist_ok=True)
    stale_file = batch_dir / "H1.hbp"
    stale_file.write_text("stale\n", encoding="ascii")

    wepp = SimpleNamespace(
        class_name="Wepp",
        logger=logging.getLogger("tests.nodb.wepp_run_service.stale_cleanup_ss_batch"),
        watershed_instance=_DummyWatershed(topaz_ids),
        climate_instance=climate,
        landuse_instance=landuse,
        runs_dir=str(tmp_path / "runs"),
        output_dir=str(output_dir),
        wepp_bin="wepp_260506fc2",
        wd=str(tmp_path),
    )

    def _fake_run_ss_batch_hillslope(**kwargs):
        assert not stale_file.exists()
        return True, kwargs["wepp_id"], 0.01

    monkeypatch.setattr(
        "wepppy.nodb.core.wepp_run_service.run_ss_batch_hillslope",
        _fake_run_ss_batch_hillslope,
    )
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )

    WeppRunService().run_hillslopes(wepp)


def test_run_watershed_does_not_rewrite_wepp_50k_bin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs_dir = tmp_path / "runs"
    output_dir = tmp_path / "output"
    interchange_dir = tmp_path / "interchange"
    runs_dir.mkdir()
    output_dir.mkdir()
    interchange_dir.mkdir()

    climate = SimpleNamespace(
        climate_mode=ClimateMode.Observed,
        is_single_storm=False,
        calendar_start_year=2024,
        getInstance=lambda _wd: climate,
    )
    wepp = SimpleNamespace(
        logger=logging.getLogger("tests.nodb.wepp_run_service.watershed"),
        run_wepp_watershed=True,
        wd=str(tmp_path),
        climate_instance=climate,
        wepp_bin="wepp_50k_ifx",
        pass_family="legacy_ascii",
        output_dir=str(output_dir),
        runs_dir=str(runs_dir),
        timed=_noop_timed,
        _status_channel=None,
        is_omni_contrasts_run=True,
        _contrast_output_options={},
        delete_after_interchange=False,
        wepp_interchange_dir=str(interchange_dir),
    )

    captured: dict[str, str | None] = {}

    def _fake_run_watershed(runs_dir: str, *, wepp_bin: str | None, status_channel) -> bool:
        captured["runs_dir"] = runs_dir
        captured["wepp_bin"] = wepp_bin
        return True

    monkeypatch.setattr(wepp_module, "run_watershed", _fake_run_watershed)
    monkeypatch.setattr(
        wepp_module.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError()),
    )
    monkeypatch.setattr(
        "wepppy.wepp.interchange.watershed_interchange.run_wepp_watershed_interchange",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        "wepppy.wepp.interchange.interchange_documentation.generate_interchange_documentation",
        lambda *_args, **_kwargs: None,
    )

    WeppRunService().run_watershed(wepp)

    assert captured["runs_dir"] == str(runs_dir)
    assert captured["wepp_bin"] == "wepp_50k_ifx"


@pytest.mark.parametrize(("multi_ofe", "ordinary_timeout"), [(False, 120), (True, 300)])
def test_water_quality_manifest_selection_follows_mod_state(tmp_path, monkeypatch, multi_ofe, ordinary_timeout):
    from wepppy.nodb.core import Ron
    from wepppy.nodb.mods.weppwq import WeppWq

    wd = str(tmp_path)
    runs = tmp_path / "wepp" / "runs"
    runs.mkdir(parents=True)
    ron = Ron(wd, "canada-wbt-mofe.cfg", initialize_components=False)
    wq = WeppWq(wd, "canada-wbt-mofe.cfg")
    wq.set_control(7, "schema_version = 1")
    ids = ["7", "9"]
    wepp = SimpleNamespace(
        class_name="Wepp", logger=logging.getLogger(__name__), watershed_instance=_DummyWatershed(ids),
        climate_instance=SimpleNamespace(climate_mode=ClimateMode.Observed),
        landuse_instance=_build_landuse(ids, "forest"), runs_dir=str(runs), wd=wd, wepp_bin="wepp_test",
        multi_ofe=multi_ofe,
    )
    selections = {}

    def run(**kwargs):
        key = kwargs["wepp_id"]
        selections[key] = (kwargs.get("wq_config"), kwargs["timeout"])
        return True, key, 0.01

    monkeypatch.setattr("wepppy.nodb.core.wepp_run_service.run_hillslope", run)
    monkeypatch.setattr(wepp_module.RedisPrep, "getInstance", lambda _: (_ for _ in ()).throw(FileNotFoundError()))
    with ron.locked():
        ron._mods.append("weppwq")
    WeppRunService().run_hillslopes(wepp)
    assert selections == {7: (str(runs / "p7.wq"), 1800), 9: (None, 1800)}
    assert (runs / "wq-selected-hillslopes.txt").read_text() == "7\n"
    assert (runs / "p7.wq").read_text() == "schema_version = 1\n"
    with ron.locked():
        ron._mods.remove("weppwq")
    WeppRunService().run_hillslopes(wepp)
    assert selections == {7: (None, ordinary_timeout), 9: (None, ordinary_timeout)}
    assert (runs / "wq-selected-hillslopes.txt").read_text() == ""
    assert (runs / "p7.wq").is_file()


@pytest.mark.parametrize("text", ["manual control", None])
def test_management_owned_wq_refuses_manual_edit(tmp_path, text):
    from wepppy.nodb.mods.weppwq import WeppWq
    from wepppy.weppcloud.routes.nodb_api.project_bp import _disable_mod_for_run

    model = WeppWq(str(tmp_path), "palouse.cfg?weppwq:input_source=management")
    with pytest.raises(ValueError, match="Landuse management supplies"):
        model.set_control(7, text)
    assert model.controls == {}
    with pytest.raises(ValueError, match="Landuse management requires"):
        _disable_mod_for_run(model, str(tmp_path), "weppwq")


@pytest.mark.parametrize("retired", ["wepp_forest_rs_261221", "wepp_forest_rs_261220"])
def test_retired_forest_preserves_outputs_before_direct_preparation_and_execution(tmp_path, retired, monkeypatch):
    from wepppy.rq import project_rq

    wepp = SimpleNamespace(
        wepp_bin=retired, class_name="Wepp", logger=logging.getLogger(__name__), wd=str(tmp_path),
        output_dir=str(tmp_path / "wepp/output"), runs_dir=str(tmp_path / "wepp/runs"),
        climate_instance=None, run_wepp_watershed=True, mods=[],
        clean=lambda: pytest.fail("cleanup before selection check"),
    )
    outputs = [tmp_path / "wepp/output/H1.hbp", tmp_path / "wepp/output/interchange/H.wq.daily.parquet"]
    for path in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"prior")
    for action in (wepp_module.Wepp.prep_hillslopes, wepp_module.Wepp.run_hillslopes,
                   wepp_module.Wepp.prep_watershed, wepp_module.Wepp.run_watershed):
        with pytest.raises(ValueError, match="installed WEPP Exec"):
            action(wepp)
    monkeypatch.setattr(project_rq.StatusMessenger, "publish", lambda *_: None)
    prep = {str(task): None for task in (project_rq.TaskEnum.run_wepp_hillslopes, project_rq.TaskEnum.run_wepp_watershed)}
    with pytest.raises(ValueError, match="installed WEPP Exec"):
        project_rq._execute_test_run(wepp, prep, "status")
    assert all(path.read_bytes() == b"prior" for path in outputs)


def test_project_run_validates_current_forest_pair_before_clean(monkeypatch):
    from wepppy.nodb.core import forest
    from wepppy.rq import project_rq

    wepp = SimpleNamespace(wepp_bin=forest.RELEASE, clean=lambda: pytest.fail("cleaned unavailable pair"))
    monkeypatch.setattr(forest.wepp_runner, "get_linux_wepp_bin_opts", lambda: [])
    monkeypatch.setattr(project_rq.StatusMessenger, "publish", lambda *_: None)
    prep = {str(task): None for task in (project_rq.TaskEnum.run_wepp_hillslopes, project_rq.TaskEnum.run_wepp_watershed)}
    with pytest.raises(ValueError, match="unavailable"):
        project_rq._execute_test_run(wepp, prep, "status")
