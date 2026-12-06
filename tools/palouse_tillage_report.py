"""Verify project artifacts and publish the matched Palouse tillage report."""

import argparse
import calendar
import csv
import hashlib
import itertools
import json
import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

from tools.palouse_tillage_validation import MAP_UNITS, STATIONS, TREATMENTS
from wepppy.wepp.interchange.hill_chemistry import _source
from wepppy.wepp.management.managements import load_map
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.reports.agriculture import _Target, _assignments, _physical
from wepppy.wepp.reports.agriculture_fertilizer import _calendar, _catalog_calendar, _executed_calendar, fertilizer_series
from wepppy.wepp.soils.utils import WeppSoilUtil


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def selected_rows(directory, dataset, columns):
    return pq.read_table(directory / (dataset + ".parquet"), columns=columns,
                         filters=[("wepp_id", "=", 2)]).to_pylist()


def verify_drill_geometry(runs, key):
    """Read the active plant and seed-row spacing from the native single-OFE file."""
    management, _ = _read_prepared_management(runs / "p2.man")
    plants = {plant.name: plant.data.pltsp for plant in management.plants}
    refs = {name.strip("'"): int(number) for name, number in
            (line.split() for line in (runs / "cropReferenceNumbers.dat").read_text().splitlines())}
    row_width = .254 if key in {"221", "222"} else .1905
    expected_stand = {28: 20, 31: 18, 32: 12}  # wheat, barley, lentil plants/ft²
    geometry = {}
    for entry in management.years:
        operation = entry.data
        if operation.imngmt != 1:
            continue
        name = operation.itype.loop_name
        crop = refs[name[:8]]
        width, spacing = operation.annualfallow.rw, plants[name]
        require(width == row_width and spacing > 0, f"Unexpected drill geometry for {key}/{name}")
        density = .3048 ** 2 / (width * spacing)
        require(abs(density - expected_stand[crop]) < .02, f"Incorrect stand for {key}/{name}")
        geometry[crop] = [width, spacing]
    return geometry


def daily_evidence(directory, years, layer_count):
    dates = [date(year, 1, 1) + timedelta(days=j)
             for year in years for j in range(365 + calendar.isleap(year))]
    chemistry = selected_rows(directory, "H.wq.daily", ["date", "ofe_id", "soil_layer"])
    expected = [(day, 1, layer) for day in dates for layer in range(1, layer_count + 1)]
    require(sorted((r["date"], r["ofe_id"], r["soil_layer"]) for r in chemistry) == expected,
            "Incomplete or duplicate daily chemistry")
    water = selected_rows(directory, "H.wat", ["year", "julian", "Q", "Area", "ofe_id"])
    concentrations = [f"sedcon_{i}" for i in range(1, 6)]
    events = selected_rows(directory, "H.pass", ["year", "julian", "event", "runvol", *concentrations])
    days = [(d.year, d.timetuple().tm_yday) for d in dates]
    totals = defaultdict(lambda: Counter())
    for source in (water, events):
        source.sort(key=lambda r: (r["year"], r["julian"]))
        require([(r["year"], r["julian"]) for r in source] == days, "Incomplete physical calendar")
    for w, e in zip(water, events, strict=True):
        evidence = totals[w["year"]]
        require(w["ofe_id"] == 1 and math.isfinite(w["Q"]) and w["Q"] >= 0 and w["Area"] > 0, "Invalid daily WAT")
        evidence["wat_mm"] += w["Q"]
        volume = e["runvol"]
        require(e["event"] in {"EVENT", "SUBEVENT", "NO EVENT"}, "Unknown PASS day type")
        if e["event"] == "EVENT":
            require(all(math.isfinite(e[c]) for c in concentrations) and math.isfinite(volume),
                    "Invalid PASS event")
            evidence["event_wat_m3"] += w["Q"] * w["Area"] / 1000
            evidence["pass_m3"] += volume
            evidence["pass_kg"] += volume * sum(e[c] for c in concentrations)
    return totals


