"""Compare a completed project's actual hillslope footprint and climate with the saved Forest baseline."""

import argparse
import csv
import hashlib
from pathlib import Path

import pyarrow.parquet as pq


def indexed_table(path, fields):
    rows = pq.read_table(path, columns=["wepp_id", *fields]).to_pylist()
    result = {row["wepp_id"]: row for row in rows}
    if len(rows) != len(result):
        raise ValueError(f"Duplicate hillslope in {path}")
    return result


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def inventory(project):
    land = indexed_table(project / "landuse/landuse.parquet", ["topaz_id", "disturbed_class"])
    soils = indexed_table(project / "soils/soils.parquet", ["mukey"])
    geometry = indexed_table(project / "watershed/hillslopes.parquet", ["area", "topaz_id"])
    if land.keys() != soils.keys() or land.keys() != geometry.keys():
        raise ValueError("Different hillslope IDs in landuse, soils and watershed")
    runs = project / "wepp/runs"
    selected = set(map(int, (runs / "wq-selected-hillslopes.txt").read_text().split()))
    path = project / "wepp/output/interchange/loss_pw0.all_years.hill.parquet"
    losses = pq.read_table(path, columns=["year", "wepp_id", "Hillslope Area"]).to_pylist()
    areas = {}
    for row in losses:
        hill, year = row["wepp_id"], row["year"]
        records = areas.setdefault(hill, {})
        if year in records:
            raise ValueError(f"Duplicate annual loss area for hillslope {hill} in {year}")
        records[year] = row["Hillslope Area"]
    if areas.keys() != land.keys():
        raise ValueError("Annual loss table covers a different hillslope footprint")
    result = []
    for hill, row in sorted(land.items()):
        if row["topaz_id"] != geometry[hill]["topaz_id"]:
            raise ValueError(f"Different TOPAZ assignments for hillslope {hill}")
        records = areas[hill]
        if set(records) != set(range(1986, 2025)) or len(set(records.values())) != 1:
            raise ValueError(f"Inconsistent 1986–2024 annual physical area for hillslope {hill}")
        deck = (runs / f"p{hill}.run").read_text().split()
        if deck[-7] != f"p{hill}.man" or deck[-4] != f"p{hill}.sol" or deck[-2] != "39":
            raise ValueError(f"Unexpected physical run-file layout or duration for hillslope {hill}")
        result.append({
            "wepp_id": str(hill),
            "topaz_id": str(row["topaz_id"]),
            "map_unit": str(soils[hill]["mukey"]),
            "agricultural": str(int(row["disturbed_class"] == "agriculture crops")),
            "chemistry_selected": str(int(hill in selected)),
            "watershed_area_ha": format(geometry[hill]["area"] / 10000, ".8f"),
            "physical_loss_area_ha": format(records[1986], ".3f"),
            "native_climate_sha256": digest(runs / deck[-5]),
            "native_slope_sha256": digest(runs / deck[-6]),
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--write", type=Path, help="Write a new baseline inventory")
    actions.add_argument("--check", type=Path, help="Compare every field with a saved inventory")
    args = parser.parse_args()
    rows = inventory(args.project)
    if args.write:
        with args.write.open("x", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    else:
        with args.check.open(newline="") as source:
            expected = {row["wepp_id"]: row for row in csv.DictReader(source)}
        actual = {row["wepp_id"]: row for row in rows}
        if actual.keys() != expected.keys():
            raise ValueError("Saved and observed hillslope inventories have different IDs")
        for hill, row in actual.items():
            for name, value in row.items():
                if expected[hill][name] != value:
                    raise ValueError(f"Hillslope {hill} differs in {name}: {expected[hill][name]} versus {value}")
    print(f"{len(rows)} hillslopes, {sum(int(r['agricultural']) for r in rows)} agricultural")


if __name__ == "__main__":
    main()
