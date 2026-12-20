"""Independently recount shared dates, exact ties and large flags with DuckDB."""

import sys
from hashlib import sha256
from pathlib import Path
import duckdb
import pandas as pd

work = Path(sys.argv[1])
out = Path(__file__).resolve().parent / "tables"
comparisons = pd.read_csv(out / "comparisons.csv").set_index(
    ["version", "metric", "group"]
)
weights = pd.read_csv(
    out / "weighted.csv", dtype={"cohort": str, "version": str}
).set_index(["metric", "cohort", "version", "group"])
# Each nonzero unexpected change belongs to exactly one size category.
parts = weights[
    [
        "below_both_contribution_pct",
        "absolute_only_contribution_pct",
        "percent_only_contribution_pct",
        "review_contribution_pct",
    ]
]
assert (
    parts.loc[weights.incongruent_abs_change.gt(0)].sum(axis=1) - 100
).abs().max() < 1e-7
frames = []
con = duckdb.connect()
con.execute("set threads=4")
for k, key, lower in [
    ("q", "runoff_mm", ">=1e-5"),
    ("peak", "peak_mm_h", ">=1e-7"),
    ("sed", "sediment_kg_m", ">0"),
]:
    prior_files = {
        "261210": work / "legacy-pairs.parquet",
        "Rust": Path("/workdir/topanga-mutations.V7qrD1iL/pairs.parquet"),
    }
    if k == "sed":
        for version in ["261210", "261010", "Forest", "Pre-port", "260430"]:
            prior_files[version] = work / f"{version}-delivery.parquet"
    for label, prior in prior_files.items():
        for v, path in [("old", prior), ("new", work / "current-pairs.parquet")]:
            col = f"rust_{k}"
            if k == "sed":
                col = "rust_raw"
                if v == "old" and label != "Rust":
                    col = "raw"
            con.execute(f"""create or replace temp table {v} as
            with s as (select trial,scenario,hill,year,day,ofe,direction,family,
                   {col}_base as x, {col}_mut as y from read_parquet('{path}'))
            select *, case when x=y then 'tie'
                when (direction='plus' and y>x) or (direction='minus' and y<x) then 'same'
                else 'inverse' end as sign_class, abs(y/x-1)>0.01 as over_one
            from s where x {lower} and y>0""")
        if label == "261210":
            # Independently recompute magnitude shares and means on the inner join.
            scale = {"q": 1000, "peak": 3600000, "sed": 1}[k]
            floor = 0.2 if k == "sed" else 0.1
            for table, other, version in [
                ("old", "new", "261210"),
                ("new", "old", "261220"),
            ]:
                totals = con.sql(f"""
                   with moves as (
                     select a.scenario || '-' || a.family as stratum, a.x,
                            (a.y-a.x) * if(a.direction='plus',1,-1) as signed_change
                     from {table} a inner join {other} b using(trial,scenario,hill,year,day,ofe,direction)
                   )
                   select coalesce(stratum,'all'), count(*),sum(abs(signed_change)),
                          sum(greatest(signed_change,0)),
                          sum(if(signed_change*{scale}>={floor} and signed_change<0.05*x,signed_change,0)),
                          count(*) filter(where signed_change*{scale}>={floor} and signed_change<0.05*x)
                   from moves group by grouping sets ((stratum),())
                """).fetchall()
                for group, n, total, adverse, absolute_only, n_abs in totals:
                    row = weights.loc[key, "261210", version, group]
                    assert row.eligible == n
                    if k == "peak" and version == "261220" and group == "all":
                        assert n_abs == 3501
                    assert (
                        abs(
                            row.absolute_only_contribution_pct
                            - 100 * absolute_only / adverse
                        )
                        < 1e-8
                    )
                    assert abs(row.weighted_pct - 100 * adverse / total) < 1e-8
                    assert (
                        abs(row.mean_incongruent_per_pair - scale * adverse / n) < 1e-11
                    )
        q = (
            con.sql("""select a.sign_class as previous_class,b.sign_class as current_class,count(*) as pairs,
                  count(*) filter(where a.over_one) as prior_over_one_pct,
                  count(*) filter(where b.over_one) as current_over_one_pct
                  from old a full join new b using(trial,scenario,hill,year,day,ofe,direction)
                  group by all order by 1,2""")
            .df()
            .fillna("ineligible")
        )
        frames.append(q.assign(version=label, metric=key))
        a, b = q.previous_class, q.current_class

        def total(mask):
            return q.loc[mask, "pairs"].sum()

        common = (a != "ineligible") & (b != "ineligible")
        prev = comparisons.loc[label, key, "all"]
        cur = comparisons.loc["261220", key, "all"]
        assert total(common) == prev.common
        for entry, c in [(prev, a), (cur, b)]:
            assert total(c != "ineligible") == entry.eligible
            assert total(c == "tie") == entry.ties
            assert total(c == "same") == entry.same_direction
        assert (
            total(common & (a == "inverse") & (b != "inverse"))
            == prev.became_incongruent
        )
        assert (
            total(common & (a != "inverse") & (b == "inverse")) == prev.became_inverse
        )
        print(
            label,
            key,
            "shared flags >1%",
            q.loc[common & (a == "same"), "prior_over_one_pct"].sum(),
            q.loc[common & (b == "same"), "current_over_one_pct"].sum(),
            "shared ties",
            total(common & (a == "tie")),
            total(common & (b == "tie")),
        )
