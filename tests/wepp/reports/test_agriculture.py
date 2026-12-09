from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from wepppy.wepp.reports.agriculture import build_report, project_treatment_label, _summarize, _identity


def _write(root, path, records):
    dest = root / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(records), dest)
    return dest


def _loss(hill, year, area, volume, sediment):
    return {"wepp_id": hill, "year": year, "Hillslope Area": area,
            "Runoff Volume": volume, "Sediment Yield": sediment}


def _land(root, ids):
    return _write(root, "landuse/landuse.parquet",
                  [{"wepp_id": hill, "topaz_id": hill * 10 + 1, "_map": "palouse-agriculture",
                    "key": 82} for hill in ids])


def test_project_label_describes_each_assigned_agricultural_treatment(tmp_path):
    assert "management unavailable" in project_treatment_label(tmp_path)
    _write(tmp_path, "landuse/landuse.parquet", [
        {"wepp_id": i, "topaz_id": i * 10, "key": key, "_map": "palouse-agriculture"}
        for i, key in enumerate(("82", "212", "82", "11"), start=1)
    ])
    assert project_treatment_label(tmp_path).split("; ") == [
        "Wheat/barley/fallow · Mulch till · Reduced N",
        "Wheat/barley/fallow · Mulch till · Reference N",
    ]


def test_real_physical_tables_fix_the_matched_area_and_reject_parent_links(tmp_path):
    base = tmp_path / "base"
    child = base / "_pups/omni/scenarios/agriculture_211"
    missing = base / "_pups/omni/scenarios/agriculture_212"
    rel = Path("wepp/output/interchange/loss_pw0.all_years.hill.parquet")
    for root in (base, child, missing):
        _land(root, (1, 2, 3))
    records = [_loss(h, y, a, v, s) for y in (2000, 2001)
               for h, a, v, s in [(1, 1., 100., 0.), (2, 3., 600., 40.), (3, 6., 6000., 600.)]]
    _write(base, rel, records)
    # Missing a hill in only one year excludes that hill from both targets and years.
    _write(child, rel, [dict(r, **{"Runoff Volume": 0.}) for r in records
                        if (r["wepp_id"], r["year"]) != (3, 2001)])
    (missing / rel).parent.mkdir(parents=True)
    (missing / rel).symlink_to(base / rel)
    result = build_report([("base", "Base", base), ("child", "Child", child), ("missing", "Missing", missing)])
    reference, reduced, absent = result["targets"]
    assert result["reference"] == "base"
    assert reference["values"]["runoff"] == 17.5
    assert reduced["values"]["runoff"] == 0
    assert reference["values"]["sediment"] == 10
    assert absent["values"]["runoff"] is None
    assert reference["values"]["applied_n"] is None
    assert result["coverage"]["runoff"] == {
        "years": [2000, 2001], "hillslopes": 2, "area_ha": 4., "excluded_hillslopes": 1,
    }


def test_crop_phase_weights_complete_occurrences_and_preserves_zero():
    mapping = [{1: 11, 2: 21}] * 2
    observed = {(1, 2001): (1., 10.), (1, 2003): (1., 20.), (2, 2001): (3., 0.)}
    values, coverage, _ = _summarize([observed, observed], mapping, crop_phase=True)
    assert values == [6., 6.]
    assert coverage["occurrence_area_ha"] == 5.
    assert coverage["area_ha"] == 4.


@pytest.mark.parametrize("mapping, area", [([{1: 11}, {1: 12}], 1.), ([{1: 11}] * 2, 1.2)])
def test_id_and_area_must_reconcile(mapping, area):
    records = [{(1, 2001): (1., 50.)}, {(1, 2001): (area, 30.)}]
    values, coverage, _ = _summarize(records, mapping)
    assert values == [None, None]
    assert coverage["hillslopes"] == 0


