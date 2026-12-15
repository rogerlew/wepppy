"""Rebuild the vector figures from the cited WEPP-Forest commit and retained daily means."""

import os
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd

mpl.use("Agg")
from matplotlib import pyplot as plt

root = Path(__file__).resolve().parent
rev = "1cd46bb549d5e50b71865ca8a0aadc9ae3f47d0f"
folder = "20261215_channel_sediment_storage/"
flow = "20261215_channel_armoring/flow/"
cal = folder + "calibration/"
chosen = "q115_d0.1_r0.5_k1_t19"
unit = "q115_d1_r1_k1_t19"
os.environ["SOURCE_DATE_EPOCH"] = "1797292800"


def read(path):
    spec = rev + ":docs/work-packages/" + path + ".csv"
    return pd.read_csv(
        BytesIO(subprocess.check_output(["git", "-C", sys.argv[1], "show", spec]))
    )


ink, teal, rust, blue, grid = "#173447", "#00766C", "#B5471D", "#365FA2", "#DDE6EB"
mpl.rcParams.update(
    {
        "font.size": 9,
        "font.family": "DejaVu Sans",
        "axes.labelcolor": ink,
        "text.color": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.axisbelow": True,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "legend.frameon": False,
        "legend.fontsize": 8.5,
        "axes.titleweight": "bold",
        "axes.titlesize": 9.5,
        "axes.titlecolor": ink,
    }
)


def save(fig, name):
    fig.savefig(
        root / "figures" / (name + ".pdf"), bbox_inches="tight", pad_inches=0.04
    )
    plt.close(fig)


# Compare the two unscaled simulations with the same hillslope and water inputs.
example = read(folder + "events")
example = example[
    (example.site == "black")
    & (example.group == "daily_unmatched")
    & (example.start == "1989-10-22")
].set_index("case")
fig, ax = plt.subplots(figsize=(6.25, 1.26))
values = [
    example.loc["daily", "hill_t"],
    example.loc["daily", "sim_t"],
    example.loc["mobile", "sim_t"],
    example.loc["daily", "gauge_t"],
]
ax.barh([3, 2, 1, 0], values, color=[blue, rust, teal, ink], height=0.62)
ax.set_yticks(
    [3, 2, 1, 0],
    ["Hillslope input", "Daily WEPP export", "Revised export", "Gauge (suspended)"],
)
for y, v in zip([3, 2, 1, 0], values):
    ax.text(v + 1, y, f"{v:.1f} t", va="center", weight="bold")
ax.set_xlim(0, 96)
ax.set_xticks([])
save(fig, "pulse")

events = read(flow + "events").query("group == 'observed' and period == 'test'")
assert len(events) == 17 and round(events.capacity_t.sum()) == 371855
fig, ax = plt.subplots(figsize=(6.65, 2.0))
x = np.arange(17)
for name, c, m, label in [
    ("capacity_t", blue, "_", "Yalin capacity"),
    ("measured_t", ink, "o", "Gauge (suspended)"),
    ("export_t", rust, "^", "Daily WEPP export"),
]:
    ax.scatter(
        x, events[name], marker=m, s=108 if m == "_" else 26, c=c, label=label, zorder=4
    )
ax.vlines(x, events.export_t, events.capacity_t, color="#BCCEDB", lw=1.2)
ax.set_yscale("log")
ax.set_ylim(1, 230000)
ax.set_yticks(10.0 ** np.arange(6), ["1", "10", "100", "1,000", "10,000", "100,000"])
ax.minorticks_off()
ax.grid(axis="y", color=grid)
ax.set_ylabel("Tonnes per event")
ax.set_xlim(-0.6, 16.6)
ax.set_xticks([3, 7.5, 10.5, 14, 16], ["1986", "1987", "1989", "1991", "1992"])
for i in [6.5, 8.5, 12.5, 15.5]:
    ax.axvline(i, color=grid, linestyle=":")
ax.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, 1.01))
save(fig, "capacity")

# Analytic response, conditional on no class overload. No site-specific parameter values.
fig, ax = plt.subplots(figsize=(6.35, 1.5))
x = np.logspace(-2, 3, 251)
for s, c, ls in [(1, teal, "-"), (0.1, blue, "--"), (0.01, rust, ":")]:
    ax.plot(
        x,
        100 * s * x / (1 + s * x),
        label=f"Settling factor {s:g}",
        color=c,
        ls=ls,
        lw=2.2,
    )
    ax.scatter([1 / s], [50], color=c, s=18, zorder=4)
