"""Plot each matched pair in consistent row order across the two panels."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

a = Path(__file__).parent
s = (
    pd.read_csv(a / "sites.csv")
    .query("grade=='fixed'")
    .sort_values("armored_minus_grass_q", ascending=False)
    .set_index("outcrop")
)
e = (
    pd.read_csv(a / "albedo.csv")
    .query("method=='alt'")
    .pivot(index="pair", columns="side", values="delta_et")
    .loc[s.index]
)
ink = "#16344a"
blue = "#126899"
orange = "#b44714"
green = "#007766"
fig, (l, r) = plt.subplots(
    1, 2, figsize=(12, 10.8), sharey=True, gridspec_kw={"width_ratios": [1.4, 1]}
)
fig.subplots_adjust(left=0.115, right=0.967, top=0.826, bottom=0.082, wspace=0.08)
fig.text(
    0.035,
    0.952,
    "Runoff differences depend on the neighbor’s soil settings",
    color=ink,
    fontsize=21,
    weight="bold",
)
fig.text(
    0.035,
    0.919,
    "38 SSURGO pairs   /   20% grades   /   100 years per pair   /   One row per outcrop MUKEY",
    color=ink,
    fontsize=12,
)
y = range(len(s))
for ax, title, xlabel in [
    (l, "Armored Bare minus neighbor", "Surface runoff difference (mm/year)"),
    (r, "Soil albedo raised from 0.05 to 0.35", "ET difference (mm/year)"),
]:
    ax.set_title(title, loc="left", pad=39, weight="bold", fontsize=13, color=ink)
    ax.set_xlabel(xlabel, labelpad=10, color=ink)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e4edf1")
    ax.axhline(s.index.get_loc(1652136), color="#f8e4bf", lw=10, zorder=-1)
    ax.axvline(0, color=ink, lw=1)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=ink, pad=6, labelsize=9)
l.set_yticks(list(y), s.index)
l.set_ylim(len(s) - 0.3, -0.75)
l.set_xlim(-620, 700)
for k, label, color, mark in [
    ("bare", "Bare", orange, "o"),
    ("management", "Grass on Bare soil", blue, "x"),
    ("grass", "Tall Grass", green, "D"),
]:
    l.scatter(
        s.armored_q - s["neighbor_" + k + "_q"],
        y,
        label=label,
        color=color,
        marker=mark,
        s=21,
    )
r.set_xlim(-125, 26)
r.scatter(e.outcrop, y, label="Armored, no PMET", marker="o", color=orange, s=22)
r.scatter(e.neighbor, y, label="Grass, no PMET", marker="D", color=green, s=18)
r.scatter([0] * len(s), y, label="Both, PMET", marker="_", color=ink, s=58)
for ax in (l, r):
    ax.legend(
        frameon=False,
        ncols=3,
        loc="lower left",
        bbox_to_anchor=(0, 1.003),
        fontsize=9,
        handletextpad=0.4,
        columnspacing=1,
        handlelength=1,
        borderaxespad=0,
    )
fig.text(
    0.035,
    0.012,
    "Highlighted row   /   Lake Tahoe survey contact with MUKEY 1652042",
    color=ink,
    fontsize=10,
)
fig.savefig(a / "comparison.png", dpi=150)
