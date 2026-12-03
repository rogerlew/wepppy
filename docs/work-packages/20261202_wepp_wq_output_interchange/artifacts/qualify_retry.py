"""Check catalog withdrawal and retries on a disposable copy of the manual layout probe."""
import argparse
from datetime import date
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from wepppy.query_engine import request_catalog_refresh
from wepppy.query_engine.catalog import load_catalog
from wepppy.wepp.interchange._rust_interchange import WeppInterchangeExecutionError
from wepppy.wepp.interchange.hill_chemistry import DATASET, SELECTION, finalize_chemistry


def check(run):
    output = run / "wepp/output"
    target = output / "interchange" / DATASET
    target.parent.mkdir(parents=True)
    key = str(target.relative_to(run))
    raw = run / "wepp/runs/p1.wq.dailyChemicals.txt"
    receipt = raw.parent / SELECTION
    original = raw.read_bytes()

    def publish():
        finalize_chemistry(output)
        request_catalog_refresh(run, str(target.parent))

    publish()
    expected = pq.read_table(target)
    assert raw.read_bytes() == original and load_catalog(run).has(key)
    assert expected.num_rows == 3285
    assert set(expected["date"].to_pylist()) == {date.fromordinal(i) for i in range(1, 1096)}
    assert max(expected["soc_pest_1"].to_pylist()) > 0
    receipt.write_text("")
    publish()
    assert not load_catalog(run).has(key) and not target.exists() and raw.read_bytes() == original

    receipt.write_text("1\n")
    for case in ("missing", "whole date missing", "overflow"):
        publish()
        assert load_catalog(run).has(key) and target.exists()
        if case == "missing":
            raw.unlink()
        else:
            lines = original.splitlines(keepends=True)
            if case == "whole date missing":
                del lines[-3:]
            else:
                lines[2] = lines[2][:42] + b"********" + lines[2][50:]
            raw.write_bytes(b"".join(lines))
        try:
            finalize_chemistry(output)
        except WeppInterchangeExecutionError as exc:
            assert "hillslope 1" in str(exc) and "p1.wq.dailyChemicals.txt record" in str(exc)
            print(case, exc)
        else:
            raise AssertionError(case)
        assert not load_catalog(run).has(key) and not target.exists()
        raw.write_bytes(original)
    publish()
    assert load_catalog(run).has(key) and pq.read_table(target).equals(expected, check_metadata=True)
    print("Restored identical rows, schema and catalog entry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manual_project", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as scratch:
        run = Path(scratch) / "project"
        copytree(args.manual_project / "wepp/runs", run / "wepp/runs")
        check(run)
