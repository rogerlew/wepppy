"""Separate runoff and ET terms in scratch runs. Require native output parity."""

import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product

import numpy as np
import pandas as pd
from evaluate import digest, measure
from run import d, files, sites, source, study


def trace(job):
    key, name = job
    mineral = name.endswith("_mineral")
    src = source(key) if mineral or name == "stock_base" else d / "hills" / key / name
    binary = d / ("mineral" if mineral else "instrumented")
    path = d / "trace" / key / name
    path.mkdir(parents=True)
    for f in files:
        shutil.copyfile(src / f, path / f)
    env = {s: v for s, v in os.environ.items() if not s.startswith(("WEPP_", "STUDY_"))}
    env["STUDY_SOIL_FRACTION"] = "0.1" if name.startswith("limited") else "1"
    with (path / "log").open("w") as out, (path / "errors").open("w") as err:
        subprocess.run(
            [binary, "hillslopes", path / "out", path / "hill.run.toml"],
            cwd=path,
            env=env,
            stdout=out,
            stderr=err,
            check=True,
        )
    reference = path if mineral else src
    for f in [] if mineral else ["H.wat.parquet", "H.pass.parquet"]:
        rel = "out/interchange/" + f
        assert digest(path / rel) == digest(src / rel), path
    w = pd.read_parquet(
        reference / "out/interchange/H.wat.parquet",
        columns=["year", "julian", "Q", "Ep", "Es", "Er"],
    )
    columns = [
        "tag",
        "year",
        "julian",
        "storm",
        "returned",
        "uptake",
        "canopy",
        "soil_draw",
        "residue",
        "er",
    ]
    df = pd.read_csv(path / "log", names=columns)
    assert len(df) == 36524 and df.tag.eq("PART").all()
    assert np.array_equal(df[["year", "julian"]], w[["year", "julian"]])
    flux = df[columns[3:]] * 1000
    for a, b in [
        (flux.storm + flux.returned, w.Q),
        (flux.uptake + flux.canopy, w.Ep),
        (flux.soil_draw + flux.residue, w.Es),
        (flux.er, w.Er),
    ]:
        assert np.allclose(a, b, rtol=2e-6, atol=1e-6), (path, (a - b).abs().max())
    if mineral:
        assert flux.residue.abs().max() < 1e-5
    print(key, name, flush=True)
    return dict(
        pair=key,
        name=name,
        **(flux.sum() / 100).to_dict(),
        min_uptake=flux.uptake.min(),
        min_residue=flux.residue.min(),
    ) | (measure(path) if mineral else {})


if __name__ == "__main__":
    with ThreadPoolExecutor(10) as pool:
        out = pd.DataFrame(
            pool.map(
                trace,
                product(
                    sites, ["stock_base", "limited_base", "kcb", "limited_short_closed"]
                ),
            )
        )
    out.to_csv(study / "partition.csv", index=False, float_format="%.10g")
    print(out.groupby("name").mean(numeric_only=True).round(4).to_string())
