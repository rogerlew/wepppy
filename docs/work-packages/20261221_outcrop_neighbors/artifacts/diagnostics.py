"""Post hoc single-factor reversals on Armored Bare. Preserve original decks."""

import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from simulate import d, run


def prepare(key, mode):
    src = d / "hills" / f"{key}-outcrop-998"
    dst = d / "hills" / f"{key}-outcrop-998-{mode}"
    dst.mkdir()
    for f in ["hill.cli", "hill.slp", "hill.run.toml", "pmetpara.txt"]:
        os.link(src / f, dst / f)
    man = (src / "hill.man").read_text().splitlines(keepends=True)
    sol = (src / "hill.sol").read_text().splitlines(keepends=True)
    if mode in ("lai", "both"):
        assert man[18].split()[1] == "0.10000"
        man[18] = man[18].replace("0.10000", "9.00000")
    if mode in ("cover", "both"):
        for i in (42, 45):
            assert man[i].count("0.90000") == 1
            man[i] = man[i].replace("0.90000", "0.40000")
    elif mode == "short":
        i = max(i for i, l in enumerate(sol) if l.strip()) - 1
        assert float(sol[i - 1].split()[0]) == 200 and float(sol[i].split()[0]) > 400
        sol[i] = sol[i].replace(sol[i].split()[0], "400.0", 1)
    (dst / "hill.man").write_text("".join(man))
    (dst / "hill.sol").write_text("".join(sol))
    return dst.name


if __name__ == "__main__":
    data = pd.read_csv(d / "metrics.csv").query(
        "role=='outcrop' and code==998 and slope_case=='fixed'"
    )
    cases = [
        prepare(r.pair, x)
        for r in data.itertuples()
        for x in ("lai", "cover", "both", "short")
        if x != "short" or r.input_mm > 400
    ]
    with ThreadPoolExecutor(8) as pool:
        rc = list(pool.map(run, cases))
    print("model failures", sum(x != 0 for x in rc))
