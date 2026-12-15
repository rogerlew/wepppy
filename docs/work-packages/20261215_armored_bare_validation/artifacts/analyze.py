"""Audit the earlier rule without admitting any presumed field labels."""

import os
import sys
from pathlib import Path

import duckdb

here = Path(__file__).resolve().parent
os.chdir(sys.argv[1])
db = duckdb.connect(config={"threads": 4})
db.execute((here / "audit.sql").read_text())
assert db.execute(
    "select count(*),count(distinct cokey) from components"
).fetchone() == (1204944, 1204944)
assert db.execute(
    "select count(*),sum(prior::int),sum(strict_unit::int) from units"
).fetchone() == (331762, 172, 345)
db.execute("copy units to 'units.parquet'")
db.execute("copy components to 'components.parquet'")
