"""Contract tests for Forest-owned specialization. Local native builds are opt-in."""

import logging
import os
from configparser import ConfigParser
from pathlib import Path
from types import SimpleNamespace

import jsonpickle
import pandas as pd
import pytest
import yaml

from wepppy.nodb.core.soils import Soils
from wepppy.soils import forest_rs
from wepppy.soils.forest_rs import profiles
from wepppy.soils.ssurgo.ssurgo import SoilSummary
from wepppy.wepp.management.managements import load_map

pytestmark = pytest.mark.integration

SOIL = """7778
Any comments:
1 1
'Forest loam' 'L' 2 .2 .75 1000000 .01 3
330 1.2 10 1 .30 .12 40 20 3 10 18
900 1.1 12 1 .25 .10 45 25 2 12 15
1 10000 0.2
"""


@pytest.fixture
def native(monkeypatch):
    executable = os.getenv("TEST_FOREST_SOIL_EXPORTER")
    if not executable:
        pytest.skip("Set TEST_FOREST_SOIL_EXPORTER for development integration")
    monkeypatch.setattr(profiles, "_EXPORTER", Path(executable).resolve(strict=True))
    forest_rs.kernel()
    profiles.check_exporter()


def test_preset_and_default():
    parser = ConfigParser()
    parser.read(Path(__file__).parents[2] / "wepppy/nodb/configs/disturbed-rs.cfg")
    config = SimpleNamespace(_config="example", _configparser=parser)
    selected = Soils.forest_rs_soils.fget
    assert selected(config)
    assert parser.getboolean("soils", "ksflag") and parser.getboolean("wepp", "frost")
    assert load_map("disturbed-rs")["42"]["DisturbedClass"] == "forest"
    for value in ("", "legacy", "None"):
        parser.set("soils", "producer", value)
        with pytest.raises(ValueError, match="producer"):
            selected(config)
    parser.remove_option("soils", "producer")
    assert not selected(config)


def test_unavailable_and_identity_mismatch(monkeypatch, tmp_path):
    monkeypatch.setattr(profiles, "_EXPORTER", tmp_path / "missing")
    with pytest.raises(RuntimeError, match="Install"):
        profiles.check_exporter()
    monkeypatch.setattr(
        forest_rs, "kernel", lambda: SimpleNamespace(inspect=lambda _: '[["other",{}]]')
    )
    with pytest.raises(RuntimeError, match="identities"):
        forest_rs.batch("inspect", [("expected", {})])


def _task(folder, key="forest", **changes):
    src = folder / "1.sol"
    src.write_text(SOIL)
    return {
        "disturbed_mukey": key,
        "source_soil_path": src,
        "output_path": folder / (key + ".sol"),
        "land_use": key,
        "texture": "loam",
        "sol_ver": 7778,
        "replacements": changes,
    }


def _args(source, dst):
    return (
        "11",
        source,
        dst,
        0.25,
        {"map_value": 0.25},
        0.65,
        True,
        330,
        False,
        0,
        False,
        10,
        None,
    )


def _inspect(path):
    return forest_rs.batch(
        "inspect", [("1", {"source": path.read_text(), "capacity": 10})]
    )["1"]["ofes"]


