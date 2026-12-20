"""Reconcile historical counts, then compare identical eligible trial dates."""

from pathlib import Path
import pandas as pd

from study import work, pkg, src
from delivery import replace_sediment
from analyze import METRICS, select, limits, counts, save
from incongruence import classify, groups

hist = Path("/workdir/topanga-mutations.V7qrD1iL")
october = Path("/wc1/holdouts/chrqin-mutation-20261010")
august = Path(
    "/workdir/peakflow-topanga-census-evidence/b575fde4a28cf85f1d28e0dfff305472b5419fd9b3639d39dc437600617080de/ledgers"
)
keys = ["trial", "year", "day", "ofe"]
out = pkg / "tables"
out.mkdir(exist_ok=True)


def archive(path):
    d = pd.read_parquet(path / "event-pairs.parquet")
    if path == october:
        sed = pd.read_parquet(path / "sediment-pairs.parquet")
        d = d.merge(sed, validate="one_to_one")
        assert len(d) == len(sed) == 225658
    for suffix, old in [("base", "baseline"), ("mut", "mutant")]:
        for metric, label in [
            ("q", "runoff_post_m"),
            ("peak", "peak_m_s"),
            ("ret", "surdra_realized_m"),
        ]:
            d[f"forest_{metric}_{suffix}"] = d[f"{label}_{old}"].where(
                d[f"{old}_event_present"]
            )
        if path == october:
            d[f"forest_sed_{suffix}"] = d[f"sediment_kg_m_{old}"]
    return d.rename(columns={"trial_id": "trial", "hillslope_id": "hill"})


def labeled(p, model, k):
    f = select(p, model, k).set_index(keys, verify_integrity=True)
    f["label"] = classify(f)
    f["bad"] = f.label.ge(0)
    f["two"] = ~f.ratio.between(0.5, 2)
    f["five"] = ~f.ratio.between(0.2, 5)
    return f


def stats(f):
    n = len(f)
    ties = f.label.eq(0).sum()
    same = f.label.gt(0).sum()
    change = (f.loc[f.bad, "ratio"] - 1).abs() * 100
    return dict(
        eligible=n,
        incongruent=same + ties,
        percent=100 * f.bad.mean(),
        ties=ties,
        same_direction=same,
        inverse=n - ties - same,
        non_tie_percent=100 * same / (n - ties) if n > ties else None,
        beyond_2x=f.two.sum(),
        beyond_5x=f.five.sum(),
        incongruent_beyond_2x=(f.bad & f.two).sum(),
        median_abs_pct_incongruent=change.median(),
        p95_abs_pct_incongruent=change.quantile(0.95),
    )


def matched(f):
    m = f.loc[f.new.notna()]
    a, b = m.bad, m.new.ge(0)
    return dict(
        common=len(m),
        prior_common_2x=m.two.sum(),
        current_common_2x=m.new_two.sum(),
        prior_common_5x=m.five.sum(),
        current_common_5x=m.new_five.sum(),
        prior_common_flagged_2x=(m.two & a).sum(),
        current_common_flagged_2x=(m.new_two & b).sum(),
        prior_flags=a.sum(),
        current_flags=b.sum(),
        became_inverse=(a & ~b).sum(),
        became_incongruent=(~a & b).sum(),
        prior_common_pct=a.mean() * 100,
        current_common_pct=b.mean() * 100,
        delta_pp=(b.mean() - a.mean()) * 100,
    )


def load_replays():
    current = pd.read_parquet(work / "current-pairs.parquet")
    past = pd.read_parquet(hist / "pairs.parquet")
    data = {
        "260430": (pd.read_parquet(hist / "dac3c950/pairs.parquet"), "forest"),
        "August": (archive(august), "forest"),
        "261010": (archive(october), "forest"),
        "Pre-port": (pd.read_parquet(hist / "b96bfced2/pairs.parquet"), "forest"),
        "Forest": (past, "forest"),
        "Rust": (past, "rust"),
        "261220": (current, "rust"),
    }
    if (work / "legacy-pairs.parquet").exists():
        data["261210"] = (pd.read_parquet(work / "legacy-pairs.parquet"), "rust")
    data = {
        v: (replace_sediment(p, m, v) if v != "August" else p, m)
        for v, (p, m) in data.items()
    }
    return data


def main():
    data = load_replays()
    current = data["261220"][0]
    rows, detail, plot, largest = [], [], [], []
    for k, (metric, scale, _) in METRICS.items():
        print(k, flush=True)
        new = labeled(current, "rust", k)
        plot.append(dict(metric=metric, **counts(new, limits(new, k))))
        for group, name, x in groups(new, k):
            detail.append(dict(metric=metric, group=group, stratum=name, **stats(x)))
        for version, (p, model) in data.items():
            if f"{model}_{k}_base" not in p:
                continue
            print(version, flush=True)
            f = labeled(p, model, k)
            shared = new.reindex(f.index)
            f["new"] = shared.label
            f["new_two"] = shared.two.eq(True)
            f["new_five"] = shared.five.eq(True)
            if version in ["Rust", "261210", "261010"]:
                diff = (new.y - new.x).reindex(f.index) - (f.y - f.x)
                frame = f.loc[
                    diff.abs().nlargest(5).index, ["scenario", "hill", "x", "y"]
                ].copy()
                frame["new_x"], frame["new_y"] = new.x, new.y
                frame["response_difference"] = diff
                largest.append(
                    frame.assign(version=version, metric=metric).reset_index()
                )
            f = f.reset_index(drop=True)
            for name, x in [
                ("all", f),
                *f.groupby("family"),
                *f.groupby("scenario"),
                *f.groupby(["scenario", "family"]),
            ]:
                rows.append(
                    dict(
                        version=version,
                        metric=metric,
                        group="-".join(name) if isinstance(name, tuple) else name,
                        **stats(x),
                        **matched(x),
                    )
                )
    key = ["version", "metric", "group"]
    baseline = pd.read_csv(src / "historical-sensitivity.csv").set_index(key)
    baseline = baseline[baseline.index.get_level_values("metric") != "sediment_kg_m"]
    check = ["eligible", "incongruent", "ties", "beyond_2x", "beyond_5x"]
    table = pd.DataFrame(rows).set_index(key)
    pd.testing.assert_frame_equal(baseline[check], table.loc[baseline.index, check])
    save(out, "comparisons", rows)
    save(out, "strata", detail)
    save(out, "figure-counts", plot)
    save(out, "largest", pd.concat(largest))
    print(table.xs("all", level="group").round(4).to_string())


if __name__ == "__main__":
    main()
