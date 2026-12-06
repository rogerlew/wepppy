import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon, mapping

from wepppy.nodb.mods.palouse_ag.classification import classify_cropland


def raster(path, values):
    with rasterio.open(path, "w", driver="GTiff", width=4, height=4, count=1,
                       dtype="uint8", crs="EPSG:4326", transform=from_origin(0, 4, 1, 1),
                       nodata=255) as dataset:
        dataset.write(np.array(values, dtype="uint8").reshape(4, 4), 1)
    return path


@pytest.mark.parametrize(("cells", "family", "reason", "counts"), [
    ([11, 111, 12, 255], "annual", "plurality", (2, 1, 0)),
    ([12, 112, 13, 255], "occasional-fallow", "plurality", (0, 2, 1)),
    ([13, 113, 12, 255], "alternate-year-fallow", "plurality", (0, 1, 2)),
    ([12, 13, 110, 255], "annual", "tie", (0, 1, 1)),
    ([14, 15, 255, 255], "annual", "no-eligible-pixels", (0, 0, 0)),
])
def test_native_center_votes(tmp_path, cells, family, reason, counts):
    aec = raster(tmp_path / "aec.tif", cells + [13] * 12)
    cover = raster(tmp_path / "cover.tif", [82] * 4 + [82, 81, 203, 255] + [82] * 8)
    # Clip the bottom two rows; the hole excludes the only generic pixel in row two.
    polygon = Polygon([(0, 2), (4, 2), (4, 4), (0, 4)],
                      holes=[[(0.1, 2.1), (.9, 2.1), (.9, 2.9), (.1, 2.9)]])
    boundary = tmp_path / "basin.geojson"
    boundary.write_text(json.dumps(mapping(polygon)))
    result = classify_cropland(aec, cover, boundary, True)
    assert (result["family"], result["reason"]) == (family, reason)
    assert tuple(result["counts"].values()) == counts
    assert classify_cropland(aec, cover, boundary, False)["family"] is None


def test_only_original_generic_hillslopes_receive_reference(monkeypatch):
    from wepppy.nodb.mods.palouse_ag import PalouseAg
    from wepppy.wepp.management.managements import load_map

    controller = object.__new__(PalouseAg)
    catalog = load_map("palouse-agriculture")
    source = {"21": "82", "22": "234", "23": "81"}
    for family, key in [("annual", "222"), ("occasional-fallow", "233"),
                        ("alternate-year-fallow", "235")]:
        monkeypatch.setattr(PalouseAg, "classify", lambda *args: {"family": family})
        vote, applied = controller.resolve(None, source, catalog)
        assert applied == {"21": key, "22": "234", "23": "81"}
        assert vote["treatment"] == key
    assert source["21"] == "82"


@pytest.mark.parametrize(("reference", "reduced", "fallow"), [
    ("222", "221", 0), ("231", "232", 2), ("233", "234", 3), ("235", "236", 5),
])
def test_fertilizer_pairs_cover_the_same_calendar(reference, reduced, fallow):
    from wepppy.wepp.management.managements import load_map

    catalog = load_map("palouse-agriculture")
    a, b = catalog[reference], catalog[reduced]
    assert a["ManagementFile"] == b["ManagementFile"]
    p, q = [r["FertilizerProgram"]["phases"] for r in (a, b)]
    assert len(p) == len(q)
    crops = [r["crop"] for r in p]
    assert (crops * 10)[:10].count("summer fallow") == fallow
    for left, right in zip(p, q, strict=True):
        assert left["crop"] == right["crop"]
        for app, reduced_app in zip(left["applications"], right["applications"], strict=True):
            assert dict(app, n_lb_ac=app["n_lb_ac"] / 2) == reduced_app
