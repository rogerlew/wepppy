"""Verify fallow-to-wheat operations and observe autumn crop establishment on the regional matrix."""
import argparse
import calendar
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from tools.palouse_native_budget import FALLOW_CYCLES, PLANTS, require
from tools.palouse_tillage_report import selected_rows, write_csv
from tools.palouse_tillage_validation import FALLOW_KEYS, FALLOW_TREATMENTS, MAP_UNITS, STATIONS
from wepppy.wepp.management.pmetpara import _read_prepared_management


def check_phase_roles(volunteer, wheat, year):
    require(volunteer[0] in PLANTS["B"] and volunteer[1:] == (1, 115, 115, 1, 115),
            f"Wrong volunteer termination in fallow year {year}: {volunteer}")
    require(wheat[0] in PLANTS["W"] and wheat[1:] == (1, 274, 227, 6, None),
            f"Wrong winter wheat residue operation in fallow year {year}: {wheat}")


def fallow_operations(path, count):
    """Resolve both active plant operations, including the treatment of residue after each."""
    model, aliases = _read_prepared_management(path)
    require(model.nofe == 1, "Expected one OFE in active management")
    operations = {}
    for phase in model.years:
        operation = phase.data
        active = operation.annualfallow
        herb = getattr(active.data, "jdherb", None)
        plant = operation.itype.loop_name
        operations[phase.name] = (aliases.get(plant, plant), operation.imngmt, active.jdplt.julian,
                                  active.jdharv.julian, active.resmgt, herb.julian if herb else None)
    years = [year[0].manindx for rotation in model.man.loops for year in rotation.years]
    require(len(years) == 30, "Expected 30 prepared crop years")
    cycle = FALLOW_CYCLES[count]
    fallows = []
    for year, phases in enumerate(years, 1):
        if cycle[(year-1) % len(cycle)] != "F":
            continue
        require(len(phases) == 2, f"Expected volunteer and winter wheat in fallow year {year}")
        volunteer, wheat = [operations[p.loop_name] for p in phases]
        check_phase_roles(volunteer, wheat, year)
        fallows.append(year)
    require(len(fallows) == 3*count, "Fallow frequency differs from the three complete decades")
    return fallows


def observations(root, ident, fallows):
    directory = root / "wepp/output/interchange"
    samples = defaultdict(list)
    for row in selected_rows(directory, "H.element", ["year", "julian", "LivBio"]):
        year, day = int(row["year"]), int(row["julian"])
        if year in fallows and day >= 274:
            mass = float(row["LivBio"])
            require(math.isfinite(mass) and mass >= 0, "Invalid sampled autumn live biomass")
            samples[year].append((day, mass))

    plant_n = defaultdict(list)
    table = pq.read_table(directory / "H.wq.daily.parquet", columns=["date", "plant_n"],
                          filters=[("wepp_id", "=", 2), ("ofe_id", "=", 1), ("soil_layer", "=", 1)])
    for row in table.to_pylist():
        date = row["date"]
        day = date.timetuple().tm_yday
        if date.year in fallows:
            value = float(row["plant_n"])
            require(math.isfinite(value) and value >= 0, f"Invalid plant N on {date}")
            if 116 <= day < 274:
                require(value == 0, f"Live crop N during summer fallow on {date}")
            if day >= 274:
                plant_n[date.year].append((day, value))
    results = []
    for year in fallows:
        mass, nitrogen = sorted(samples[year]), sorted(plant_n[year])
        expected_days = list(range(274, 367 if calendar.isleap(year) else 366))
        require(mass and [d for d, _ in nitrogen] == expected_days, f"Missing autumn crop observations in year {year}")
        results.append(dict(**ident, simulation_year=year, biomass_samples=len(mass),
                            first_sampled_live_biomass_day=next((d for d, v in mass if v > 0), None),
                            max_live_biomass_kg_m2=max(v for _, v in mass),
                            daily_plant_n_samples=len(nitrogen),
                            first_positive_plant_n_day=next((d for d, v in nitrogen if v > 0), None),
                            max_top_layer_plant_n_kg_ha=max(v for _, v in nitrogen)))
    return results


def collect(root):
    selection = json.loads((root / "validation-selection.json").read_text())
    ident = {key: selection[key] for key in ("station", "map_unit", "treatment")}
    count = next(n for n, pairs in FALLOW_TREATMENTS.items() if any(ident["treatment"] in p for p in pairs))
    ident["fallow_years_per_decade"] = count
    fallows = fallow_operations(root / "wepp/runs/p2.man", count)
    return observations(root, ident, fallows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--projects", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    cases = [collect(project) for project in args.projects]
    expected = set(itertools.product(STATIONS, MAP_UNITS, FALLOW_KEYS))
    keys = [(r[0]["station"], r[0]["map_unit"], r[0]["treatment"]) for r in cases]
    require(len(keys) == len(expected) and set(keys) == expected, "Expected all 216 regional cases exactly once")
    write_csv(args.output, [r for case in cases for r in case])
    for key, case in zip(keys, cases, strict=True):
        require(any(r["first_sampled_live_biomass_day"] and r["first_positive_plant_n_day"] for r in case),
                f"No autumn with observed winter wheat live biomass and plant N across thirty years: {key}")


if __name__ == "__main__":
    main()
