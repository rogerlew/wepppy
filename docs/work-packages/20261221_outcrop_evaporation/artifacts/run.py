"""Run the paired outcrop sensitivity matrix on private copies."""

import csv
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

prev = Path(os.environ["PREV"])
d = Path(os.environ["D"])
study = Path(__file__).resolve().parent
parent = study.parents[1] / "20261221_outcrop_neighbors/artifacts"
with (parent / "sites.csv").open() as f:
    sites = {r["outcrop"]: r for r in csv.DictReader(f)}
files = [
    "hill.cli",
    "hill.run.toml",
    "hill.slp",
    "hill.sol",
    "hill.man",
    "pmetpara.txt",
]


def source(key):
    return prev / "hills" / f"{key}-outcrop-998"


def cases():
    yield "check", 1.0, False, None
    yield "kcb", None, False, None
    for scale, short, (label, k) in product(
        [None, 0.1], [False, True], [("base", None), ("closed", 0.0), ("open", 1.0)]
    ):
        name = (
            ("limited" if scale else "stock")
            + ("_short" if short else "")
            + "_"
            + label
        )
        if name != "stock_base":
            yield name, scale, short, k


def diagnostics():
    for tag, scale in [("stock", None), ("limited", 0.1)]:
        for test in ["noadj", "cover"]:
            yield tag + "_" + test, scale, False, None


def inputs(key, name, short, k):
    src = source(key)
    pmet = (src / "pmetpara.txt").read_text()
    if name == "kcb":
        assert pmet == "1\nArmBare1,0.95,0.8,1,-\n"
        pmet = pmet.replace(",0.95,", ",0.25,")
    soil = (src / "hill.sol").read_text().splitlines(keepends=True)
    if short:
        assert float(soil[-3].split()[0]) == 200 and float(soil[-2].split()[0]) >= 400
        soil[-2] = soil[-2].replace(soil[-2].split()[0], "400.0", 1)
    if k is not None:
        assert soil[-1].split() == ["1", "10000.0", "0.01"]
        soil[-1] = f"1 10000.0 {k}\n"
    if name.endswith("_noadj"):
        i = next(
            i
            for i, v in enumerate(soil)
            if not v.startswith("#") and "'armored bare'" in v
        )
        assert soil[i].startswith("1")
        soil[i] = "0" + soil[i][1:]
    changes = {"hill.sol": "".join(soil), "pmetpara.txt": pmet}
    if name.endswith("_cover"):
        lines = (src / "hill.man").read_text().splitlines(keepends=True)
        for i in (42, 45):
            assert lines[i].count("0.90000") == 1
            lines[i] = lines[i].replace("0.90000", "1.00000")
        changes["hill.man"] = "".join(lines)
    return changes


def execute(job):
    key, (name, scale, short, k) = job
    path = d / "hills" / key / name
    base = source(key)
    path.mkdir(parents=True)
    changes = inputs(key, name, short, k)
    for f in files:
        if f in changes:
            (path / f).write_text(changes[f])
        else:
            shutil.copyfile(base / f, path / f)
    env = {s: v for s, v in os.environ.items() if not s.startswith(("WEPP_", "STUDY_"))}
    engine = prev / "engine"
    if scale is not None:
        engine = d / "experimental"
        env["STUDY_SOIL_FRACTION"] = str(scale)
    with (path / "log").open("w") as log:
        result = subprocess.run(
            [engine, "hillslopes", path / "out", path / "hill.run.toml"],
            cwd=path,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    print(key, name, result.returncode, flush=True)
    return result.returncode


if __name__ == "__main__":
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(execute, product(sites, cases())))
        extra = list(pool.map(execute, product(sites, diagnostics())))
    assert len(results) == 38 * 13 and len(extra) == 38 * 4 and not any(results + extra)
