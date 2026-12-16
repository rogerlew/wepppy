"""Recreate the synthetic three-duration experiment using a pinned source checkout."""

import ast
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

here = Path(__file__).resolve().parent
repo, scratch = [Path(arg).resolve() for arg in sys.argv[1:]]
pin = json.loads((here / "publication-manifest.json").read_text())["change_commit"]
scratch.mkdir()
source = scratch / "source"
source.mkdir()
archive = subprocess.check_output(
    [
        "git",
        "-C",
        repo,
        "archive",
        pin,
        "Cargo.toml",
        "Cargo.lock",
        "src",
        "examples",
        "tests/fixtures/channel-runon",
        "third_party",
    ]
)
subprocess.run(["tar", "xf", "-", "-C", source], input=archive, check=True)
target = scratch / "target"
subprocess.run(
    ["cargo", "build", "--locked", "--release", "--target-dir", target],
    cwd=source,
    check=True,
)
deps = target / "release/deps"
(lib,) = deps.glob("libopenwepp_input_contract-*.rlib")
extract = scratch / "read_pass"
subprocess.run(
    [
        "rustc",
        "--edition",
        "2024",
        "-L",
        f"dependency={deps}",
        "--extern",
        f"openwepp_input_contract={lib}",
        here / "read_pass.rs",
        "-o",
        extract,
    ],
    check=True,
)
binary = target / "release/wepp-forest-rs"


def rows(path):
    with path.open() as f:
        return [r for r in csv.DictReader(f) if r["day"] == "4"]


def write(name, data):
    with (scratch / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def run(*args):
    return subprocess.run([binary, *args], capture_output=True, text=True, check=True)


summary, hills, reaches = [], [], []
for dur in ("1.3", "6", "12"):
    case = source / "examples" / ("storm-" + dur)
    shutil.copytree(source / "examples/run-files", case)
    climate = case / "p1.cli"
    lines = climate.read_text().splitlines()
    for day in range(1, 5):
        hours = dur if day == 4 else "12"
        lines[14 + day] = f"{day} 1 1 80.0 {hours} 0.1 3.1 15.0 8.0 120 2.3 182 5.0"
    climate.write_text("\n".join(lines) + "\n")
    hill, ws, out = case / "p1.run.toml", case / "pw0.run.toml", case / "output"
    trace = run("run", hill, "--trace", "1", "4")
    day = list(csv.DictReader(trace.stdout.splitlines()))[3]
    run("hillslopes", out, hill)
    run("watershed", ws, out)
    water_only = case / "bywater"
    run("watershed", ws, water_only, "--sediment", "runoff")
    passes = subprocess.check_output([extract, out / "H1.hbp"], text=True)
    returned = np.array(
        ast.literal_eval(re.search(r"hourly_return_m=(\[.*?\])", trace.stderr)[1])
    )
    q = np.array(
        ast.literal_eval(re.search(r"hourly_outlet_m=(\[.*?\])", trace.stderr)[1])
    )
    times, net = np.array(
        [
            (float(v[0]), float(v[1]))
            for line in trace.stderr.splitlines()
            if (v := line.split(","))[0].replace(".", "").isdigit() and len(v) == 4
        ]
    ).T
    liquid = np.diff(np.interp(np.arange(25) * 3600, times, net))
    for i, p in enumerate(csv.DictReader(passes.splitlines())):
        hills.append(
            {
                "duration_h": dur,
                "hour": i + 1,
                "liquid_mm": liquid[i] * 1000,
                "direct_mm": max(0.0, (q[i] - returned[i]) * 1000),
                "return_mm": returned[i] * 1000,
                "hbp_m3": p["water_m3"],
                "hbp_kg": p["sediment_kg"],
            }
        )
    steps = rows(out / "sediment_steps.csv")
    alternative = rows(water_only / "sediment_steps.csv")
    for a, b in zip(steps, alternative, strict=True):
        assert a["mean_m3_s"] == b["mean_m3_s"] and a["end_s"] == b["end_s"]

        def load(row):
            return sum(float(row[f"class{i}_kg"]) for i in range(1, 6))

        reaches.append(
            {
                "duration_h": dur,
                "end_s": a["end_s"],
                "q_m3_s": a["mean_m3_s"],
                "export_kg": load(a),
                "water_weighted_kg": load(b),
            }
        )
    event = (
        pq.read_table(out / "interchange/ebe_pw0.parquet").slice(3, 1).to_pylist()[0]
    )
    (ledger,) = rows(out / "sediment_budget.csv")
    summary.append(
        dict(
            duration_h=dur,
            depth_mm=day["runoff_mm"],
            peak_mm_h=day["peak_mm_h"],
            width_m=day["rill_width_m"],
            outlet_m3=event["runoff_volume"],
            outlet_peak_m3_s=event["peak_runoff"],
            **ledger,
        )
    )
write("storms.csv", summary)
write("hillslope.csv", hills)
write("channel.csv", reaches)
