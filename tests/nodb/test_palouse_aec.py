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
    for family, key in [("annual", "223"), ("occasional-fallow", "233"),
                        ("alternate-year-fallow", "235")]:
        monkeypatch.setattr(PalouseAg, "classify", lambda *args: {"family": family})
        vote, applied = controller.resolve(None, source, catalog)
        assert applied == {"21": key, "22": "234", "23": "81"}
        assert vote["treatment"] == key
    assert source["21"] == "82"


@pytest.mark.parametrize(("reference", "reduced", "fallow"), [
    ("222", "221", 0), ("223", "224", 0), ("225", "226", 0), ("227", "228", 0),
    ("231", "232", 2), ("241", "242", 2), ("243", "244", 2),
    ("233", "234", 3), ("245", "246", 3), ("247", "248", 3),
    ("235", "236", 5), ("249", "250", 5), ("251", "252", 5),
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


@pytest.mark.parametrize("key", [82, 201, 203, 222, 231, 233, 235, 241, 243, 245, 247, 249, 251])
def test_drill_geometry_matches_crop_stand(key):
    from wepppy.wepp.management.managements import get_management_summary

    management = get_management_summary(key, "palouse-agriculture").get_management()
    plants = {plant.name: plant.data for plant in management.plants}
    # Native WEPP derives population from row width times in-row spacing (m²).
    plants_per_sq_ft = {"Whe_27068": 20, "SEG2_L166_Whea": 20, "Bar_9949": 18, "L97_Pea_": 12}
    for year in management.years:
        crop = year.data
        if crop.imngmt != 1:
            continue
        name = crop.itype.loop_name
        width = crop.annualfallow.rw
        assert width == pytest.approx(0.254 if key == 222 else 0.1905)
        assert 0.09290304 / (width * plants[name].pltsp) == pytest.approx(plants_per_sq_ft[name], abs=0.02)


def test_two_fallow_calendar_credits_barley_after_harvested_pulse():
    from wepppy.wepp.management.managements import load_map

    phases = load_map("palouse-agriculture")["231"]["FertilizerProgram"]["phases"]
    crops = ["winter wheat", "spring barley", "spring lentil", "spring barley", "summer fallow"]
    doses = [65, 60, 0, 54, 0]
    assert [phase["crop"] for phase in phases] == crops * 2
    assert [sum(app["n_lb_ac"] for app in phase["applications"]) for phase in phases] == doses * 2


@pytest.mark.parametrize(("original", "mulch", "conventional"), [
    (231, 241, 243), (233, 245, 247), (235, 249, 251),
])
def test_fallow_tillage_edits_keep_n_program_and_use_distinct_operation_days(original, mulch, conventional):
    from wepppy.wepp.management.managements import get_management_summary, load_map

    catalog = load_map("palouse-agriculture")
    for key, tillage in ((mulch, "mulch"), (conventional, "conventional")):
        for offset in (0, 1):
            record = catalog[str(key + offset)]
            assert record["SoilTillage"] == tillage
            assert record["FertilizerProgram"] == catalog[str(original + offset)]["FertilizerProgram"]
        management = get_management_summary(key, "palouse-agriculture").get_management()
        schedules = [[(op.mdate.julian, op.op.loop_name) for op in effect.data] for effect in management.surfs]
        for schedule in schedules:
            days = [day for day, _ in schedule]
            assert days == sorted(set(days))  # WEPP advances strictly past the last tillage day.
        if tillage == "mulch":
            assert schedules[2] == [(115, "CHISELSW"), (274, "DRDDO")]
        else:
            assert schedules[1][:2] == [(114, "HASP"), (115, "DRDDO")]
            assert schedules[2] == [(115, "FIEL0001"), (145, "HASP"), (176, "RORRP"),
                                    (206, "RORRP"), (237, "RORRP"), (274, "DRDDO")]
