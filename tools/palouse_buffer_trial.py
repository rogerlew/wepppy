"""Run the regional annual Palouse treatment with two parent filter-strip lengths."""
import argparse
import csv
from datetime import date, timedelta
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from types import SimpleNamespace

from tools.palouse_annual_trial import BIN, IDS
from tools.palouse_native_budget import digest, require
from wepppy.nodb.mods.weppwq.palouse import prepare_inputs
from wepppy.wepp.management.managements import get_management_summary, load_map
from wepppy.wepp.management.pmetpara import pmetpara_prep
from wepppy.wepp.reports.agriculture_fertilizer import _applications
from wepppy.wepp.management.utils import ManagementMultipleOfeSynth
from wepppy.wepp.soils.utils import SoilMultipleOfeSynth
from wepppy.nodb.mods.palouse_ag.buffer import segment_toe
from wepppy.topo.watershed_abstraction.slope_file import SlopeFile


def validate(runs, width, field_length, treatment):
    """Verify each modeled day and harvest against independent treatment expectations."""
    crop_ids = {name.strip("'"): int(number) for name, number in
                (line.split() for line in (runs / "cropReferenceNumbers.dat").read_text().splitlines())}
    yields = (runs.parent / "output/yield.txt").read_text()
    plants = dict(re.findall(r"Crop Type #\s*(\d+) is (\S+)", yields))
    harvests = re.findall(r"Crop Type #\s*(\d+) Date =\s*(\d+) OFE #\s*(\d+)\s+yield=\s*([\d.]+)", yields)
    require([crop_ids[plants[index]] for index, _, _, _ in harvests] == list(IDS)
            and all(ofe == "1" and float(grain) > 0 for _, _, ofe, grain in harvests), "Unexpected harvests")
    days = {date(1, 1, 1) + timedelta(days=i) for i in range(1095)}
    observed = {(ofe, species): set() for ofe in (1, 2) for species in (1, 2)}
    applied = {}
    with (runs / "ledger.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = int(row["ofe"]), int(row["species"])
            day = date(*(int(row[k]) for k in ("year", "month", "day")))
            require(day not in observed[key], "Duplicate daily nutrient budget")
            observed[key].add(day)
            amount = float(row["applied"])
            if amount != 0:
                require(key == (1, 1), "Applied fertilizer outside cropped OFE nitrogen account")
                applied[day] = amount
    require(all(dates == days for dates in observed.values()), "Incomplete daily nutrient budgets")
    rate = 1 if treatment == 223 else 0.5
    expected = {date(2, 4, 20): 60 * rate, date(3, 10, 1): 90 * rate}
    require(applied.keys() == expected.keys() and all(
        math.isclose(applied[d], n * 0.45359237 / 0.40468564224, rel_tol=2e-6)
        for d, n in expected.items()), "Wrong fertilizer date or rate on cropped OFE")
    observed_lengths = set()
    with (runs / "p2.wq.dailyChemicals.txt").open() as stream:
        next(stream)
        next(stream)
        for line in stream:
            columns = line.split()
            if columns:
                observed_lengths.add((int(columns[3]), float(columns[5])))
    require(observed_lengths == {(1, round(field_length - width, 3)), (2, float(width))},
            f"Wrong modeled segment lengths: {observed_lengths}")
    coverage = {}
    events, _ = _applications(runs, 2, coverage)
    require(math.isclose(sum(events.values()), sum(applied.values()), rel_tol=2e-6)
            and math.isclose(coverage[2], (field_length-width)/field_length),
            "Agriculture report disagrees with native fertilizer or cropped area")
    return dict(treatment=treatment, buffer_m=width, days_per_ofe=len(days),
                crop_length_m=round(field_length-width, 3), harvests=len(harvests),
                cropped_applied_n_kg_ha=sum(applied.values()), toe_applied_n_kg_ha=0,
                slope_sha256=digest(runs / "p2.slp"), ledger_sha256=digest(runs / "ledger.csv"))


def replay(regional, stage, width, key):
    def donor(treatment):
        return regional / f"106152-2487278-{treatment}-stock/wepp/runs"

    source = donor(key)
    runs = stage / f"buffer-{width}m-{key}" / "wepp/runs"
    runs.mkdir(parents=True)
    (runs.parent / "output").mkdir()
    for name in ("p2.cli", "gwcoeff.txt", "tc.txt", "wepp_ui.txt"):
        shutil.copyfile(source / name, runs / name)
    slope = source / "p2.slp"
    length = float(slope.read_text().splitlines()[3].split()[1])
    require(0 < width < length, "Each example needs a cropped OFE and a buffer OFE")
    segment_toe(SlopeFile(str(slope)), length, width, 2, dst_fn=str(runs / "p2.slp"))
    # The no-till donor retains native SSURGO surface conductivity for the grass.
    SoilMultipleOfeSynth([str(source / "p2.sol"), str(donor(227) / "p2.sol")]).write(
        str(runs / "p2.sol"), ksflag=1)
    stack = [get_management_summary(k, "palouse-agriculture").get_management() for k in (key, 200)]
    ManagementMultipleOfeSynth(stack, deduplicate_scenarios=True).write(str(runs / "p2.man"), sim_years=3)
    pmetpara_prep(str(runs), 0.95, 0.8)
    landuse = SimpleNamespace(source_mapping="palouse-agriculture", custom_mapping_relpath=None,
                              get_mapping_dict=lambda: load_map("palouse-agriculture"), domlc_d={"22": str(key)},
                              domlc_mofe_d={"22": {"1": str(key), "2": "200"}})
    controls = prepare_inputs(SimpleNamespace(multi_ofe=True, wepp_bin="wepp_261210_wqbeta6"), landuse,
                              SimpleNamespace(_subs_summary=["22"], mofe_nsegments={"22": 2}),
                              SimpleNamespace(wepp=lambda top: 2), runs, "", SimpleNamespace(year0=1, input_years=3))
    run = (source / "p2.run").read_text().splitlines()
    require(run[-3:] == ["0", "30", "0"], "Unexpected regional run tail")
    run[-2] = "3"
    (runs / "p2.run").write_text("\n".join(run) + "\n")
    with (runs / "p2.run").open() as stdin, (runs / "log").open("w") as log:
        subprocess.run([BIN], cwd=runs, stdin=stdin, stdout=log, stderr=subprocess.STDOUT, check=True,
                       timeout=180, env={**os.environ, "WEPP_WQ_CONFIG": controls[2], "WEPP_WQ_BUDGET_FILE": "ledger.csv"})
    require("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (runs / "log").read_text(), "Incomplete run")
    return validate(runs, width, length, key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regional", type=Path, help="Regional decks from palouse_beta6_study")
    parser.add_argument("output", type=Path, help="New directory for native decks, outputs and results.json")
    parser.add_argument("--budget-checker", type=Path, required=True,
                        help="Forest tools/check_wepp_wq_budget.py from the paired release")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows = [replay(args.regional.resolve(), args.output.resolve(), width, key)
            for width in (10, 20) for key in (223, 224)]
    for row in rows:
        ledger = args.output / f"buffer-{row['buffer_m']}m-{row['treatment']}" / "wepp/runs/ledger.csv"
        checked = subprocess.run(
            [sys.executable, str(args.budget_checker), str(ledger), "--start", "0001-01-01",
             "--end", "0003-12-31", "--ofes", "2", "--species", "1", "2"],
            check=True, capture_output=True, text=True, timeout=60)
        budgets = json.loads(checked.stdout)
        row["budget_residual_kg"] = {name: budgets[str(index)]["residual_kg"]
                                     for index, name in ((1, "N"), (2, "P"))}
    for reference, reduced in zip(rows[::2], rows[1::2], strict=True):
        require(reference["slope_sha256"] == reduced["slope_sha256"], "Treatment changed the geometry")
    (args.output / "results.json").write_text(json.dumps(dict(binary_sha256=digest(BIN), cases=rows), indent=2) + "\n")


if __name__ == "__main__":
    main()
