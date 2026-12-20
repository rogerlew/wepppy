"""Measure the magnitude of same-direction changes on each common set of dates."""

import numpy as np
import pandas as pd
from compare import METRICS, labeled, load_replays, out, save


def summarize(f):
    absolute = f.delta.abs()
    unexpected = absolute.where(f.label.gt(0), 0)
    nonzero = unexpected[unexpected.gt(0)]
    total = absolute.sum()
    amount = unexpected.sum()
    top = unexpected.nlargest(10).sum()
    return dict(
        eligible=len(f),
        flagged=f.bad.sum(),
        ties=f.label.eq(0).sum(),
        flag_pct=f.bad.mean() * 100,
        total_abs_change=total,
        incongruent_abs_change=amount,
        weighted_pct=100 * amount / total if total else None,
        mean_abs_change=total / len(f),
        mean_incongruent_per_pair=amount / len(f),
        median_nonzero_incongruent=nonzero.median(),
        p95_nonzero_incongruent=nonzero.quantile(0.95),
        top10_contribution_pct=100 * top / amount if amount else None,
        below_both_contribution_pct=100
        * unexpected[~f.absolute_ok & ~f.percent_ok].sum()
        / amount
        if amount
        else None,
        absolute_only_contribution_pct=100
        * unexpected[f.absolute_ok & ~f.percent_ok].sum()
        / amount
        if amount
        else None,
        percent_only_contribution_pct=100
        * unexpected[~f.absolute_ok & f.percent_ok].sum()
        / amount
        if amount
        else None,
        review_contribution_pct=100 * unexpected[f.review].sum() / amount
        if amount
        else None,
        review_count=f.review.sum(),
    )


def main():
    data = load_replays()
    stats = []
    extremes = []
    for key, (metric, _, _) in METRICS.items():
        frames = {}
        for name, (ledger, model) in data.items():
            if f"{model}_{key}_base" not in ledger:
                continue
            f = labeled(ledger, model, key)
            f["delta"] = f.y - f.x
            size = f.delta.abs()
            f["absolute_ok"] = size.ge(0.2 if key == "sed" else 0.1)
            f["percent_ok"] = (100 * size / f.x).ge(5)
            f["review"] = f.label.gt(0) & f.absolute_ok & f.percent_ok
            frames[name] = f
        current = frames["261220"]
        for name, frame in frames.items():
            selections = [("all", name, frame)]
            if name != "261220":
                shared = frame.index.intersection(current.index, sort=False)
                selections.extend(
                    [
                        (name, name, frame.loc[shared]),
                        (name, "261220", current.loc[shared]),
                    ]
                )
            for cohort, version, d in selections:
                meta = dict(metric=metric, cohort=cohort, version=version)
                if cohort == "261210" or (cohort == "all" and version == "261220"):
                    ranked = d.loc[d.label.gt(0)].sort_values(
                        "delta", ascending=False, key=abs
                    )
                    top = ranked.head(10).reset_index()
                    top["rank"] = np.arange(1, len(top) + 1)
                    top["contribution_pct"] = (
                        100 * top.delta.abs() / ranked.delta.abs().sum()
                    )
                    extremes.append(top.assign(**meta))
                d = d.reset_index(drop=True)
                subgroups = [("all", d)]
                if cohort in ["all", "261210"] and version in ["261210", "261220"]:
                    subgroups.extend(d.groupby(["scenario", "family"]))
                    subgroups.extend(d.groupby("family"))
                for group, subset in subgroups:
                    label = group if isinstance(group, str) else "-".join(group)
                    stats.append(dict(**meta, group=label, **summarize(subset)))
        print(metric, flush=True)
    save(out, "weighted", stats)
    save(out, "largest-incongruent", pd.concat(extremes, ignore_index=True))


if __name__ == "__main__":
    main()
