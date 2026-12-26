"""Measure water balance, site contrasts and paired daily responses."""

import hashlib
import shlex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run_study import albedo, d, files, lookup, prev, src

a = Path(__file__).parent
sites = pd.read_csv(src / "sites.csv").set_index("outcrop")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(folder):
    key, side, case, *salb = folder.name.split("-")
    k = int(key)
    r = sites.loc[k]
    fixed = d / "hills" / f"{key}-{side}-grass"
    orig = prev / "hills" / f"{key}-{side}-31"
    base = (
        prev / "hills" / f"{key}-outcrop-998" if side == "outcrop" and salb else fixed
    )
    assert digest(folder / "hill.cli") == r.cli_sha256
    slope = prev / "hills" / f"{key}-{side}-31-grade" if case == "grade" else orig
    assert (folder / "hill.slp").read_bytes() == (slope / "hill.slp").read_bytes()
    toml = (orig / files[0]).read_text()
    if case == "alt":
        toml = toml.replace('pmetpara = "pmetpara.txt"\n', "")
        assert not (folder / files[-1]).exists()
    else:
        assert (folder / files[-1]).read_bytes() == (base / files[-1]).read_bytes()
    assert (folder / files[0]).read_text() == toml
    man = (folder / "hill.man").read_text()
    assert man == (base / "hill.man").read_text()
    sol = (folder / "hill.sol").read_text()
    source = ((orig if case == "management" else base) / "hill.sol").read_text()
    if salb:
        source = albedo(source, salb[0])
    if case == "frost":
        source = source.replace("\n1 0\n", "\n1 1\n")
    assert sol == source
    rows = [
        shlex.split(s) for s in sol.splitlines() if s.strip() and not s.startswith("#")
    ]
    assert rows[0] == ["9002"] and rows[2] == ["1", str(int(case == "frost"))]
    assert float(rows[4][4]) == 0.75 and (
        not salb or float(rows[4][3]) == float(salb[0])
    )
    armored = side == "outcrop" and salb
    assert rows[3][1] == (
        "armored bare" if armored else "bare" if case == "management" else "tall grass"
    )
    if not armored:
        m = man.splitlines()
        assert (
            m[8] == "Tah_7670"
            and float(m[18].split()[1]) == 5
            and float(m[17].split()[5]) == 0.4
        )
        assert float(m[34].split()[-1]) == float(m[37].split()[2]) == 0.6
        if case != "management":
            assert float(rows[5][2]) == float(lookup[rows[3][2], "tall grass"]["avke"])
    idx = folder / "out/interchange"
    w = pd.read_parquet(idx / "H.wat.parquet")
    h = pd.read_parquet(
        idx / "H.pass.parquet", columns=["year", "julian", "runvol", "sbrunv"]
    )
    ks = pd.read_parquet(idx / "H.soil.parquet", columns=["Keff"]).Keff
    assert len(w) == len(h) == len(ks) == 36524 and np.isfinite(w.to_numpy()).all()
    assert w.year.nunique() == 100 and not w.duplicated(["year", "julian"]).any()
    assert w[["year", "julian"]].equals(h[["year", "julian"]]) and w.Area.eq(1000).all()
    assert np.allclose(w.Q, h.runvol, rtol=2e-6, atol=1e-6) and np.allclose(
        w.latqcc, h.sbrunv, rtol=2e-6, atol=1e-6
    )
    assert abs(w.P.sum() / 100 - r.precip_mm_yr) < 0.002
    et = w.Ep + w.Es + w.Er
    stores = w.SoilWaterTotal + w["Snow-Water"] + w.InterceptionStorage
    closure = w.P - w.Q - w.latqcc - w.Dp - et - stores.diff()
    return dict(
        pair=k,
        side=side,
        case=case,
        mukey=k if side == "outcrop" else r.neighbor,
        salb=float(rows[4][3]),
        surface_ks=float(rows[5][2]),
        mean_keff=ks.mean(),
        q=w.Q.sum() / 100,
        q_after2=w.Q[w.year > 2].sum() / 98,
        et=et.sum() / 100,
        ep=w.Ep.sum() / 100,
        es=w.Es.sum() / 100,
        er=w.Er.sum() / 100,
        lateral=w.latqcc.sum() / 100,
        deep=w.Dp.sum() / 100,
        closure=closure.iloc[1:].sum() / 100,
        frozen_days=(w.frozwt > 0).sum(),
        wat_sha256=digest(idx / "H.wat.parquet"),
    )


def compare(pair):
    k, side, method = pair
    paths = [d / "hills" / f"{k}-{side}-{method}-{value}" for value in ("0.05", "0.35")]
    lo, hi = [pd.read_parquet(p / "out/interchange/H.wat.parquet") for p in paths]
    if method == "pm":
        reference = (
            prev / "hills" / f"{k}-outcrop-998"
            if side == "outcrop"
            else d / "hills" / f"{k}-neighbor-grass"
        )
        assert lo.equals(pd.read_parquet(reference / "out/interchange/H.wat.parquet"))
    assert lo[["year", "julian", "P"]].equals(hi[["year", "julian", "P"]])
    el = lo.Ep + lo.Es + lo.Er
    eh = hi.Ep + hi.Es + hi.Er
    return dict(
        pair=k,
        side=side,
        method=method,
        et_low=el.sum() / 100,
        et_high=eh.sum() / 100,
        delta_et=(eh - el).sum() / 100,
        delta_q=(hi.Q - lo.Q).sum() / 100,
        days_et=(eh != el).sum(),
        max_abs_daily_et=(eh - el).abs().max(),
        days_frost_diff=(hi.frozwt != lo.frozwt).sum(),
        identical_water=lo.equals(hi),
    )


with ThreadPoolExecutor(4) as pool:
    metrics = pd.DataFrame(pool.map(summarize, sorted((d / "hills").iterdir())))
    sensitivity = pd.DataFrame(
        pool.map(
            compare,
            metrics[metrics.case.isin(["pm", "alt", "frost"])][["pair", "side", "case"]]
            .drop_duplicates()
            .itertuples(index=False, name=None),
        )
    )
assert len(metrics) == 474 and len(sensitivity) == 153
metrics.to_csv(a / "metrics.csv", index=False, float_format="%.10g")
sensitivity.to_csv(a / "albedo.csv", index=False, float_format="%.10g")
print(metrics.groupby("case")[["closure", "frozen_days"]].agg(["min", "max"]))
print(
    sensitivity.groupby(["method", "side"])
    .agg(
        {
            "delta_et": ["min", "mean", "median", "max"],
            "delta_q": ["mean", "median"],
            "identical_water": "sum",
            "days_et": "sum",
        }
    )
    .to_string()
)
