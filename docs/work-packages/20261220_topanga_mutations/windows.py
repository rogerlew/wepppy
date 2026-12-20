"""Check review flags in adjacent daily release outputs, including genuine zero days."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import subprocess
import pandas as pd
from study import pkg, work, versions, ENV, sha

out = pkg / "tables"
events = pd.read_csv(out / "review-events.csv", parse_dates=["date"])
dates = pd.date_range("1980-01-01", "2024-12-31")
requests = {}
for r in events.itertuples():
    for case in ["baseline", r.family + "-" + r.direction]:
        root = work / "cases" / r.scenario / f"h{r.hill}" / case
        requests.setdefault(root, set()).add(dates.get_loc(r.date))


def collect(root):
    result = subprocess.check_output(
        [versions["261220"], "run", "study.toml"], cwd=root / "runs", env=ENV
    )
    assert sha(result) == (root / "daily.sha256").read_text()
    indices = sorted({i + offset for i in requests[root] for offset in [-1, 0, 1]})
    df = pd.read_csv(
        BytesIO(result),
        usecols=[
            "simulation_year",
            "julian_day",
            "runoff_mm",
            "peak_mm_h",
            "sed_leave_kg_m",
        ],
    )
    sub = df.loc[indices]
    assert (
        (dates[indices].year == sub.simulation_year + 1979)
        & (dates[indices].dayofyear == sub.julian_day)
    ).all()
    return sub


with ThreadPoolExecutor(12) as pool:
    daily = dict(zip(requests, pool.map(collect, requests)))
rows = []
for r in events.itertuples():
    i = dates.get_loc(r.date)
    root = work / "cases" / r.scenario / f"h{r.hill}"
    field = "sed_leave_kg_m" if r.metric == "sediment_kg_m" else r.metric
    agg = "max" if field == "peak_mm_h" else "sum"
    sign = 1 if r.direction == "plus" else -1

    def check(a, b):
        return sign * (b - a) >= max(
            0.05 * a, 0.2 if field == "sed_leave_kg_m" else 0.1
        )

    x, y = [
        daily[root / case].loc[i - 1 : i + 1, field]
        for case in ["baseline", r.family + "-" + r.direction]
    ]
    a, b = x.agg(agg), y.agg(agg)
    rows.append(
        dict(
            trial=r.trial,
            date=r.date,
            metric=r.metric,
            control=x[i],
            mutated=y[i],
            prior_control=x[i - 1],
            prior_mutated=y[i - 1],
            next_control=x[i + 1],
            next_mutated=y[i + 1],
            window_control=a,
            window_mutated=b,
            window_pct=100 * (b / a - 1),
            daily_pass=check(x[i], y[i]),
            window_pass=check(a, b),
            both_pass=check(x[i], y[i]) and check(a, b),
        )
    )
df = pd.DataFrame(rows)
print(
    len(daily), df.groupby("metric")[["daily_pass", "window_pass", "both_pass"]].sum()
)
df.to_csv(out / "windows.csv", index=False, float_format="%.12g")