def test_specialization_replaced_before_export_and_reload(
    tmp_path, native, monkeypatch
):
    root = tmp_path / "soils"
    root.mkdir()
    task = _task(root, ki="*0.5", avke="*2", bd="1.3")
    task["recompute_wp_fc_using_rosetta_on_bd_override"] = True
    profiles.disturb([task], [], root, 10, True)
    src = root / "forest.soil.yaml"
    doc = yaml.safe_load(src.read_text())
    (ofe,) = doc["ofes"]
    assert ofe["layers"][0]["bottom_mm"] == 330
    assert ofe["layers"][0]["vertical_ksat_mm_h"] == 10
    assert ofe["specialization"]["first_layer_retention"]["prepared_fc_m3_m3"] > 0
    assert _inspect(root / "forest.sol")[0]["layers"][0]["vertical_ksat_mm_h"] == 20
    assert (root / "1.sol").read_text() == SOIL
    # Replacing an object must discard the old multiplier, erosion and density.
    ofe["specialization"] = {"lookup": "new", "surface_ksat_mm_h": {"multiply": 3}}
    src.write_text(yaml.safe_dump(doc))
    dst = tmp_path / "p1.sol"
    profiles.prepare([_args(src, dst)])
    profiles.verify_pairs(tmp_path, [1])
    (prepared,) = _inspect(dst)
    first, last = prepared["layers"]
    assert [first["bottom_mm"], last["bottom_mm"]] == [200, 330]
    assert first["vertical_ksat_mm_h"] == 30 and last["vertical_ksat_mm_h"] == 10
    assert first["fine_earth_bulk_density_g_cm3"] == 1.2
    assert prepared["interrill_erodibility_kg_s_m4"] == 1e6
    assert prepared["bottom_boundary"]["conductivity_mm_h"] == 0.25
    assert "map_value=0.25" in dst.read_text()
    original = dst.read_bytes()
    dst.write_bytes(original + b" ")
    with pytest.raises(ValueError, match="Stale"):
        profiles.verify_pairs(tmp_path, [1])
    dst.write_bytes(original)
    sibling = tmp_path / "p1.soil.yaml"
    sibling.write_text(sibling.read_text() + "\n")
    with pytest.raises(ValueError, match="Stale"):
        profiles.verify_pairs(tmp_path, [1])
    sibling.unlink()
    with pytest.raises(ValueError, match="Missing"):
        profiles.verify_pairs(tmp_path, [1])
    assert dst.read_bytes() == original


def test_stack_order_exception_and_no_partial_publication(tmp_path, native):
    first = _task(tmp_path, "forest", ksat=90)
    second = _task(tmp_path, "developed", ksat=4)
    plan = {
        "topaz_id": "11",
        "key": "hill_11.mofe",
        "sol_fn": "hill_11.mofe.sol",
        "stack": [second["output_path"], first["output_path"]],
        "land_uses": ["developed", "forest"],
    }
    profiles.disturb([first, second], [plan], tmp_path, 10, True)
    path = tmp_path / plan["sol_fn"]
    assert [o["layers"][0]["vertical_ksat_mm_h"] for o in _inspect(path)] == [4, 90]
    stack = path.with_suffix(".soil.yaml")
    assert [
        o["specialization"]["land_use"]
        for o in yaml.safe_load(stack.read_text())["ofes"]
    ] == plan["land_uses"]
    # A developed exemption conflicts with the single Forest bottom boundary.
    with pytest.raises(ValueError, match="common resolved bottom"):
        profiles.prepare([_args(stack, tmp_path / "p1.sol")])
    assert not (tmp_path / "p1.sol").exists()
    before = path.read_bytes()
    first["replacements"]["ksat"] = 11
    second["replacements"]["ksat"] = -1
    with pytest.raises(ValueError, match="export"):
        profiles.disturb([first, second], [plan], tmp_path, 10, True)
    assert before == path.read_bytes()
    assert _inspect(tmp_path / "forest.sol")[0]["layers"][0]["vertical_ksat_mm_h"] == 90
    with pytest.raises(RuntimeError, match="capacity"):
        profiles.disturb([first], [], tmp_path, 2, True)
    with pytest.raises(ValueError, match="key"):
        profiles.disturb([_task(tmp_path, "../x")], [], tmp_path, 10, True)
    (tmp_path / "1.sol.retention.json").touch()
    with pytest.raises(ValueError, match="retention"):
        profiles.disturb([first], [], tmp_path, 10, True)


def test_nodb_parquet_reload(tmp_path, native, monkeypatch):
    root = tmp_path / "soils"
    root.mkdir()
    profiles.disturb([_task(root, avke=35)], [], root, 10, True)
    summary = SoilSummary(
        mukey="forest",
        fname="forest.sol",
        soils_dir=str(root),
        desc="Test",
        build_date="2026-12-26",
    )
    serialized = jsonpickle.encode({"forest": summary})
    reopened = jsonpickle.decode(Soils._preprocess_json_for_decode(serialized))
    assert type(reopened["forest"]) is SoilSummary
    translator = SimpleNamespace(wepp=lambda top: 1)
    state = SimpleNamespace(
        wd=str(tmp_path),
        class_name="Soils",
        logger=logging.getLogger(__name__),
        soils=reopened,
        soils_dir=str(root),
        domsoil_d={"11": "forest", "14": "forest"},
        raw_ssurgo_domsoil_d={"11": "1234"},
        ssurgo_substitution_d={"11": {"replacement_mukey": "1", "reason": "fallback"}},
        watershed_instance=SimpleNamespace(translator_factory=lambda: translator),
    )
    state._subs_summary_gen = lambda: Soils._subs_summary_gen(state)
    refresh = []
    monkeypatch.setattr(
        "wepppy.nodb.core.soils.request_catalog_refresh",
        lambda *args: refresh.append(args),
    )
    Soils.dump_soils_parquet(state)
    data = pd.read_parquet(root / "soils.parquet")
    assert len(data) == 1 and data.topaz_id.item() == 11 and data.wepp_id.item() == 1
    assert data.mukey.item() == "forest" and data.raw_mukey.item() == "1234"
    assert data.substituted_mukey.item() == "1" and data.clay.item() == 20
    assert refresh == [(str(tmp_path), "soils/soils.parquet")]


