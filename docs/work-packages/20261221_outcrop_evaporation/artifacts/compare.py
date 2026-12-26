"""Pair each treatment with the pilot and the matched vegetated reference."""

from pathlib import Path

import numpy as np
import pandas as pd

a = Path(__file__).resolve().parent
ref = (
    pd.read_csv(a.parents[1] / "20261221_outcrop_grass_albedo/artifacts/sites.csv")
    .query('grade=="fixed"')
    .set_index("outcrop")
)
df = pd.concat(
    [pd.read_csv(a / file) for file in ["metrics.csv", "surface.csv", "mineral.csv"]]
)
base = df.query('name=="stock_base"').set_index("pair").sort_index()
bare = df.query('name=="bare"').set_index("pair").sort_index()
ref = ref.loc[base.index]
assert np.allclose(ref.armored_q, base.q) and np.allclose(ref.bare_q, bare.q)
assert not df.duplicated(["name", "pair"]).any() and len(df) == 38 * 25
assert (df.closure.abs() < 0.1).all() and (df.min_event_cover.dropna() > 39.99).all()
rows = []
for name, t in df.groupby("name"):
    t = t.set_index("pair").loc[base.index]
    dq = t.q - base.q
    rows.append(
        dict(
            name=name,
            q=t.q.mean(),
            et=t.et.mean(),
            ep=t.ep.mean(),
            lateral=t.lateral.mean(),
            deep=t.deep.mean(),
            mean_delta=dq.mean(),
            median_delta=dq.median(),
            min_delta=dq.min(),
            max_delta=dq.max(),
            higher=(dq > 0).sum(),
            higher_after2=(t.q_after2 > base.q_after2).sum(),
            station_delta=dq.groupby(ref.station).mean().mean(),
            higher_than_grass=(t.q > ref.neighbor_grass_q).sum(),
            sed=t.sed.mean(),
            median_sed=t.sed.median(),
            max_sed=t.sed.max(),
            higher_sed=(t.sed > base.sed).sum(),
            lower_sed_than_bare=(t.sed < bare.sed).sum(),
            reduction_pct=100 * (1 - t.sed.mean() / bare.sed.mean()),
        )
    )
table = pd.DataFrame(rows)
table.to_csv(a / "summary.csv", index=False, float_format="%.9g")
print(
    table[
        [
            "name",
            "q",
            "et",
            "mean_delta",
            "median_delta",
            "higher",
            "higher_after2",
            "higher_than_grass",
            "sed",
            "lower_sed_than_bare",
            "reduction_pct",
        ]
    ]
    .round(3)
    .to_string(index=False)
)
print("closure", df.closure.abs().max())
print(
    df.query("pair==1652136")[["name", "q", "et", "lateral", "deep", "sed"]]
    .round(4)
    .to_string(index=False)
)
