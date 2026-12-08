"""A missing, duplicate or reversed member must remain visible in the report."""

from itertools import product

import pytest

from tools.palouse_tillage_report import MAP_UNITS, STATIONS, TREATMENTS, summarize


def records():
    cases = []
    annual = []
    for station, soil, key in product(STATIONS, MAP_UNITS, TREATMENTS):
        k = TREATMENTS.index(key)
        common = dict(station=station, map_unit=soil, treatment=key)
        cases.append(dict(**common, area_ha=10, soil_profile=str(soil), slope_hash="slope",
                          climate_hash=station, cokey=soil, survey_release="fixture", start_year=1,
                          fertilizer_hash="schedule", source_mm_h=3, applied_mm_h=3-k,
                          runoff_mm=2-k, sediment_t_ha=0))
        for year in range(1, 31):
            annual.append(dict(**common, year=year, simulation_year=year, phase="wheat",
                               runoff_mm=2-k, sediment_t_ha=0))
    return cases, annual


def test_zero_sediment_and_reversed_runoff():
    comparisons = summarize(*records())
    assert len(comparisons) == 2 * (324 + 12)
    assert {r["order"] for r in comparisons if r["metric"] == "sediment_t_ha"} == {"ordered tie"}
    assert {r["order"] for r in comparisons if r["metric"] == "runoff_mm"} == {"reversal"}


def test_duplicate_year_cannot_replace_missing_year():
    cases, annual = records()
    annual[-1] = annual[-2]
    with pytest.raises(ValueError, match="unique scored records"):
        summarize(cases, annual)


def test_missing_treatment():
    cases, annual = records()
    with pytest.raises(ValueError, match="36 unique cases"):
        summarize(cases[:-1], annual)


def fallow_records():
    """The first ten years deliberately disagree with the two scored decades."""
    from tools.palouse_tillage_validation import FALLOW_TREATMENTS

    cases, annual = [], []
    for station, soil in product(STATIONS, MAP_UNITS):
        for count, pairs in FALLOW_TREATMENTS.items():
            for t, (ref, red) in enumerate(pairs):
                for n, key in ((2, ref), (1, red)):
                    ident = dict(station=station, map_unit=soil, treatment=key)
                    cases.append(dict(**ident, area_ha=10, soil_profile=str(soil), slope_hash="slope",
                                      climate_hash=station, cokey=soil, survey_release="fixture", start_year=1,
                                      fertilizer_hash=f"{count}-{n}", source_mm_h=3, applied_mm_h=3-t,
                                      physical_soil=f"{soil}-{t}", physical_management=f"{count}-{t}",
                                      runoff_mm=t, sediment_t_ha=0))
                    for year in range(1, 31):
                        annual.append(dict(**ident, year=year, simulation_year=year, phase=f"phase{year%10}",
                                           runoff_mm=t if year > 10 else 1000, sediment_t_ha=0, applied_n_kg_ha=n*10))
    return cases, annual


def test_fallow_matrix_keeps_frequency_and_fertilizer_matched():
    cases, annual = fallow_records()
    comparisons = summarize(cases, annual, fallow_matrix=True)
    assert len(comparisons) == 3 * 2 * 12 * 21 * 2
    assert {r["simulation_year"] for r in comparisons} == {0, *range(11, 31)}
    assert {r["fallow_years_per_decade"] for r in comparisons} == {2, 3, 5}
    assert {r["n_level"] for r in comparisons} == {"Reference", "Reduced"}
    cases[1]["physical_management"] = "other rotation"
    with pytest.raises(ValueError, match="mismatched physical inputs"):
        summarize(cases, annual, fallow_matrix=True)


def test_fallow_matrix_rejects_one_wrong_fertilizer_rate():
    cases, annual = fallow_records()
    next(r for r in annual if r["treatment"] == "242" and r["year"] == 30)["applied_n_kg_ha"] += 1
    with pytest.raises(ValueError, match="half N"):
        summarize(cases, annual, fallow_matrix=True)


