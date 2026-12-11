"""Check prepared physical files, native layer inventories and scenario inheritance."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tomllib

import pytest

from tests.nodb.mods._omni_test_support import omni_module
from wepppy.nodb.mods.palouse_ag.calibration import (
    apply_prepared_calibration, calibration_snapshot, measured_initial_pools, soil_chemistry,
)
from wepppy.wepp.management.managements import get_management_summary
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.management.utils.multi_ofe import ManagementMultipleOfeSynth
from wepppy.wepp.soils.utils import SoilMultipleOfeSynth, WeppSoilUtil


def soil(path, name='study soil'):
    path.write_text(
        f"7778\n# Source Data: Surgo\nAny comments:\n1 1\n'{name}' 'loam' 3 .2 .75 400000 .002 2\n"
        "50 1.4 18 1 .3 .1 10 10 2 2 1\n200 1.4 9 1 .3 .1 50 50 2 6 1\n"
        "400 1.4 3 1 .3 .1 10 20 2 7 1\n1 10000 .05\n"
    )


def cal(wd, value):
    lookup, _ = calibration_snapshot(wd)
    lookup["profiles"]["study soil"] = {"managements": {"82": {"beinp": {"28": value},
                                                                "surface_ksat_mm_h": 7}}}
    (wd / "palouse_ag/calibration.json").write_text(json.dumps(lookup))


def plant_values(path):
    man, _ = _read_prepared_management(path)
    return {plant.name: plant.data.beinp for plant in man.plants if hasattr(plant.data, "beinp")}


def test_parent_and_cloned_child_consume_isolated_lookup(tmp_path, omni_module, monkeypatch):
    parent = tmp_path / "parent"
    parent.mkdir()
    cal(parent, 27)
    monkeypatch.setattr(omni_module, "nodir_resolve", lambda *args, **kwargs: None)
    child = Path(omni_module._omni_clone({"type": "dummy"}, str(parent), runid="palouse"))
    assert calibration_snapshot(parent)[1] == calibration_snapshot(child)[1]
    cal(child, 31)

    def prepare(wd):
        runs = wd / "wepp/runs"
        runs.mkdir(parents=True, exist_ok=True)
        man = get_management_summary(82, "palouse-agriculture").get_management()
        for stem, name in (("p2", "study soil"), ("p3", "other soil")):
            soil(runs / f"{stem}.sol", name)
            (runs / f"{stem}.man").write_text(str(man))
        lookup, sha = calibration_snapshot(wd)
        before = plant_values(runs / "p2.man")
        for ident in (2,3):
            apply_prepared_calibration(runs, ident, ["82"], lookup)
        after = plant_values(runs / "p2.man")
        assert plant_values(runs / "p3.man") == before
        assert [h["ksat"] for h in WeppSoilUtil(str(runs/"p2.sol")).obj["ofes"][0]["horizons"]] == [7,7,3]
        assert [h["ksat"] for h in WeppSoilUtil(str(runs/"p3.sol")).obj["ofes"][0]["horizons"]] == [18,9,3]
        assert WeppSoilUtil(str(runs/"p2.sol")).obj["ofes"][0]["res_lyr"]["kslast"] == .05
        return {k:v for k,v in after.items() if v != before[k]}, sha
    with ThreadPoolExecutor(2) as pool:
        (first, a), (second, b) = pool.map(prepare, (parent, child))
    assert a != b and list(first.values()) == [27] and list(second.values()) == [31]


def test_segmented_soil_and_management_calibrate_crop_only(tmp_path):
    cal(tmp_path, 27)
    lookup, _ = calibration_snapshot(tmp_path)
    src = tmp_path/"source.sol"
    soil(src)
    SoilMultipleOfeSynth([str(src), str(src)]).write(str(tmp_path/"p2.sol"), ksflag=1)
    keys = ["82","200"]
    stack = [get_management_summary(int(key), "palouse-agriculture").get_management() for key in keys]
    man = ManagementMultipleOfeSynth(stack).build(sim_years=3)
    path = tmp_path/"p2.man"
    path.write_text(str(man))
    before = plant_values(path)
    apply_prepared_calibration(tmp_path, 2, keys, lookup, source_soil=src)
    after = plant_values(path)
    assert [v for name,v in after.items() if before[name] != v] == [27]
    profile = WeppSoilUtil(str(tmp_path/"p2.sol"))
    assert [[h["ksat"] for h in o["horizons"]] for o in profile.obj["ofes"]] == [[7,7,3],[18,9,3]]
    assert after["OFE2_bromegr1"] == before["OFE2_bromegr1"]


def test_interval_inventory_conserves_mass_and_distinguishes_unsampled_from_zero():
    record = {"site":"field", "source":"preplant test", "sample_date":"2023-01-01",
              "management_key":"82", "management_sha256":"mgmt", "soil_sha256":"soil",
              "geometry_source":"day-one native soil geometry", "layer_bottom_mm":[100,200,300,400],
              "layer_dry_bulk_density_mg_m3":[1,1.25,1.3,1.3],
              "intervals":{"nitrate_n":[{"top_mm":0,"bottom_mm":150,"kg_ha":30},
                                        {"top_mm":200,"bottom_mm":300,"kg_ha":0}]}}
    args=dict(start_year=2023,soil_sha256="soil",management_sha256="mgmt",layers=4,key="82")
    with pytest.raises(ValueError, match="Partial"):
        measured_initial_pools(record, **args)
    record.update(background_source="control initialization",background_mg_kg={"nitrate_n":{"2":4}})
    measured = measured_initial_pools(record, **args)
    # 20 + 10 kg/ha observed; the unsampled lower half of layer 2 contributes 2.5 kg/ha.
    assert measured["nitrate_n"] == [20,10,0,-1]
    result = soil_chemistry({"profiles":{}, "soil_defaults":{"rtn":.02,"rtof":.5,"cmn":.0003}},
                            "soil","82",4,measured)
    assert tomllib.loads(result)["initial"]["nitrate_n"] == [20,10,0,-1]
    with pytest.raises(ValueError, match="first simulation day"):
        measured_initial_pools({**record, "sample_date":"2023-04-30"},**args)
