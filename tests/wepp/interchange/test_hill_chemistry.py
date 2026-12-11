"""Selection, retry, and scenario boundaries above the required native parser."""
from pathlib import Path

import pytest

from wepppy.wepp.interchange import hill_chemistry as chemistry

pytestmark = pytest.mark.unit


def test_incomplete_execution_withdraws_cataloged_result(tmp_path: Path, monkeypatch):
    run = tmp_path / "project"
    output = run / "wepp/output"
    runs = run / "wepp/runs"
    runs.mkdir(parents=True)
    target = output / "interchange" / chemistry.DATASET
    target.parent.mkdir(parents=True)
    target.write_bytes(b"previous generation")
    refreshed = []
    monkeypatch.setattr(chemistry, "request_catalog_refresh", lambda *args: refreshed.append(args))
    chemistry.write_chemistry_selection(runs / chemistry.SELECTION, None)
    with pytest.raises(ValueError, match="Native hillslope run is incomplete"):
        chemistry.finalize_chemistry(output)
    assert not target.exists()
    assert refreshed == [(run, str(target))]


def test_child_ignores_inherited_legacy_control_and_receipt(tmp_path: Path):
    runs = tmp_path / "wepp/runs"
    runs.mkdir(parents=True)
    control = runs / "p2.wq"
    control.write_text("parent selection")
    chemistry.write_chemistry_selection(runs / chemistry.SELECTION, [2])
    child = tmp_path / "_pups/omni/scenarios/agriculture_221/wepp"
    (child / "runs").mkdir(parents=True)
    for src in (control, runs / chemistry.SELECTION):
        (child / "runs" / src.name).symlink_to(src)
    chemistry.finalize_chemistry(child / "output")
    assert control.read_text() == "parent selection"
    assert not (child / "output/interchange" / chemistry.DATASET).exists()


def test_selected_child_needs_local_daily_output(tmp_path: Path, monkeypatch):
    child = tmp_path / "_pups/omni/scenarios/agriculture_221/wepp"
    runs = child / "runs"
    runs.mkdir(parents=True)
    (runs / "p2.wq").write_text("child selection")
    parent_daily = tmp_path / "wepp/runs/p2.wq.dailyChemicals.txt"
    parent_daily.parent.mkdir(parents=True)
    parent_daily.write_text("parent daily data")
    (runs / parent_daily.name).symlink_to(parent_daily)
    refreshed = []
    monkeypatch.setattr(chemistry, "request_catalog_refresh", lambda *args: refreshed.append(args))
    with pytest.raises(ValueError, match="Hillslope 2.*record 1.*run-local"):
        chemistry.finalize_chemistry(child / "output")
    assert parent_daily.read_text() == "parent daily data"
    assert refreshed[0][0] == child.parent


@pytest.mark.parametrize(
    ("version", "station", "year"),
    [("5.323", "46.7 -117.0 801 40 2008 6", 2008),
     ("1 0", " " * 20 + "  1" + " " * 30 + "  3", 1)],
)
def test_physical_start_year_uses_native_records(tmp_path, version, station, year):
    runs = tmp_path / "wepp/runs"
    runs.mkdir(parents=True)
    control = runs / "p7.wq"
    control.write_text("schema_version = 1\n[[ofe]]\nid = 1\nburied_residue_fractions = [1, 0]\n")
    control.with_suffix(".run").write_text("p7.cli\np7.sol\n0\n3\n0\n")
    control.with_suffix(".cli").write_text(f"{version}\nflags\nstation\nheading\n{station}\n")
    assert chemistry._source(control) == (7, str(control) + ".dailyChemicals.txt", year, 3, [2])
