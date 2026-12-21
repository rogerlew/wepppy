"""Paired hillslope experiment. Use an empty output location in D."""

import csv
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from wepppy.wepp.management.managements import get_management_summary
from wepppy.wepp.soils.utils import WeppSoilUtil

d = Path(os.environ["D"])
with open("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv") as f:
    lookup = {(x["stext"], x["luse"]): x for x in csv.DictReader(f)}


def prepare(r, role, code):
    k = r[role]
    name = "bare" if code == 31 else "armored bare"
    case = f"{r['outcrop']}-{role}-{code}"
    path = d / "hills" / case
    path.mkdir(parents=True)
    src = WeppSoilUtil(str(d / "base" / f"{k}.sol"))
    row = lookup[src.simple_texture, name]
    soil = src.to_over9000(row, version=9002)
    soil.write(str(path / "hill.sol"))
    man = get_management_summary(code, "disturbed").get_management()
    man.set_bdtill(soil.bd)
    man.set_rdmax(float(row["rdmax"]))
    man.set_xmxlai(float(row["xmxlai"]))
    for key in ("plant.data.decfct", "plant.data.dropfc"):
        man[key] = row[key]
    (path / "hill.man").write_text(str(man.build_multiple_year_man(100)))
    plant = man.plants[0].name
    (path / "pmetpara.txt").write_text(
        f"1\n{plant},{row['pmet_kcb']},{row['pmet_rawp']},1,-\n"
    )
    (path / "hill.slp").write_text(
        f"2023.3\n1\n180.0 10.0 {r['station_elev_m']}\n2 100.0\n0.0000, 0.2000 1.0000, 0.2000\n"
    )
    os.link(d / "weather" / r["outcrop"] / "wepp.cli", path / "hill.cli")
    (path / "hill.run.toml").write_text("""schema = "wepp-forest-hillslope-runfile-v1"
run_name = "hill"
unit_system = "metric"
hillslope_id = 1
water_balance = "hourly"
years = 100
[inputs]
management = "hill.man"
slope = "hill.slp"
climate = "hill.cli"
soil = "hill.sol"
pmetpara = "pmetpara.txt"
[inputs.snow]
rst = 0.0
newsnw = 100.0
ssd = 250.0
[outputs]
format = "parquet"
pass = "H1.hbp"
""")
    return case


def run(case):
    path = d / "hills" / case
    with (path / "log").open("w") as log:
        status = subprocess.run(
            [d / "engine", "hillslopes", path / "out", path / "hill.run.toml"],
            cwd=path,
            env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    print(case, status.returncode, flush=True)
    return status.returncode


if __name__ == "__main__":
    rows = list(csv.DictReader((d / "stations.csv").open()))
    cases = [
        prepare(r, side, key)
        for r in rows
        for side in ("outcrop", "neighbor")
        for key in (31, 998)
    ]
    with ThreadPoolExecutor(8) as pool:
        status = list(pool.map(run, cases))
    print("model failures", sum(s != 0 for s in status))
