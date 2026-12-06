"""Compare two revisions of the beta 5 binary on matched production case artifacts."""

import argparse
import json
import re
from pathlib import Path

from tools.palouse_tillage_report import digest, require, write_csv
from wepppy.wepp.management.managements import load_map
from wepppy.wepp.reports.agriculture import _read_target
from wepppy.wepp.soils.utils import WeppSoilUtil


def projects(report, runs_root):
    index = {}
    region = json.loads((report / "regional/manifest.json").read_text())
    rotation = json.loads((report / "frequency-results.json").read_text())
    for record in region + rotation:
        name = record.get("runid") or record["project"]
        key = (record["station"], record["map_unit"], record.get("treatment") or record["key"])
        require(key not in index, f"Duplicate case {key}")
        index[key] = runs_root / name[:2] / name
    require(len(index) == 44, "Incomplete native release matrix")
    return index


def release_identity(runs):
    digests = []
    for name in ("p2.err", "pw0.err"):
        match = re.search(r'binary_sha256=([0-9a-f]{64})\b', (runs / name).read_text())
        require(match is not None, f"Missing native identity in {runs/name}")
        digests.append(match[1])
    return tuple(digests)


def compare(old, new, catalog, case):
    a, b = [root / "wepp/runs" for root in (old, new)]
    for name in ("p2.man", "p2.run", "p2.slp", "p2.cli", "p2.chm", "p2.chmmgt", "p2.wq",
                 "crop", "pest", "fert", "palouse.air", "cropReferenceNumbers.dat", "pmetpara.txt",
                 "wepp_ui.txt", "tc.txt", "gwcoeff.txt"):
        require(digest(a / name) == digest(b / name), f"Unmatched input {name} for {case}")
    require(WeppSoilUtil(str(a / "p2.sol")).obj["ofes"] == WeppSoilUtil(str(b / "p2.sol")).obj["ofes"],
            f"Unmatched prepared soil for {case}")
    station, soil, treatment = case
    targets = [_read_target((treatment, treatment, p), catalog) for p in (old, new)]
    require(all(t.mapping == {2: 22} and t.assignments == {2: catalog[treatment]} for t in targets),
            f"Unmatched hillslope target for {case}")
    rows = []
    for metric in targets[0].measures:
        before, after = [t.measures[metric] for t in targets]
        keys = {(2, year) for year in range(1, 31)}
        require(before.keys() == after.keys() == keys, f"Missing annual {metric} in {case}")
        deltas = [after[key][1] - before[key][1] for key in sorted(keys)]
        rows.append(dict(station=station, map_unit=soil, treatment=treatment, metric=metric,
                         rev2_annual_mean=sum(before[k][1] for k in sorted(keys)) / 30,
                         rev3_annual_mean=sum(after[k][1] for k in sorted(keys)) / 30,
                         max_abs_annual_change=max(abs(d) for d in deltas)))
    return rows, (release_identity(a), release_identity(b))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rev2", type=Path, required=True)
    parser.add_argument("--rev3", type=Path, required=True)
    parser.add_argument("--runs-root", type=Path, required=True)
    parser.add_argument("--rev2-binaries", nargs=2, required=True, metavar=("HILLSLOPE_SHA256", "WATERSHED_SHA256"))
    parser.add_argument("--rev3-binaries", nargs=2, required=True, metavar=("HILLSLOPE_SHA256", "WATERSHED_SHA256"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    old, new = [projects(p, args.runs_root) for p in (args.rev2, args.rev3)]
    require(old.keys() == new.keys(), "Unmatched study cases")
    catalog = load_map("palouse-agriculture")
    results, ids = [], set()
    for key in sorted(old):
        rows, identity = compare(old[key], new[key], catalog, key)
        results.extend(rows)
        ids.add(identity)
    require(len(ids) == 1, "Runs mixed native revisions")
    before, after = ids.pop()
    require(before == tuple(args.rev2_binaries) and after == tuple(args.rev3_binaries),
            "Executed release differs from specified source binary digests")
    require(all(a != b for a, b in zip(before, after, strict=True)), "Release binaries did not change")
    write_csv(args.output, results)
    print(json.dumps({"rev2_hill_watershed": before, "rev3_hill_watershed": after, "cases": len(old)}))


if __name__ == "__main__":
    main()
