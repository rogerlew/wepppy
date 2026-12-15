"""Inspect the actual base-soil files and selected components in private scratch."""

import csv
import logging
import sys
from pathlib import Path

import duckdb

from wepppy.soils.ssurgo.source import read_artifact_provenance
from wepppy.soils.ssurgo.ssurgo import SurgoSoilCollection

out = Path(sys.argv[1])
endpoint = sys.argv[2]
release = "forest-us-ssurgo-20261001-statsgo2-20161013-v1"


def run():
    selected = duckdb.execute(
        "SELECT mukey FROM read_csv_auto(?) WHERE strict_unit OR mukey IN (1652062,1652105,464673,59735) ORDER BY mukey",
        [str(out / "cases.csv")],
    ).fetchall()
    keys = [x[0] for x in selected]
    assert len(keys) == 349
    warm = len(sys.argv) > 3 and sys.argv[3] == "warm"
    prefix = "warm_" if warm else ""
    base = out / (prefix + "base")
    logging.basicConfig(level=logging.ERROR)
    assert (out / "audit.sqlite").exists() == warm
    base.mkdir()
    soil = SurgoSoilCollection(
        keys,
        cache_db_path=str(out / "audit.sqlite"),
        endpoint=endpoint,
        profile="wepppy-json-v1",
        release=release,
    )
    if warm:
        assert soil._sync_n == 0
    soil.makeWeppSoils(
        initial_sat=0.75, ksflag=False, max_workers=2, logger=logging.getLogger("audit")
    )
    soil.writeWeppSoils(wd=str(base), version="7778")
    rows = []
    for key in keys:
        path = base / f"{key}.sol"
        valid = key in soil.weppSoils
        assert path.is_file() == valid
        if not valid:
            assert key in soil.invalidSoils
            rejected = soil.invalidSoils[key]
            reason = "worker_failure" if rejected is None else rejected.log[-1]
            rows.append([key, "invalid", None, None, None, reason, None])
            continue
        info = read_artifact_provenance(str(path))
        assert (
            info["mukey"] == key
            and info["source"]["binding"]["identity"]["release"] == release
        )
        text = path.read_text()
        assert text.splitlines()[0].strip().startswith("7778")
        name, pct = (
            soil.conn.execute(
                "SELECT compname,comppct_r FROM component WHERE mukey=? AND cokey=?",
                (key, info["cokey"]),
            ).fetchone()
            if info["cokey"] is not None
            else (None, None)
        )
        status = "rock" if name and name.strip().lower() == "rock outcrop" else "other"
        rows.append([key, status, info["cokey"], name, pct, None, info["soil_sha256"]])
    with (out / (prefix + "builder.csv")).open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "mukey",
                "built",
                "selected_cokey",
                "selected_name",
                "selected_pct",
                "reason",
                "sha256",
            ]
        )
        writer.writerows(rows)


if __name__ == "__main__":
    run()
