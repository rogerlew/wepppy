"""Rebuild H547 in a private copy of the study run. See package.md."""

if __name__ == "__main__":
    import json
    import os
    import shutil
    import sys
    import tempfile
    from pathlib import Path

    if os.environ.get("REDIS_HOST") != "127.0.0.1" or not os.environ.get("REDIS_PORT"):
        raise RuntimeError("Use a private scratch Redis instance (see package.md)")
    import pandas as pd

    from wepppy.nodb import armored_bare as p
    from wepppy.nodb.core import Landuse, Soils
    from wepppy.nodb.mods.disturbed import Disturbed

    src = Path("/wc1/runs/th/throbbing-sylvan")
    base = Path(sys.argv[1])
    wd = Path(tempfile.mkdtemp(prefix="armored-", dir=sys.argv[2]))
    print(wd, flush=True)
    for name in [
        "ron",
        "landuse",
        "soils",
        "watershed",
        "disturbed",
        "wepp",
        "climate",
        "unitizer",
    ]:
        fn = name + ".nodb"
        raw = (src / fn).read_text().replace(str(src), str(wd))
        for module in ["landuse", "soils", "watershed", "ron", "wepp", "climate"]:
            raw = raw.replace(
                "wepppy.nodb." + module + ".", "wepppy.nodb.core." + module + "."
            )
        (wd / fn).write_text(raw)
    for folder in ["soils", "landuse", "disturbed", "watershed"]:
        shutil.copytree(src / folder, wd / folder)
    for f in ["dem/wbt/subwta.tif", "nodb.version"]:
        (wd / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / f, wd / f)
    for ext in [".sol", ".sol.provenance.json"]:
        shutil.copyfile(base / ("1652136" + ext), wd / "soils" / ("1652136" + ext))
    identity = json.loads((base / "1652136.sol.provenance.json").read_bytes())[
        "source"
    ]["binding"]["identity"]
    s = Soils.getInstance(str(wd))
    lu = Landuse.getInstance(str(wd))
    d = Disturbed.getInstance(str(wd))
    assert s.wd == lu.wd == d.wd == str(wd)
    print(
        "scope",
        p.in_scope(s),
        lu.mode,
        s.mode,
        s.ssurgo_db,
        lu.lc_fn,
        s.ssurgo_fn,
        s.watershed_instance.subwta,
        lu.domlc_d["2871"],
        lu.managements["31"].man_fn,
        lu.ron_instance.cellsize,
        flush=True,
    )
    print(
        "soil", list(s.soils)[:10], s.ssurgo_domsoil_d["2871"], s.soils["1652136"].fname
    )
    with s.locked():
        s._soil_data_source = identity
        s._soil_data_policy = "explicit"
        s._armored_bare_enabled = True
        s.raw_ssurgo_domsoil_d = s.ssurgo_domsoil_d.copy()
        s.domsoil_d = s.ssurgo_domsoil_d.copy()
    print(
        "available", p.unavailable(s, lu, s.mode), p.admission(s, lu, True), flush=True
    )
    print("profile", p._profile(s, "1652136", p._survey()["1652136"]), flush=True)
    records, origins = p._decisions(s, lu, True)
    print("overlap", origins, records["2871:0"], flush=True)
    assert list(origins) == ["2871:0"]
    from wepppy.nodb.base import TriggerEvents
    from wepppy.nodb.core import Wepp

    w = Wepp.getInstance(str(wd))
    assert w.wd == str(wd)
    (wd / "wepp/runs").mkdir(parents=True)
    translator = s.watershed_instance.translator_factory()
    from wepppy.nodb.core.wepp import prep_soil
    from wepppy.wepp.management import read_management
    from wepppy.wepp.soils.utils import WeppSoilUtil

    lu.build_managements()
    for stage in ("clean", "True", "False"):
        enabled = stage == "True"
        with s.locked():
            s._armored_bare_enabled = enabled
            s.domsoil_d = s.ssurgo_domsoil_d.copy()
            bases = set(s.domsoil_d.values())
            s.soils = {k: v for k, v in s.soils.items() if k in bases}
        s.trigger(TriggerEvents.SOILS_BUILD_COMPLETE)
        print(
            "result",
            stage,
            s.armored_bare_result.get("area_ha"),
            s.armored_bare_result.get("applied"),
        )
        frame = pd.read_parquet(wd / "landuse/landuse.parquet")
        print(
            frame[frame.wepp_id == 547][
                ["key", "man_fn", "cancov", "inrcov", "rilcov"]
            ].to_string(index=False)
        )
        assert int(frame[frame.wepp_id == 547].key.item()) == (998 if enabled else 31)
        saved = Soils.load_detached(str(wd))
        cover = Landuse.load_detached(str(wd))
        assert saved.armored_bare_enabled is enabled
        assert bool(getattr(cover, "_armored_bare_origins", {})) is enabled
        assert cover.domlc_d["2871"] == ("998" if enabled else "31")
        summary = pd.read_parquet(wd / "soils/soils.parquet")
        assert summary[summary.wepp_id == 547].mukey.item() == saved.domsoil_d["2871"]
        print("soil artifact", s.domsoil_d["2871"], flush=True)
        w._prep_managements(translator)
        soil = s.soils[s.domsoil_d["2871"]]
        prep_soil(
            (
                "2871",
                str(wd / "soils" / soil.fname),
                str(wd / "wepp/runs/p547.sol"),
                w.kslast,
                None,
                s.initial_sat,
                s.clip_soils,
                s.clip_soils_depth,
                s.clip_soils_minimum,
                s.clip_soils_minimum_depth,
                False,
                w.soil_input_capacity,
                None,
            )
        )
        d.pmetpara_prep()
        for name in ["p547.man", "p547.sol", "pmetpara.txt"]:
            shutil.copyfile(wd / "wepp/runs" / name, wd / (stage + name))
        man = read_management(str(wd / (stage + "p547.man")))
        ofe = WeppSoilUtil(str(wd / (stage + "p547.sol"))).obj["ofes"][0]
        print(
            "prepared",
            stage,
            man.inis[0].data.inrcov,
            man.inis[0].data.rilcov,
            man.plants[0].data.xmxlai,
            ofe["kr"],
            ofe["horizons"][0]["ksat"],
        )
        assert float(ofe["kr"]) == (0.00001 if enabled else 0.0001)
        assert float(ofe["horizons"][0]["ksat"]) == 10
        if enabled:
            assert "ArmBare1,0.95,0.8" in (wd / "Truepmetpara.txt").read_text()
            assert man.inis[0].data.inrcov == man.inis[0].data.rilcov == 0.9
            assert man.plants[0].data.xmxlai == 0.1
    for name in ["p547.man", "p547.sol", "pmetpara.txt"]:

        def readback(stage, name=name):
            return [
                line
                for line in (wd / (stage + name)).read_bytes().splitlines(keepends=True)
                if not (name.endswith(".sol") and line.startswith(b"# Build Date:"))
            ]

        assert readback("clean") == readback("False"), name
    print("clone ok")
