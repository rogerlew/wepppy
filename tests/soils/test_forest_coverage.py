"""Offline v2 completion must never change the pinned Builder policy."""

import json

import pyarrow.parquet as pq
import pytest

from wepppy.soils.forest_rs import coverage, evidence, project

pytestmark = pytest.mark.integration


def sample():
    def unit(key, rock, rubble=0):
        return {
            "mukey": key,
            "status": "candidate",
            "policy": coverage.POLICY,
            "rock_pct": rock + rubble / 2,
            "total_pct": 100,
            "bedrock_pct": rock,
            "rubble_pct": rubble,
            "mineral": None if rock == 100 else {"name": key},
        }

    records = {key: unit(key, 0) for key in ["2", "10", coverage.GAP]}
    records["8"] = unit("8", 55, 30)
    records["9"] = unit("9", 100)
    return coverage.Units("test", records, {k: {"id": k} for k in records})


def test_mixed_and_gap():
    units = sample()
    ofe, audit = coverage._plane(100, {"8": 40, "2": 40}, units, 0.75)
    assert ofe["rock_area_fraction"] == pytest.approx(0.28)
    assert ofe["source_key"] == "2"
    assert audit["weights_m2"][coverage.GAP] == 20
    assert (audit["bedrock_m2"], audit["rubble_m2"], audit["mineral_m2"]) == (
        22,
        12,
        72,
    )
    assert coverage._plane(1, {}, units, 0.75)[0]["source_key"] == coverage.GAP
    assert coverage._plane(2, {"10": 1, "2": 1}, units, 0.75)[0]["source_key"] == "2"


def test_gaps_cannot_conceal_bad_data(tmp_path):
    u = sample()
    with pytest.raises(KeyError):
        coverage._plane(1, {"404": 1}, u, 0.5)
    with pytest.raises(ValueError, match="area"):
        coverage._plane(1, {"2": 2}, u, 0.5)
    with pytest.raises(ValueError, match="catalog"):
        u.merge(coverage.Units("other", {}, {}))
    (tmp_path / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="manifest"):
        coverage.catalog(tmp_path, None)
    with pytest.raises(ValueError, match="unresolved footprint"):
        evidence.stage(
            tmp_path / "old.yaml",
            [(1, {})],
            {},
            "test",
            saturation=0.75,
            frost=True,
            raster_sha256="a",
        )


def test_exposed_footprint_preserves_canopy_and_receipts(tmp_path):
    hills = {
        7: [
            {
                "area_m2": 10,
                "weights_m2": {"9": 10},
                "selected": "42",
                "effective": "42",
                "authority": "landcover",
            }
        ]
    }
    root = tmp_path / "staged"
    lookup = (
        project.MAPPING.parents[3]
        / "nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv"
    )
    coverage.build(root, hills, sample(), lookup, "raster", saturation=0.75, frost=True)
    (row,) = pq.read_table(root / "soils.parquet").to_pylist()
    assert row["landuse"] == "42"
    for field, suffix in [
        ("soil_sha256", "soil.yaml"),
        ("base_sha256", "base.yaml"),
        ("evidence_sha256", "base.evidence.json"),
    ]:
        assert row[field] == project.digest(root / f"p7.{suffix}")
    (ofe,) = json.loads((root / "p7.soil.yaml").read_bytes())["ofes"]
    assert ofe == {"rock_area_fraction": 1.0, "mineral": None, "source_key": "9"}
