"""Validate OFE coverage, archive identity, and archived management/soil severity agreement."""
import csv
import gzip
import json
import re
from pathlib import Path

evidence = Path(__file__).resolve().parents[1] / "artifacts" / "model"
files = sorted(evidence.glob("*.csv.gz"))
assert len(files) == 14
for path in files:
    rid = path.name.removesuffix(".csv.gz")
    identity = json.loads((evidence / (rid + ".identity.json")).read_text())
    assert identity["runid"] == rid and all(x["identical"] for x in identity["files"])
    with gzip.open(path, "rt") as src:
        rows = list(csv.DictReader(src))
    hills = {}
    fallback = 0
    for row in rows:
        match = re.search(r"\b(low|moderate|high) sev fire\b", row["management_label"])
        assert row["severity"] == (match[1] if match else "unburned")
        fallback += row["label_source"] == "management"
        hills.setdefault(row["wepp_id"], []).append(row)
    for group in hills.values():
        expected = int(group[0]["num_ofes"])
        assert [int(row["ofe"]) for row in group] == list(range(1, expected+1))
        assert abs(sum(float(row["length_fraction"]) for row in group) - 1) < 1.e-8
        assert all(float(row["length_m"]) > 0 and float(row["width_m"]) > 0 for row in group)
    print(rid, len(hills), len(rows), fallback, len(identity["files"]))
