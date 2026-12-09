from __future__ import annotations

import json
from pathlib import Path

import pytest

from wepppy.wepp.management import ManagementMapLoadError, load_map

pytestmark = pytest.mark.unit


def test_load_map_reads_explicit_json_path(tmp_path: Path) -> None:
    map_path = tmp_path / "custom_map.json"
    map_payload = {
        "9": {
            "Key": 9,
            "Description": "Custom class",
            "ManagementFile": "custom.man",
            "ManagementDir": ".",
            "Color": [0, 0, 0, 255],
        }
    }
    map_path.write_text(json.dumps(map_payload), encoding="utf-8")

    mapping = load_map(str(map_path))
    assert "9" in mapping
    assert mapping["9"]["ManagementFile"] == "custom.man"
    assert Path(mapping["9"]["ManagementDir"]).resolve() == map_path.parent.resolve()


def test_load_map_rejects_missing_explicit_json_path(tmp_path: Path) -> None:
    missing = tmp_path / "missing_map.json"

    with pytest.raises(ManagementMapLoadError) as exc_info:
        load_map(str(missing))

    assert exc_info.value.code == "management_map_missing"


def test_load_map_rejects_invalid_explicit_json_path(tmp_path: Path) -> None:
    map_path = tmp_path / "invalid_map.json"
    map_path.write_text("{invalid", encoding="utf-8")

    with pytest.raises(ManagementMapLoadError) as exc_info:
        load_map(str(map_path))

    assert exc_info.value.code == "management_map_invalid_json"


def test_load_map_rejects_invalid_record_shape(tmp_path: Path) -> None:
    map_path = tmp_path / "invalid_shape.json"
    map_path.write_text(json.dumps({"9": {"Description": "missing key"}}), encoding="utf-8")

    with pytest.raises(ManagementMapLoadError) as exc_info:
        load_map(str(map_path))

    assert exc_info.value.code == "management_map_invalid_shape"


def test_load_map_rejects_management_dir_escape(tmp_path: Path) -> None:
    map_path = tmp_path / "escape_map.json"
    map_payload = {
        "9": {
            "Key": 9,
            "Description": "Custom class",
            "ManagementFile": "custom.man",
            "ManagementDir": "../outside",
            "Color": [0, 0, 0, 255],
        }
    }
    map_path.write_text(json.dumps(map_payload), encoding="utf-8")

    with pytest.raises(ManagementMapLoadError) as exc_info:
        load_map(str(map_path))

    assert exc_info.value.code == "management_map_invalid_shape"


def test_disturbed_esdac_name_selects_its_catalog_without_changing_existing_names():
    plain = load_map("esdac")
    selected = load_map("eu-esdac-disturbed")
    assert selected["22"]["DisturbedClass"] == "forest"
    assert selected["22"]["ManagementFile"] == plain["22"]["ManagementFile"]
    assert "DisturbedClass" not in plain["22"]
    assert load_map("legacy-esdac-mapping") == plain
    assert load_map("eu-disturbed")["25"]["Description"] == "Mixed forest"


def test_explicit_disturbed_esdac_filename_uses_the_given_file(tmp_path):
    explicit = tmp_path / "eu-esdac-disturbed.json"
    explicit.write_text(json.dumps({"1": {"Key": 1, "Description": "Custom"}}), encoding="utf-8")
    assert load_map(str(explicit))["1"]["Description"] == "Custom"


@pytest.mark.parametrize("map_name", ["eu-esdac-disturbed", "eu-disturbed"])
def test_european_grass_fire_classes_match_default_disturbed_templates(map_name):
    from wepppy.nodb.mods.disturbed import build_disturbed_key_lookup

    default = load_map("disturbed")
    selected = load_map(map_name)
    lookup = build_disturbed_key_lookup(selected)
    for key in ("129", "130", "131", "132"):
        row = selected[key]
        assert row["DisturbedClass"] == default[key]["DisturbedClass"]
        assert row["ManagementFile"] == default[key]["ManagementFile"]
        assert row["Description"] == default[key]["Description"]
        assert lookup[row["DisturbedClass"].replace(" ", "_")] == key


def test_palouse_agriculture_requires_its_own_catalog(tmp_path, monkeypatch):
    from wepppy.wepp.management import managements

    monkeypatch.setattr(managements, "_management_dir", str(tmp_path))
    with pytest.raises(ManagementMapLoadError, match="palouse-agriculture") as missing:
        load_map("palouse-agriculture")
    assert missing.value.code == "management_map_missing"

    catalog = tmp_path / "palouse_agriculture_map.json"
    treatment = {"82": {"Key": 82, "ManagementFile": "wheat.man"}}
    catalog.write_text(json.dumps(treatment))
    with pytest.raises(ManagementMapLoadError, match="key '82'"):
        load_map("palouse-agriculture")
    assert load_map("palouse")["82"]["ManagementFile"] != "wheat.man"


def test_palouse_catalog_assigns_complete_rotations_and_dated_n():
    from wepppy.nodb.mods.weppwq.fertilizer import chemical_management
    from wepppy.wepp.management.managements import get_management_summary

    catalog = load_map("palouse-agriculture")
    crops = {k: v for k, v in catalog.items() if v.get("DisturbedClass") == "agriculture crops"}
    assert set(crops) == {
        "82", "201", "203", "211", "212", "213", "221", "222",
        "223", "224", "225", "226", "227", "228",
        "231", "232", "233", "234", "235", "236",
        "241", "242", "243", "244", "245", "246",
        "247", "248", "249", "250", "251", "252",
    }
    assert "FertilizerProgram" not in catalog["81"]
    for key in catalog:
        summary = get_management_summary(int(key), "palouse-agriculture")
        assert (Path(summary.man_dir) / summary.man_fn).is_file()
    for key in ("82", "201", "203", "211", "212", "213"):
        entry = crops[key]
        program = entry["FertilizerProgram"]
        schedule = chemical_management(program, 2008, 6, {4: 0.46000001}).splitlines()
        assert int(schedule[6]) == 4
        events = [row.split() for row in schedule[10:]]
        assert [row[:3] for row in events] == [
            ["2009", "4", "25"], ["2010", "10", "1"], ["2012", "4", "24"], ["2013", "10", "1"]
        ]
        doses = [float(row[7]) * 0.46000001 / 1.120851156 for row in events]
        expected = [60, 65] if program["level"] == "Reference" else [30, 32.5]
        assert doses == pytest.approx(expected * 2)
    assert crops["82"]["ManagementFile"] == crops["212"]["ManagementFile"]

    assert crops["221"]["ManagementFile"] == crops["222"]["ManagementFile"]
    for key, expected_n in (("221", 45), ("222", 90)):
        program = crops[key]["FertilizerProgram"]
        assert program["phases"][0] == {"crop": "spring lentil", "applications": []}
        rows = chemical_management(program, 2008, 6, {5: 0.34}).splitlines()
        assert int(rows[6]) == 3
        events = [row.split() for row in rows[10:]]
        assert [row[:3] for row in events] == [
            ["2008", "10", "14"], ["2010", "10", "15"], ["2012", "10", "14"]
        ]
        assert all(row[6] == "5" for row in events)
        assert [float(row[7]) * 0.34 / 1.120851156 for row in events] == pytest.approx([expected_n] * 3)
