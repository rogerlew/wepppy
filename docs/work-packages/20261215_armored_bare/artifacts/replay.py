"""Isolated Blackwood management and erosion sensitivities. Run from WEPPpy root."""

import contextlib
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from route import route

from wepppy.wepp.management.managements import get_management_summary

rs = Path("/workdir/wepp-forest-rs")
binary = rs / "target/release/wepp-forest-rs"
assert (
    hashlib.sha256(binary.read_bytes()).hexdigest()
    == "87806bf9107455f6725d15027849e5a5f5e57980d9bf245c72582114945a4e2e"
)
packages = rs / "docs/work-packages"
hydro = packages / "20261214_blackwood_hydrology"
sys.path.insert(0, str(hydro))
import simulate

reference = pd.read_csv(packages / "20261215_blackwood_sources/hills.csv")
reference = reference[reference.case == "control"].set_index("hill")
sites = [334, 535, 547, 550, 556]
dates = pd.date_range("1980-01-01", "1992-12-31")
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
lookup = pd.read_csv(
    "wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv"
).set_index(["stext", "luse"])
row = lookup.loc[("sand loam", "bare")]


def management(cover):
    m = get_management_summary(31, "disturbed").get_management()
    m.set_rdmax(float(row["rdmax"]))
    m.set_xmxlai(float(row["xmxlai"]))
    for field in ("plant.data.decfct", "plant.data.dropfc"):
        m[field] = float(row[field])
    if cover:
        m.inis[0].data.inrcov = m.inis[0].data.rilcov = 0.9
    return str(m.build_multiple_year_man(44))


def experiment(work):
    base = work / "base"
    subprocess.run([sys.executable, "-B", hydro / "stage.py", base], check=True)
    simulate.run.hills = simulate.run.route = lambda *_: None
    with contextlib.redirect_stdout(sys.stderr):
        simulate.trial(base, work / "bw", 0.65, 0.0, 0.25, 0.04, 13, 1)
    runs = work / "bw/runs"
    pm = runs / "pmetpara.txt"
    src = pm.read_text()
    assert src.count("bromegr1,") == 5
    results = []
    for h in sites:
        sol = runs / f"p{h}.sol"
        man = runs / f"p{h}.man"
        original = sol.read_text()
        archived = man.read_text()
        man.unlink()  # Private staging link to the temporary base copy.
        for case in [
            "archive",
            "current",
            "initial90",
            "ki10",
            "kr10",
            "both10",
            "k60",
            "both10_k60",
        ]:
            pm.write_text(
                src if case == "archive" else src.replace("bromegr1,", "Bnc_5010,")
            )
            man.write_text(
                archived if case == "archive" else management(case == "initial90")
            )
            lines = original.splitlines(keepends=True)
            assert lines[-4].split()[-3:] == ["400000", "0.0001", "2"]
            if case.startswith(("ki10", "both10")):
                lines[-4] = lines[-4].replace("400000", "40000")
            if case.startswith(("kr10", "both10")):
                lines[-4] = lines[-4].replace("0.0001", "0.00001")
            if case.endswith("k60"):
                assert lines[-3].split()[2] == "10"
                lines[-3] = lines[-3].replace("\t 10\t", "\t 60\t", 1)
                assert lines[-3].split()[2] == "60"
            sol.write_text("".join(lines))
            out = work / case / str(h)
            out.mkdir(parents=True)
            subprocess.run(
                [binary, "run", runs / f"p{h}.run", "--parquet", out, str(h)],
                check=True,
                env=env,
                stdout=subprocess.DEVNULL,
            )
            (work / case / "output").mkdir(exist_ok=True)
            with (work / case / f"output/H{h}.hbp").open("wb") as outpass:
                subprocess.run(
                    [binary, "write-pass", runs / f"p{h}.run", str(h)],
                    check=True,
                    env=env,
                    stdout=outpass,
                )
            df = pd.read_parquet(out / "interchange/H.pass.parquet")
            assert (df.wepp_id == h).all()
            ix = pd.to_datetime(
                df.year.astype(str) + df.julian.astype(str).str.zfill(3), format="%Y%j"
            )
            assert dates.equals(pd.DatetimeIndex(ix))
            df.index = dates
            mass = df.tdet - df.tdep
            assert (mass >= 0).all() and (df.runvol >= 0).all()
            totals = [mass.sum(), df.runvol.sum(), mass["1991-10-25"]]
            if case == "archive":
                np.testing.assert_allclose(
                    totals,
                    reference.loc[h, ["full_kg", "full_surface_m3", "oct25_kg"]].astype(
                        float
                    ),
                    rtol=1e-9,
                )
            results.append([case, h, *totals])
    pm.write_text(src)
    return pd.DataFrame(
        results, columns=["case", "hill", "delivery_kg", "surface_m3", "oct25_1991_kg"]
    )


with tempfile.TemporaryDirectory(dir="/workdir") as scratch:
    frame = experiment(Path(scratch))
    basin = route(Path(scratch), binary, env, frame.case.unique(), sites)
    basin.to_csv(sys.argv[1], index=False, float_format="%.12g")
print(
    frame.groupby("case", sort=False).sum(numeric_only=True).drop(columns="hill"),
    file=sys.stderr,
)
frame.to_csv(sys.stdout, index=False, float_format="%.12g")
