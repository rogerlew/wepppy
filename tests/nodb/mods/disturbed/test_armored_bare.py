"""Release, footprint, management and reversal boundaries for Armored Bare."""

import hashlib
import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from wepppy.nodb import armored_bare as pilot
from wepppy.nodb.core.landuse import LanduseMode
from wepppy.nodb.core.soils import Soils, SoilsMode
from wepppy.nodb.mods.disturbed.disturbed import (
    Disturbed,
    read_disturbed_land_soil_lookup,
)
from wepppy.soils.ssurgo.source import SoilDataSourceError
from wepppy.wepp.management import get_management_summary, load_map

pytestmark = [pytest.mark.nodb]


def test_catalog_and_parameters():
    for name in (
        "au-disturbed",
        "c3s-disturbed-nigeria",
        "c3s-disturbed",
        "ca-disturbed",
        "disturbed",
        "esdac",
        "eu-disturbed",
        "eu-esdac-disturbed",
        "lu10v5ua",
        None,
        "palouse-agriculture",
        "palouse",
        "revegetation",
        "rred",
        "turkey",
        "vi-disturbed",
    ):
        mapping = load_map(name)
        assert [
            k for k, r in mapping.items() if r.get("DisturbedClass") == pilot.CLASS
        ] == ["998"]
        m = get_management_summary(998, name).get_management()
        assert m.inis[0].data.inrcov == m.inis[0].data.rilcov == 0.9
        assert m.plants[0].data.xmxlai == 0.1
        assert "ArmBare1" in str(m.build_multiple_year_man(2))
    rows = read_disturbed_land_soil_lookup(
        str(pilot._TABLE.with_name("disturbed_land_soil_lookup.csv"))
    )
    for texture in ("clay loam", "loam", "sand loam", "silt loam"):
        bare = rows[texture, "bare"]
        armor = rows[texture, pilot.CLASS]
        assert float(armor["kr"]) == pytest.approx(float(bare["kr"]) * 0.1)
        for field in ("ki", "shcrit", "avke", "pmet_kcb", "pmet_rawp"):
            assert armor[field] == bare[field]


def test_visibility_and_legacy_preferences(monkeypatch):
    import wepppy.nodb.project_config_capabilities as registry

    profile = NS(locale_profile="continental-us")
    monkeypatch.setattr(registry, "resolve_run_capability_authority", lambda c: profile)
    config = {}
    state = NS(mods=["disturbed"], config_get_raw=lambda s, k, d: config.get(k, d))
    visible = Disturbed.show_armored_bare.fget
    saved = Soils.armored_bare_enabled.fget
    assert not visible(state) and not saved(state)
    for show in (True, False):
        for enabled in (True, False):
            config.update(
                show_armored_bare=str(show), armored_bare_enabled=str(enabled)
            )
            assert visible(state) is show
            assert pilot.config_flag(state, "soils", "armored_bare_enabled") is enabled
            assert not saved(state)
    state._armored_bare_enabled = True
    config["show_armored_bare"] = "true"
    for locale in ("alaska", "hawaii", "us-virgin-islands", "europe", None):
        profile.locale_profile = locale
        assert not visible(state) and saved(state)
    profile.locale_profile = "continental-us"
    state.mods = []
    assert not visible(state)
    config["show_armored_bare"] = "invalid"
    with pytest.raises(ValueError, match="show_armored_bare"):
        visible(state)
    state._armored_bare_enabled = "false"
    with pytest.raises(ValueError, match="saved"):
        saved(state)


