"""Paired differences on one common scale for all sites."""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

d = Path(os.environ["D"])
s = (
    pd.read_csv(d / "sites.csv")
    .sort_values("fixed_same_bare_delta", ascending=False)
    .reset_index(drop=True)
)
fig, ax = plt.subplots(figsize=(10, 11.6))
fig.subplots_adjust(left=0.22, right=0.967, bottom=0.105, top=0.85)
ink = "#173042"
blue = "#14668a"
red = "#b44416"
fig.text(
    0.038,
    0.958,
    "Does the outcrop produce more surface runoff?",
    weight="bold",
    size=19,
    color=ink,
)
fig.text(
    0.038,
    0.925,
    "38 adjacent SSURGO pairs   /   Matched 20% slopes   /   100 years of shared weather per pair",
    size=11,
    color=ink,
)
fig.legend(
    handles=[
        Line2D(
            [], [], marker="o", color=blue, linestyle="", label="Bare on both soils"
        ),
        Line2D(
            [],
            [],
            marker="D",
            color=red,
            linestyle="",
            label="Armored Bare on outcrop, Bare on neighbor",
        ),
    ],
    loc="upper left",
    bbox_to_anchor=(0.033, 0.91),
    frameon=False,
    ncol=2,
    fontsize=11,
)
ax.set_xlim(-620, 620)
ax.set_ylim(len(s) - 0.4, -0.6)
ax.spines[:].set_visible(False)
ax.grid(axis="x", color="#dce3e8", lw=0.8)
ax.axvline(0, color=ink, lw=1.15)
ax.tick_params(length=0, pad=6, colors=ink)
ax.set_yticks(
    range(len(s)),
    [f"{r.survey}    {r.outcrop}" for r in s.itertuples()],
    fontfamily="monospace",
    fontsize=9,
)
ax.text(
    -0.228,
    1.012,
    "SURVEY   OUTCROP KEY",
    transform=ax.transAxes,
    fontsize=9,
    color=ink,
    weight="bold",
)
for pos, label in [(0.23, "Less from outcrop"), (0.77, "More from outcrop")]:
    ax.text(
        pos,
        1.012,
        label,
        transform=ax.transAxes,
        ha="center",
        fontsize=10,
        color=ink,
        weight="bold",
    )
for i, r in s.iterrows():
    if r.outcrop == 1652136:
        ax.axhspan(i - 0.48, i + 0.48, color="#fff0c6", zorder=-2)
        ax.get_yticklabels()[i].set_weight("bold")
    ax.plot(
        [r.fixed_pilot_delta, r.fixed_same_bare_delta], [i, i], lw=1.5, color="#93a3ad"
    )
    ax.plot(r.fixed_same_bare_delta, i, "o", ms=6, color=blue)
    ax.plot(r.fixed_pilot_delta, i, "D", ms=5.2, color=red)
ax.set_xlabel(
    "Outcrop minus neighbor, mean annual runoff (mm/year)",
    color=ink,
    labelpad=9,
    fontsize=11,
)
fig.text(
    0.038,
    0.026,
    "Each line holds the neighboring soil fixed. Yellow marks the Blackwood map unit. These are simulated differences.",
    size=10,
    color=ink,
)
fig.savefig(d / "runoff.png", dpi=165)
fig.savefig(d / "preview.png", dpi=74)