def test_active_conventional_spring_operations_keep_separate_days():
    from tools.palouse_tillage_report import catalog_surfaces

    cycle = catalog_surfaces("Palouse/grain_2_fallow_in_10_ct.man")
    for year in (1, 2, 3, 6, 7, 8):
        assert [(day, implement) for day, implement, _, _ in cycle[year][0]][:2] == [(114, "HASP"), (115, "DRDDO")]


def test_incomplete_region_requires_identified_failure_and_matched_denominators():
    cases, annual = fallow_records()
    missing = cases.pop()
    identity = tuple(missing[k] for k in ("station", "map_unit", "treatment"))
    remaining = [r for r in annual if tuple(r[k] for k in ("station", "map_unit", "treatment")) != identity]
    failed = [dict(station=identity[0], map_unit=identity[1], treatment=identity[2],
                   runid="known-run", stage="hillslope interchange", reason="native residue field overflow")]
    with pytest.raises(ValueError, match="216 unique cases"):
        summarize(cases, remaining, fallow_matrix=True)
    with pytest.raises(ValueError, match="216 unique cases"):
        summarize(cases + [missing], annual, fallow_matrix=True, failed_cases=failed)
    rows = summarize(cases, remaining, fallow_matrix=True, failed_cases=failed)
    means = [r for r in rows if r["metric"] == "runoff_mm" and not r["simulation_year"]]
    assert len(means) == 71
    assert len([r for r in means if r["fallow_years_per_decade"] == 5 and r["n_level"] == "Reduced"]) == 11


@pytest.mark.parametrize("nutrient", ["N", "P"])
def test_internal_residue_transfer_adds_zero_external_nutrient(nutrient):
    from tools.palouse_native_budget import check_internal_burial
    day = dict(year=2, month=9, day=1, burial="0.000")
    assert check_internal_burial([day], nutrient) == {"checked_days": 1, "nonzero_days": 0}
    for unexpected in ("0.000001", "-0.1", "nan"):
        with pytest.raises(ValueError, match=f"External {nutrient} burial"):
            check_internal_burial([dict(day, burial=unexpected)], nutrient)


def test_volunteer_termination_only_applies_to_spring_volunteer():
    from tools.palouse_establishment_report import check_phase_roles
    volunteer = ("Bar_9949", 1, 115, 115, 1, 115)
    wheat = ("Whe_27068", 1, 274, 227, 6, None)
    check_phase_roles(volunteer, wheat, 5)
    with pytest.raises(ValueError, match="winter wheat residue operation"):
        check_phase_roles(volunteer, wheat[:-2] + (1, 115), 5)
    with pytest.raises(ValueError, match="volunteer termination"):
        check_phase_roles(volunteer[:-2] + (6, None), wheat, 5)


def test_witness_binds_native_outputs_and_limits_parallel_export_roundoff():
    from math import nextafter
    from tools.palouse_tillage_report import compare_witness_records
    base = dict(runoff_p_kg_ha=.11, runoff_mm=1.1, climate_hash="abc")
    near = dict(base, runoff_p_kg_ha=nextafter(.11, 1.0))
    assert 0 < compare_witness_records(base, near)["runoff_p_kg_ha"] < 1e-16
    with pytest.raises(ValueError, match="four binary64"):
        compare_witness_records(base, dict(near, runoff_p_kg_ha=.11000000001))
    with pytest.raises(ValueError, match="runoff_mm differs"):
        compare_witness_records(base, dict(near, runoff_mm=nextafter(1.1, 2.0)))


def test_harvest_summary_scores_harvested_hectares_and_handles_csv_readback():
    from tools.palouse_tillage_report import harvest_summary

    wheat = dict(station="456789", treatment="231", phase="winter wheat", simulation_year="11",
                 harvest_crop="W", grain_t_ha="3.2")
    fallow = dict(wheat, phase="summer fallow", harvest_crop="", grain_t_ha="", simulation_year="15")
    rows = [dict(wheat, simulation_year="1", grain_t_ha="9.9"), fallow, wheat]
    assert harvest_summary(rows) == {("456789", "W", "Reference"): [3.2]}
    with pytest.raises(ValueError, match="during fallow"):
        harvest_summary([dict(fallow, grain_t_ha=0)])
    with pytest.raises(ValueError, match="mismatched grain harvest"):
        harvest_summary([dict(wheat, harvest_crop="B")])
