"""Recheck each regional treatment against the native daily and 30-year N/P budget."""

import argparse
import csv
import json
import re
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from tools.palouse_frequency_report import model_date, verify_native_ledger
from tools.palouse_tillage_report import require, write_csv
from wepppy.wepp.reports.agriculture_fertilizer import _applications


def audit(root, *, checker, ledgers):
    selection = json.loads((root / "validation-selection.json").read_text())
    runs = root / "wepp/runs"
    scheduled, _ = _applications(runs, 2)
    applications = {day: dose for (day, _, _), dose in scheduled.items()}
    require(len(scheduled) == len(applications), "Expected one fertilizer program per day")
    harvests = {}
    year = None
    for line in (runs / "p2.err").read_text().splitlines():
        if match := re.search(r"SIMULATION YEAR\s*=\s*(\d+)", line):
            year = int(match[1])
        if match := re.search(r"ANNUAL CROP HARVEST DATE\s+(\d+).*yield\s+([\d.]+)", line):
            harvests[model_date(year, int(match[1]))] = float(match[2])
    require(len(harvests) == 20, f"Missing wheat/barley harvests for {root}")
    _, _, digest, closure = verify_native_ledger(
        root, selection["binary"], applications, harvests, checker, ledgers
    )
    with (ledgers / f"{root.name}.csv").open() as stream:
        area = float(next(csv.DictReader(stream))["area_ha"])
    rows = []
    for species, result in closure.items():
        if result["period"] == "passed":
            residual = result["period_residual_kg"] / area
        else:
            match = re.fullmatch(r"ValueError: Period residual (\S+) kg/ha for \(1, [12]\)", result["diagnostic"])
            require(match is not None, f"Unexpected budget failure for {root}: {result}")
            residual = float(match[1])
        rows.append(dict(project=root.name, station=selection["station"], map_unit=selection["map_unit"],
                         treatment=selection["treatment"], species=species, daily=result["daily"],
                         period=result["period"], period_residual_kg_ha=residual, ledger_sha256=digest))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projects", required=True, nargs="+", type=Path)
    parser.add_argument("--checker", required=True, type=Path)
    parser.add_argument("--ledgers", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    check = partial(audit, checker=args.checker, ledgers=args.ledgers)
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [r for group in pool.map(check, sorted(args.projects)) for r in group]
    require(len({(r["station"], r["map_unit"], r["treatment"]) for r in rows}) == 36 and len(rows) == 72,
            "Incomplete regional nutrient matrix")
    write_csv(args.output, rows)


if __name__ == "__main__":
    main()