def test_preflight_and_unchanged_checkout(monkeypatch, native, tmp_path):
    from wepp_runner.forest_release import RELEASE
    from wepppy.nodb import project_config_capabilities as capabilities
    from wepppy.nodb.core import forest

    parser = ConfigParser()
    parser.read(Path(__file__).parents[2] / "wepppy/nodb/configs/disturbed-rs.cfg")
    wepp = SimpleNamespace(
        wepp_bin=RELEASE, _config="disturbed-rs.cfg", _configparser=parser
    )
    soils = SimpleNamespace(
        mods=["disturbed"],
        wepp_instance=wepp,
        locales=("us",),
        config_stem="disturbed-rs",
        config_get_float=lambda section, key: 7778.0,
        soil_input_capacity=10,
        soils_map=None,
        ssurgo_db="ssurgo",
        uses_esdac=lambda: False,
    )
    monkeypatch.setattr(
        capabilities,
        "resolve_run_capability_authority",
        lambda obj: SimpleNamespace(runtime_tokens=("us",)),
    )
    forest_rs.preflight(soils, True)
    with pytest.raises(ValueError, match="Expected generated Forest soil"):
        forest._verify_soils(
            wepp, tmp_path, [1], {"p1": {"inputs": {"soil": "pw0.sol"}}}
        )
    with pytest.raises(ValueError, match="gridded"):
        forest_rs.preflight(soils, False)
    with pytest.raises(ValueError, match="Prepare again"):
        forest._verify_soils(wepp, tmp_path, [1])
    parser.remove_option("soils", "producer")
    forest._verify_soils(wepp, tmp_path, [1])
    assert not list(tmp_path.iterdir())


def test_reject_duplicate_yaml_and_marked_ingest(tmp_path, native):
    task = _task(tmp_path, avke=15)
    profiles.disturb([task], [], tmp_path, 10, True)
    src = tmp_path / "forest.soil.yaml"
    output = tmp_path / "p1.sol"
    src.write_text(src.read_text() + "schema: wepp-forest-soil-v1\n")
    with pytest.raises(ValueError, match="Duplicate"):
        profiles.prepare([_args(src, output)])
    src.unlink()
    with pytest.raises(ValueError, match="Missing authoritative"):
        profiles.prepare([_args(tmp_path / "forest.sol", output)])
    assert not output.exists()


def test_stack_after_removing_specialization(tmp_path, native):
    task = _task(tmp_path, ksat=20)
    profiles.disturb([task], [], tmp_path, 10, True)
    path = tmp_path / "forest.soil.yaml"
    doc = yaml.safe_load(path.read_text())
    del doc["ofes"][0]["specialization"]
    path.write_text(yaml.safe_dump(doc))
    plan = {
        "topaz_id": "11",
        "key": "hill_11.mofe",
        "sol_fn": "hill_11.mofe.sol",
        "stack": [task["output_path"]] * 2,
        "land_uses": ["forest"] * 2,
    }
    profiles.disturb([], [plan], tmp_path, 10, True)
    result = _inspect(tmp_path / plan["sol_fn"])
    assert [o["layers"][0]["vertical_ksat_mm_h"] for o in result] == [10, 10]


