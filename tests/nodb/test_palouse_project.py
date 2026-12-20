"""The beta preset and generated project snapshot agree at NoDb initialization."""
import json
from pathlib import Path
from importlib import import_module
from unittest.mock import Mock

import pytest

from wepppy.nodb.core import Landuse, Ron, Soils, Watershed, Wepp
from wepppy.nodb.mods.weppwq import WeppWq, management_owns_wq
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot


@pytest.mark.parametrize(("preset", "overrides", "multi_ofe"), [
    ("palouse-agriculture", {}, False),
    ("palouse-agriculture", {"wepp:multi_ofe": "true"}, True),
    ("palouse-agriculture-mofe", {}, True),
])
def test_palouse_snapshot_initializes_required_controllers(tmp_path, monkeypatch, preset, overrides, multi_ofe):
    # This test exercises snapshot configuration. Lease concurrency has separate Redis coverage.
    monkeypatch.setattr(import_module("wepppy.nodb.mods.omni.omni"), "RedisScopeLeaseFactory", lambda: lambda scope: Mock(spec=["assert_owned", "release"]))
    wd = str(tmp_path)
    candidate = resolve_preset_snapshot(preset, overrides, source_revision="test")
    cfg, _ = materialize_preset_snapshot(tmp_path, candidate)
    ron = Ron(wd, cfg.name)
    assert {"omni", "treatments", "weppwq", "palouse_ag"} <= set(ron.mods)
    assert (tmp_path / "palouse_ag.nodb").is_file()
    assert "disturbed" not in ron.mods
    assert not (Path(wd) / "disturbed.nodb").exists()
    assert management_owns_wq(WeppWq.for_run(wd))
    assert str(Watershed.getInstance(wd).delineation_backend.name).lower() == "wbt"
    options = Landuse.getInstance(wd).agriculture_treatments()
    assert options["82"].endswith("Reference N")
    expected = {
        f"{crop}, {frequency} fallows in 10, {till}, {level} N"
        for frequency, crop in ((2, "Grain/legume"), (3, "Grain"), (5, "Grain"))
        for till in ("No-till", "Mulch till", "Conv. till")
        for level in ("Reference", "Reduced")
    }
    keys = [*range(231, 237), *range(241, 253)]
    assert {options[str(key)] for key in keys} == expected
    wepp = Wepp.getInstance(wd)
    assert wepp.wepp_bin == "wepp_forest_rs_261220"
    assert wepp.multi_ofe is multi_ofe
    assert Soils.getInstance(wd).ksflag == 1
    with ron.locked():
        ron._mods = [mod for mod in ron.mods if mod != "weppwq"]
    with pytest.raises(ValueError, match="require the WEPP-WQ module"):
        WeppWq.for_run(wd)


@pytest.mark.parametrize("depth,expected", [(200, 3), (1399, 8), (1600, 10), (1800, 10)])
def test_chemistry_layers_include_forest_bottom_extension(tmp_path, depth, expected):
    from wepppy.nodb.mods.weppwq.palouse import _soil_layers

    soil = tmp_path / "p1.sol"
    soil.write_text(
        "7778\nAny comments:\n1 1\n'Test' 'SIL' 1 0.16 0.75 5061660 0.0106 3.5\n"
        f"{depth} 1.2 9.72 10.0 0.296 0.148 9.0 18.0 5.5 16.1 0.0\n1 10000 0.01\n"
    )
    assert _soil_layers(soil) == expected


def test_wheat_lentil_crop_references_follow_prepared_plant_names(tmp_path):
    from wepppy.nodb.mods.weppwq.palouse import _crop_references
    from wepppy.wepp.management.managements import get_management_summary
    from wepppy.wepp.management.pmetpara import pmetpara_prep

    management = get_management_summary(222, "palouse-agriculture").get_management()
    deck = tmp_path / "p2.man"
    deck.write_text(str(management.build_multiple_year_man(6)))
    pmetpara_prep(str(tmp_path), 0.95, 0.8)
    header = next(line for line in deck.read_text().splitlines() if line.startswith("# MIPA-01"))
    identities = json.loads(header.split(": ", 1)[1])
    wheat = next(alias for alias, row in identities.items() if row["original"] == "SEG2_L166_Whea")
    assert f"'{wheat}' 28" in _crop_references(tmp_path, [2]).splitlines()


