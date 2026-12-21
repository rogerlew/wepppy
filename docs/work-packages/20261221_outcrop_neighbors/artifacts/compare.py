"""One vote per paired site. Comparisons use the same climate sequence."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

d = Path(os.environ["D"])
m = pd.read_csv(d / "metrics.csv")
s = pd.read_csv(d / "stations.csv").set_index("outcrop")
s.station_name = s.station_name.str.split().str.join(" ")
e = pd.read_csv(d / "survey.csv")
y = pd.read_csv(d / "annual.csv", index_col=0)


def pick(side, code, case="fixed"):
    return m[(m.role == side) & (m.code == code) & (m.slope_case == case)].set_index(
        "pair"
    )


def four(case):
    return [
        pick(side, code, case)
        for side, code in [
            ("outcrop", 31),
            ("outcrop", 998),
            ("neighbor", 31),
            ("neighbor", 998),
        ]
    ]


o, a, n, b = four("fixed")
assert len(o) == len(n) == len(b) == len(a) == 38
assert (o.p == n.p).all() and (a.p == o.p).all()
assert np.allclose(o.kr * 0.1, a.kr) and (o.surface_ks_mm_h == a.surface_ks_mm_h).all()
res = []
for group, sel in [("fixed", four("fixed")), ("reported", four("reported"))]:
    i, j, k, l = sel
    if group == "reported":
        assert len(j) == 27
    for comp, u, v in [
        ("both_bare", i, k),
        ("pilot_vs_bare", j, k),
        ("both_armored", j, l),
        ("pilot_effect", j, i),
    ]:
        diff = u.q - v.q
        res.append(
            dict(
                group=group,
                contrast=comp,
                count=len(diff),
                higher=int((diff > 0).sum()),
                avg_u=u.q.mean(),
                avg_v=v.q.mean(),
                mean=diff.mean(),
                median=diff.median(),
                low=diff.min(),
                high=diff.max(),
                mean_pp=(u.runoff_pct - v.runoff_pct).mean(),
                mean_after2=(u.q_after2 - v.q_after2).mean(),
                higher_after2=((u.q_after2 - v.q_after2) > 0).sum(),
            )
        )
    for role, frame in [
        ("rock_bare", i),
        ("rock_armored", j),
        ("soil_bare", k),
        ("soil_armored", l),
    ]:
        s[group + "_" + role + "_q"] = frame.q
    s[group + "_pilot_delta"] = j.q - k.q
    s[group + "_same_bare_delta"] = i.q - k.q
for r, t in [("outcrop", o), ("neighbor", n)]:
    f = e[e.role == r].set_index("pair")
    for field in [
        "compname",
        "comppct_r",
        "runoff",
        "hydgrp",
        "survey_contact_cm",
        "slope_r",
    ]:
        s[r + "_" + field] = f[field]
    for field in ["runtime_mm", "paw_mm", "input_mm", "surface_ks_mm_h", "rock_pct"]:
        s[r + "_" + field] = t[field]
s["years_pilot_higher"] = [
    (y[f"{h}-outcrop-998"] > y[f"{h}-neighbor-31"]).sum() for h in s.index
]
s["years_bare_higher"] = [
    (y[f"{h}-outcrop-31"] > y[f"{h}-neighbor-31"]).sum() for h in s.index
]
for case in ["cover", "lai", "both", "short"]:
    f = pick("outcrop", 998, case)
    s["test_" + case + "_q"] = f.q
    delta = f.q - a.q.loc[f.index]
    print(
        case,
        len(f),
        delta.describe().round(3).to_dict(),
        "higher vs neighbor",
        sum(f.q > n.q.loc[f.index]),
    )
    if case == "short":
        assert f.runtime_mm.eq(600).all()
print(
    "Depth diff counts",
    np.sign(o.runtime_mm - n.runtime_mm).value_counts().to_dict(),
    "paw lower",
    sum(o.paw_mm < n.paw_mm),
)
print(
    "ET partition",
    m[m.slope_case.isin(["fixed", "cover", "lai", "short"]) & (m.role == "outcrop")]
    .groupby(["slope_case", "code"])[["q", "et", "plant", "deep", "lateral"]]
    .mean()
    .round(2),
)
print("Max residual", m.closure_mm_y.abs().max())
print(
    "Fixed on 27",
    s.dropna(subset=["reported_pilot_delta"])[
        ["fixed_pilot_delta", "fixed_same_bare_delta"]
    ].agg(["mean", "median", lambda x: sum(x > 0)]),
)
print(
    "Extreme examples",
    s.sort_values("fixed_pilot_delta").iloc[[0, -1]][
        ["survey", "neighbor", "fixed_pilot_delta"]
    ],
)
print("On survey subset")
ok = s.outcrop_runoff.notna() & s.neighbor_runoff.notna()
print(
    s.loc[
        ok,
        [
            "outcrop_runoff",
            "neighbor_runoff",
            "fixed_same_bare_delta",
            "fixed_pilot_delta",
        ],
    ]
    .round(1)
    .to_string()
)
print(pd.DataFrame(res).round(3).to_string(index=False))
pd.DataFrame(res).to_csv(d / "contrasts.csv", index=False, float_format="%.6f")
s.to_csv(d / "sites.csv", float_format="%.12g")
