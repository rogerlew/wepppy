"""Verify physical outputs before comparing study treatments."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from itertools import chain

import numpy as np
import pandas as pd
from run import cases, d, diagnostics, files, inputs, prev, sites, source, study


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def measure(path):
    idx = path / "out/interchange"
    w = pd.read_parquet(idx / "H.wat.parquet")
    h = pd.read_parquet(idx / "H.pass.parquet")
    c = pd.read_parquet(idx / "H.soil.parquet", columns=["Keff"])
    e = pd.read_parquet(idx / "H.ebe.parquet", columns=["Sed.Del"])
    el = pd.read_parquet(
        idx / "H.element.parquet", columns=["IntCov", "RilCov", "SedLeave"]
    )
    assert len(w) == len(h) == len(c) == 36524 and w.year.nunique() == 100
    assert (
        w[["year", "julian"]].equals(h[["year", "julian"]])
        and not w.duplicated(["year", "julian"]).any()
    )
    assert np.isfinite(w.to_numpy()).all() and w.Area.eq(1000).all()
    assert np.allclose(w.Q, h.runvol, rtol=2e-6, atol=1e-6) and np.allclose(
        w.latqcc, h.sbrunv, rtol=2e-6, atol=1e-6
    )
    load = h.runvol * h.filter(like="sedcon_").sum(axis=1, skipna=False)
    assert np.isfinite(load).all() and (load >= 0).all()
    assert np.allclose(
        load.sum(),
        [e["Sed.Del"].sum() * 10, el.SedLeave.sum() * 10],
        rtol=2e-6,
        atol=1e-6,
    ), path
    et = w.Ep + w.Es + w.Er
    stores = w.SoilWaterTotal + w["Snow-Water"] + w.InterceptionStorage
    residual = w.P - w.Q - w.latqcc - w.Dp - et - stores.diff()
    return dict(
        depth=w.ProfileDepth.iloc[0],
        paw=(w.ProfileFCStore - w.ProfileWPStore).mean(),
        p=w.P.sum() / 100,
        q=w.Q.sum() / 100,
        q_after2=w.Q[w.year > 2].sum() / 98,
        ep=w.Ep.sum() / 100,
        es=w.Es.sum() / 100,
        er=w.Er.sum() / 100,
        et=et.sum() / 100,
        lateral=w.latqcc.sum() / 100,
        deep=w.Dp.sum() / 100,
        avg_keff=c.Keff.mean(),
        sed=load.sum() / 10000,
        detachment=h.tdet.sum() / 10000,
        max_daily_q=w.Q.max(),
        min_event_cover=el[["IntCov", "RilCov"]].min().min(),
        closure=residual.iloc[1:].sum() / 100,
    )


def site(key):
    base = source(key)
    reference = measure(base)
    rows = [
        dict(pair=key, name="stock_base", **reference),
        dict(pair=key, name="bare", **measure(prev / "hills" / f"{key}-outcrop-31")),
    ]
    for name, scale, short, k in chain(cases(), diagnostics()):
        path = d / "hills" / key / name
        changes = inputs(key, name, short, k)
        for f in files:
            if f in changes:
                assert (path / f).read_text() == changes[f]
            else:
                assert digest(path / f) == digest(base / f)
        assert digest(path / "hill.cli").hex() == sites[key]["cli_sha256"]
        values = measure(path)
        if name == "check":
            for file in [
                "H.wat.parquet",
                "H.pass.parquet",
                "H.element.parquet",
                "H.ebe.parquet",
                "H.soil.parquet",
            ]:
                rel = "out/interchange/" + file
                if digest(path / rel) != digest(base / rel):
                    pd.testing.assert_frame_equal(
                        pd.read_parquet(path / rel),
                        pd.read_parquet(base / rel),
                        check_exact=True,
                    )
        assert abs(values["p"] - float(sites[key]["precip_mm_yr"])) < 0.002
        assert abs(values["depth"] - (600 if short else reference["depth"])) < 0.01
        if k == 0:
            assert abs(values["deep"]) < 1e-6
        rows.append(dict(pair=key, name=name, **values))
    return rows


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        data = pd.DataFrame(chain.from_iterable(pool.map(site, sites)))
    assert len(data) == 38 * 19
    data.to_csv(study / "metrics.csv", index=False, float_format="%.10g")
    print(
        data.groupby("name")[
            [
                "q",
                "ep",
                "es",
                "et",
                "lateral",
                "deep",
                "sed",
                "avg_keff",
                "min_event_cover",
            ]
        ]
        .mean()
        .round(4)
        .to_string()
    )
    print("largest residual", data.closure.abs().max())