def collect(root):
    selection = json.loads((root / "validation-selection.json").read_text())
    station, soil, key = (selection[k] for k in ("station", "map_unit", "treatment"))
    runs, output = root / "wepp/runs", root / "wepp/output"
    directory = output / "interchange"
    catalog = load_map("palouse-agriculture")
    assignments, mapping = _assignments(root, catalog)
    require(mapping == {2: 22} and assignments[2] == catalog[key], "Wrong hillslope assignment")
    target = _Target(key, key, assignments, mapping)
    areas = _physical(target, root)
    driver = [line.split("#")[0].strip() for line in (runs / "p2.run").read_text().splitlines()]
    start, duration = _executed_calendar(runs, 2, [line for line in driver if line])
    require(duration == 30, "Expected 30 years")
    years = range(start, start + duration)
    identities = {(2, year) for year in years}
    require(set(areas) == identities and len(set(areas.values())) == 1, "Annual area or year mismatch")
    for metric in ("runoff", "sediment"):
        require(set(target.measures[metric]) == identities, f"Incomplete {metric}")
    require((runs / "wq-selected-hillslopes.txt").read_text().split() == ["2"], "Wrong chemistry selection")
    require((runs / "p2.err").read_text().count("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY") == 1,
            "Missing or repeated hillslope completion")
    require((runs / "pw0.err").read_text().count("WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY") == 1,
            "Missing watershed completion")
    provenance = json.loads((root / f"soils/{soil}.sol.provenance.json").read_text())
    require(provenance["mukey"] == soil and provenance["soil_sha256"] == digest(root / f"soils/{soil}.sol"),
            "SSURGO source differs from its provenance")
    with (runs / "p2.cli").open() as stream:
        header = [next(stream) for _ in range(5)]
    require(station + ".par" in header[4] and "-r26109" in header[4], "Wrong forcing station or seed")
    source = WeppSoilUtil(str(root / f"soils/{soil}.sol")).obj
    final = WeppSoilUtil(str(runs / "p2.sol")).obj
    src = source["ofes"][0]["horizons"]
    dst = final["ofes"][0]["horizons"]
    require(final["ksflag"] == source["ksflag"] == 1 and final["res_lyr"] == source["res_lyr"],
            "Changed conductivity flag or restrictive layer")
    tillage = catalog[key]["SoilTillage"]
    for a, b in zip(src, dst, strict=True):
        unchanged = set(a) - ({"ksat"} if tillage != "no-till" and a["solthk"] <= 200 else set())
        require(all(a[k] == b[k] for k in unchanged), "Unexpected change in a physical soil horizon")
    surface = {h["ksat"] for h in dst if h["solthk"] <= 200}
    require(any(h["solthk"] == 200 for h in dst), "Missing 200 mm boundary")
    if tillage != "no-till":
        require(len(surface) == 1 and any(f"Palouse {tillage} tillage" in h for h in final["header"]),
                "Missing production conductivity treatment")
    verify_drill_geometry(runs, key)
    calendar_rows = _calendar(runs / "p2.man")
    reference = _catalog_calendar(catalog[key]["ManagementFile"])
    phases = catalog[key]["FertilizerProgram"]["phases"]
    require(len(calendar_rows) == duration and
            all(row == reference[i % len(reference)] for i, row in enumerate(calendar_rows)),
            "Staged management differs from declared rotation")
    ids = {}
    nitrogen, _, verified = fertilizer_series(root, 2, catalog[key], list(years), annual_identities=ids)
    require(verified and set(ids) == set(years), "Unverified dated fertilizer program")
    _, _, _, _, layers = _source(runs / "p2.wq")
    totals = daily_evidence(directory, years, layers[0])
    annual = []
    for i, year in enumerate(years):
        area, runoff = target.measures["runoff"][2, year]
        _, sediment = target.measures["sediment"][2, year]
        v, m = runoff * area * 10, sediment * area
        diagnostic = totals[year]
        require(v >= 0 and m >= 0, "Negative physical annual measure")
        # Native LOSS prints one decimal; the HBP physics also carries float32 rounding.
        for name, native in (("pass_m3", v), ("event_wat_m3", v), ("pass_kg", m)):
            require(abs(diagnostic[name] - native) <= .05 + 2e-6 * native,
                    f"{root.name}/{year}/{name} exceeds native precision")
        annual.append(dict(station=station, map_unit=soil, treatment=key, year=year,
                           simulation_year=i + 1, phase=phases[i % len(phases)]["crop"],
                           runoff_mm=runoff, sediment_t_ha=sediment / 1000,
                           applied_n_kg_ha=nitrogen[year], wat_mm=diagnostic["wat_mm"], pass_volume_error_m3=diagnostic["pass_m3"] - v,
                           event_wat_error_m3=diagnostic["event_wat_m3"] - v,
                           pass_sediment_error_kg=diagnostic["pass_kg"] - m))
    paths = [root / n for n in ["config-manifest.json", "palouse-agriculture.cfg", "landuse/landuse.parquet",
                                "watershed/hillslopes.parquet", f"soils/{soil}.sol",
                                f"soils/{soil}.sol.provenance.json"]]
    paths.extend((root / "climate").glob("*.par"))
    paths += [runs / n for n in ("pw0.err", "pw0.run", "pmetpara.txt", "wepp_ui.txt", "p2.sol", "p2.slp", "p2.cli", "p2.man", "p2.run", "p2.wq", "p2.chm",
                                 "p2.chmmgt", "p2.err", "p2.wq.dailyChemicals.txt", "wq-selected-hillslopes.txt",
                                 "crop", "fert", "pest", "palouse.air", "cropReferenceNumbers.dat")]
    paths += [output / n for n in ["H2.wat.dat", "H2.hbp", "loss_pw0.txt"]]
    paths += [directory / n for n in ["H.wq.daily.parquet", "H.wat.parquet", "H.pass.parquet",
                                     "loss_pw0.all_years.hill.parquet"]]
    paths += [root / "climate/cligen_wepp.log", root / "climate/wepp.inp"]
    hashes = {str(p.relative_to(root)): digest(p) for p in paths}
    case = dict(station=station, map_unit=soil, treatment=key, area_ha=areas[2, start],
                source_mm_h=src[0]["ksat"], applied_mm_h=dst[0]["ksat"], start_year=start,
                cokey=provenance["cokey"], survey_release=provenance["source"]["binding"]["identity"]["release"],
                soil_profile=hashlib.sha256(json.dumps(source["ofes"], sort_keys=True).encode()).hexdigest(),
                climate_hash=hashes["wepp/runs/p2.cli"], slope_hash=hashes["wepp/runs/p2.slp"],
                fertilizer_hash=hashes["wepp/runs/p2.chmmgt"],
                runoff_mm=mean(r["runoff_mm"] for r in annual[3:]),
                sediment_t_ha=mean(r["sediment_t_ha"] for r in annual[3:]))
    return case, annual, dict(**selection, files=hashes)


