"""Separate stock-engine input screen after the evaporation experiment."""

import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product

import pandas as pd
from evaluate import measure
from run import d, files, inputs, prev, sites, source, study


def screen(job):
    key, ks, low = job
    name = ("kcb" if low else "stock") + "_ks" + ks
    src = source(key)
    path = d / "surface" / key / name
    path.mkdir(parents=True)
    for f in files:
        shutil.copyfile(src / f, path / f)
    if low:
        (path / "pmetpara.txt").write_text(
            inputs(key, "kcb", False, None)["pmetpara.txt"]
        )
    sol = path / "hill.sol"
    lines = sol.read_text().splitlines(keepends=True)
    tokens = lines[-3].split()
    assert float(tokens[0]) == 200 and float(tokens[2]) == 10
    tokens[2] = ks
    lines[-3] = "\t" + "\t ".join(tokens) + "\n"
    sol.write_text("".join(lines))
    assert sol.read_text().splitlines()[-3].split() == tokens
    env = {s: v for s, v in os.environ.items() if not s.startswith(("WEPP_", "STUDY_"))}
    with (path / "log").open("w") as log:
        subprocess.run(
            [prev / "engine", "hillslopes", path / "out", path / "hill.run.toml"],
            cwd=path,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    print(key, name, flush=True)
    return dict(pair=key, name=name, **measure(path))


if __name__ == "__main__":
    with ThreadPoolExecutor(10) as pool:
        data = pd.DataFrame(
            pool.map(screen, product(sites, ["1", "0.1"], [False, True]))
        )
    assert len(data) == 152
    data.to_csv(study / "surface.csv", index=False, float_format="%.10g")
    print(data.groupby("name").mean(numeric_only=True).round(4).to_string())
