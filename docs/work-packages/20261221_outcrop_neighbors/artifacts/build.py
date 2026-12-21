"""Build both sides through the pinned local Soil Data Access endpoint."""

import csv
import logging
import os
import sys
from pathlib import Path

from wepppy.soils.ssurgo.source import read_artifact_provenance
from wepppy.soils.ssurgo.ssurgo import SurgoSoilCollection

d = Path(os.environ["D"])
pairs = list(csv.DictReader((d / "pairs.csv").open()))
keys = sorted(
    {int(row[s]) for row in pairs if row["neighbor"] for s in ("outcrop", "neighbor")}
)
logging.basicConfig(level=logging.ERROR)
base = d / "base"
base.mkdir()
release = "forest-us-ssurgo-20261001-statsgo2-20161013-v1"
soils = SurgoSoilCollection(
    keys,
    cache_db_path=str(d / "local.sqlite"),
    endpoint=sys.argv[1],
    profile="wepppy-json-v1",
    release=release,
)
soils.makeWeppSoils(
    initial_sat=0.75, ksflag=False, max_workers=3, logger=logging.getLogger("pairs")
)
soils.writeWeppSoils(wd=str(base), version="7778")
with (d / "builds.csv").open("x") as f:
    w = csv.writer(f)
    w.writerow(["mukey", "cokey", "status"])
    for k in keys:
        p = base / f"{k}.sol"
        if k in soils.invalidSoils:
            assert not p.exists()
            bad = soils.invalidSoils[k]
            w.writerow([k, None, bad.log[-1] if bad is not None else "worker failure"])
            continue
        info = read_artifact_provenance(str(p))
        assert (
            info["mukey"] == k
            and info["source"]["binding"]["identity"]["release"] == release
        )
        w.writerow([k, info["cokey"], "built"])