def _grid(path, data):
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=1,
        width=len(data),
        count=1,
        dtype="int32",
        crs="EPSG:32610",
        transform=from_origin(1, 100, 10, 10),
        nodata=-1,
    ) as grid:
        grid.write(np.array([data], dtype="int32"), 1)
    return path


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "in_scope", lambda s: True)
    cover = _grid(tmp_path / "cover.tif", [31, 31, 31, 31, 52, 52, 52, 52])
    watershed = NS(
        subwta=_grid(tmp_path / "hills.tif", [101] * 8),
        mofe_map=_grid(tmp_path / "ofe.tif", [1] * 4 + [2] * 4),
        mofe_buffer=False,
    )
    mapping = load_map("disturbed")
    lu = NS(
        mode=LanduseMode.Gridded,
        lc_fn=cover,
        wd=tmp_path,
        mods=["disturbed"],
        multi_ofe=True,
        locked=nullcontext,
        ron_instance=NS(cellsize=10),
        domlc_d={"101": "31"},
        domlc_mofe_d={"101": {"1": "31", "2": "52"}},
        get_mapping_dict=lambda: mapping,
        managements={
            key: get_management_summary(key, "disturbed") for key in ("31", "52")
        },
        _build_multiple_ofe=lambda **kw: None,
        build_managements=lambda **kw: None,
    )
    src = {
        "profile": "wepppy-json-v1",
        "release": pilot.RELEASE,
        "endpoint": "https://example.org",
    }
    path = tmp_path / "80854.sol"
    path.write_text("# Mukey: 80854\n# Major Component: 28132098 (comppct_r = 100.0)\n")
    manifest = {
        "id": pilot.RELEASE,
        "datasets": [{"dataset": "SSURGO", "sha256": pilot._DIGEST}],
    }
    binding = {"schema_version": 1, "historical_rows_unknown": False, "identity": src}
    fetch = {
        "table": "component",
        "row_count": 1,
        "identity": src,
        "metadata": {"release_manifest": manifest},
    }
    record = {
        "schema_version": 1,
        "mukey": 80854,
        "cokey": 28132098,
        "source": {"binding": binding, "fetches": [fetch]},
        "soil_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    path.with_suffix(".sol.provenance.json").write_text(json.dumps(record))
    return NS(
        landuse_instance=lu,
        watershed_instance=watershed,
        locked=nullcontext,
        soils_dir=tmp_path,
        soils={"80854": NS(fname=path.name)},
        mode=SoilsMode.Gridded,
        soil_data_source=src,
        soil_data_policy="explicit",
        armored_bare_enabled=True,
        soils_map=None,
        ssurgo_db="ssurgo/gNATSGSO/2025",
        ssurgo_fn=_grid(tmp_path / "soil.tif", [80854] * 8),
        raw_ssurgo_domsoil_d={"101": "80854"},
        domsoil_d={"101": "80854"},
        ssurgo_substitution_d={},
    )


def test_mixed_units_and_user_edits(run):
    lu = run.landuse_instance
    for _ in range(2):
        with pilot.reconcile(run):
            assert lu.domlc_mofe_d["101"] == {"1": "998", "2": "52"}
        result = run._armored_bare_result
        assert (result["detected"], result["applied"], result["area_ha"]) == (
            2,
            1,
            0.04,
        )
    run.armored_bare_enabled = False
    with pilot.reconcile(run):
        assert lu.domlc_mofe_d["101"]["1"] == "31"
    run.armored_bare_enabled = True
    for key in ("52", "41", "31", "998"):
        pilot.record_selection(lu, "101", "1", key)
        lu.domlc_mofe_d["101"]["1"] = key
        with pilot.reconcile(run):
            assert lu.domlc_mofe_d["101"]["1"] == ("998" if key == "31" else key)
        assert run._armored_bare_result["applied"] == int(key == "31")
    run.armored_bare_enabled = False
    with pilot.reconcile(run):
        assert lu.domlc_mofe_d["101"]["1"] == "998"


@pytest.mark.parametrize(
    "total,soil,mapped,joint,effective",
    [
        pytest.param(57, 33, 29, 28, "998", id="381"),
        pytest.param(60, 42, 23, 23, "998", id="591-plurality"),
        pytest.param(28, 12, 11, 11, "31", id="383"),
        pytest.param(17, 7, 9, 7, "31", id="532"),
        pytest.param(76, 55, 59, 53, "998", id="553"),
        pytest.param(55, 40, 44, 39, "998", id="569"),
        pytest.param(8, 5, 3, 0, "998", id="disjoint"),
        pytest.param(8, 5, 0, 0, "998", id="missing-cover-pixels"),
        pytest.param(8, 4, 8, 4, "31", id="tie"),
        pytest.param(8, 3, 8, 3, "31", id="below"),
    ],
)
def test_selected_bare_soil_majority(run, total, soil, mapped, joint, effective):
    lu = run.landuse_instance
    lu.multi_ofe = False
    lu.domlc_mofe_d = None
    _grid(run.watershed_instance.subwta, [101] * total)
    _grid(run.ssurgo_fn, [80854] * soil + [-1] * (total - soil))
    # Place exactly 'joint' Bare cells on the verified soil.
    other = [52, 41, 42] if mapped else [-1]
    cover = [other[i % len(other)] for i in range(total)]
    cover[soil - joint : soil - joint + mapped] = [31] * mapped
    _grid(lu.lc_fn, cover)
    with pilot.reconcile(run):
        assert lu.domlc_d["101"] == effective
    row = run._armored_bare_result["units"]["101:0"]
    assert row["selected"] == "31"
    assert row["reason"] == ("applied" if effective == "998" else "insufficient_overlap")
    assert (row["cells"], row["soil_cells"], row["mapped_cells"]) == (total, soil, mapped)
    assert row["joint"] == row["mapped_joint"] == joint


def test_sibling_bare_segments_use_their_own_soil_cells(run):
    lu = run.landuse_instance
    lu.domlc_mofe_d["101"]["2"] = "31"
    _grid(run.ssurgo_fn, [80854, 80854, 12, -1, 80854, 80854, 80854, -1])
    _grid(lu.lc_fn, [31, 31, 31, 31, 52, 41, 31, 31])
    for enabled in (True, False, True, True):
        run.armored_bare_enabled = enabled
        with pilot.reconcile(run):
            assert lu.domlc_mofe_d["101"] == {"1": "31", "2": "998" if enabled else "31"}
        if enabled:
            rows = run._armored_bare_result["units"]
            assert rows["101:1"]["soil_cells"] == 2
            assert rows["101:2"]["soil_cells"] == 3
            assert rows["101:2"]["joint"] == 1


def test_gridded_requires_aligned_sources_even_for_explicit_bare(run):
    lu = run.landuse_instance
    pilot.record_selection(lu, "101", "1", "31")
    _grid(lu.lc_fn, [31])
    with pytest.raises(ValueError, match="aligned"):
        pilot._decisions(run, lu, True)
    lu.lc_fn.unlink()
    with pytest.raises(rasterio.errors.RasterioIOError):
        pilot._decisions(run, lu, True)
    lu.mode = LanduseMode.Single
    row = pilot._decisions(run, lu, True)[0]["101:1"]
    assert row["effective"] == "998"
    assert row["soil_cells"] == row["joint"] == 4
    assert "mapped_cells" not in row and "mapped_joint" not in row


def test_soil_majority_explicit_choice_and_rollback(run):
    lu = run.landuse_instance
    lu.multi_ofe = False
    lu.domlc_mofe_d = None
    _grid(run.ssurgo_fn, [80854] * 4 + [-1] * 4)
    with pilot.reconcile(run):
        assert lu.domlc_d["101"] == "31"
    assert run._armored_bare_result["reasons"] == {"insufficient_overlap": 1}
    pilot.record_selection(lu, "101", "0", "31")
    assert not pilot._decisions(run, lu, True)[1]
    _grid(run.ssurgo_fn, [80854] * 8)
    with pytest.raises(RuntimeError, match="writer"), pilot.reconcile(run):
        assert lu.domlc_d["101"] == "998"
        raise RuntimeError("writer")
    assert lu.domlc_d["101"] == "31"
    assert not lu._armored_bare_origins
    assert run._armored_bare_result["applied"] == 0
    with pilot.reconcile(run):
        assert lu.domlc_d["101"] == "998"
    row = run._armored_bare_result["units"]["101:0"]
    assert row["joint"] == row["soil_cells"] == 8
    assert row["mapped_joint"] == row["mapped_cells"] == 4
    run.mode = SoilsMode.Single
    with pilot.reconcile(run):
        assert lu.domlc_d["101"] == "31"


def test_no_borrowed_or_ambiguous_targets(run):
    lu = run.landuse_instance
    mapping = lu.get_mapping_dict()
    mapping["copy"] = mapping["998"]
    with pytest.raises(ValueError, match="exactly one"), pilot.reconcile(run):
        pytest.fail("ambiguous target")
    assert lu.domlc_mofe_d["101"]["1"] == "31"
    run.raw_ssurgo_domsoil_d["101"] = "1406248"
    with pilot.reconcile(run):
        pass
    assert run._armored_bare_result["detected"] == 2
    assert run._armored_bare_result["applied"] == 0
    run.domsoil_d["101"] = "1406248"
    assert pilot._decisions(run, lu, True)[0]["101:1"]["reason"] == "no_base_soil"
    lu.domlc_d = None
    assert pilot._decisions(run, lu, True) == ({}, {})


def test_provenance(run):
    row = pilot._survey()["80854"]
    assert len(pilot._survey()) == 193
    assert pilot._profile(run, "80854", dict(row, cokey="1")) == (
        "component_mismatch",
        28132098,
    )
    path = Path(run.soils_dir) / "80854.sol"
    sidecar = path.with_suffix(".sol.provenance.json")
    record = json.loads(sidecar.read_text())
    record["cokey"] = 42
    sidecar.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="header"):
        pilot._profile(run, "80854", row)
    path.write_text("changed")
    with pytest.raises(SoilDataSourceError, match="hash"):
        pilot._profile(run, "80854", row)


