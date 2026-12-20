from __future__ import annotations

from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from wepppy.nodb.mods.ag_fields import ag_fields as ag_fields_module


pytestmark = [pytest.mark.unit, pytest.mark.nodb]


def test_run_wepp_ag_fields_passes_configured_binary_to_subfield_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    subfields = pd.DataFrame(
        [
            {
                "field_id": 10,
                "topaz_id": 20,
                "wepp_id": 30,
                "sub_field_id": 40,
            }
        ]
    )
    schedule = pd.DataFrame([{"field_id": 10, "Crop2001": "wheat"}])
    monkeypatch.setattr(pd, "read_parquet", lambda _path: schedule)

    calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        ag_fields_module,
        "run_wepp_subfield",
        lambda *args, **kwargs: calls.append(args),
    )

    controller = SimpleNamespace(
        logger=SimpleNamespace(info=lambda *_args, **_kwargs: None, error=lambda *_args, **_kwargs: None),
        climate_instance=SimpleNamespace(observed_start_year=2001, observed_end_year=2001),
        watershed_instance=SimpleNamespace(clip_hillslopes=False, clip_hillslope_length=None),
        wepp_bin="wepp_261210",
        subfields_parquet=subfields,
        rotation_schedule_parquet="rotation_schedule.parquet",
        field_id_key="field_id",
        wd="/tmp/ag-fields-run",
        get_rotation_key=lambda year: f"Crop{year}",
        _observed_year_bounds=lambda: (2001, 2001),
        locked=lambda: nullcontext(),
        _workflow_signature=lambda: "workflow-signature",
    )

    ag_fields_module.AgFields.run_wepp_ag_fields(controller, max_workers=1)

    assert len(calls) == 1
    assert calls[0][8] == "wepp_261210"


@pytest.mark.parametrize("spatial_mode", [1, 2])
def test_run_wepp_subfield_reaches_runner_with_explicit_binary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    spatial_mode: int,
) -> None:
    runs_dir = tmp_path / "wepp" / "ag_fields" / "runs"
    slope_dir = tmp_path / "ag_fields" / "sub_fields" / "slope_files"
    runs_dir.mkdir(parents=True)
    slope_dir.mkdir(parents=True)
    (slope_dir / "field_1_2.slp").write_text("slope", encoding="utf-8")

    monkeypatch.setattr(
        ag_fields_module.Climate,
        "getInstance",
        lambda _wd: SimpleNamespace(input_years=3, climate_mode=ag_fields_module.ClimateMode.Prism800m, climate_spatialmode=spatial_mode),
    )
    monkeypatch.setattr(
        ag_fields_module.Landuse,
        "getInstance",
        lambda _wd: SimpleNamespace(mapping="default"),
    )

    class DummyRotationManager:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def build_rotation_stack(self, schedule: list[str], path: str, *, pmet_assignments=None) -> None:
            assert schedule == ["wheat", "wheat", "wheat"]
            Path(path).write_text("management", encoding="utf-8")

    monkeypatch.setattr(ag_fields_module, "CropRotationManager", DummyRotationManager)

    import wepppyo3.wepp_interchange as native
    monkeypatch.setattr(native, "ag_fields_hbp_header", lambda path: ("p3.cli", 1.0))
    (runs_dir.parent / "output").mkdir()
    runner_calls: list[tuple[int, str, str, bool]] = []

    def _run_hillslope(sub_field_id: int, wd: str, *, wepp_bin: str, no_file_checks: bool) -> None:
        (runs_dir.parent / "output" / f"H{sub_field_id}.hbp").write_bytes(b"new")
        runner_calls.append((sub_field_id, wd, wepp_bin, no_file_checks))

    monkeypatch.setattr(ag_fields_module, "run_hillslope", _run_hillslope)

    ag_fields_module.run_wepp_subfield(
        str(tmp_path),
        field_id=1,
        topaz_id="2",
        wepp_id=3,
        sub_field_id=4,
        crop_rotation_schedule=["wheat", "wheat", "wheat"],
        clip_hillslopes=False,
        clip_hillslope_length=None,
        wepp_bin="wepp_261210",
    )

    assert runner_calls == [(4, str(runs_dir), "wepp_261210", True)]
    assert "../output/H4.hbp" in (runs_dir / "p4.run").read_text().splitlines()
    assert (runs_dir / "p4.man").is_file()
    assert (runs_dir / "p4.slp").read_text(encoding="utf-8") == "slope"

    parent = tmp_path / "wepp" / "runs" / "p3.cli"
    parent.parent.mkdir(parents=True)
    parent.write_bytes(b"distinct parent climate fixture")
    lines = (runs_dir / "p4.run").read_text().splitlines()
    reference = [line for line in lines if line.endswith(".cli")]
    assert reference == ["../../runs/p3.cli"]
    assert (runs_dir / reference[0]).resolve() == parent.resolve()
    assert (runs_dir / reference[0]).read_bytes() == parent.read_bytes()
    assert lines[-2:] == ["3", "0"]

