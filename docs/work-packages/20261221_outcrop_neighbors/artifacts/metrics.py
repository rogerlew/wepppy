"""Validate input identity and calculate site means from native Rust output."""

import hashlib
import os
import shlex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

d = Path(os.environ["D"])
sites = pd.read_csv(d / "stations.csv").set_index("outcrop")
soil = pd.read_csv(d / "survey.csv").set_index(["pair", "role"])


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def summarize(folder):
    name = folder.name
    ref, role, code, *extra = name.split("-")
    k = int(ref)
    grade = soil.loc[(k, role), "slope_r"] if extra == ["grade"] else 20.0
    idx = folder / "out/interchange"
    if not (idx / "H.pass.parquet").exists():
        print("missing", name, flush=True)
        return None
    assert digest(folder / "hill.cli") == sites.loc[k, "cli_sha256"]
    sl = (folder / "hill.slp").read_text().splitlines()
    assert sl[3] == "2 100.0" and all(
        abs(float(v) * 100 - grade) < 1e-5
        for v in sl[-1].replace(",", "").split()[1::2]
    )
    sr = [
        shlex.split(l)
        for l in (folder / "hill.sol").read_text().splitlines()
        if l.strip() and not l.startswith("#")
    ]
    man = (folder / "hill.man").read_text().splitlines()
    assert sr[0] == ["9002"] and sr[3][1] == (
        "armored bare" if code == "998" else "bare"
    )
    assert (
        man[2].startswith("100 ")
        and ("ArmBare1" if code == "998" else "Bnc_5010") in man
    )
    assert float(man[18].split()[1]) == (
        0.1 if code == "998" and extra not in (["lai"], ["both"]) else 9
    )
    j = next(i for i, l in enumerate(man) if "0.60000 330 1000" in l)
    assert (
        float(man[j].split()[-1])
        == float(man[j + 3].split()[2])
        == (0.9 if code == "998" and extra not in (["cover"], ["both"]) else 0.4)
    )
    w = pd.read_parquet(idx / "H.wat.parquet")
    h = pd.read_parquet(
        idx / "H.pass.parquet", columns=["year", "julian", "runvol", "sbrunv"]
    )
    assert (
        len(w) == len(h) == 36524
        and w.year.nunique() == 100
        and not w.duplicated(["year", "julian"]).any()
    )
    assert (
        w[["year", "julian"]].equals(h[["year", "julian"]]) and w.Area.eq(1000.0).all()
    )
    assert np.allclose(w.Q, h.runvol, rtol=2e-6, atol=1e-6) and np.allclose(
        w.latqcc, h.sbrunv, rtol=2e-6, atol=1e-6
    )
    assert abs(w.P.sum() / 100 - sites.loc[k, "precip_mm_yr"]) < 0.002
    assert np.isfinite(w.to_numpy()).all()
    et = w.Ep + w.Es + w.Er
    stores = w.SoilWaterTotal + w["Snow-Water"] + w.InterceptionStorage
    residual = w.P - w.Q - w.latqcc - w.Dp - et - stores.diff()
    q = w.Q.groupby(w.year).sum().to_numpy()
    summary = dict(
        pair=k,
        role=role,
        code=int(code),
        slope_case="reported"
        if extra == ["grade"]
        else (extra[0] if extra else "fixed"),
        slope_pct=grade,
        mukey=int(soil.loc[(k, role), "mukey"]),
        texture=sr[3][2],
        input_mm=float(sr[-2][0]),
        runtime_mm=round(w.ProfileDepth.iloc[0], 2),
        surface_ks_mm_h=float(sr[5][2]),
        bottom_ks_mm_h=float(sr[-2][2]),
        bedrock_proxy_mm_h=float(sr[-1][-1]),
        rock_pct=float(sr[5][10]),
        kr=float(sr[4][-2]),
        paw_mm=(w.ProfileFCStore - w.ProfileWPStore).mean(),
        p=w.P.sum() / 100,
        q=q.mean(),
        q_after2=q[2:].mean(),
        runoff_pct=100 * w.Q.sum() / w.P.sum(),
        lateral=w.latqcc.sum() / 100,
        et=et.sum() / 100,
        plant=w.Ep.sum() / 100,
        deep=w.Dp.sum() / 100,
        max_day_mm=w.Q.max(),
        closure_mm_y=residual.iloc[1:].sum() / 100,
        soil_sha256=digest(folder / "hill.sol"),
        man_sha256=digest(folder / "hill.man"),
        wat_sha256=digest(idx / "H.wat.parquet"),
    )
    return summary, q


if __name__ == "__main__":
    folders = sorted((d / "hills").iterdir())
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(summarize, folders))
    df = pd.DataFrame([r[0] for r in results if r])
    df.to_csv(d / "metrics.csv", index=False, float_format="%.9g")
    pd.DataFrame(
        {f.name: r[1] for f, r in zip(folders, results) if r}, index=range(1, 101)
    ).to_csv(d / "annual.csv", index_label="year", float_format="%.8g")
