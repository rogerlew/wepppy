"""Screen by effect size while retaining the original binary direction labels."""

from pathlib import Path
import numpy as np
import pandas as pd
from study import work, pkg
from analyze import select, METRICS, save
from incongruence import classify

out = pkg / "tables"
hist = Path("/workdir/topanga-mutations.V7qrD1iL/pairs.parquet")
sources = {
    "261220": pd.read_parquet(work / "current-pairs.parquet"),
    "261210": pd.read_parquet(work / "legacy-pairs.parquet"),
    "Rust": pd.read_parquet(hist),
}
keys = ["trial", "year", "day", "ofe"]
levels = {"loose": (1, 0.01, 0.1), "review": (5, 0.1, 0.2), "strict": (10, 1.0, 1.0)}
rows = []
examples = []
breakdown = []
for k, (metric, scale, _) in METRICS.items():
    frames = {}
    for v, ledger in sources.items():
        part = select(ledger, "rust", k)
        frames[v] = part
        if k == "sed" and v == "261220":
            frames["261220-raw"] = part.assign(
                x=ledger.rust_raw_base, y=ledger.rust_raw_mut
            )
    for v, f in frames.items():
        f["delta"] = f.y - f.x
        f["flag"] = classify(f) >= 0
        f["tie"] = f.delta == 0
        f["pct"] = 100 * f.delta / f.x
        f["date"] = pd.to_datetime(
            f.year.astype(str) + f.day.astype(str).str.zfill(3), format="%Y%j"
        )
        for level, (pct, water, sed) in levels.items():
            absolute = sed if k == "sed" else water
            # Compare integer tenths for the EBE display grid, including exact boundaries.
            if k == "sed" and v != "261220-raw":
                x, y = (np.rint(s * 10).astype(int) for s in (f.x, f.y))
                abs_ok = (y - x).abs() >= round(10 * absolute)
                pct_ok = 100 * (y - x).abs() >= pct * x
            else:
                abs_ok = f.delta.abs() >= absolute
                pct_ok = f.pct.abs() >= pct
            f[level] = abs_ok & pct_ok
            if level == "review":
                f["size"] = np.select(
                    [f.tie, ~abs_ok & ~pct_ok, ~abs_ok, ~pct_ok],
                    ["tie", "below_both", "percent_only", "absolute_only"],
                    default="review",
                )
        frames[v] = f.set_index(keys, verify_integrity=True)
    for v, f in frames.items():
        cohorts = [("all", v, f)]
        if v in ["261210", "Rust"]:
            other = frames["261220"]
            shared = f.index.intersection(other.index, sort=False)
            cohorts.extend(
                [(v, v, f.reindex(shared)), (v, "261220", other.reindex(shared))]
            )
        for cohort, model, d in cohorts:
            for level, (pct, water, sed) in levels.items():
                a = d[level]
                b = a & d.flag
                rows.append(
                    dict(
                        metric=metric,
                        cohort=cohort,
                        version=model,
                        screen=level,
                        min_percent=pct,
                        min_absolute=sed if k == "sed" else water,
                        eligible=len(d),
                        flags=d.flag.sum(),
                        qualifying=a.sum(),
                        flagged=b.sum(),
                        flagged_per_10000=1e4 * b.mean(),
                        hills=d.loc[b, "hill"].nunique(),
                        dates=d.loc[b, "date"].nunique(),
                    )
                )
        if v == "261220":
            for name, d in [("all", f), *f.groupby(["scenario", "family"])]:
                q = d[d.flag]
                r = q[q.review]
                breakdown.append(
                    dict(
                        metric=metric,
                        group="-".join(name) if isinstance(name, tuple) else name,
                        eligible=len(d),
                        flags=len(q),
                        **{
                            s: (q["size"] == s).sum()
                            for s in [
                                "tie",
                                "below_both",
                                "percent_only",
                                "absolute_only",
                                "review",
                            ]
                        },
                        strict=q.strict.sum(),
                        dates=r.date.nunique(),
                        hills=r.hill.nunique(),
                        return_present=r.has_return.sum(),
                    )
                )
            ex = f.loc[f.flag & f.review].reset_index()
            ex = ex.sort_values("delta", key=abs, ascending=False)
            examples.append(ex.assign(metric=metric))
save(out, "magnitude", rows)
save(out, "flag-breakdown", breakdown)
save(out, "review-events", pd.concat(examples))
