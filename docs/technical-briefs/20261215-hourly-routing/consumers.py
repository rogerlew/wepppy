"""Read the six-hour case with WEPPpy's pinned Linux CPython 3.12 extension."""

import csv
import hashlib
import importlib
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

pin = "fd01cc0c642a5c0e2703837d7708961edc458782"
source, replay = [Path(a).resolve() for a in sys.argv[1:]]
case = replay / "source/examples/storm-6"
model = replay / "target/release/wepp-forest-rs"
output = replay / "consumers.csv"
module = "release/linux/py312/wepppyo3/wepp_interchange"
assert sys.version_info[:2] == (3, 12)
with tempfile.TemporaryDirectory() as tmp, output.open("w") as out:
    root = Path(tmp)
    archive = subprocess.check_output(["git", "-C", source, "archive", pin, module])
    subprocess.run(["tar", "xf", "-", "-C", root], input=archive, check=True)
    sys.path.insert(0, str((root / module).parent))
    w = importlib.import_module("wepp_interchange")
    assert Path(w.__file__).parent == root / module
    print(
        "wepp_interchange_rust.so",
        hashlib.sha256(
            (root / module / "wepp_interchange_rust.so").read_bytes()
        ).hexdigest(),
    )
    hill = case / "p1.run.toml"
    daily = case / "p1daily.run.toml"
    daily.write_text(
        hill.read_text().replace('water_balance = "hourly"', 'water_balance = "daily"')
    )
    rows = csv.writer(out, lineterminator="\n")
    keys = ["runvol", "peakro", "dur", "tdet", "tdep"]
    rows.writerow(
        [
            "profile",
            "daily_rows",
            "standard_parquet",
            "agfields_parquet",
            "weighted_routing",
            *keys,
        ]
    )
    for profile, deck, extra in [
        ("paired", hill, []),
        ("sources", hill, ["--forest-sources"]),
        ("daily", daily, []),
    ]:
        folder = root / profile
        folder.mkdir()
        f = str(folder / "H1.hbp")
        with open(f, "wb") as stream:
            subprocess.run(
                [model, "write-pass", deck, "1", *extra], stdout=stream, check=True
            )
        cols = w.hillslope_pass_to_columns(f, 1, 0, pass_family="hbp")
        assert len(cols["julian"]) == 365 and cols["julian"][3] == 4
        counts = []
        for name, fn, inputs in [
            ("standard", w.hillslope_pass_files_to_parquet, [f]),
            ("agfields", w.ag_fields_hillslope_pass_files_to_parquet, [(f, 1, 1)]),
        ]:
            path = str(folder / (name + ".parquet"))
            fn(inputs, path, 1, 0, pass_family="hbp")
            table = pq.read_table(path)
            assert table.num_rows == 365
            for key in keys:
                assert table[key].to_pylist() == cols[key], (profile, name, key)
            counts.append(table.num_rows)
        try:
            area = 92690.359375  # m² as serialized by the example
            w.combine_weighted_hillslope_pass_files(
                [("1", f, area)], str(folder / "H2.hbp"), area, "p1.cli"
            )
        except ValueError as exc:
            assert (
                profile == "paired"
                and "requires daily or source-component HBP" in str(exc)
            )
            status = "rejected"
        else:
            assert profile in {"daily", "sources"}
            status = "accepted"
        rows.writerow(
            [profile, len(cols["julian"]), *counts, status, *[cols[k][3] for k in keys]]
        )