pd.concat(frames).to_csv(out / "transitions.csv", index=False)

# Reconcile the practical screen against daily release output independently of labels.
events = pd.read_csv(out / "review-events.csv")
w = pd.read_csv(out / "windows.csv")
joined = events.merge(w, on=["trial", "date", "metric"], validate="one_to_one")
assert len(joined) == len(w) == len(events)
retained = joined[joined.both_pass]
assert len(retained.drop_duplicates(["trial", "date"])) == 86
assert len(retained) == 103
assert ((retained.mutated > retained.control) == (retained.direction == "plus")).all()
assert (
    (retained.window_mutated > retained.window_control)
    == (retained.direction == "plus")
).all()
cols = [
    "date",
    "scenario",
    "hill",
    "family",
    "direction",
    "metric",
    "control",
    "mutated",
    "window_control",
    "window_mutated",
    "window_pct",
    "has_return",
    "trial",
]
retained.sort_values(["date", "hill", "metric"])[cols].to_csv(
    out / "persistent-events.csv", index=False, float_format="%.12g"
)
counts = pd.read_csv(out / "flag-breakdown.csv")
assert (
    counts[["tie", "below_both", "percent_only", "absolute_only", "review"]]
    .sum(axis=1)
    .eq(counts["flags"])
    .all()
)
assert counts[counts.group == "all"].review.sum() == len(w)
for metric, expected in [("runoff_mm", 21), ("peak_mm_h", 71), ("sediment_kg_m", 11)]:
    group = retained[retained.metric == metric]
    assert len(group) == expected
    floor = 0.2 if metric == "sediment_kg_m" else 0.1
    for prefix in ["", "window_"]:
        x, y = group[prefix + "control"], group[prefix + "mutated"]
        assert ((y - x).abs() >= floor - 1e-10).all() and (
            (y / x - 1).abs() >= 0.05 - 1e-10
        ).all()

raw = pd.read_parquet(work / "erosion-pairs.parquet")
assert len(raw) == comparisons.loc["261220", "sediment_kg_m", "all"].eligible
assert (
    raw.incongruent.sum()
    == comparisons.loc["261220", "sediment_kg_m", "all"].incongruent
)
assert (raw.control_kg_m.gt(0) & raw.mutated_kg_m.gt(0)).all()
assert not raw.duplicated(["trial", "year", "day", "ofe"]).any()
m = pd.read_csv(out / "magnitude.csv")
for item in m[m.screen == "review"].itertuples():
    weighted = weights.loc[item.metric, item.cohort, item.version, "all"]
    assert weighted.review_count == item.flagged
    assert weighted.eligible == item.eligible
    assert weighted.flagged == item.flags
for label in ("261220", "261210", "Rust"):
    s = m[
        (m.metric == "sediment_kg_m")
        & (m.cohort == "all")
        & (m.version == label)
        & (m.screen == "review")
    ].iloc[0]
    assert s.eligible == comparisons.loc[label, "sediment_kg_m", "all"].eligible
    assert s["flags"] == comparisons.loc[label, "sediment_kg_m", "all"].incongruent
assert joined.daily_pass.all()
candidate = (
    raw.incongruent
    & (raw.mutated_kg_m.sub(raw.control_kg_m).abs() >= 0.2)
    & ((raw.ratio - 1).abs() >= 0.05)
)
key = ["trial", "year", "day", "ofe"]
assert (
    pd.MultiIndex.from_frame(raw.loc[candidate, key])
    .sort_values()
    .equals(
        pd.MultiIndex.from_frame(
            events.loc[events.metric == "sediment_kg_m", key]
        ).sort_values()
    )
)
# Every file logged here was written only after seven archived outputs matched.
index = (work / "native.sha256").read_text().splitlines()
assert len(index) == 5 * 1368
paths = set()
for line in index:
    digest, name = line.split("  ")
    assert sha256((work / "recorders" / name).read_bytes()).hexdigest() == digest
    paths.add(name)
assert len(paths) == len(index)

csv_pairs = pd.read_csv(work / "erosion-pairs.csv.gz", float_precision="round_trip")
pd.testing.assert_frame_equal(raw, csv_pairs, check_exact=True)
observations = pd.read_parquet(work / "current-pairs.parquet")
positive = (observations.rust_raw_base > 0) & (observations.rust_raw_mut > 0)
for col, source in [
    ("control_kg_m", "rust_raw_base"),
    ("mutated_kg_m", "rust_raw_mut"),
]:
    pd.testing.assert_series_equal(
        raw[col],
        observations.loc[positive, source].reset_index(drop=True),
        check_names=False,
        check_exact=True,
    )
