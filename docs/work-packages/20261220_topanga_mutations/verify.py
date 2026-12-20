"""Independently recount shared dates, printed ties and large flags with DuckDB."""

import sys
from pathlib import Path
import duckdb
import pandas as pd

work = Path(sys.argv[1])
out = Path(__file__).resolve().parent / "tables"
comparisons = pd.read_csv(out / "comparisons.csv").set_index(
    ["version", "metric", "group"]
)
frames = []
con = duckdb.connect()
con.execute("set threads=4")
for k, key, lower in [
    ("q", "runoff_mm", ">=1e-5"),
    ("peak", "peak_mm_h", ">=1e-7"),
    ("sed", "sediment_kg_m", ">0"),
]:
    for label, prior in [
        ("261210", work / "legacy-pairs.parquet"),
        ("Rust", Path("/workdir/topanga-mutations.V7qrD1iL/pairs.parquet")),
    ]:
        for v, path in [("old", prior), ("new", work / "current-pairs.parquet")]:
            con.execute(f"""create or replace temp table {v} as
            with s as (select trial,scenario,hill,year,day,ofe,direction,
                   rust_{k}_base as x, rust_{k}_mut as y from read_parquet('{path}'))
            select *, case when x=y then 'tie'
                when (direction='plus' and y>x) or (direction='minus' and y<x) then 'same'
                else 'inverse' end as sign_class, abs(y/x-1)>0.01 as over_one
            from s where x {lower} and y>0""")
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
