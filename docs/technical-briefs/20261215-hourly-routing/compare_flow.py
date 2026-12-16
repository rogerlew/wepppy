"""Compare a daily event with paired hourly flow and a matched-summary control."""

import csv
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq

root = Path(sys.argv[1]).resolve()
source = root / "source"
case = source / "examples/storm-6"
binary = root / "target/release/wepp-forest-rs"
# Work in a separate tree so neither the original example nor the model changes.
exp = root / "shape-test"
shutil.copytree(source, exp, ignore=shutil.ignore_patterns("storm-1.3", "storm-12"))
deck = exp / "examples/storm-6"
target = root / "shape-target"
store = exp / "src/channel.rs"
assert hashlib.sha256(store.read_bytes()).hexdigest() == (
    "6fc62d6e9e2574565ed08b27438116486837cbb526b2df3a99e69e883ff5f7ca"
)
# Only change the water distribution at the inlet after solving local water.
# This fixture has one top hill. Give the reconstruction its six-hour storm
# duration rather than volume/peak (which would force constant discharge).
code = store.read_text()
old = "        let (out, volume, delta) = state.reach.route_network("
assert code.count(old) == 1
store.write_text(
    code.replace(
        old,
        """        let mut h = h;
        if j == 4 {
            assert!(h[2].hourly.take().is_some());
            h[2].duration = 6. * 3600.;
        }
"""
        + old,
    )
)
subprocess.run(
    ["cargo", "build", "--locked", "--release", "--target-dir", target],
    cwd=exp,
    check=True,
)
control = target / "release/wepp-forest-rs"
print("Shape control SHA-256", hashlib.sha256(control.read_bytes()).hexdigest())

daily = deck / "compare-daily.run.toml"
daily.write_text(
    (deck / "p1.run.toml")
    .read_text()
    .replace('water_balance = "hourly"', 'water_balance = "daily"')
)
subprocess.run([binary, "hillslopes", deck / "daily-pass", daily], check=True)
# Request every endpoint rather than only the day's largest value.
options = deck / "chan.inp"
assert options.read_text().splitlines()[0] == "1 600"
options.write_text(options.read_text().replace("1 600", "3 600", 1))
ws = (deck / "pw0.run.toml").read_text()
ws = (
    ws.split("[inputs.channel_sediment]")[0]
    + "[[inputs.hillslopes_block]]"
    + ws.split("[[inputs.hillslopes_block]]")[1].split("[outputs.channel_sediment]")[0]
)


def table(folder, name):
    return pq.read_table(folder / "interchange" / (name + ".parquet")).to_pylist()


flows, summary = {}, []
for label in ("daily", "hourly", "matched"):
    inputs = "daily-pass" if label == "daily" else "output"
    run = deck / f"route-{label}.run.toml"
    run.write_text(ws.replace("output/H1.hbp", f"{inputs}/H1.hbp"))
    out = deck / f"route-{label}"
    subprocess.run(
        [control if label == "matched" else binary, "watershed", run, out], check=True
    )
    steps = table(out, "chan.out")
    flux = table(out, "chanwb")
    event = table(out, "ebe_pw0")[3]
    assert event["julian"] == 4 and len(flux) == 365
    q = {
        int(r["Time (s)"]): r["Peak_Discharge (m^3/s)"]
        for r in steps
        if r["julian"] == 4
    }
    (q[0],) = [
        r["Peak_Discharge (m^3/s)"]
        for r in steps
        if r["julian"] == 3 and r["Time (s)"] == 86400
    ]
    assert sorted(q) == list(range(0, 86401, 600))
    assert max(q.values()) == event["peak_runoff"]
    if label == "hourly":
        baseline = steps
        assert event == table(case / "output", "ebe_pw0")[3]
    if label == "matched":
        assert [s for s in steps if s["julian"] < 4] == [
            s for s in baseline if s["julian"] < 4
        ]
        assert flux[3]["Inflow (m^3)"] == summary[1]["inflow_m3"]
    flows[label] = q
    summary.append(
        {
            "mode": label,
            "inflow_m3": flux[3]["Inflow (m^3)"],
            "outflow_m3": event["runoff_volume"],
            "peak_m3_s": event["peak_runoff"],
            "time_s": max(q, key=q.get),
            "residual_m3": flux[3]["Balance (m^3)"],
        }
    )
for name, data in [
    (
        "outlet_flow",
        [{"end_s": i, **{k: v[i] for k, v in flows.items()}} for i in sorted(q)],
    ),
    ("outlet_stats", summary),
]:
    with (root / (name + ".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
