"""Compare every published chemistry cell against an independent whitespace decode."""
import argparse
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path

import duckdb
import numpy as np
import pyarrow.parquet as pq


REL = "wepp/output/interchange/H.wq.daily.parquet"
# Names in the order of the native deep WRITE statements.
DEEP = """OFE-LENGTH OFE-WIDTH BOTTOM-DEPTH BULK-DENSITY POROSITY CARBON SOIL-RESIDUE
PLANT-AVAILABLE-WATER VERTICAL-FLOW LATERAL-FLOW TEMPERATURE NITRATE-N AMMONIUM-N
FRESH-N ACTIVE-N STABLE-N UPTAKE-N DENITRIFIED-N VERTICAL-N LATERAL-N LABILE-P
ACTIVE-MINERAL-P STABLE-MINERAL-P FRESH-ORGANIC-P ACTIVE-ORGANIC-P STABLE-ORGANIC-P
UPTAKE-P VERTICAL-P LATERAL-P SOC-Pest VERTICAL-Pest LATERAL-Pest""".split()


def audit(run, reference, ids):
    entry, = [e for e in json.loads((run / "_query_engine/catalog.json").read_text())["files"]
              if e["path"] == REL]
    table = pq.read_table(run / entry["path"])
    assert table.schema.metadata[b"dataset_version"] == b"1.2"
    assert set(table["wepp_id"].to_pylist()) == ids
    assert table.num_rows == 21920 * len(ids)
    for hill in sorted(ids):
        name = f"wepp/runs/p{hill}.wq.dailyChemicals.txt"
        raw = run / name
        assert sha256(raw.read_bytes()).digest() == sha256((reference / name).read_bytes()).digest()
        assert (run / f"wepp/runs/p{hill}.wq.chemgraph.txt").stat().st_size == 0
        data = table.filter(np.array(table["wepp_id"]) == hill)
        dates = data["date"].to_pylist()
        layers = data["soil_layer"].to_numpy()
        assert set(data["ofe_id"].to_pylist()) == {1}
        with raw.open() as stream:
            names = next(stream).split()[5:]
            units = next(stream).split()[5:]
            expected = np.full((21920, len(names)), np.nan)
            deep_indices = [names.index(field) for field in DEEP]
            for i, line in enumerate(stream):
                *key, values = line.split(maxsplit=5)
                y, m, d, ofe, layer = map(int, key)
                assert ofe == 1 and layer == layers[i] == 1 + i % 10
                assert date(y, m, d) == dates[i] == date(2008, 1, 1) + timedelta(days=i // 10)
                expected[i, slice(None) if layer == 1 else deep_indices] = values.split()
            assert i == 21919
        for i, (name, unit) in enumerate(zip(names, units, strict=True)):
            field = name.lower().replace("-", "_") + ("_1" if name.endswith("Pest") else "")
            assert data.schema.field(field).metadata[b"units"].decode() == unit.strip("-()")
            actual = data[field]
            assert actual.null_count == np.isnan(expected[:, i]).sum()
            np.testing.assert_array_equal(actual.to_numpy(), expected[:, i])
    print(run.name, sorted(ids), table.num_rows, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("qualified_beta4_copy", type=Path)
    args = parser.parse_args()
    sub = Path("_pups/omni/scenarios")
    for treatment in ["parent", 82, 201, 203, 211, 212, 213, 221, 222]:
        rel = Path(".") if treatment == "parent" else sub / f"agriculture_{treatment}"
        audit(args.project / rel, args.qualified_beta4_copy / rel, {2} if treatment == "parent" else {1, 2})
    query = """
        SELECT r.date, r.nitrate_n AS reduced_kg_ha, f.nitrate_n AS reference_kg_ha,
               f.nitrate_n - r.nitrate_n AS difference_kg_ha,
               f.ofe_length * f.ofe_width / 10000 AS area_ha,
               (f.nitrate_n - r.nitrate_n) * area_ha AS difference_kg
        FROM read_parquet(?) r JOIN read_parquet(?) f USING (wepp_id, date, ofe_id, soil_layer)
        WHERE r.wepp_id=1 AND r.ofe_id=1 AND r.soil_layer=1
          AND r.date BETWEEN DATE '2008-10-13' AND DATE '2008-10-15'
        ORDER BY r.date
    """
    files = [str(args.project / sub / f"agriculture_{k}" / REL) for k in (221, 222)]
    rows = duckdb.execute(query, files).fetchall()
    assert len(rows) == 3 and rows[0][3] == 0 and rows[1][3] > 0
    print(rows)


if __name__ == "__main__":
    main()
