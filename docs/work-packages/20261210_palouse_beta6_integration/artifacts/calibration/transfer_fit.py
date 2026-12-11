"""Summarize the existing regional runs against qualified local observations."""
from pathlib import Path
import sys

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "tools"))
from palouse_beta6_report import (GRAIN, LB_ACRE_PER_KG_HA, LB_ACRE_PER_KG_M2,
                                 STATIONS, info, load_data)

KEY = ["station", "soil", "treatment", "model"]
PULSES = {"field pea", "spring lentil"}
PUBLIC = {"spring lentil": "spring legume"}


def observations(group, station, crop, samples):
    if crop == "summer fallow":
        return {"yield_disposition": "no harvest phase"}
    if station == "Pullman" and crop == "winter wheat":
        values = group.bu_acre
        return {
            "yield_disposition": "grower context only; landscape position unmatched",
            "reference": "Erin: best fields and clay ridges",
            "reference_unit": "bu/acre, 60 lb at 13% moisture",
            "reference_low": 90, "reference_high": 110,
            "years_in_best_field_band": values.between(90, 110).sum(),
            "years_in_clay_ridge_band_40_50": values.between(40, 50).sum(),
        }
    species = {"field pea": "dry pea", "spring lentil": "spring lentil",
               "spring barley": "spring barley"}.get(crop)
    match = samples[(samples.trial == "WSU rotation Table 1")
                    & samples.site.str.startswith(station) & (samples.crop == species)]
    if match.empty:
        return {"yield_disposition": "provisional; no local crop range selected"}
    # Sensitivity comparison only. The trial report does not give grain moisture.
    low = match.value.min() / GRAIN[crop][0]
    high = match.value.max() / GRAIN[crop][0]
    return {"if_trial_at_convention_low_bu_acre": low,
            "if_trial_at_convention_high_bu_acre": high,
            "years_in_band_if_trial_at_convention": group.bu_acre.between(low, high).sum(),
            "yield_disposition": "local crop context; trial moisture and field unmatched",
            "reference": "WSU rotation Table 1, " + ", ".join(match.field_season.astype(str)),
            "reference_unit": "lb/acre at unstated moisture",
            "reference_low": match.value.min(), "reference_high": match.value.max()}


def run():
    data = load_data(HERE.parent / "regional/annual.csv.gz", ["stock", "soiln"])
    data["crop"] = data.crop.fillna("summer fallow")
    samples = pd.read_csv(HERE / "field-observations.csv")
    fit = []
    lag = []
    catalog = info()
    for key, record in data.groupby(KEY):
        site = STATIONS[key[0]]
        identity = dict(zip(KEY, key), site=site)
        for crop, group in record.groupby("crop"):
            row = dict(identity, crop=PUBLIC.get(crop, crop), seasons=len(group),
                       field_fit="provisional; no paired site-soil-management-season",
                       nitrate_fit="provisional; no matched seasonal nitrate")
            if crop in GRAIN:
                row.update(dry_lb_acre_mean=group.grain_kg_m2.mean() * LB_ACRE_PER_KG_M2,
                           bu_acre_min=group.bu_acre.min(), bu_acre_mean=group.bu_acre.mean(),
                           bu_acre_max=group.bu_acre.max(), lb_per_bushel=GRAIN[crop][0],
                           convention_moisture_percent=100 * GRAIN[crop][1])
            for column in ("march_nitrate_600", "aug_nitrate_600"):
                row[column + "_lbN_acre_mean"] = group[column + "_lb_acre"].mean()
            row.update(observations(group, site, crop, samples))
            fit.append(row)
        phases = catalog[key[2]]["FertilizerProgram"]["phases"]
        record = record.set_index("year").sort_index()
        def rate(year):
            return sum(a["n_lb_ac"] for a in phases[(year-1) % len(phases)]["applications"])
        for year, cereal in record.iterrows():
            if year-1 not in record.index:
                continue
            prior = record.loc[year-1]
            if prior.crop not in PULSES or cereal.crop not in {"winter wheat", "spring barley"}:
                continue
            row = dict(identity, cereal_year=year, previous_crop=PUBLIC.get(prior.crop, prior.crop),
                       cereal=cereal.crop, program_N_lb_acre=rate(year),
                       preceding_fixation_lbN_acre=prior.N_fixation * LB_ACRE_PER_KG_HA,
                       preceding_aug_nitrate_600_lbN_acre=prior.aug_nitrate_600_lb_acre,
                       cereal_march_nitrate_600_lbN_acre=cereal.march_nitrate_600_lb_acre,
                       cereal_aug_nitrate_600_lbN_acre=cereal.aug_nitrate_600_lb_acre,
                       cereal_uptake_lbN_acre=cereal.uptake_n_kg_ha * LB_ACRE_PER_KG_HA,
                       cereal_yield_bu_acre=cereal.bu_acre)
            if (year-3 in record.index and cereal.crop == "spring barley"
                    and record.loc[year-2].crop == cereal.crop and record.loc[year-3].crop == "winter wheat"):
                other = record.loc[year-2]
                row.update(comparator_year=year-2, comparator_predecessor="winter wheat",
                           programmed_credit_lbN_acre=rate(year-2)-rate(year),
                           delta_march_nitrate_600_lbN_acre=cereal.march_nitrate_600_lb_acre-other.march_nitrate_600_lb_acre,
                           delta_aug_nitrate_600_lbN_acre=cereal.aug_nitrate_600_lb_acre-other.aug_nitrate_600_lb_acre,
                           delta_uptake_lbN_acre=(cereal.uptake_n_kg_ha-other.uptake_n_kg_ha)*LB_ACRE_PER_KG_HA,
                           delta_yield_bu_acre=cereal.bu_acre-other.bu_acre)
            lag.append(row)
    for rows, name in [(fit, "treatment-crop-fit"), (lag, "legume-next-cereal")]:
        pd.DataFrame(rows).to_csv(HERE / (name + ".csv.gz"), index=False, float_format="%.4f",
                                  compression={"method": "gzip", "mtime": 0})


if __name__ == "__main__":
    run()
