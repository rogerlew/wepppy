"""Compare the live WEPPpy projection with a local read-only survey release."""

import csv
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

from wepppy.soils.ssurgo import ssurgo
from wepppy.soils.ssurgo.source import JsonSoilClient, SoilDataSource

root = Path("/workdir/soil-data-access")
file = root / "data/national/extracted/All_SSURGO_10_01_2026.gpkg"
db = sqlite3.connect(f"file:{file}?mode=ro&immutable=1", uri=True)
out = Path(sys.argv[1])
release = "forest-us-ssurgo-20261001-statsgo2-20161013-v1"
profile = json.loads((root / "contracts/wepppy-query-profiles.json").read_text())
cols = {p["cache_table"]: p["columns"] for p in profile["profiles"]}
client = JsonSoilClient(SoilDataSource(sys.argv[2], "wepppy-json-v1", release), cols)
receipts = []


def fetch(fn, keys, table):
    for i in range(0, len(keys), 800):
        batch = keys[i : i + 800]
        rows = fn(batch, client=client)
        event = client.last_event
        receipts.append(
            (
                table,
                len(batch),
                len(rows),
                hashlib.sha256(str(batch).encode()).hexdigest(),
                event["response_sha256"],
                event["observed_at"],
            )
        )
        yield from rows
        time.sleep(0.05)


def write(file, header, rows):
    with (out / file).open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def collect():
    keys = [r[0] for r in db.execute("select mukey from mapunit order by mukey")]
    assert len(keys) == 331762
    print("Fetching all map units", flush=True)

    def components():
        for row in fetch(ssurgo._fetch_components, keys, "component"):
            yield (*row[:4], row[7])

    write("live.csv", ["mukey", "cokey", "compname", "pct", "muname"], components())
    print("Components collected", flush=True)
    write(
        "requests.csv",
        ["table", "keys", "parsed_rows", "keys_sha256", "response_sha256", "utc"],
        receipts,
    )
    (out / "metadata.json").write_text(json.dumps(client.metadata, indent=2) + "\n")


if __name__ == "__main__":
    collect()
