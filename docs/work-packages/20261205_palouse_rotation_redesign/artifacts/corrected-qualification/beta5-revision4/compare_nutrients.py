"""Quantify matched daily nutrient ledger and WEPP chemistry differences between releases."""

import argparse
import csv
import json
from pathlib import Path

import pyarrow.compute as pc
import pyarrow.csv as acsv
import pyarrow.parquet as pq


def differences(before, after, identifiers):
    if before.column_names != after.column_names or before.num_rows != after.num_rows:
        raise ValueError("Column names or row counts differ")
    changed = {}
    for name in before.column_names:
        a, b = before[name], after[name]
        if a.equals(b):
            continue
        if name in identifiers or not a.is_valid().equals(b.is_valid()):
            raise ValueError(f"Row identity or missing-data pattern differs in {name}")
        gap = pc.abs(pc.subtract(b, a))
        if pc.all(pc.is_finite(gap)).as_py() is not True:
            raise ValueError(f"Nonfinite difference in {name}")
        changed[name] = {
            "changed": pc.sum(pc.cast(pc.not_equal(a, b), "int64")).as_py(),
            "max_abs": pc.max(gap).as_py(),
        }
    return changed


def compare_case(old, new, baseline_ledgers, candidate_ledgers, runs):
    ledgers = [acsv.read_csv(folder / f"{name}.csv")
               for folder, name in [(baseline_ledgers, old), (candidate_ledgers, new)]]
    rows = []
    for species in (1, 2):
        subset = [t.filter(pc.equal(t["species"], species)) for t in ledgers]
        if any(t.num_rows != 10957 for t in subset):
            raise ValueError(f"Incomplete 30-year budget in {new}, species {species}")
        changed = differences(*subset, {"year", "month", "day", "ofe", "species", "area_ha"})
        rows.append(dict(case=new, source="ledger", species=species, changes=changed))
    tables = [pq.read_table(runs / name[:2] / name / "wepp/output/interchange/H.wq.daily.parquet")
              for name in (old, new)]
    changed = differences(*tables, {"wepp_id", "date", "ofe_id", "soil_layer"})
    rows.append(dict(case=new, source="daily chemistry", changes=changed))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", required=True, type=Path,
                        help="CSV with baseline and project run IDs, including the independent witness")
    for name in ("baseline-ledgers", "candidate-ledgers", "runs", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    with args.pairs.open() as stream:
        pairs = [(r["baseline"], r["project"]) for r in csv.DictReader(stream)
                 if not r["project"].endswith("-witness")]
    if len({old for old, _ in pairs}) != 44 or len({new for _, new in pairs}) != 44 or len(pairs) != 44:
        raise ValueError("Expected 44 distinct matched treatment pairs")
    rows = []
    for old, new in sorted(pairs):
        rows.extend(compare_case(old, new, args.baseline_ledgers, args.candidate_ledgers, args.runs))
    args.output.write_text(json.dumps(rows, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