def test_saved_palouse_beta3_requires_a_paired_rerun(tmp_path):
    from types import SimpleNamespace
    from wepppy.nodb.mods.weppwq.palouse import prepare_inputs

    with pytest.raises(ValueError, match="rerun the parent and its Agriculture scenarios"):
        prepare_inputs(SimpleNamespace(multi_ofe=False, wepp_bin="wepp_261202_wqbeta3"),
                       SimpleNamespace(source_mapping="palouse-agriculture", custom_mapping_relpath=None),
                       None, None, tmp_path, "", None)


@pytest.mark.parametrize("binary", ["wepp_forest_rs_261220"])
def test_palouse_rejects_an_interchange_without_gregorian_exports(tmp_path, binary, monkeypatch):
    from types import SimpleNamespace
    from wepppy.nodb.mods.weppwq.palouse import prepare_inputs
    from wepppy.wepp.interchange import _rust_interchange as native

    monkeypatch.setattr(native, "_import_wepppyo3_interchange", lambda: SimpleNamespace())
    with pytest.raises(native.WeppInterchangeUnavailableError, match="hbp_physical_day_calendar"):
        prepare_inputs(SimpleNamespace(multi_ofe=False, wepp_bin=binary),
                       SimpleNamespace(source_mapping="palouse-agriculture", custom_mapping_relpath=None),
                       None, None, tmp_path, "", None)


def test_fertilizer_price_reads_legacy_and_preserves_concurrent_controller_fields(tmp_path):
    wd = str(tmp_path)
    controller = WeppWq(wd, "palouse.cfg")
    path = tmp_path / "weppwq.nodb"
    original = path.read_bytes()
    snapshot = WeppWq.load_detached(wd)
    assert snapshot.nitrogen_fertilizer_price_usd_per_kg_n == pytest.approx(1.19 / 0.45359237)
    assert path.read_bytes() == original
    controller.set_control("1", "schema_version = 1")
    snapshot.set_nitrogen_fertilizer_price(0)
    saved = WeppWq.load_detached(wd)
    assert saved.controls == {"1": "schema_version = 1\n"}
    assert saved.nitrogen_fertilizer_price_usd_per_kg_n == 0
    before_invalid = path.read_bytes()
    for invalid in ("", None, True, "2.0", -1, float("inf"), float("nan")):
        with pytest.raises(ValueError, match="finite, nonnegative"):
            saved.set_nitrogen_fertilizer_price(invalid)
    assert path.read_bytes() == before_invalid


@pytest.mark.parametrize(("width", "expected"), [(10, [45., 45., 10.]), (100, [100.]), (150, [100.])])
def test_palouse_geometry_places_requested_buffer_last(tmp_path, width, expected):
    from wepppy.nodb.mods.palouse_ag.buffer import segment_toe
    from wepppy.topo.watershed_abstraction.slope_file import SlopeFile

    source = tmp_path / "parent.slp"
    source.write_text("97.5\n1\n0 12\n2 100\n0, 0.08 1, 0.04\n")
    destination = tmp_path / "hill.mofe.slp"
    assert segment_toe(SlopeFile(str(source)), 45, width, 19, str(destination)) == len(expected)
    lengths = [float(row.split()[1]) for row in destination.read_text().splitlines()[3::2]]
    assert lengths == expected


def test_palouse_mofe_creation_uses_same_access_preset_and_grass_default():
    from wepppy.project_config_serialization import parse_config_text

    def config(overrides, preset="palouse-agriculture"):
        snapshot = resolve_preset_snapshot(preset, overrides, source_revision="test")
        return parse_config_text(snapshot.config_bytes.decode())

    single, multi = config({}), config({"wepp:multi_ofe": "true"})
    named = config({}, "palouse-agriculture-mofe")
    assert named["watershed"]["mofe_max_ofes"] == 5
    assert named == {**multi, "watershed": {**multi["watershed"], "mofe_max_ofes": 5}}
    assert single["wepp"]["multi_ofe"] is False
    assert multi["wepp"]["multi_ofe"] is True
    assert multi["landuse"]["mofe_buffer_selection"] == 200
    assert multi["nodb"]["mods"] == single["nodb"]["mods"]