def test_disjoint_mapped_targets_keep_reference_and_completed_rows(tmp_path):
    targets = []
    for key, hill in (("child", 1), ("base", 2)):
        root = tmp_path / key
        _land(root, (hill,))
        _write(root, "wepp/output/interchange/loss_pw0.all_years.hill.parquet",
               [_loss(hill, 2020, 1., 100., 0.)])
        targets.append((key, key, root))
    result = build_report(targets)
    assert result["reference"] == "base"
    assert [row["id"] for row in result["targets"]] == ["child", "base"]
    assert result["coverage"]["runoff"]["hillslopes"] == 0
    assert all(row["values"]["runoff"] is None for row in result["targets"])


def test_phase_identity_uses_only_matched_crop_occurrences():
    common = (1, 2020)
    lhs = {common: (2., 100.), (2, 2021): (1., 100.)}
    rhs = {common: (2., 50.)}
    values, _, support = _summarize([lhs, rhs], [{1: 11, 2: 21}, {1: 11}], crop_phase=True)
    assert values == [100., 50.]
    lhs_management = {common: "wheat", (2, 2021): "barley"}
    rhs_management = {common: "wheat"}
    assert _identity(lhs_management, support) == _identity(rhs_management, support)
    assert _identity({}, support) is None
    assert _identity({common: "other tillage"}, support) != _identity(rhs_management, support)


@pytest.mark.parametrize("receipt, expected", [(None, [1, 2]), ("", []), ("pending\n", []), ("2\n", [2])])
def test_selection_receipt_supersedes_retained_chemistry_and_schedule(tmp_path, monkeypatch, receipt, expected):
    from wepppy.wepp.reports import agriculture

    _land(tmp_path, (1, 2))
    _write(tmp_path, "wepp/output/interchange/loss_pw0.all_years.hill.parquet",
           [_loss(h, 2009, 1., 100., 0.) for h in (1, 2)])
    _write(tmp_path, "wepp/output/interchange/H.wq.daily.parquet", [{"placeholder": 1}])
    folder = tmp_path / "wepp/runs"
    folder.mkdir()
    if receipt is not None:
        (folder / "wq-selected-hillslopes.txt").write_text(receipt)
    observed_schedules = []
    observed_chemistry = []

    def economics(root, hill, treatment, years, *, phase_identities, annual_identities, cropped_fractions):
        observed_schedules.append(hill)
        return {2009: 50.}, {}, None

    def chemistry(path, hills):
        observed_chemistry.extend(hills)
        return {h: {2009: {"area_ha": 1., "runoff_n": 0.}} for h in hills}

    monkeypatch.setattr(agriculture, "fertilizer_series", economics)
    monkeypatch.setattr(agriculture, "chemistry_series", chemistry)
    report = build_report([("base", "Base", tmp_path)])
    assert sorted(observed_schedules) == expected
    assert sorted(observed_chemistry) == expected
    for metric in ("applied_n", "runoff_n"):
        assert report["coverage"][metric]["hillslopes"] == len(expected)
    assert report["coverage"]["runoff"]["hillslopes"] == 2


def test_general_management_ignores_unmatched_hills_and_years(tmp_path, monkeypatch):
    from wepppy.wepp.reports import agriculture

    def fertilizer(root, hill, treatment, years, *, phase_identities, annual_identities, cropped_fractions):
        for year in years:
            annual_identities[year] = "wheat" if (hill, year) == (1, 2009) else "other"
        return dict.fromkeys(years, 60.), {}, "whole-run"

    monkeypatch.setattr(agriculture, "fertilizer_series", fertilizer)
    targets = []
    for key, hills, years in (("base", (1, 2), (2008, 2009)), ("child", (1,), (2009,))):
        root = tmp_path / key
        _land(root, hills)
        _write(root, "wepp/output/interchange/loss_pw0.all_years.hill.parquet",
               [_loss(hill, year, 1., 50., 0.) for hill in hills for year in years])
        targets.append((key, key, root))
    report = build_report(targets)
    assert report["coverage"]["applied_n"]["hillslopes"] == 1
    assert report["coverage"]["applied_n"]["years"] == [2009]
    base, child = report["targets"]
    assert base["management_id"]
    assert base["management_id"] == child["management_id"]
