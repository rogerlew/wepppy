"""Inventory the built-in mappings by the same names used by load_map."""

import csv
import json
import sys
from pathlib import Path

from wepppy.wepp.management.managements import WEPPPY_MAN_DIR, load_map

aliases = {
    "map": None,
    "palouse_agriculture_map": "palouse-agriculture",
    "eu-corine-disturbed": "eu-disturbed",
}
rows = []
for path in sorted(Path(WEPPPY_MAN_DIR).glob("*.json")):
    name = aliases.get(path.stem, path.stem.removesuffix("_map"))
    data = load_map(name)
    assert data == json.loads(path.read_text()), path
    classes = [row.get("DisturbedClass") for row in data.values()]
    rows.append(
        [
            path.name,
            name or "default",
            len(data),
            classes.count("bare"),
            classes.count("armored bare"),
        ]
    )
assert len(rows) == 16
with Path(sys.argv[1]).open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["file", "mapping", "entries", "bare", "armored_bare"])
    writer.writerows(rows)
