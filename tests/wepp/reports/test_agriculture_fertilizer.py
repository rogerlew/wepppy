"""Exercise calendar spending and crop attribution through the native input format."""

import json
from pathlib import Path
from shutil import copyfile

import pytest

from wepppy.nodb.mods.weppwq.fertilizer import chemical_management
from wepppy.wepp.management.managements import WEPPPY_MAN_DIR
from wepppy.wepp.reports.agriculture_fertilizer import fertilizer_series


DATA = Path(WEPPPY_MAN_DIR)
YEARS = [2008, 2009]


def _write_case(project, treatment_id):
    runs = project / "wepp" / "runs"
    runs.mkdir(parents=True)
    catalog = json.loads((DATA / "palouse_agriculture_map.json").read_text())
    treatment = catalog[treatment_id]
    (runs / "p1.wq").write_text(
        'schema_version = 1\n[files]\nfertilizer_database = "fert"\n'
        '[[ofe]]\nid = 1\nmanagement = "p1.chmmgt"\nsoil_chemistry = "p1.chm"\n'
        'buried_residue_fractions = [1]\n'
    )
    copyfile(DATA / "Palouse" / "wq" / "fert", runs / "fert")
    copyfile(DATA / treatment["ManagementFile"], runs / "p1.man")
    (runs / "p1.cli").write_text("5.32300\n1 0 0\nStation\nHeader\n46 -117 777 40 2008 2\n")
    (runs / "p1.run").write_text("p1.man\np1.slp\np1.cli\np1.sol\n0\n2\n0\n")
    (runs / "p1.chmmgt").write_text(
        chemical_management(treatment["FertilizerProgram"], 2008, 2, {5: 0.34})
    )
    return runs, treatment


@pytest.mark.parametrize("forest", [False, True])
def test_cost_and_attribution_follow_native_product_schedule(tmp_path, forest):
    signatures = []
    results = []
    for key in ("221", "222"):
        wd = tmp_path / key
        runs, treatment = _write_case(wd, key)
        if forest:
            from wepp_runner.forest_controls import make_control, write_control
            (runs / "p1.run").unlink()
            write_control(runs, *make_control(years=2, hill=1, options={}, chemistry=True))
        annual, phase, identity = fertilizer_series(wd, 1, treatment, YEARS)
        results.append(annual[2008])
        assert annual[2009] == 0
        assert phase == {(2008, "spring lentil"): 0.0, (2009, "winter wheat"): annual[2008]}
        assert identity
        signatures.append(identity)
    assert signatures[0] == signatures[1]
    price_usd_per_kg = 1.19 / 0.45359237
    extra_cost_per_acre = (results[1] - results[0]) * 0.40468564224 * price_usd_per_kg
    assert extra_cost_per_acre == pytest.approx(53.55, abs=1e-6)
    assert round(extra_cost_per_acre / 2, 2) == 26.78
    assert extra_cost_per_acre / 7 == pytest.approx(7.65)


def test_unattributable_crop_keeps_verifiable_annual_cost(tmp_path):
    runs, treatment = _write_case(tmp_path, "222")
    schedule = runs / "p1.chmmgt"
    schedule.write_text(schedule.read_text().replace("2008 10 14", "2008 10 10"))
    annual, phase, identity = fertilizer_series(tmp_path, 1, treatment, YEARS)
    assert annual[2008] == pytest.approx(100.87660406)
    assert phase == {}
    assert identity is None


@pytest.mark.parametrize("corruption", ["outside", "symlink", "truncated", "invalid_grade", "infinite"])
def test_missing_or_invalid_consumed_inputs_are_unavailable(tmp_path, corruption):
    runs, treatment = _write_case(tmp_path, "221")
    schedule = runs / "p1.chmmgt"
    manifest = runs / "p1.wq"
    if corruption == "outside":
        schedule.rename(tmp_path / schedule.name)
        manifest.write_text(manifest.read_text().replace("p1.chmmgt", "../../p1.chmmgt"))
    elif corruption == "symlink":
        schedule.rename(tmp_path / schedule.name)
        schedule.symlink_to(tmp_path / schedule.name)
    elif corruption == "truncated":
        schedule.write_text("\n".join(schedule.read_text().splitlines()[:-1]))
    elif corruption == "infinite":
        schedule.write_text(schedule.read_text().replace("148.34794714", "Inf"))
    else:
        grade = runs / "fert"
        grade.write_text(grade.read_text().replace("AN34 0.34", "AN34 NaN"))
    assert fertilizer_series(tmp_path, 1, treatment, YEARS) == ({}, {}, None)