def compare_witness(root, witness):
    """Compare independent queued executions, excluding the soil build timestamp."""
    require(root.resolve() != witness.resolve(), "Witness must be a separate project")
    a, a_years, a_manifest = collect(root)
    b, b_years, b_manifest = collect(witness)
    require(a == b and a_years == b_years and a_manifest["job"] != b_manifest["job"],
            "Witness selections or annual results differ")
    scope = ["wepp/runs/" + name for name in (
        "p2.run", "p2.cli", "p2.man", "p2.slp", "p2.chm", "p2.chmmgt", "p2.wq",
        "wq-selected-hillslopes.txt", "p2.wq.dailyChemicals.txt", "pmetpara.txt", "wepp_ui.txt")]
    scope += ["wepp/output/H2.wat.dat", "wepp/output/H2.hbp", "wepp/output/loss_pw0.txt"]
    for path in scope:
        require(a_manifest["files"][path] == b_manifest["files"][path], f"Witness mismatch in {path}")
    soil = "wepp/runs/p2.sol"
    decks = [[line for line in (p / soil).read_text().splitlines() if not line.startswith("# Build Date:")]
             for p in (root, witness)]
    require(decks[0] == decks[1], "Witness soil mismatch")
    return dict(primary=a_manifest["job"], witness=b_manifest, exact_input_output_matches=scope,
                soil_ignored_comment="# Build Date:", matched_annual_years=len(a_years),
                max_abs_errors={k: max(abs(r[k]) for r in a_years) for k in
                                ("pass_volume_error_m3", "event_wat_error_m3", "pass_sediment_error_kg")})


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def direction(values):
    a, b, c = values
    if a < b < c:
        return "strict"
    return "ordered tie" if a <= b <= c else "reversal"


def summarize(cases, annual):
    by_case = {(str(c["station"]), int(c["map_unit"]), str(c["treatment"])): c for c in cases}
    triplets = list(itertools.product(STATIONS, MAP_UNITS))
    require(len(cases) == len(by_case) == 36, "Expected 36 unique cases")
    comparisons = []
    scored = [r for r in annual if int(r["simulation_year"]) >= 4]
    by_year = {(str(r["station"]), int(r["map_unit"]), str(r["treatment"]), int(r["simulation_year"])): r
               for r in scored}
    require(len(scored) == len(by_year) == 972, "Expected 972 unique scored records")
    for station in STATIONS:
        require(len({r["climate_hash"] for r in cases if str(r["station"]) == station}) == 1,
                f"Unmatched climate for station {station}")
    require(len({r["slope_hash"] for r in cases}) == 1, "Geometry varies across matrix")
    for soil in MAP_UNITS:
        require(len({(r["cokey"], r["survey_release"], r["soil_profile"]) for r in cases
                     if int(r["map_unit"]) == soil}) == 1, f"Survey source varies for {soil}")
    for station, soil in triplets:
        triple = [by_case[station, soil, k] for k in TREATMENTS]
        for shared in ("area_ha", "soil_profile", "start_year", "climate_hash", "slope_hash", "fertilizer_hash"):
            require(len({r[shared] for r in triple}) == 1, f"Unmatched {shared} for {station}/{soil}")
        n, m, t = [float(r["applied_mm_h"]) for r in triple]
        require(n == float(triple[0]["source_mm_h"]) and math.isclose(m, (n + t)/2, abs_tol=.00011),
                f"Surface treatment mismatch for {station}/{soil}")
        for row in triple:
            treatment = str(row["treatment"])
            for metric in ("runoff_mm", "sediment_t_ha"):
                values = [float(by_year[station, soil, treatment, i][metric]) for i in range(4, 31)]
                require(all(math.isfinite(v) and v >= 0 for v in values) and
                        mean(values) == float(row[metric]), "Case mean differs from retained annual records")
        for year in [0, *range(4, 31)]:
            rows = [by_year[station, soil, k, year] for k in TREATMENTS] if year else triple
            if year:
                require(len({(r["phase"], r["year"]) for r in rows}) == 1, "Unmatched annual phase")
            for metric in ("runoff_mm", "sediment_t_ha"):
                a, b, c = [float(r[metric]) for r in rows]
                comparisons.append(dict(station=station, map_unit=soil, simulation_year=year,
                    phase=rows[0]["phase"] if year else "27-year mean", metric=metric,
                    no_till=a, mulch=b, conventional=c, mulch_minus_no_till=b-a,
                    conventional_minus_mulch=c-b, order=direction((a,b,c))))
    return comparisons


