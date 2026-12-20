"""Apply the December 14 IRS and EBE event definitions to each release."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from study import work, cases
from analyze import pairs
from extract import key, event_dates


def collect(k):
    hill = int(k.parts[1][1:])
    if sys.argv[2] == "legacy":
        root = work / "legacy/cases" / k
        a = np.loadtxt(root / "runs/census.csv", delimiter=",")
        e = np.loadtxt(
            root / f"output/H{hill}.ebe.dat", skiprows=3, usecols=(0, 1, 2, 12)
        )
        assert np.isfinite(e).all() and (e >= 0).all()
        delivery = pd.Series(e[:, 3], index=event_dates(e), name="rust_sed")
    else:
        b = np.loadtxt(work / "cases" / k / "trace.csv", delimiter=",")
        assert np.isfinite(b).all() and (b >= 0).all(), k
        dates = key(b)
        delivered = b[:, 7] == 1
        raw = pd.Series(b[delivered, 8], index=dates[delivered], name="rust_raw")
        delivery = pd.concat(
            [raw, raw.map(lambda v: float(f"{v:.1f}")).rename("rust_sed")], axis=1
        )
        a = b[b[:, 3] == 1][:, [0, 1, 2, 4, 5, 6]]
    assert np.isfinite(a).all() and (a >= 0).all(), k
    wet = (a[:, 3] > 0) | (a[:, 4] > 0)
    data = pd.DataFrame(
        a[wet, 3:6], index=key(a)[wet], columns=["rust_q", "rust_peak", "rust_ret"]
    )
    data = data.join(delivery, how="outer")
    return len(a), data.assign(
        scenario=k.parts[0],
        hill=hill,
        case=k.name,
        year=data.index // 1000,
        day=data.index % 1000,
        ofe=1,
    )


if __name__ == "__main__":
    label = sys.argv[2]
    if label == "legacy":
        assert len((work / "legacy.sha256").read_text().splitlines()) == 7 * len(cases)
    else:
        assert len((work / "traces.sha256").read_text().splitlines()) == len(cases)
        hashes = pd.read_csv(work / "daily.csv")
        assert (
            len(hashes) == len(cases)
            and hashes.iloc[:, 1:].eq(hashes["261220"], axis=0).all().all()
        )
    with ProcessPoolExecutor(8) as pool:
        calls, frames = zip(*pool.map(collect, cases, chunksize=6))
    data = pd.concat(frames, ignore_index=True)
    print(label, sum(calls), len(data), data.count())
    data.to_parquet(work / f"{label}-events.parquet", index=False, compression="zstd")
    ledger = pairs(data, cases)
    ledger.to_parquet(work / f"{label}-pairs.parquet", index=False, compression="zstd")
    for col in ("q", "sed"):
        x, y = [ledger[f"rust_{col}_{s}"] for s in ("base", "mut")]
        if col == "q":
            a, b = x.notna(), y.notna()
        else:
            a, b = x.gt(0), y.gt(0)
        print(
            col,
            "both, control only, mutation only",
            sum(a & b),
            sum(a & ~b),
            sum(b & ~a),
        )
