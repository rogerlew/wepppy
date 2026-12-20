"""Render the three original plots with fresh 261220 eligible pairs."""

import pandas as pd
from study import work, pkg, sha
from delivery import replace_sediment
from analyze import METRICS, limits, select

assert (
    sha((work / "renderer.py").read_bytes())
    == "13a21c35db175cddfe25dffd44cbc62e7ba9974f0b54e5e5a0dbff699993c3d9"
)
import sys

sys.path.insert(0, str(work))
from renderer import draw

p = replace_sediment(pd.read_parquet(work / "current-pairs.parquet"), "rust", "261220")
audit = pd.read_csv(pkg / "tables/figure-counts.csv").set_index("metric")
dest = pkg / "figures"
dest.mkdir(exist_ok=True)
for i, (k, label, unit, name) in enumerate(
    [
        ("q", "runoff", "mm", "runoff"),
        ("sed", "sediment delivery", "kg/m", "erosion"),
        ("peak", "peak flow", "mm/h", "peakflow"),
    ],
    1,
):
    f = select(p, "rust", k)
    stats = audit.loc[METRICS[k][0]].to_dict()
    print(
        name,
        draw(
            f,
            i,
            label,
            unit,
            limits(f, k),
            dest,
            dict(all=stats, outside_axis_limits=stats["outside_axis_limits"]),
        ),
    )
    (dest / f"mutation-{i}.png").replace(dest / f"{name}.png")