def test_legacy_executable_rejected_before_stage4_mutation():
    controller = SimpleNamespace(logger=ag_fields_module.logging.getLogger(__name__), wepp_bin="wepp_260803")
    with pytest.raises(RuntimeError, match="hbp_supported=true"):
        ag_fields_module.AgFields.run_wepp_ag_fields(controller)


def test_crop_loop_pmet_survives_stacking_and_clearing(tmp_path: Path):
    from wepppy.nodb.mods.ag_fields import pmet
    from wepppy.wepp.management.managements import read_management

    fixtures = Path(__file__).resolve().parents[2] / "wepp/management/fixtures/ag_fields_rotation_synth"
    sources = [fixtures / "canola_spring_mt.man", fixtures / "oats_spring_conventional.man"]
    loops = sorted(pmet.inventory(sources))
    values = {key: {"kcb": 0.5 + index / 100, "rawp": 0.8} for index, key in enumerate(loops)}
    manager = object.__new__(ag_fields_module.CropRotationManager)
    manager.rotation_lookup = {path.stem: SimpleNamespace(man_path=str(path)) for path in sources}
    path = tmp_path / "p1.man"
    manager.build_rotation_stack([p.stem for p in sources], str(path), pmet_assignments=values)
    pmet.write_field_table(tmp_path, sources, values)
    pmet.verify_deck(path, tmp_path / "pmetpara.txt")
    for plant in read_management(str(path)).plants:
        assert values[pmet.original_id(plant)]["kcb"] == plant._pmet_identity["kcb"]
    pmet.write_field_table(tmp_path, (), {})
    assert not (tmp_path / "pmetpara.txt").exists()


@pytest.mark.parametrize("values", [{"wheat": {"kcb": -1, "rawp": 0.8}},
                                     {"wheat": {"kcb": 1, "rawp": 1.1}},
                                     {"wheat": {"kcb": float("nan"), "rawp": 0.8}},
                                     {"wheat": {"kcb": 10**500, "rawp": 0.8}},
                                     {"unknown": {"kcb": 1, "rawp": 0.8}}])
def test_crop_loop_pmet_rejects_invalid_table(values):
    from wepppy.nodb.mods.ag_fields import pmet
    with pytest.raises(ValueError):
        pmet.validate(values, ["wheat"])



def test_field_pmet_rejects_symlink_before_reading(tmp_path):
    from wepppy.nodb.mods.ag_fields import pmet

    field = tmp_path / "field"
    field.mkdir()
    outside = tmp_path / "outside"
    outside.write_text("retained")
    (field / "pmetpara.txt").symlink_to(outside)
    with pytest.raises(ValueError, match="regular file"):
        pmet.merge_parent_table(tmp_path, field)
    assert outside.read_text() == "retained"


@pytest.mark.parametrize("binary", ["wepp_forest_rs_261221", "wepp_forest_rs_261222"])
def test_direct_forest_rejected_before_subfield_mutation(binary):
    controller = SimpleNamespace(logger=ag_fields_module.logging.getLogger(__name__), wepp_bin=binary,
                                 locked=lambda: pytest.fail("cleared previous signatures"))
    with pytest.raises(ValueError, match="positional WEPP"):
        ag_fields_module.AgFields.run_wepp_ag_fields(controller)
