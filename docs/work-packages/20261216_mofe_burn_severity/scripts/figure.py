"""Generate the paired study figure from the analysis tables."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ART = Path(__file__).resolve().parents[1] / "artifacts"
errors = pd.read_csv(ART / "paired_errors.csv")
whole = errors[errors.method == "whole_model"].sort_values("gain_pp", ascending=False)
source = errors[errors.method == "source_classified"].set_index("watershed").loc[whole.watershed]
y = np.arange(len(whole))
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8), sharey=True)
for ax, frame, title in zip(axes, [whole, source], ["Whole modeled hillslopes", "Shared, source-classified area"]):
    ax.hlines(y, frame.single, frame.multiple, color="#9ca6ae", lw=2)
    ax.scatter(frame.single, y, marker="o", facecolors="white", edgecolors="#4f5660",
               s=62, lw=1.7, label="Single OFE", zorder=3)
    ax.scatter(frame.multiple, y, marker="D", color="#006c79", s=38, label="Multiple OFEs", zorder=4)
    ax.set_title(title, fontsize=12)
    ax.set_xlabel("Distribution error (percentage points)")
    ax.set_xlim(left=0)
    ax.grid(axis="x", alpha=.2)
    ax.spines[["right","top","left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
for ax in axes:
    ax.set_xlim(0, max(whole.single.max(), source.single.max(), whole.multiple.max(), source.multiple.max())*1.07)
axes[0].set_yticks(y, whole.watershed)
axes[0].invert_yaxis()
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, .08, 1, 1))
fig.savefig(ART / "paired_errors.png", dpi=175)
plt.close(fig)