def test_custom_files_and_statsgo_never_apply(run):
    lu = run.landuse_instance
    from wepppy.wepp.management import WEPPPY_MAN_DIR

    lu.custom_mapping_relpath = "custom.json"
    lu.source_mapping = "disturbed"
    for row in lu.get_mapping_dict().values():
        row["ManagementDir"] = str(WEPPPY_MAN_DIR)
    assert pilot._decisions(run, lu, True)[1]["101:1"]["effective"] == "998"
    for key in ("31", "998"):
        row = lu.get_mapping_dict()[key]
        original = row["ManagementFile"]
        row["ManagementFile"] = "forest.man"
        records, origins = pilot._decisions(run, lu, True)
        assert records["101:1"]["reason"] == "management_override" and not origins
        row["ManagementFile"] = original
    run._armored_bare_statsgo = True
    records, origins = pilot._decisions(run, lu, True)
    assert records["101:1"]["reason"] == "statsgo_fallback" and not origins


def test_attempt_failure_and_stale_same_key_edit(run):
    @pilot.observe_build
    def build(soils):
        raise ValueError("base soil failed")

    with pytest.raises(ValueError, match="base soil"):
        build(run)
    assert run._armored_bare_attempt == "failed"
    lu = run.landuse_instance
    with pytest.raises(RuntimeError, match="Inputs changed"), pilot.reconcile(run):
        pilot.record_selection(lu, "101", "1", "998")
    assert not lu._armored_bare_origins
    assert lu.domlc_mofe_d["101"]["1"] == "998"