def test_native_treatment_parent_source(tmp_path, native, monkeypatch):
    from wepppy.nodb.mods.treatments import treatments

    parent = tmp_path / "parent" / "soils"
    child = tmp_path / "child" / "soils"
    for path in (parent, child):
        path.mkdir(parents=True)
    (parent / "763002.sol").write_text(SOIL)
    summary = SoilSummary(
        mukey="763002",
        fname="763002.sol",
        soils_dir=str(child),
        build_date="2026-12-26",
        desc="base",
    )
    soils = SimpleNamespace(
        parent_wd=str(parent.parent),
        soils_dir=str(child),
        islocked=lambda: True,
        domsoil_d={"101": "763002"},
        soils={"763002": summary},
        forest_rs_soils=True,
        soil_input_capacity=10,
        ksflag=True,
    )
    man = SimpleNamespace(disturbed_class="forest")
    land = SimpleNamespace(domlc_d={"101": "41"}, managements={"41": man})
    disturbed = SimpleNamespace(
        sol_ver=7778, land_soil_replacements_d={("loam", "forest"): {"avke": 55}}
    )
    controller = treatments.Treatments.__new__(treatments.Treatments)
    controller.logger = logging.getLogger(__name__)
    controller.wd = str(child.parent)
    monkeypatch.setattr(treatments, "simple_texture", lambda **kwargs: "loam")
    controller._modify_soil(land, soils, disturbed, "101")
    assert (
        _inspect(child / "763002-loam-forest.sol")[0]["layers"][0]["vertical_ksat_mm_h"]
        == 55
    )
    assert (parent / "763002.sol").read_text() == SOIL


def test_publication_rejects_links_and_rolls_back(tmp_path, monkeypatch):
    folder = tmp_path / "soils"
    folder.mkdir()
    link = tmp_path / "linked"
    link.symlink_to(folder)
    with pytest.raises(ValueError, match="unlinked"):
        profiles._publish([(link / "p1.sol", "bad")])
    src = folder / "p1.sol"
    src.write_text("base")
    src.chmod(0o600)
    linked = folder / "linked.sol"
    linked.symlink_to(src)
    with pytest.raises(ValueError, match="regular"):
        profiles._source(linked)
    with pytest.raises(ValueError, match="regular"):
        profiles._publish([(src, "changed"), (linked, "bad")])
    assert src.read_text() == "base"
    replace = os.replace

    def fail_second(before, after):
        if after.name == "p2.sol":
            raise OSError("test publish failure")
        replace(before, after)

    monkeypatch.setattr(profiles.os, "replace", fail_second)
    with pytest.raises(OSError, match="test publish"):
        profiles._publish([(src, "changed"), (folder / "p2.sol", "other")])
    assert src.read_text() == "base"
    profiles._publish([(src, "updated")])
    assert src.stat().st_mode & 0o777 == 0o600


def test_old_two_pass_extension_rejected(monkeypatch):
    from wepppyo3 import forest_soils

    monkeypatch.delattr(forest_soils, "ROSETTA_PTF_VERSION", raising=False)
    with pytest.raises(RuntimeError, match="native rosetta-ptf"):
        forest_rs.kernel()


def test_survey_one_batch_matches_wheel(monkeypatch):
    from rosetta_ptf import Rosetta2, Rosetta3
    from wepppy.soils.forest_rs import survey

    calls = []
    layer = dict(desgnmaster="A", hzdepb_r=30, sandtotal_r=45, claytotal_r=20)
    view = SimpleNamespace(
        get_components=lambda key: [{"cokey": key}],
        get_layers=lambda key: [dict(layer, dbthirdbar_r=None if key == 1 else 1.45)],
    )

    def record(operation, jobs):
        calls.append(operation)
        return forest_rs.batch(operation, jobs)

    monkeypatch.setattr(survey, "batch", record)
    results = survey._derive(view, [1, 2])
    assert calls == ["derive"]
    texture = dict(sand=45, silt=35, clay=20)
    for key, predicted in (
        ("1", Rosetta2().predict_kwargs(**texture)),
        ("2", Rosetta3().predict_kwargs(**texture, bd=1.45)),
    ):
        row = results[key]["rows"][0]
        assert row["field_cap"] == pytest.approx(predicted["fc"], abs=1e-12)
        assert row["wilt_pt"] == pytest.approx(predicted["wp"], abs=1e-12)
        assert row["ksat_r"] == pytest.approx(predicted["ks"] / 8.64, abs=1e-12)
