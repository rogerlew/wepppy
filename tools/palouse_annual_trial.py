"""Replay six PCW annual crop treatments across the regional study's station and soil matrix."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from collections import defaultdict
from datetime import date
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from types import SimpleNamespace

from tools.palouse_tillage_validation import MAP_UNITS, STATIONS
from tools.palouse_native_budget import check_closure, digest, model_date, require
from wepppy.nodb.mods.weppwq.palouse import prepare_inputs
from wepppy.wepp.management.managements import get_management_summary, load_map, read_management
from wepppy.wepp.management.pmetpara import pmetpara_prep

BIN = Path(__file__).resolve().parents[1] / "wepp_runner/bin/wepp_261210_wqbeta6_hill"
# Each donor supplies the matching tillage-specific soil, common slope and climate.
PAIRS = ((223, 243), (225, 241), (227, 231))
CROPS = ("winter wheat", "spring barley", "field pea")
IDS = (28, 31, 33)


def field_outputs(root):
    """Read delivered water and sediment and autumn live biomass on the single OFE."""
    output = root / "output"
    slope = (root / "runs/p2.slp").read_text().splitlines()
    require(int(slope[1]) == 1, "PCW trial requires one OFE")
    length = float(slope[3].split()[1])
    runoff, sediment, live = defaultdict(float), defaultdict(float), defaultdict(float)
    for line in (output / "H2.ebe.dat").read_text().splitlines()[3:]:
        cells = line.split()
        if cells:
            year = int(cells[2])
            runoff[year] += float(cells[4])
            # Native delivered kg per metre of field width to tonnes per hectare.
            sediment[year] += 10 * float(cells[12]) / length
    for line in (output / "H2.element.dat").read_text().splitlines()[2:]:
        cells = line.split()
        if cells and int(cells[2]) >= 10:
            year = int(cells[3])
            if year % 3 == 0:
                live[year] = max(live[year], float(cells[17]))
    require(set(live) == set(range(3, 31, 3)), "Missing autumn observations")
    return runoff, sediment, live


def collect(root, station, soil, key, record, expected, checker):
    runs = root / "runs"
    text = (root / "output/yield.txt").read_text()
    codes = dict(re.findall(r"Crop Type #\s+(\d+) is (\w+)", text))
    lookup = {name.strip("'"): int(i) for name, i in
              (line.split() for line in (runs / "cropReferenceNumbers.dat").read_text().splitlines())}
    harvests = re.findall(r"Crop Type #\s+(\d+) Date =\s*(\d+) OFE #\s+1\s+yield=\s*([\d.]+)", text)
    require(len(harvests) == 30, f"Expected thirty annual harvests in {root}")
    exported = {1: {}, 2: {}}
    applied = {}
    with (runs / "ledger.csv").open() as stream:
        for row in csv.DictReader(stream):
            day = date(*(int(row[k]) for k in ("year", "month", "day")))
            species = int(row["species"])
            if float(row["harvest"]) > 0 and species in exported:
                exported[species][day] = float(row["harvest"])
            if float(row["applied"]):
                require(species == 1 and day not in applied, f"Unexpected fertilizer on {day}")
                applied[day] = float(row["applied"])
    require(applied.keys() == expected.keys() and all(
        math.isclose(applied[d], n, rel_tol=2e-6) for d, n in expected.items()), "Native fertilizer mismatch")
    runoff, sediment, live = field_outputs(root)
    rows = []
    for year, (index, day, grain) in enumerate(harvests, 1):
        slot = (year - 1) % 3
        require(lookup[codes[index]] == IDS[slot], f"Wrong harvested crop in year {year}")
        when = model_date(year, int(day))
        rows.append(dict(station=station, map_unit=soil, treatment=key, tillage=record["SoilTillage"], level=record["FertilizerProgram"]["level"],
                         year=year, crop=CROPS[slot], harvest=when.isoformat(), grain_t_ha=round(float(grain)*10, 3),
                         runoff_mm=round(runoff[year], 3), sediment_t_ha=round(sediment[year], 6),
                         autumn_wheat_max_live_kg_m2=live.get(year, ""),
                         harvest_n_kg_ha=exported[1].get(when, 0), harvest_p_kg_ha=exported[2].get(when, 0),
                         applied_n_kg_ha=sum(n for d, n in applied.items() if d.year == year)))

    receipt = dict(station=station, map_unit=soil, treatment=key, binary=digest(BIN), management=digest(runs / "p2.man"),
                   fertilizer=digest(runs / "p2.chmmgt"), soil=digest(runs / "p2.sol"), climate=digest(runs / "p2.cli"),
                   ledger=digest(runs / "ledger.csv"), closure=check_closure(runs / "ledger.csv", checker))
    return rows, receipt


def replay(case, *, projects, stage, checker):
    station, soil, key, donor = case
    source = projects / f"ft-{station}-{soil}-{donor}/wepp/runs"
    root = stage / f"pcw-{station}-{soil}-{key}" / "wepp"
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    for name in ("p2.cli", "p2.slp", "p2.sol",
                 "gwcoeff.txt", "tc.txt", "wepp_ui.txt"):
        shutil.copyfile(source / name, runs / name)
    record = load_map("palouse-agriculture")[str(key)]
    management = get_management_summary(key, "palouse-agriculture").get_management()
    management.set_bdtill(read_management(str(source / "p2.man")).inis[0].data.bdtill)
    (runs / "p2.man").write_text(str(management.build_multiple_year_man(30)))
    pmetpara_prep(str(runs), 0.95, 0.8)
    landuse = SimpleNamespace(source_mapping="palouse-agriculture", custom_mapping_relpath=None,
                              get_mapping_dict=lambda: load_map("palouse-agriculture"), domlc_d={"22": str(key)})
    prepare_inputs(SimpleNamespace(wepp_bin="wepp_261210_wqbeta6", multi_ofe=False), landuse,
                   SimpleNamespace(_subs_summary=["22"]), SimpleNamespace(wepp=lambda top: 2),
                   runs, "", SimpleNamespace(year0=1, input_years=30))
    fractions = {int(row.split()[0]): float(row.split()[2]) for row in (runs / "fert").read_text().splitlines()[10:]}
    schedule = (runs / "p2.chmmgt").read_text()
    expected = {}
    for row in schedule.splitlines()[10:]:
        y, m, d, _, _, _, product, mass, *_ = row.split()
        expected[date(int(y), int(m), int(d))] = float(mass) * fractions[int(product)]
    require(len(expected) == 20, "Expected ten barley and ten autumn wheat applications")
    commands = (source / "p2.run").read_text().splitlines()
    index = commands.index("p2.man") - 1
    require(commands[index] == "No", "Unexpected donor yield option")
    commands[index:index + 1] = ["Yes", "../output/yield.txt"]
    (runs / "p2.run").write_text("\n".join(commands) + "\n")
    with (runs / "log").open("w") as log, (runs / "p2.run").open() as stdin:
        subprocess.run([BIN], cwd=runs, stdin=stdin, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180,
                       env={**os.environ, "WEPP_WQ_CONFIG": "p2.wq", "WEPP_WQ_BUDGET_FILE": "ledger.csv"})
    require("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (runs / "log").read_text(), f"Incomplete {root}")
    return collect(root, station, soil, key, record, expected, checker)


def run_matrix(projects, staging, output, checker, workers=1):
    meta = json.loads(BIN.with_suffix(".json").read_text())
    require(meta["sha256"] == digest(BIN) and meta["release_tag"] == "261210_wqbeta6", "Expected beta 6")
    rows, receipts = [], []
    cases = [(station, soil, key, donor) for station in STATIONS for soil in MAP_UNITS
             for reference, donor in PAIRS for key in (reference, reference + 1)]
    run = partial(replay, projects=projects, stage=staging, checker=checker)
    with ProcessPoolExecutor(workers) as pool:
        for annual, receipt in pool.map(run, cases):
            rows.extend(annual)
            receipts.append(receipt)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "pcw-annual.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (output / "pcw-receipts.json").write_text(json.dumps(receipts, indent=2) + "\n")
    require(all(result["period"] == "passed" and result["daily"] == "passed"
                for receipt in receipts for result in receipt["closure"].values()),
            "PCW nutrient closure failed. See pcw-receipts.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("projects", "staging", "output", "budget-checker"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    run_matrix(args.projects, args.staging, args.output, args.budget_checker.resolve(), args.workers)


if __name__ == "__main__":
    main()
