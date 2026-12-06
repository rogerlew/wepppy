"""Verify the management-to-soil join and the material written to the run deck."""
from types import SimpleNamespace

import pytest


def test_prepare_hillslopes_sharing_ssurgo_source(tmp_path, monkeypatch):
    from wepppy.nodb.core.wepp import prep_soil
    from wepppy.nodb.mods.palouse_ag.conductivity import hillslope_tillage
    from wepppy.wepp.interchange import _rust_interchange
    from wepppy.wepp.management.managements import load_map
    from wepppy.wepp.soils.utils import WeppSoilUtil

    source = tmp_path / "soil.sol"
    source.write_text(
        "7778\n# Source Data: Surgo\nAny comments:\n1 1\n"
        "'soil' 'loam' 3 0.2 0.75 400000 0.002 2.0\n"
        "50 1.4 18 1 0.3 0.1 10 10 2 2 1\n"
        "200 1.4 9 1 0.3 0.1 50 50 2 6 1\n"
        "400 1.4 3 1 0.3 0.1 10 20 2 7 1\n1 10000 0.05\n"
    )
    original = source.read_bytes()
    landuse = SimpleNamespace(
        _palouse_catalog=lambda: load_map("palouse-agriculture"),
        domlc_d={"11": "82", "21": "201", "31": "213", "41": "221", "51": "81"},
    )
    run = SimpleNamespace(config_get_str=lambda *_: "palouse-agriculture", landuse_instance=landuse)
    tillage = hillslope_tillage(run, SimpleNamespace(mode=0))
    assert tillage == {"11": "mulch", "21": "conventional", "31": "no-till", "41": None, "51": None}
    assert hillslope_tillage(run, SimpleNamespace(mode=5)) == {}

    def native(surface, source_mm_h, treatment):
        assert surface == [(50, 10, 10, 2), (200, 50, 50, 6)]
        assert source_mm_h == 18
        return {"mulch": 11, "conventional": 4}[treatment]

    monkeypatch.setattr(_rust_interchange, "require_wepppyo3_interchange",
                        lambda *_: SimpleNamespace(palouse_surface_conductivity=native))
    for hill, expected in zip(tillage, ([11, 11], [4, 4], [18, 9], [18, 9], [18, 9]), strict=True):
        dst = tmp_path / f"p{hill}.sol"
        args = (hill, str(source), str(dst), None, None, .75, False, None, False, None, False, 10, tillage[hill])
        prep_soil(args)
        staged = WeppSoilUtil(str(dst)).obj
        assert staged["ksflag"] == 1
        ofe = staged["ofes"][0]
        assert [h["ksat"] for h in ofe["horizons"]] == [*expected, 3]
        assert ofe["res_lyr"]["kslast"] == pytest.approx(.05)
    assert source.read_bytes() == original