def test_phase_matching_survives_missing_edge_years_and_unrelated_changes(tmp_path):
    runs, treatment = _write_case(tmp_path, "221")
    man = runs / "p1.man"
    heading = "2 # number of years in each rotation\n"
    prefix, sequence = man.read_text().split(heading)
    man.write_text(prefix + heading.replace("2 #", "6 #") + sequence * 3)
    (runs / "p1.run").write_text("p1.man\np1.slp\np1.cli\np1.sol\n0\n6\n0\n")
    schedule = runs / "p1.chmmgt"
    schedule.write_text(chemical_management(treatment["FertilizerProgram"], 2008, 6, {5: 0.34}))
    interior = [2009, 2010, 2011, 2012]
    original = {}
    annual, phase, whole = fertilizer_series(tmp_path, 1, treatment, interior, phase_identities=original)
    assert set(annual) == set(interior)
    assert (2009, "winter wheat") not in phase  # Its application was outside the chosen years.
    wheat = 2011, "winter wheat"
    assert phase[wheat] == pytest.approx(50.43830203)
    schedule.write_text(schedule.read_text().replace("2012 10 14", "2012 10 13"))
    changed = {}
    _, phase, current = fertilizer_series(tmp_path, 1, treatment, interior, phase_identities=changed)
    assert whole and current is None
    assert (2012, "spring lentil") not in phase
    assert changed[wheat] == original[wheat]


def test_crop_dates_reject_climate_from_unrelated_project(tmp_path):
    runs, treatment = _write_case(tmp_path, "221")
    (tmp_path / "other").mkdir()
    copyfile(runs / "p1.cli", tmp_path / "other" / "p1.cli")
    driver = runs / "p1.run"
    driver.write_text(driver.read_text().replace("p1.cli", "../../other/p1.cli"))
    identities = {}
    annual, phases, whole = fertilizer_series(tmp_path, 1, treatment, YEARS, phase_identities=identities)
    assert annual[2008] == pytest.approx(50.43830203)
    assert not phases and not identities and whole is None


def test_accounting_year_identity_excludes_changes_in_other_years(tmp_path):
    runs, treatment = _write_case(tmp_path, "221")
    original = {}
    fertilizer_series(tmp_path, 1, treatment, YEARS, annual_identities=original)
    assert set(original) == {2008, 2009}
    schedule = runs / "p1.chmmgt"
    schedule.write_text(schedule.read_text().replace("2008 10 14", "2008 10 10"))
    changed = {}
    fertilizer_series(tmp_path, 1, treatment, YEARS, annual_identities=changed)
    assert changed == {2009: original[2009]}


def test_reverse_manifest_order_preserves_crop_and_toe_fertilizer(tmp_path):
    from wepppy.nodb.mods.palouse_ag.buffer import segment_toe
    from wepppy.topo.watershed_abstraction.slope_file import SlopeFile
    from wepppy.wepp.management.managements import get_management_summary
    from wepppy.wepp.management.utils import ManagementMultipleOfeSynth
    from wepppy.wepp.reports.agriculture_fertilizer import _applications

    runs, _ = _write_case(tmp_path, "222")
    plants = [get_management_summary(key, "palouse-agriculture").get_management() for key in ("222", "200")]
    ManagementMultipleOfeSynth(plants, deduplicate_scenarios=True).write(str(runs / "p1.man"), sim_years=2)
    slope = tmp_path / "one.slp"
    slope.write_text("97.5\n1\n0 12\n2 100\n0, 0.08 1, 0.04\n")
    segment_toe(SlopeFile(str(slope)), 100, 10, 2, dst_fn=str(runs / "p1.slp"))
    grass = {"level": "Unfertilized grass", "phases": [{"applications": []}]}
    (runs / "toe.chmmgt").write_text(chemical_management(grass, 2008, 2, {5: 0.34}))
    p = runs / "p1.wq"
    header, cropped = p.read_text().split("[[ofe]]")
    toe = cropped.replace("id = 1", "id = 2").replace("p1.chmmgt", "toe.chmmgt").replace("p1.chm", "toe.chm")
    p.write_text(header + "[[ofe]]" + toe + "[[ofe]]" + cropped)
    fractions = {}
    events, _ = _applications(runs, 1, fractions)
    assert sum(events.values()) == pytest.approx(100.87660406)
    assert fractions == {1: pytest.approx(0.9)}
