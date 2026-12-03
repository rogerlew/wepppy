"""Audit daily upstream runon for the one perennial channel of the Palouse trial."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import tempfile

import numpy as np
import pyarrow.parquet as pq
from wepppyo3 import wepp_interchange


def review(output, *, historical):
    """Compare volumes in cubic meters using the dates in independently decoded shards."""
    shards = sorted(output.glob("H*.hbp"))
    if len(shards) != 3:
        raise ValueError(f"Expected three hillslope shards in {output}")
    with tempfile.TemporaryDirectory() as tmp:
        parquet = Path(tmp) / "H.pass.parquet"
        wepp_interchange.hillslope_pass_files_to_parquet(
            [str(path) for path in shards], str(parquet), 1, 0, pass_family="hbp"
        )
        rows = pq.read_table(parquet).to_pandas()
    padding = rows.month == 13
    if padding.any() and not historical:
        raise ValueError("New Gregorian export contains storage padding")
    physical = rows.loc[~padding]
    start, end = date(2008, 1, 1), date(2013, 12, 31)
    dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    keys = [(d.year, d.timetuple().tm_yday) for d in dates]
    if set(physical.wepp_id) != {1, 2, 3}:
        raise ValueError("Expected unique hillslope IDs 1, 2 and 3")
    for hill, frame in physical.groupby("wepp_id"):
        calendar_days = [date(*map(int, k)) for k in zip(frame.year, frame.month, frame.day_of_month)]
        if calendar_days != dates or frame.sim_day_index.tolist() != list(range(1, len(dates) + 1)):
            raise ValueError(f"Unexpected hillslope calendar for H{hill}")
    flows = ["runvol", "sbrunv", "drrunv", "gwbfv"]
    if not np.isfinite(physical[flows].to_numpy()).all():
        raise ValueError("Nonfinite hillslope water volume")
    expected = physical.groupby(["year", "julian"])[flows].sum().sum(axis=1)
    upstream = {}
    for line in (output / "chnwb.txt").read_text().splitlines():
        fields = line.split()
        if fields and fields[0] == "1":
            key = int(fields[2]), int(fields[1])
            if key in upstream:
                raise ValueError(f"Duplicate channel day {key}")
            upstream[key] = float(fields[10]) * float(fields[21]) / 1000
    if list(upstream) != keys or expected.index.to_list() != keys:
        raise ValueError("Channel and hillslope dates differ")
    actual = np.array(list(upstream.values()))
    # Two-decimal printed channel area and seven-significant-digit upstream depth.
    mismatch = ~np.isclose(actual, expected, rtol=2e-5, atol=1e-4)
    if mismatch.any() and not historical:
        raise ValueError(f"New watershed runon differs on {sum(mismatch)} days")
    return dict(days=len(dates), hillslope_rows=len(rows), padding_rows=int(sum(padding)),
                mismatch_days=int(sum(mismatch)), first_mismatch=next(
                    (day.isoformat() for day, bad in zip(dates, mismatch) if bad), None),
                max_daily_absolute_error_m3=round(float(np.max(np.abs(actual - expected))), 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--historical", action="store_true")
    args = parser.parse_args()
    print(json.dumps(review(args.output, historical=args.historical), sort_keys=True))
