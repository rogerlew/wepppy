"""Match original and corrected Palouse tillage artifacts and compare modeled surface conditions."""

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

from tools.palouse_tillage_report import require, write_csv


def report_cases(report, root):
    with (report / "cases.csv").open() as stream:
        cases = {(r["station"], int(r["map_unit"]), r["treatment"]): r for r in csv.DictReader(stream)}
    manifest = json.loads((report / "manifest.json").read_text())
    projects = {(r["station"], int(r["map_unit"]), r["treatment"]): root / r["runid"][:2] / r["runid"]
                for r in manifest}
    require(cases.keys() == projects.keys() and len(cases) == len(manifest) == 36, "Incomplete study")
    return cases, projects


def surface(project):
    directory = project / "wepp/output/interchange"
    chemistry = pq.read_table(directory / "H.wq.daily.parquet", columns=["date", "surface_residue"],
                              filters=[("wepp_id", "=", 2), ("ofe_id", "=", 1), ("soil_layer", "=", 1),
                                       ("date", ">=", date(4, 1, 1))])
    dates = chemistry["date"].to_pylist()
    require(len(dates) == len(set(dates)) == (date(31, 1, 1) - date(4, 1, 1)).days,
            "Incomplete daily surface residue record")
    element = pq.read_table(directory / "H.element.parquet", columns=["year", "julian", "IntCov"],
                            filters=[("wepp_id", "=", 2), ("ofe_id", "=", 1), ("year", ">=", 4)])
    cover = {(r["year"], r["julian"]): r["IntCov"] for r in element.to_pylist()}
    require(len(cover) == element.num_rows and cover, "Duplicate or missing ground-cover samples")
    return mean(chemistry["surface_residue"].to_pylist()), cover


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True, help="Original verified report")
    parser.add_argument("--corrected", type=Path, required=True, help="Corrected verified report")
    parser.add_argument("--runs-root", type=Path, required=True, help="Root containing both sets of sharded projects")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    old, old_projects = report_cases(args.baseline, args.runs_root)
    new, new_projects = report_cases(args.corrected, args.runs_root)
    require(old.keys() == new.keys(), "Unmatched studies")
    rows = []
    for case in sorted(new):
        station, soil, treatment = case
        a, b = old[case], new[case]
        for k in ("area_ha", "applied_mm_h", "soil_profile", "slope_hash", "climate_hash", "fertilizer_hash"):
            require(a[k] == b[k], f"Study inputs differ for {case}/{k}")
        a_residue, a_cover = surface(old_projects[case])
        b_residue, b_cover = surface(new_projects[case])
        # H.element is sampled less frequently than the daily chemistry file. Compare identical observation dates.
        shared = sorted(a_cover.keys() & b_cover.keys())
        require(shared, f"No matched ground-cover dates for {case}")
        metrics = {"runoff_mm": (float(a["runoff_mm"]), float(b["runoff_mm"])),
                   "sediment_t_ha": (float(a["sediment_t_ha"]), float(b["sediment_t_ha"])),
                   "surface_residue_kg_ha": (a_residue, b_residue),
                   "interrill_cover_pct": (mean(a_cover[d] for d in shared), mean(b_cover[d] for d in shared))}
        record = dict(station=station, map_unit=soil, treatment=treatment, matched_cover_dates=len(shared))
        for metric, (original, corrected) in metrics.items():
            record[f"original_{metric}"] = original
            record[f"corrected_{metric}"] = corrected
            record[f"change_{metric}"] = corrected - original
        rows.append(record)
    write_csv(args.output, rows)


if __name__ == "__main__":
    main()
