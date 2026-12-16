"""Draw the six figures from the retained tables. Run next to main.tex."""

from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ink, teal, ochre, blue = "#173447", "#006F66", "#A94813", "#3566A0"
mpl.rcParams.update(
    {
        "pdf.fonttype": 42,
        "font.size": 10,
        "text.color": ink,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#92A8AE",
        "axes.labelcolor": ink,
        "axes.axisbelow": True,
        "axes.titleweight": "bold",
        "axes.titlesize": 11,
        "axes.titlecolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "ytick.major.size": 0,
        "legend.frameon": False,
        "legend.fontsize": 10,
        "legend.handlelength": 2,
        "hatch.linewidth": 0.55,
    }
)
Path("figures").mkdir(exist_ok=True)
hills = pd.read_csv("hillslope.csv")
six = hills[hills.duration_h == 6].iloc[:6]
steps = pd.read_csv("channel.csv").query("duration_h == 6")
x = six.hour.to_numpy()


def finish(name):
    for ax in plt.gcf().axes:
        ax.grid(axis="y", color="#DDE6E9", lw=0.75)
    plt.savefig(f"figures/{name}.pdf", metadata={"CreationDate": None})
    plt.close()


def key(fig, ax, columns):
    fig.legend(
        *ax.get_legend_handles_labels(),
        loc="upper center",
        ncol=columns,
        bbox_to_anchor=(0.53, 1.02),
        columnspacing=1.5,
        handletextpad=0.55,
    )


fig, axes = plt.subplots(1, 3, sharey=True, figsize=(7.1, 2.08))
fig.subplots_adjust(left=0.10, right=0.985, top=0.83, bottom=0.26, wspace=0.11)
for ax, (duration, hill) in zip(axes, hills.groupby("duration_h"), strict=True):
    depth = hill.direct_mm + hill.return_mm
    ax.stairs(depth, np.arange(25), fill=True, color=teal, alpha=0.16)
    ax.stairs(depth, np.arange(25), color=teal, lw=2)
    ax.set(xlim=(0, 12), xticks=[0, 3, 6, 9, 12], ylim=(0, 72), yticks=[0, 20, 40, 60])
    ax.set_title(f"{duration:g} h storm", loc="left")
    ax.text(
        0.96,
        0.81,
        f"Peak {depth.max():.1f}",
        transform=ax.transAxes,
        ha="right",
        color=teal,
        weight="bold",
    )
axes[0].set_ylabel("Runoff (mm/h)")
fig.text(0.54, 0.014, "Hours from storm start", ha="center")
finish("storms")

fig, ax = plt.subplots(figsize=(7.1, 2.55))
fig.subplots_adjust(left=0.104, right=0.985, top=0.81, bottom=0.21)
ax.bar(x, six.direct_mm, 0.62, color=ink, label="Direct runoff")
ax.bar(x, six.return_mm, 0.62, bottom=six.direct_mm, color=teal, label="Surface return")
ax.plot(x, six.liquid_mm, "o--", color=ochre, lw=2, ms=6, label="Net rain")
ax.set(xticks=x, xlabel="Hour of the storm", ylabel="Depth per hour (mm)", ylim=(0, 30))
key(fig, ax, 3)
finish("balance")

profiles = pd.read_csv("profiles.csv").set_index("id")
fig, ax = plt.subplots(figsize=(7.1, 2.46))
fig.subplots_adjust(left=0.107, right=0.99, top=0.82, bottom=0.145)
for i, (column, name, color) in enumerate(
    [
        ("oct10", "October 261010", blue),
        ("day", "Timed water, daily erosion", ochre),
        ("byhour", "Hourly erosion", teal),
    ]
):
    a = profiles[column]
    pts = ax.bar(
        np.arange(3) + 0.26 * (i - 1),
        [a.mean(), a[4], a[44]],
        width=0.245,
        color=color,
        hatch=["///", "", ".."][i],
        edgecolor="white",
        label=name,
    )
    ax.bar_label(pts, fmt=lambda v: f"{v:,.0f}", fontsize=9, padding=2)
