"""Show the effect of restored small positive deliveries on the size screen."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd
from study import work, pkg

d = pd.read_parquet(work / "erosion-pairs.parquet")
f = d.loc[d.incongruent]
x = (f.mutated_kg_m - f.control_kg_m).abs()
y = 100 * (f.ratio - 1).abs()
review = (x >= 0.2) & (y >= 5)
added = f.added_by_full_precision
assert not (review & added).any()
fig, ax = plt.subplots(figsize=(9.3, 4.95))
fig.subplots_adjust(left=0.115, right=0.976, bottom=0.27, top=0.945)
ax.set(xscale="log", yscale="log", xlim=(6e-8, 2.1), ylim=(1e-6, 1.8e4))
ax.set_axisbelow(True)
ax.grid(color="#dbe3e6", lw=0.6)
ax.tick_params(which="both", length=0, pad=6, labelsize=10, colors="#294253")
for edge in ax.spines.values():
    edge.set_visible(False)
ax.fill_between([0.2, 2.1], 5, 1.8e4, color="#fceddf")
ax.axvline(0.2, color="#a14c21", ls="--", lw=1)
ax.axhline(5, color="#a14c21", ls="--", lw=1)
ax.text(0.65, 2000, "Review", color="#883912", fontsize=10, ha="center", weight="bold")
ax.text(0.157, 3700, "0.2 kg/m", color="#883912", ha="right", fontsize=10)
ax.text(1e-7, 8, "5%", color="#883912", fontsize=10)
legend = []
for mask, color, marker, alpha, size, label in [
    (~review & ~added, "#356282", "o", 0.26, 9, "Other flags"),
    (added, "#07876d", "^", 0.65, 14, "Newly eligible flags"),
    (review, "#c54a0e", "D", 0.82, 22, "Review candidates"),
]:
    ax.scatter(x[mask], y[mask], s=size, c=color, marker=marker, alpha=alpha, lw=0)
    legend.append(
        Line2D(
            [],
            [],
            color=color,
            marker=marker,
            ls="none",
            markersize=6,
            label=f"{label} ({mask.sum():,})",
        )
    )
ax.set_xlabel(
    "Absolute change in sediment delivery (kg/m)",
    color="#20394b",
    fontsize=11,
    labelpad=7,
)
ax.set_ylabel(
    "Absolute change relative to control (%)", color="#20394b", fontsize=11, labelpad=9
)
ax.annotate(
    "Hill 10   ·   23 Jan 1997",
    xy=(x[y.idxmax()], y.max()),
    xytext=(3e-6, 350),
    arrowprops=dict(arrowstyle="-", color="#126750"),
    color="#126750",
    fontsize=10,
)
fig.legend(
    handles=legend,
    loc="lower center",
    ncol=3,
    frameon=False,
    fontsize=10,
    handletextpad=0.25,
    bbox_to_anchor=(0.53, 0.012),
)
fig.savefig(pkg / "figures/erosion-effects.png", dpi=220)
