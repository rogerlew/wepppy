"""Use native event delivery before applying any positivity or magnitude tests."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from study import work, cases
from analyze import pairs
from extract import event_dates
from native_sediment import roots

keys = ["trial", "year", "day", "ofe"]
sides = ["base", "mut"]


def collect(item):
    version, key = item
    e = np.loadtxt(
        work / "recorders" / version / "delivery" / key / "delivery.csv", delimiter=","
    )
    assert np.isfinite(e).all() and (e >= 0).all(), item
    dates = event_dates(e)
    return pd.DataFrame(
        dict(
            year=dates // 1000,
            day=dates % 1000,
            ofe=1,
            hill=int(key.parts[1][1:]),
            scenario=key.parts[0],
            case=key.name,
            raw=e[:, 3],
        )
    )


def replace_sediment(p, model, version):
    """Align the sidecar by original event keys and verify the printed EBE values."""
    if version in ["Rust", "261220"]:
        raw = p[["rust_raw_base", "rust_raw_mut"]].to_numpy()
    else:
        d = pd.read_parquet(work / f"{version}-delivery.parquet")
        raw = (
            d.set_index(keys, verify_integrity=True)
            .reindex(pd.MultiIndex.from_frame(p[keys]))[["raw_base", "raw_mut"]]
            .to_numpy()
        )
        assert np.isfinite(raw).sum() == d[["raw_base", "raw_mut"]].count().sum(), (
            version
        )
    out = p.copy(deep=False)
    for i, side in enumerate(sides):
        name = f"{model}_sed_{side}"
        x = raw[:, i]
        stored = p[name].to_numpy()
        assert np.allclose(np.round(x, 1), stored, rtol=0, atol=0, equal_nan=True), (
            version
        )
        out[name] = x
    return out


if __name__ == "__main__":
    for version in sys.argv[3:] or roots:
        with ProcessPoolExecutor(6) as pool:
            data = pd.concat(
                pool.map(collect, [(version, k) for k in cases], chunksize=10),
                ignore_index=True,
            )
        ledger = pairs(data, cases)
        ledger.to_parquet(
            work / f"{version}-delivery.parquet", index=False, compression="zstd"
        )
        print(version, len(data), len(ledger), flush=True)