ax.set_xscale("log")
ax.set_xticks(10.0 ** np.arange(-2, 4), ["0.01", "0.1", "1", "10", "100", "1,000"])
ax.minorticks_off()
ax.set_ylim(-2, 102)
ax.set_xlim(0.01, 1000)
ax.set_yticks([0, 25, 50, 75, 100])
ax.grid(color=grid)
ax.set_ylabel("Deposited (%)")
ax.set_xlabel("Effective settling speed × wetted area / discharge   (dimensionless)")
ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 0.99))
save(fig, "settling")

h = pd.read_csv(root / "hydrographs.csv", parse_dates=["date"]).set_index("date")
audit = read(cal + "windows")
for row in audit.itertuples():
    v = h.loc[row.start : row.end]
    if (pd.Timestamp(row.end) - pd.Timestamp(row.start)).days + 1 == len(v):
        assert np.isclose(
            v[{"obs": "gauge", "100": "base", "115": "scaled"}[row.case]].mean(),
            row.mean_cms,
            rtol=1e-9,
        )
fig, axs = plt.subplots(1, 3, figsize=(6.65, 1.86))
for ax, (year, heading) in zip(
    axs, [(1982, "October 1982"), (1986, "Feb–Mar 1986"), (1991, "May–Jun 1991")]
):
    t = h.loc[str(year)]
    for key, c, ls, label in [
        ("gauge", ink, "-", "USGS"),
        ("base", rust, "--", "Original precipitation"),
        ("scaled", teal, "-", "+15% precipitation"),
    ]:
        ax.plot(t.index, t[key], color=c, ls=ls, label=label, lw=1.6)
    ax.set_xticks(
        t.index[[0, len(t) // 2, -1]],
        t.index[[0, len(t) // 2, -1]].strftime("%b %d"),
        fontsize=7.5,
    )
    ax.grid(axis="y", color=grid)
    ax.set_ylim(bottom=0)
    ax.set_title(heading)
axs[0].set_ylabel("Daily mean (m³/s)")
fig.legend(
    *axs[0].get_legend_handles_labels(),
    ncol=3,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.04),
)
fig.subplots_adjust(wspace=0.34)
save(fig, "discharge")

scores = (
    read(cal + "scores")
    .query("period == 'test' and precip_pct == 115")
    .set_index("case")
)
assert len(scores) == 38
fig, ax = plt.subplots(figsize=(6.35, 1.75))
ax.scatter(
    scores.drop("daily115").outside_t,
    scores.drop("daily115").hits,
    s=20,
    color="#8299AC",
)
ax.axvline(831.208, color=ink, ls="--", lw=1)
ax.text(960, 8.7, "Gauge outside events", fontsize=8, color=ink)
for key, label, c, marker, offset in [
    (unit, "Defaults", blue, "s", (7, 16)),
    (chosen, "Joint fit", teal, "D", (-45, 6)),
    ("q115_d0.01_r0.5_k1_t19", "Event fit", rust, "^", (-52, -2)),
    ("daily115", "Daily", ink, "o", (-35, -4)),
]:
    p = scores.loc[key]
    ax.scatter([p.outside_t], [p.hits], s=53, color=c, marker=marker, zorder=4)
    ax.annotate(
        label,
        (p.outside_t, p.hits),
        xytext=offset,
        textcoords="offset points",
        color=c,
        weight="bold",
        fontsize=8.5,
    )
ax.set_ylim(-0.65, 10)
ax.set_xlim(0, 10800)
ax.set_yticks([0, 2, 4, 6, 8, 10])
ax.set_xticks(np.arange(0, 10001, 2000), [f"{i:,}" for i in range(0, 10001, 2000)])
ax.set_ylabel("Hits out of 17")
ax.set_xlabel("Export outside observed events (t)")
ax.grid(axis="y", color=grid)
save(fig, "tradeoff")

a = read(cal + "annual")
np.testing.assert_allclose(
    a.opening_t + a.hills_t + a.fresh_t, a.export_t + a.closing_t, atol=1e-7
)
t = a.groupby("year").sum()
fig, ax = plt.subplots(figsize=(6.35, 1.83))
x = t.index.to_numpy()
y = t.hill_stock_t.to_numpy()
ax.bar(x, y, color=teal, label="Hillslope origin", width=0.75)
ax.bar(x, t.closing_t - y, bottom=y, color=blue, label="Channel origin", width=0.75)
ax.grid(axis="y", color=grid)
ax.set_xticks(x, x, fontsize=8)
ax.set_ylabel("Year-end stock (t)")
ax.set_yticks([0, 2000, 4000, 6000, 8000], ["0", "2,000", "4,000", "6,000", "8,000"])
ax.legend(ncol=2, loc="upper left", borderaxespad=0)
ax.set_xlim(1979.5, 1992.5)
save(fig, "inventory")
