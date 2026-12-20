"""Compare expected and incongruent change relative to each 261210 total."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd
from study import pkg

data = pd.read_csv(pkg / "tables/weighted.csv", dtype={"version": str, "cohort": str})
data = data[(data.cohort == "261210") & (data.group == "all")].set_index(
    ["metric", "version"]
)
labels = {
    "runoff_mm": "Runoff",
    "peak_mm_h": "Peak flow",
    "sediment_kg_m": "Sediment delivery",
}
fig, ax = plt.subplots(figsize=(9.4, 4.55))
fig.subplots_adjust(left=0.035, right=0.98, bottom=0.19, top=0.89)
ink = "#193c52"
blue = "#477c92"
orange = "#c6541a"
for i, (metric, label) in enumerate(labels.items()):
    scale = 100 / data.loc[metric, "261210"].total_abs_change
    top = 6.6 - 2.6 * i
    ax.text(-0.5, top + 0.48, label, weight="bold", fontsize=12, color=ink, va="bottom")
    for j, version in enumerate(["261210", "261220"]):
        r = data.loc[metric, version]
        y = top - j * 0.78
        total = r.total_abs_change * scale
        unexpected = r.incongruent_abs_change * scale
        ax.barh(y, unexpected, height=0.53, color=orange)
        ax.barh(y, total - unexpected, height=0.53, left=unexpected, color=blue)
        ax.text(-2, y, version, ha="right", va="center", fontsize=10, color=ink)
        ax.text(
            115,
            y,
            f"{unexpected:.2f}",
            ha="right",
            va="center",
            color=orange,
            weight="bold",
            fontsize=11,
        )
        ax.text(133, y, f"{total:.2f}", ha="right", va="center", color=ink, fontsize=11)
        ax.text(
            156,
            y,
            f"{r.weighted_pct:.2f}%",
            ha="right",
            va="center",
            color=ink,
            fontsize=11,
            weight="bold",
        )
ax.text(
    156, 7.35, "Share", ha="right", va="center", color=ink, fontsize=10, weight="bold"
)
fig.text(
    0.5,
    0.95,
    "Absolute change on shared pairs  ·  261210 total = 100 for each response",
    ha="center",
    va="center",
    fontsize=12,
    color=ink,
)
ax.text(
    115,
    7.35,
    "Unexpected",
    ha="right",
    va="center",
    color=ink,
    fontsize=10,
    weight="bold",
)
ax.text(
    133, 7.35, "Total", ha="right", va="center", color=ink, fontsize=10, weight="bold"
)
ax.set(xlim=(-14, 157), ylim=(0, 7.85))
ax.axis("off")
fig.legend(
    handles=[
        Patch(color=orange, label="Unexpected direction"),
        Patch(color=blue, label="Expected direction"),
    ],
    loc="lower center",
    ncol=2,
    frameon=False,
    fontsize=11,
    bbox_to_anchor=(0.5, 0.02),
)
fig.savefig(pkg / "figures/magnitude-weighted.png", dpi=220)