def publish(output, cases, annual):
    comparisons = summarize(cases, annual)
    write_csv(output / "comparisons.csv", comparisons)
    lines = ["# Palouse tillage validation", "", "The comparison scores years 4–30 of the wheat, barley and fallow rotation. "
             "Each treatment includes its catalog field operations, residue management, reference fertilizer and soil conductivity.",
             "", "| Outcome | Window | Strict order | Ordered with ties | Reversals |",
             "|---|---|---:|---:|---:|"]
    for metric, label in [("runoff_mm", "Runoff (mm)"), ("sediment_t_ha", "Sediment (t/ha)")]:
        for yearly, period in [(False, "27-year mean"), (True, "Annual")]:
            counts = Counter(r["order"] for r in comparisons if r["metric"] == metric
                             and bool(r["simulation_year"]) == yearly)
            lines.append(f"| {label} | {period} | {counts['strict']} | {counts['ordered tie']} | {counts['reversal']} |")
    lines += ["", "### Largest annual reversals", ""]
    for metric, unit in (("runoff_mm", "mm"), ("sediment_t_ha", "t/ha")):
        reversals = [row for row in comparisons if row["metric"] == metric and row["simulation_year"]
                     and row["order"] == "reversal"]
        if reversals:
            diff, row, step = min((row[field], i, step) for i, row in enumerate(reversals)
                                  for field, step in (("mulch_minus_no_till", "mulch minus no-till"),
                                                      ("conventional_minus_mulch", "conventional minus mulch")))
            row = reversals[row]
            lines.append(f"- {step.capitalize()} was {diff:.5g} {unit} at station {row['station']}, "
                         f"map unit {row['map_unit']}, year {row['simulation_year']} ({row['phase']}).")
    lines += ["", "Strict order means no-till < mulch till < conventional till. Ordered ties include equal zeroes. "
              "Runoff is delivered event volume normalized by modeled area. Daily WAT also records runoff on days below the delivery threshold.",
              "", "See [case means](cases.csv), [annual records including warm-up](annual.csv), "
              "[signed comparisons and crop phases](comparisons.csv) and the [artifact manifest](manifest.json).",
              "", "The three station realizations share a fixed delineated hillslope. The comparison tests modeled treatment direction. "
              "Absolute field accuracy and the separate contribution of conductivity require independent observations."]
    (output / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--witness", type=Path, help="Independent Pullman/68563/mulch queued project")
    parser.add_argument("--projects", nargs="+", type=Path)
    args = parser.parse_args()
    if not args.projects:
        with (args.output / "cases.csv").open() as c, (args.output / "annual.csv").open() as a:
            publish(args.output, list(csv.DictReader(c)), list(csv.DictReader(a)))
        return
    cases, annual, manifest = [], [], []
    for root in args.projects:
        case, rows, record = collect(root.absolute())
        cases.append(case)
        annual.extend(rows)
        manifest.append(record)
    summarize(cases, annual)
    if args.witness is None:
        parser.error("--projects requires a separate --witness")
    sentinel = next(p for p, c in zip(args.projects, cases, strict=True)
                    if (c["station"], c["map_unit"], c["treatment"]) == ("456789", 68563, "82"))
    parity = compare_witness(sentinel.absolute(), args.witness.absolute())
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "witness.json").write_text(json.dumps(parity, indent=2) + "\n")
    write_csv(args.output / "cases.csv", cases)
    write_csv(args.output / "annual.csv", annual)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    publish(args.output, cases, annual)


if __name__ == "__main__":
    main()
