"""Reuse the matched inputs from outcrop_neighbors. Run from the WEPPpy checkout."""

import csv
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from wepppy.wepp.management.managements import get_management_summary
from wepppy.wepp.soils.utils import WeppSoilUtil

prev = Path(os.environ["PREV"])
d = Path(os.environ["D"])
src = Path(__file__).resolve().parents[2] / "20261221_outcrop_neighbors/artifacts"
with open("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv") as f:
    lookup = {(x["stext"], x["luse"]): x for x in csv.DictReader(f)}

files = (
    "hill.run.toml",
    "hill.slp",
    "hill.cli",
    "hill.sol",
    "hill.man",
    "pmetpara.txt",
)


def clone(base, name, skip=()):
    target = d / "hills" / name
    target.mkdir(parents=True)
    for f in files:
        if f not in skip:
            shutil.copyfile(base / f, target / f)
    return target


def grass(base, mukey, name):
    path = clone(base, name, files[3:])
    soil_source = WeppSoilUtil(str(prev / "base" / f"{mukey}.sol"))
    row = lookup[soil_source.simple_texture, "tall grass"]
    soil = soil_source.to_over9000(row, version=9002)
    soil.write(str(path / "hill.sol"))
    man = get_management_summary(71, "disturbed").get_management()
    man.set_bdtill(soil.bd)
    man.set_rdmax(float(row["rdmax"]))
    man.set_xmxlai(float(row["xmxlai"]))
    for key in ("plant.data.decfct", "plant.data.dropfc"):
        man[key] = row[key]
    (path / "hill.man").write_text(str(man.build_multiple_year_man(100)))
    (path / "pmetpara.txt").write_text(
        f"1\n{man.plants[0].name},{row['pmet_kcb']},{row['pmet_rawp']},1,-\n"
    )
    return path


def albedo(sol, value):
    lines = sol.splitlines(keepends=True)
    i = [
        i for i, line in enumerate(lines) if line.strip() and not line.startswith("#")
    ][4]
    lines[i], n = re.subn(r"\S+(?=(?:\s+\S+){4}\s*$)", value, lines[i])
    assert n == 1
    return "".join(lines)


def prepare(row):
    k = row["outcrop"]
    for side in ("outcrop", "neighbor"):
        key = f"{k}-{side}"
        bare = prev / "hills" / f"{key}-31"
        g = grass(bare, row[side], key + "-grass")
        yield g
        if row["reported_rock_bare_q"]:
            grade = clone(g, key + "-grade", ["hill.slp"])
            shutil.copyfile(
                prev / "hills" / f"{key}-31-grade/hill.slp", grade / "hill.slp"
            )
            yield grade
        if side == "neighbor":
            control = clone(g, key + "-management", ["hill.sol"])
            shutil.copyfile(bare / "hill.sol", control / "hill.sol")
            yield control
        base = g if side == "neighbor" else prev / "hills" / f"{key}-998"
        for method in ("pm", "alt"):
            for value in ("0.05", "0.35"):
                t = clone(
                    base,
                    f"{key}-{method}-{value}",
                    ["pmetpara.txt"] if method == "alt" else [],
                )
                if method == "alt":
                    run = t / "hill.run.toml"
                    run.write_text(
                        run.read_text().replace('pmetpara = "pmetpara.txt"\n', "")
                    )
                sol = t / "hill.sol"
                sol.write_text(albedo(sol.read_text(), value))
                yield t


def run(path):
    with (path / "log").open("w") as f:
        proc = subprocess.run(
            [prev / "engine", "hillslopes", path / "out", path / "hill.run.toml"],
            cwd=path,
            env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
            stdout=f,
            stderr=subprocess.STDOUT,
        )
    print(path.name, proc.returncode, flush=True)
    return proc.returncode


if __name__ == "__main__":
    with (src / "sites.csv").open() as f, ThreadPoolExecutor(12) as pool:
        jobs = [
            pool.submit(run, path) for row in csv.DictReader(f) for path in prepare(row)
        ]
    assert len(jobs) == 472 and all(job.result() == 0 for job in jobs)
