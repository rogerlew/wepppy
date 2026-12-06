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
