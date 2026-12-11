"""Reproduce the Disturbed single-OFE annual rotation study from regional donor projects."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path

from tools.palouse_annual_trial import CROPS, field_outputs
from tools.palouse_tillage_validation import MAP_UNITS, STATIONS
from wepppy.wepp.management.managements import get_management_summary, read_management
from wepppy.wepp.management.pmetpara import pmetpara_prep


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(case, *, donors, stage, binary):
    station, soil, key = case
    donor = donors / f"pcw-{station}-{soil}-227/wepp/runs"
    root = stage / f"{station}-{soil}-{key}"
    runs = root / "runs"
    runs.mkdir(parents=True)
    out = root / "output"
    out.mkdir()
    for name in ("p2.cli", "p2.slp", "p2.sol", "p2.run", "gwcoeff.txt", "tc.txt", "wepp_ui.txt"):
        shutil.copyfile(donor / name, runs / name)
    management = get_management_summary(key, "disturbed").get_management()
    management.set_bdtill(read_management(str(donor / "p2.man")).inis[0].data.bdtill)
    (runs / "p2.man").write_text(str(management.build_multiple_year_man(30)))
    pmetpara_prep(str(runs), 0.95, 0.8)
    inputs = {p.name: digest(p) for p in sorted(runs.iterdir())}
    with (runs / "p2.run").open() as deck, (runs / "log").open("w") as log:
        subprocess.run([binary], cwd=runs, stdin=deck, stdout=log, stderr=subprocess.STDOUT,
                       env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ")},
                       check=True, timeout=180)
    log_text = (runs / "log").read_text()
    if log_text.count("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY") != 1:
        raise ValueError(f"Incomplete run in {runs}")
    grain = (out / "yield.txt").read_text()
    names = dict(re.findall(r"Crop Type #\s+(\d+) is (\w+)", grain))
    header = next(line for line in (runs / "p2.man").read_text().splitlines() if "MIPA-01 plant identities:" in line)
    aliases = json.loads(header.split(": ", 1)[1])
    harvests = re.findall(r"Crop Type #\s+(\d+) Date =\s*(\d+) OFE #\s+1\s+yield=\s*([\d.]+)", grain)
    if len(harvests) != 30:
        raise ValueError(f"Expected 30 harvests in {runs}")
    runoff, delivered, autumn = field_outputs(root)
    years = re.split(r"SIMULATION YEAR\s*=\s*(\d+)", log_text)[1:]
    if [int(label) for label in years[::2]] != list(range(1, 31)):
        raise ValueError(f"Unexpected simulation years in {runs}")
    rows = []
    for year, (code, day, mass) in enumerate(harvests, 1):
        phase = (year - 1) % 3
        logged = re.findall(r"ANNUAL CROP HARVEST DATE\s+(\d+) -- plane\s+1 yield\s+([\d.]+)", years[2*year-1])
        expected_day = 227 if key == 227 else (227, 232, 222)[phase]
        if logged != [(day, mass)] or int(day) != expected_day or float(mass) <= 0:
            raise ValueError(f"Harvest validation failed in {runs}, year {year}")
        plant = aliases.get(names[code], {}).get("original", names[code])
        if plant != ("Whe_27068", "Bar_8319", "Pea_17971")[phase]:
            raise ValueError(f"Unexpected harvest in {runs}, year {year}: {plant}")
        rows.append(dict(station=station, map_unit=soil, key=key, year=year, crop=CROPS[phase],
                         harvest_day=int(day), grain_t_ha=round(float(mass)*10, 3),
                         runoff_mm=round(runoff[year], 3), delivered_t_ha=round(delivered[year], 6),
                         autumn_wheat_kg_m2=autumn.get(year, "")))
    loss = (out / "H2.loss.dat").read_text()
    detachment = re.findall(r"Avg\. of Net Detachment Areas\)\s*=\s*([\d.]+) kg/m2", loss)
    if len(detachment) != 1:
        raise ValueError(f"Expected one period soil loss summary in {runs}")
    receipt = dict(station=station, map_unit=soil, key=key, inputs=inputs,
                   mean_net_detachment_area_loss_t_ha_yr=round(float(detachment[0])*10, 4),
                   outputs={name: digest(out/name) for name in ("yield.txt", "H2.ebe.dat", "H2.element.dat", "H2.loss.dat")})
    return rows, receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("donors", "stage", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    binary = Path("wepp_runner/bin/wepp_261210_hill").resolve()
    with ThreadPoolExecutor(6) as pool:
        run_case = partial(replay, donors=args.donors, stage=args.stage, binary=binary)
        results = list(pool.map(run_case, product(STATIONS, MAP_UNITS, (223, 225, 227))))
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "annual.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0][0][0], lineterminator="\n")
        writer.writeheader()
        for rows, receipt in results:
            writer.writerows(rows)
    (args.output / "receipts.json").write_text(json.dumps(dict(binary=binary.name, sha256=digest(binary),
        cases=[receipt for _, receipt in results]), indent=2) + "\n")
