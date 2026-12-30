import json

import pytest

from wepppy.soils.forest_rs import evidence as api

pytestmark = pytest.mark.unit


def test_stage_uses_footprint(tmp_path):
    path = tmp_path / "test.soil.yaml"
    rows = {
        k: dict(
            status="candidate",
            total_pct=100,
            mukey=k,
            rock_pct=r,
            mineral={"name": k},
            reasons=[],
        )
        for k, r in (("1", 6), ("2", 2), ("3", 100))
    }
    kwargs = dict(saturation=0.75, frost=True, raster_sha256="test")
    receipt = api.stage(
        path, [(100, {"1": 75, "2": 25}), (5, {"3": 5})], rows, "test", **kwargs
    )
    saved = path.read_bytes()
    assert api.digest(json.loads(saved)) == receipt["base_sha256"]
    a, b = json.loads(saved)["ofes"]
    assert a["source_key"] == "1" and a["rock_area_fraction"] == 0.05
    assert b["mineral"] is None
    rows["1"]["status"] = "review"
    for areas in ({"1": 100}, {"2": 30}, {"2": float("nan")}):
        with pytest.raises(ValueError):
            api.stage(path, [(100, areas)], rows, "test", **kwargs)
        assert path.read_bytes() == saved


def test_cache_roundtrip_and_corruption(tmp_path, monkeypatch):
    fields = {"mukey": ["id", None]}
    meta = dict(
        dataset="SSURGO",
        profile="p",
        release="r",
        max_mukeys=2,
        tables={"mapunit": {"key": "mukey", "fields": fields}},
    )
    monkeypatch.setattr(api, "METADATA", api.digest(meta))
    calls = []

    def fetch(url, req=None):
        if req is None:
            return meta
        calls.append(req)
        return dict(
            dataset="SSURGO",
            profile="p",
            release="r",
            missing=[],
            counts={"mapunit": 1},
            tables={"mapunit": [{"mukey": "1"}]},
        )

    for _ in range(2):
        assert (
            api.acquire("x", [1], tmp_path, "a", fetch)[0]["mapunit"][0]["mukey"] == "1"
        )
    assert len(calls) == 1
    with pytest.raises(ValueError):
        api.acquire("x", [2], tmp_path, "a", fetch)
    (path,) = (tmp_path / "survey-v2").glob("*.json")
    path.write_text(path.read_text().replace("SSURGO", "STATSGO2"))
    with pytest.raises(ValueError):
        api.acquire("x", [1], tmp_path, "a", fetch)
