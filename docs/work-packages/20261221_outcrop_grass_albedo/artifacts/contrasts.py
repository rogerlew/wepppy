"""Compare the same sites within each grade scenario. One vote per pair."""

from pathlib import Path

import pandas as pd

a = Path(__file__).parent
src = a.parents[1] / "20261221_outcrop_neighbors/artifacts"
parent = pd.read_csv(src / "metrics.csv")
sites = pd.read_csv(src / "sites.csv").set_index("outcrop")
metrics = pd.read_csv(a / "metrics.csv")
results = []
all_sites = []
for group, case, n in (("fixed", "grass", 38), ("reported", "grade", 27)):
    old = parent[parent.slope_case == group]
    new = metrics[metrics.case == case]
    treatments = {
        "armored": old[(old.role == "outcrop") & (old.code == 998)],
        "bare": old[(old.role == "outcrop") & (old.code == 31)],
        "rock_grass": new[new.side == "outcrop"],
        "neighbor_bare": old[(old.role == "neighbor") & (old.code == 31)],
        "neighbor_grass": new[new.side == "neighbor"],
    }
    if group == "fixed":
        treatments["neighbor_management"] = metrics[metrics.case == "management"]
    table = pd.concat(
        {
            k: v.set_index("pair")[["q", "et", "q_after2"]]
            for k, v in treatments.items()
        },
        axis=1,
    )
    assert len(table) == n and not table.isna().any().any()
    for k in ["armored", "bare", "rock_grass"]:
        for j in treatments:
            if not j.startswith("neighbor_"):
                continue
            diff = table[k].q - table[j].q
            late = table[k].q_after2 - table[j].q_after2
            results.append(
                dict(
                    group=group,
                    outcrop=k,
                    neighbor=j,
                    count=n,
                    outcrop_q=table[k].q.mean(),
                    neighbor_q=table[j].q.mean(),
                    diff=diff.mean(),
                    median=diff.median(),
                    higher=(diff > 0).sum(),
                    higher_after2=(late > 0).sum(),
                    diff_after2=late.mean(),
                    outcrop_et=table[k].et.mean(),
                    neighbor_et=table[j].et.mean(),
                )
            )
    table.columns = ["_".join(t) for t in table.columns]
    table["armored_minus_grass_q"] = table.armored_q - table.neighbor_grass_q
    table["grade"] = group
    all_sites.append(
        sites.loc[
            table.index,
            [
                "neighbor",
                "site_lat",
                "site_lon",
                "station",
                "precip_mm_yr",
                "outcrop_slope_r",
                "neighbor_slope_r",
            ],
        ].join(table)
    )
pd.concat(all_sites).to_csv(
    a / "sites.csv", index_label="outcrop", float_format="%.11g"
)
out = pd.DataFrame(results)
out.to_csv(a / "contrasts.csv", index=False, float_format="%.9g")
print(out.round(2).to_string(index=False))
