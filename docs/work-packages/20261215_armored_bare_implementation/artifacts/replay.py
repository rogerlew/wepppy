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

rs = Path("/workdir/wepp-forest-rs")
binary = Path(sys.argv[1])
assert (
    hashlib.sha256(binary.read_bytes()).hexdigest()
    == "74af63f23748689b2df8b84116bd8da201482a1a77fd4614e801203ec50c9b39"
)
packages = rs / "docs/work-packages"
hydro = packages / "20261214_blackwood_hydrology"
sys.path.insert(0, str(hydro))
import simulate

reference = pd.read_csv(packages / "20261215_blackwood_sources/hills.csv")
reference = reference[reference.case == "control"].set_index("hill")
sites = [547]
dates = pd.date_range("1980-01-01", "1992-12-31")
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
inputs = Path(sys.argv[2])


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
        original = sol.read_bytes()
        sol.unlink()
        sol.write_bytes(original)
        pm.unlink()
        pm.write_text(src)
        archived = man.read_text()
        man.unlink()  # Private staging link to the temporary base copy.
        for case, prefix in [
            ("archive", None),
            ("bare", "clean"),
            ("armored bare", "True"),
            ("restored", "False"),
        ]:
            if prefix:
                for destination in (sol, man, pm):
                    destination.write_bytes(
                        (inputs / (prefix + destination.name)).read_bytes()
                    )
                plant = "ArmBare1" if prefix == "True" else "Bnc_5010"
                assert plant in man.read_text() and f"{plant},0.95," in pm.read_text()
                assert float(sol.read_text().splitlines()[-4].split()[-2]) == (
                    0.00001 if prefix == "True" else 0.0001
                )
            else:
                man.write_text(archived)
            out = work / case / str(h)
            out.mkdir(parents=True)
            subprocess.run(
                [binary, "run", runs / f"p{h}.run", "--parquet", out, str(h)],
                check=True,
                env=env,
                stdout=subprocess.DEVNULL,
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
            wat = pd.read_parquet(out / "interchange/H.wat.parquet")
            assert len(wat) == len(df) and np.isfinite(wat.Ep).all()
            results.append(
                [
                    case,
                    h,
                    *totals,
                    wat.Ep.sum() / 13,
                    wat.Es.sum() / 13,
                    wat.Er.sum() / 13,
                    wat.Area.iloc[0],
                ]
            )
    pm.write_text(src)
    return pd.DataFrame(
        results,
        columns=[
            "case",
            "hill",
            "delivery_kg",
            "surface_m3",
            "oct25_1991_kg",
            "plant_mm_yr",
            "soil_mm_yr",
            "residue_mm_yr",
            "area_m2",
        ],
    )


with tempfile.TemporaryDirectory(dir="/workdir") as scratch:
    frame = experiment(Path(scratch))
np.testing.assert_array_equal(frame.iloc[1, 1:].values, frame.iloc[3, 1:].values)
frame.to_csv(sys.stdout, index=False, float_format="%.12g")
