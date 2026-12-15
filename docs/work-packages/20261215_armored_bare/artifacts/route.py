"""Score hourly hillslope passes routed through the reference daily channel network."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

packages = Path("/workdir/wepp-forest-rs/docs/work-packages")
windows = pd.read_csv(packages / "20261215_interval_channel/events.csv")
obs = pd.read_csv(
    packages / "20261214_blackwood_hydrology/observed.csv",
    index_col="date",
    parse_dates=True,
)
dates = pd.date_range("1980-01-01", "1992-12-31")


def score(name, path):
    daily = pd.read_csv(path / "water_events.csv", float_precision="round_trip")
    assert daily.element.eq(892).all() and np.isfinite(daily.values).all()
    np.testing.assert_array_equal(daily.year, dates.year)
    np.testing.assert_array_equal(daily.day, dates.dayofyear)
    daily.index = dates
    mass = daily.outlet_sediment_kg
    events = pd.Series(0, index=dates)
    ratios = {"fit": [], "test": []}
    for w in windows.itertuples():
        events.loc[w.start : w.end] = w.event
        ratios[w.period].append(mass.loc[w.start : w.end].sum() / w.obs_kg)
    cutoff = obs.sed.loc["1982":"1992-09-29"].quantile(0.95)
    hit = mass.loc["1982":"1992-09-29"] >= cutoff
    padded = hit.rolling(3, center=True, min_periods=1).max().astype(bool)
    groups = (padded & ~padded.shift(fill_value=False)).cumsum().where(padded, 0)
    unmatched = sum(
        1
        for key, s in events.loc[hit.index].groupby(groups)
        if key and not s.any() and s.index[0].year >= 1986
    )
    test = daily.loc["1986":"1992-09-29"]
    q = test.volume_m3
    ref = obs.q.loc[q.index] * 86400
    kge = 1 - np.linalg.norm(
        [q.corr(ref) - 1, q.std() / ref.std() - 1, q.mean() / ref.mean() - 1]
    )
    late = mass.loc[test.index]
    result = {
        "case": name,
        "unmatched": unmatched,
        "later_m3": q.sum(),
        "later_kge": kge,
        "later_kg": late.sum(),
        "later_event_kg": late[events.loc[test.index] > 0].sum(),
        "flood_kg": mass.loc["1986-02-13":"1986-02-22"].sum()
        + mass.loc["1986-03-06":"1986-03-11"].sum(),
        "oct25_1991_kg": mass["1991-10-25"],
    }
    for period, values in ratios.items():
        x = pd.Series(values)
        result[period + "_hits"] = x.between(0.5, 1.5).sum()
        result[period + "_low"] = (x < 0.5).sum()
        result[period + "_high"] = (x > 1.5).sum()
    if name == "archive":
        assert unmatched == 35
        np.testing.assert_allclose(
            [q.sum(), late.sum(), kge],
            [116871565.05, 9473528.89014, 0.56988541635],
            rtol=1e-9,
        )
    return result


def route(work, binary, env, cases, sites):
    ref = work / "bw"
    dest = work / "corrected"
    subprocess.run(
        [
            sys.executable,
            "-B",
            packages / "20261215_blackwood_calibration/widths.py",
            ref,
            dest,
        ],
        check=True,
    )

    def write_pass(h):
        with (ref / f"output/H{h}.hbp").open("wb") as out:
            subprocess.run(
                [binary, "write-pass", ref / f"runs/p{h}.run", str(h)],
                stdout=out,
                env=env,
                check=True,
            )

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(write_pass, (h for h in range(1, 587) if h not in sites)))

    def run(case):
        path = work / case
        for h in range(1, 587):
            if h not in sites:
                (path / f"output/H{h}.hbp").symlink_to(ref / f"output/H{h}.hbp")
        # Resolve ../output against each case's own runs directory.
        (path / "runs").mkdir()
        for f in (dest / "runs").iterdir():
            (path / "runs" / f.name).symlink_to(f)
        subprocess.run(
            [
                binary,
                "watershed",
                path / "runs/pw0.run",
                path / "routed",
                "--threads",
                "3",
            ],
            check=True,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        return score(case, path / "routed")

    with ThreadPoolExecutor(4) as pool:
        return pd.DataFrame(pool.map(run, cases))
