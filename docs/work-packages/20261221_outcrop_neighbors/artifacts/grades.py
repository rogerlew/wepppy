"""Repeat at reported grades without changing the station or other inputs."""

import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from simulate import d, run

s = (
    pd.read_csv(d / "survey.csv")
    .pivot(index="pair", columns="role", values="slope_r")
    .dropna()
)
cases = []
for k, row in s.iterrows():
    for side, grade in row.items():
        for key in (31, 998):
            name = f"{k}-{side}-{key}"
            src = d / "hills" / name
            dst = src.with_name(name + "-grade")
            dst.mkdir()
            for fn in (
                "hill.run.toml",
                "hill.man",
                "hill.sol",
                "hill.cli",
                "pmetpara.txt",
            ):
                os.link(src / fn, dst / fn)
            text = (src / "hill.slp").read_text()
            assert text.count("0.2000") == 2
            (dst / "hill.slp").write_text(text.replace("0.2000", f"{grade / 100:.6f}"))
            cases.append(dst.name)
with ThreadPoolExecutor(8) as pool:
    status = list(pool.map(run, cases))
print("model failures", sum(x != 0 for x in status))
