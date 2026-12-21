"""Paired runoff effects and average sediment export."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

a = Path(__file__).parent
df = pd.concat(
    [pd.read_csv(a / f) for f in ("metrics.csv", "mineral.csv", "surface.csv")]
)
q = df.pivot(index="pair", columns="name", values="q")
summ = pd.read_csv(a / "summary.csv").set_index("name")
cases = {
    "kcb": "Kcb 0.25",
    "limited_base": "10% soil demand",
    "stock_mineral": "No residue interception",
    "limited_short_closed": "10% demand, short, sealed",
    "stock_ks1": "Surface Ks 1 mm/h",
    "stock_ks0.1": "Surface Ks 0.1 mm/h",
}
ink = "#183345"
blue = "#177390"
gold = "#b1491c"
fig, (ax, sed) = plt.subplots(
    1, 2, figsize=(11.6, 5.8), gridspec_kw={"width_ratios": [3.4, 1]}, sharey=True
)
fig.subplots_adjust(left=0.207, right=0.96, top=0.75, bottom=0.21, wspace=0.17)
fig.text(
    0.035,
    0.915,
    "Lower surface conductivity raised runoff at all 38 sites",
    color=ink,
    fontsize=19,
    weight="bold",
)
fig.text(
    0.035,
    0.851,
    "Armored Bare at 20% grade    /    100 years per site    /    Each dot compares one outcrop with its pilot run",
    color=ink,
    fontsize=11,
)
for x in (ax, sed):
    x.spines[:].set_visible(False)
    x.tick_params(length=0, colors=ink, pad=7)
    x.grid(axis="y", color="#e4edf1")
    x.set_axisbelow(True)
ax.set_yticks(range(len(cases)), cases.values())
ax.set_ylim(len(cases) - 0.45, -0.55)
ax.axvline(0, color=ink, lw=1)
sed.axvline(summ.loc["stock_base", "sed"], color=gold, lw=1.4, ls="--")
ax.set_title(
    "Change in annual surface runoff (mm/year)",
    loc="left",
    color=ink,
    size=12,
    pad=11,
    weight="bold",
)
sed.set_title("Sediment (t/ha/year)", color=ink, size=12, pad=11, weight="bold")
for i, case in enumerate(cases):
    delta = (q[case] - q.stock_base).sort_values()
    ax.scatter(
        delta,
        i + np.tile([0, 0.14, -0.14, 0.24, -0.24], 8)[: len(delta)],
        s=17,
        alpha=0.7,
        color=blue,
        edgecolors="none",
    )
    ax.scatter(
        delta.median(),
        i,
        s=60,
        marker="D",
        color=ink,
        edgecolors="white",
        linewidths=0.7,
    )
    v = summ.loc[case, "sed"]
    sed.barh(i, v, color=blue, height=0.44)
    sed.text(v + 0.007, i, f"{v:.3f}", va="center", color=ink, size=9)
sed.set_xlim(0, 0.243)
sed.set_xticks([0, 0.1, 0.2])
fig.text(
    0.035,
    0.072,
    "Diamonds show median runoff changes. Bars show mean sediment delivery. The dashed line marks the pilot mean of 0.116 t/ha/year.",
    color=ink,
    size=10,
)
fig.savefig(a / "effects.png", dpi=160)
