"""Compare completed palouse_buffer_trial runs with unbuffered and split cropland controls."""
import argparse
import csv
import os
from pathlib import Path
import re
import shutil
import subprocess

from tools.palouse_annual_trial import BIN
from tools.palouse_native_budget import digest, require
from wepppy.wepp.management.managements import get_management_summary
from wepppy.wepp.management.utils import ManagementMultipleOfeSynth
from wepppy.wepp.soils.utils import SoilMultipleOfeSynth


def control(args, donor, buffered, width, key):
    runs = args.output / f"crop-{width}m-{key}" / "runs"
    runs.mkdir(parents=True)
    (runs.parent / "output").mkdir()
    for name in ("p2.run", "p2.chmmgt", "p2.cli", "crop", "cropReferenceNumbers.dat",
                 "pest", "fert", "pmetpara.txt", "tc.txt", "gwcoeff.txt", "wepp_ui.txt", "palouse.air"):
        shutil.copyfile(buffered / name, runs / name)
    source = buffered if width else donor
    for name in ("p2.wq", "p2.chm", "p2.slp"):
        shutil.copyfile(source / name, runs / name)
    if width:
        soil = str(donor / "p2.sol")
        SoilMultipleOfeSynth([soil, soil]).write(str(runs / "p2.sol"), ksflag=1)
        crops = [get_management_summary(key, "palouse-agriculture").get_management() for _ in range(2)]
        ManagementMultipleOfeSynth(crops, deduplicate_scenarios=True).write(str(runs / "p2.man"), sim_years=3)
        shutil.copyfile(runs / "p2.chmmgt", runs / "p2.ofe2.chmmgt")
    else:
        for name in ("p2.man", "p2.sol"):
            shutil.copyfile(donor / name, runs / name)
    with (runs / "p2.run").open() as stdin, (runs / "log").open("w") as stdout:
        subprocess.run([BIN], cwd=runs, stdin=stdin, stdout=stdout, stderr=subprocess.STDOUT,
                       env={**os.environ, "WEPP_WQ_CONFIG": "p2.wq", "WEPP_WQ_BUDGET_FILE": "ledger.csv"},
                       check=True, timeout=180)
    require("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (runs / "log").read_text(),
            f"Incomplete control in {runs}")
    return runs


def summarize(runs, width, cover, key):
    loss = runs.parent / "output/H2.loss.dat"
    text = loss.read_text()
    require(re.search(r"total summary:\s+years\s+1 -\s+3", text), "Expected three simulation years")
    rain, winter = map(float, re.findall(r"produced\s+([\d.]+) mm of runoff", text))
    mass, = map(float, re.findall(r"([\d.]+)\s+kg \(based on profile width", text))
    detachment, = map(float, re.findall(r"Soil Loss \(Avg. of Net Detachment Areas\) =\s+([\d.]+)", text))
    return dict(treatment=key, toe_cover=cover, toe_length_m=width,
                runoff_mm_per_year=(rain + winter) / 3,
                detachment_area_loss_t_ha_year=10 * detachment,
                sediment_kg_ha_year=mass / (135.9 * 894.0 / 10000),
                slope_sha256=digest(runs / "p2.slp"), loss_sha256=digest(loss))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("regional", "buffered", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    for key in (223, 224):
        donor = args.regional / f"pcw-106152-2487278-{key}/wepp/runs"
        for width in (0, 10, 20):
            buffered = args.buffered / f"buffer-{width or 10}m-{key}/runs"
            require(digest(donor / "p2.cli") == digest(buffered / "p2.cli"), "Different weather")
            crop = control(args, donor, buffered, width, key)
            rows.append(summarize(crop, width, "cropland", key))
            if width:
                rows.append(summarize(buffered, width, "grass", key))
    with (args.output / "comparison.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