ax.set(
    xticks=[0, 1, 2],
    xticklabels=["Mean of 60 profiles", "H4 · clay loam", "H44 · sandy loam"],
    ylim=(0, 16500),
    yticks=[0, 5000, 10000, 15000],
    ylabel="Delivery (kg/m)",
)
key(fig, ax, 3)
finish("profiles")

fig, ax = plt.subplots(figsize=(7.1, 2.48))
fig.subplots_adjust(left=0.10, right=0.99, top=0.82, bottom=0.214)
for col, dx, color, name in [
    ("hbp_m3", -0.18, blue, "Surface water volume"),
    ("hbp_kg", 0.18, ochre, "Sediment mass"),
]:
    a = six[col]
    bars = ax.bar(x + dx, 100 * a / a.sum(), 0.34, color=color, label=name)
    ax.bar_label(bars, fmt="%.1f", fontsize=9, padding=2)
ax.set(xticks=x, xlabel="Hour of the storm", ylabel="Share of event (%)", ylim=(0, 49))
key(fig, ax, 2)
finish("pass")

fig, (a, b) = plt.subplots(
    2, 1, figsize=(7.1, 3.04), sharex=True, height_ratios=(0.67, 1)
)
fig.subplots_adjust(left=0.112, right=0.984, top=0.945, bottom=0.175, hspace=0.52)
edges = np.r_[0, steps.end_s / 3600]
a.stairs(steps.q_m3_s, edges, lw=1.9, color=ink, baseline=None)
a.set(ylabel="Flow (m³/s)", ylim=(0, 0.72), yticks=[0, 0.3, 0.6])
a.text(0.985, 0.72, "Same flow in both runs", ha="right", transform=a.transAxes)
a.tick_params(axis="x", bottom=False)
b.stairs(
    steps.export_kg,
    edges,
    lw=2.15,
    color=teal,
    baseline=None,
    label="Hourly sediment shares",
)
b.stairs(
    steps.water_weighted_kg,
    edges,
    lw=1.85,
    color=ochre,
    ls="--",
    baseline=None,
    label="Hourly water shares",
)
b.set(
    xlim=(0, 7),
    xticks=np.arange(8),
    xlabel="Hours from storm start",
    ylabel="kg per 10 min",
    yticks=[0, 300, 600],
    ylim=(0, 735),
)
b.legend(loc="lower center", bbox_to_anchor=(0.5, 0.955), ncol=2, borderaxespad=0)
finish("channel")

flow = pd.read_csv("outlet_flow.csv")
hours = flow.end_s / 3600
fig, axes = plt.subplots(1, 2, figsize=(7.1, 3.58))
fig.subplots_adjust(left=0.095, right=0.977, bottom=0.16, top=0.765, wspace=0.26)
for ax, name, title, limit, ticks in [
    (axes[0], "daily", "A   Full model runs", 1.7, [0, 0.5, 1, 1.5]),
    (
        axes[1],
        "matched",
        "B   Same hillslope peak and volume",
        0.88,
        [0, 0.2, 0.4, 0.6, 0.8],
    ),
]:
    ax.plot(hours, flow[name], ls="--", lw=2.0, color=ochre, label="Double exponential")
    ax.plot(hours, flow.hourly, lw=2, color=teal, label="Hourly volumes")
    ax.set(xlim=(0, 7), ylim=(0, limit), xticks=range(8), yticks=ticks)
    ax.set_title(title, loc="left", fontsize=10.3, pad=9)
    for series, color in [(name, ochre), ("hourly", teal)]:
        i = flow[series].idxmax()
        t, peak = hours[i], flow[series][i]
        ax.scatter(t, peak, s=25, zorder=4, color=color)
        if series == "hourly":
            xytext = (0.85, peak + limit * 0.12)
        else:
            xytext = (t + 1.42, peak + limit * 0.015)
        ax.annotate(
            f"{peak:.3f}",
            (t, peak),
            xytext=xytext,
            color=color,
            weight="bold",
            ha="center",
            va="center",
            arrowprops={"arrowstyle": "-", "lw": 0.85, "color": color},
        )
axes[0].set_ylabel("Outlet discharge (m³/s)")
fig.text(0.53, 0.014, "Hours from storm start", ha="center")
key(fig, axes[0], 2)
finish("outlet")
