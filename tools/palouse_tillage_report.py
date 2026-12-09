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
from functools import lru_cache
from pathlib import Path
from statistics import mean

import pyarrow.parquet as pq

from tools.palouse_native_budget import (
    FALLOW_CYCLES, check_harvests, digest, require, verify_native_ledger,
)
from tools.palouse_tillage_validation import FALLOW_KEYS, FALLOW_TREATMENTS, MAP_UNITS, STATIONS, TREATMENTS
from wepppy.wepp.interchange.hill_chemistry import _source
from wepppy.wepp.management.managements import WEPPPY_MAN_DIR, load_map
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.reports.agriculture import _Target, _assignments, _physical
from wepppy.wepp.reports.agriculture_chemistry import chemistry_series
from wepppy.wepp.reports.agriculture_fertilizer import _applications, _calendar, _catalog_calendar, _executed_calendar, fertilizer_series
from wepppy.wepp.soils.utils import WeppSoilUtil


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


def surface_sequences(path):
    """Resolve surface operations through the active year and rotation references."""
    management, _ = _read_prepared_management(path)
    surfaces = {s.name: tuple((op.mdate.julian, op.op.loop_name, op.tildep, op.typtil) for op in s.data)
                for s in management.surfs}
    phases = {y.name: surfaces.get(y.data.tilseq.loop_name, ()) for y in management.years}
    return [tuple(phases[r.loop_name] for r in year[0].manindx)
            for rotation in management.man.loops for year in rotation.years]


@lru_cache(maxsize=32)
def catalog_surfaces(filename):
    return surface_sequences(Path(WEPPPY_MAN_DIR) / filename)


def verify_fallow_operations(runs, record):
    actual = surface_sequences(runs / "p2.man")
    source = catalog_surfaces(record["ManagementFile"])
    require(len(actual) == 30 and all(year == source[i % len(source)] for i, year in enumerate(actual)),
            "Prepared tillage operations differ from the catalog cycle")
    for i, year in enumerate(actual):
        for operations in year:
            days = [op[0] for op in operations]
            require(days == sorted(set(days)), f"Duplicate or out-of-order tillage dates in year {i+1}")
        phases = record["FertilizerProgram"]["phases"]
        crop = phases[i % len(phases)]["crop"]
        if record["SoilTillage"] == "conventional" and crop in ("spring barley", "spring lentil"):
            require([(op[0], op[1]) for op in year[0][:2]] == [(114, "HASP"), (115, "DRDDO")],
                    f"Spring seedbed and drill operations missing in year {i+1}")


def daily_evidence(directory, years, layer_count):
    dates = [date(year, 1, 1) + timedelta(days=j)
             for year in years for j in range(365 + calendar.isleap(year))]
    chemistry = selected_rows(directory, "H.wq.daily", ["date", "ofe_id", "soil_layer", "uptake_n"])
    expected = [(day, 1, layer) for day in dates for layer in range(1, layer_count + 1)]
    require(sorted((r["date"], r["ofe_id"], r["soil_layer"]) for r in chemistry) == expected,
            "Incomplete or duplicate daily chemistry")
    water = selected_rows(directory, "H.wat", ["year", "julian", "Q", "Area", "ofe_id"])
    concentrations = [f"sedcon_{i}" for i in range(1, 6)]
    events = selected_rows(directory, "H.pass", ["year", "julian", "event", "runvol", *concentrations])
    days = [(d.year, d.timetuple().tm_yday) for d in dates]
    totals = defaultdict(lambda: Counter())
    for row in chemistry:
        require(math.isfinite(row["uptake_n"]) and row["uptake_n"] >= 0, "Invalid profile plant N uptake")
        totals[row["date"].year]["uptake_n_kg_ha"] += row["uptake_n"]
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


def scored_fallow_cover(directory, fallow_years):
    """Give each scored fallow year equal weight despite uneven sampling of native element records."""
    by_year = defaultdict(list)
    rows = selected_rows(directory, "H.element", ["year", "month", "IntCov", "LivBio"])
    for row in rows:
        if row["year"] in fallow_years and 5 <= row["month"] <= 8:
            require(row["LivBio"] == 0, "Live biomass during managed summer fallow")
            cover = row["IntCov"]
            require(math.isfinite(cover) and 0 <= cover <= 100, "Interrill cover outside 0–100 percent")
            by_year[row["year"]].append(cover)
    require(set(by_year) == set(fallow_years), "Missing summer fallow cover observations")
    return mean(mean(values) for values in by_year.values())


def read_soil_profiles(root, soil, tillage):
    """Verify the active soil profile produced by the production prep path."""
    runs = root / "wepp/runs"
    source = WeppSoilUtil(str(root / f"soils/{soil}.sol")).obj
    final = WeppSoilUtil(str(runs / "p2.sol")).obj
    src = source["ofes"][0]["horizons"]
    dst = final["ofes"][0]["horizons"]
    require(final["ksflag"] == source["ksflag"] == 1 and final["res_lyr"] == source["res_lyr"],
            "Changed conductivity flag or restrictive layer")
    for a, b in zip(src, dst, strict=True):
        unchanged = set(a) - ({"ksat"} if tillage in ("mulch", "conventional") and a["solthk"] <= 200 else set())
        require(all(a[k] == b[k] for k in unchanged), "Unexpected change in a physical soil horizon")
    surface = {h["ksat"] for h in dst if h["solthk"] <= 200}
    require(any(h["solthk"] == 200 for h in dst), "Missing 200 mm boundary")
    if tillage in ("mulch", "conventional"):
        require(len(surface) == 1 and any(f"Palouse {tillage} tillage" in h for h in final["header"]),
                "Missing production conductivity treatment")
    return source["ofes"], final["ofes"]


def soil_digest(ofes):
    return hashlib.sha256(json.dumps(ofes, sort_keys=True).encode()).hexdigest()


def qualify_fallow_budget(root, selection, checker, *, harvests=None):
    """Qualify raw hillslope N/P even when watershed interchange cannot publish."""
    key = str(selection["treatment"])
    runs = root / "wepp/runs"
    require(checker is not None and checker.is_file(), "Expanded matrix requires the paired WEPP budget checker")
    if harvests is None:
        count = next(n for n, pairs in FALLOW_TREATMENTS.items() if any(key in pair for pair in pairs))
        _, harvests = check_harvests(runs, FALLOW_CYCLES[count])
    staged, _ = _applications(runs, 2)
    events = {day: dose for (day, _, _), dose in staged.items()}
    require(len(staged) == len(events), "Multiple fertilizers on one day")
    applied, exported, ledger_hash, closure = verify_native_ledger(
        root, selection["binary"], events, harvests, checker, None,
    )
    budget = dict(ledger_sha256=ledger_hash, checker_sha256=digest(checker), closure=closure)
    return applied, exported, budget


def collect(root, checker=None):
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
    source, final = read_soil_profiles(root, soil, catalog[key]["SoilTillage"])
    src, dst = source[0]["horizons"], final[0]["horizons"]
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
    is_frequency = key in FALLOW_KEYS
    chemistry = {}
    if is_frequency:
        verify_fallow_operations(runs, catalog[key])
        chemistry = chemistry_series(directory / "H.wq.daily.parquet", {2}).get(2, {})
        require(set(chemistry) == set(years), "Missing chemistry year")
    budget = {}
    measured_harvests = {}
    if is_frequency:
        frequency = next(n for n, pairs in FALLOW_TREATMENTS.items() if any(key in pair for pair in pairs))
        crops, yields = check_harvests(runs, FALLOW_CYCLES[frequency])
        measured_harvests = {day.year: (crops[day], mass * 10) for day, mass in yields.items()}
        applied, exported, budget = qualify_fallow_budget(root, selection, checker, harvests=yields)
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
        if is_frequency:
            crop, grain_t_ha = measured_harvests.get(year, (None, None))
            annual[-1].update(harvest_crop=crop, grain_t_ha=grain_t_ha)
            annual[-1]["uptake_n_kg_ha"] = diagnostic["uptake_n_kg_ha"]
            annual[-1]["harvested_n_kg_ha"] = sum(v for d, v in exported[1].items() if d.year == year)
            annual[-1]["harvested_p_kg_ha"] = sum(v for d, v in exported[2].items() if d.year == year)
            require(math.isclose(sum(v for d, v in applied.items() if d.year == year), nitrogen[year],
                                 abs_tol=.0001), f"Applied N differs from replay in year {year}")
            for flux in ("runoff_n", "sediment_n", "vertical_n", "runoff_p", "sediment_p", "vertical_p"):
                value = chemistry[year][flux]
                require(math.isfinite(value) and value >= 0, f"Invalid {flux} in year {year}")
                annual[-1][flux + "_kg_ha"] = value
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
    scored = annual[10:] if is_frequency else annual[3:]
    case = dict(station=station, map_unit=soil, treatment=key, area_ha=areas[2, start],
                source_mm_h=src[0]["ksat"], applied_mm_h=dst[0]["ksat"], start_year=start,
                cokey=provenance["cokey"], survey_release=provenance["source"]["binding"]["identity"]["release"],
                soil_profile=soil_digest(source),
                climate_hash=hashes["wepp/runs/p2.cli"], slope_hash=hashes["wepp/runs/p2.slp"],
                fertilizer_hash=hashes["wepp/runs/p2.chmmgt"],
                runoff_mm=mean(r["runoff_mm"] for r in scored),
                sediment_t_ha=mean(r["sediment_t_ha"] for r in scored))
    if is_frequency:
        fallow_years = {r["year"] for r in scored if r["phase"] == "summer fallow"}
        case["summer_fallow_interrill_cover_pct"] = scored_fallow_cover(directory, fallow_years)
        case.update(tillage=catalog[key]["SoilTillage"], physical_soil=soil_digest(final),
                    physical_management=hashes["wepp/runs/p2.man"])
        for metric in ("applied_n_kg_ha", "uptake_n_kg_ha", "harvested_n_kg_ha", "harvested_p_kg_ha", "runoff_n_kg_ha", "sediment_n_kg_ha", "vertical_n_kg_ha",
                       "runoff_p_kg_ha", "sediment_p_kg_ha", "vertical_p_kg_ha"):
            case[metric] = mean(r[metric] for r in scored)
    evidence = dict(**selection, files=hashes)
    if is_frequency:
        evidence["native_budget"] = budget
    return case, annual, evidence


def compare_witness_records(first, second):
    """Measure rounding in the production four-thread sum of daily nutrient exports."""
    require(first.keys() == second.keys(), "Witness output fields differ")
    export_columns = {f"{route}_{nutrient}_kg_ha" for route in ("runoff", "sediment", "vertical")
                      for nutrient in ("n", "p")}
    observed = {}
    for key, value in first.items():
        other = second[key]
        if key in export_columns:
            step = max(math.ulp(value), math.ulp(other))
            difference = abs(value - other)
            require(difference <= 4 * step, f"Witness {key} differs by more than four binary64 ULPs")
            observed[key] = difference
        else:
            require(value == other, f"Witness {key} differs")
    return observed


def compare_witness(root, witness, checker=None):
    """Compare independent queued executions, excluding the soil build timestamp."""
    require(root.resolve() != witness.resolve(), "Witness must be a separate project")
    a, a_years, a_manifest = collect(root, checker)
    b, b_years, b_manifest = collect(witness, checker)
    require(a_manifest["job"] != b_manifest["job"], "Witness must have an independent RQ job")
    rounding = [compare_witness_records(a, b)]
    rounding.extend(compare_witness_records(x, y) for x, y in zip(a_years, b_years, strict=True))
    scope = ["wepp/runs/" + name for name in (
        "p2.run", "p2.cli", "p2.man", "p2.slp", "p2.chm", "p2.chmmgt", "p2.wq",
        "wq-selected-hillslopes.txt", "p2.wq.dailyChemicals.txt", "pmetpara.txt", "wepp_ui.txt")]
    scope += ["wepp/output/H2.wat.dat", "wepp/output/H2.hbp", "wepp/output/loss_pw0.txt"]
    for path in scope:
        require(a_manifest["files"][path] == b_manifest["files"][path], f"Witness mismatch in {path}")
    if checker:
        require(a_manifest["native_budget"] == b_manifest["native_budget"],
                "Witness nutrient ledger differs from original")
    soil = "wepp/runs/p2.sol"
    decks = [[line for line in (p / soil).read_text().splitlines() if not line.startswith("# Build Date:")]
             for p in (root, witness)]
    require(decks[0] == decks[1], "Witness soil mismatch")
    return dict(primary=a_manifest["job"], witness=b_manifest, exact_input_output_matches=scope,
                soil_ignored_comment="# Build Date:", matched_annual_years=len(a_years),
                max_derived_export_difference_kg_ha={k: max(r[k] for r in rounding) for k in rounding[0]},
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


def failed_identities(failed_cases):
    ids = set()
    for record in failed_cases:
        require(all(record.get(k) for k in ("runid", "station", "map_unit", "treatment", "stage", "reason")),
                "Each failed case must identify the run, selection, failed stage and reason")
        ids.add((str(record["station"]), int(record["map_unit"]), str(record["treatment"])))
    require(len(ids) == len(failed_cases), "Duplicate failed case")
    return ids


def summarize(cases, annual, *, fallow_matrix=False, failed_cases=()):
    if fallow_matrix:
        groups = [(n, level, keys) for n, pairs in FALLOW_TREATMENTS.items()
                  for level, keys in zip(("Reference", "Reduced"), zip(*pairs), strict=True)]
        first = 11
    else:
        groups = [(None, None, TREATMENTS)]
        first = 4
    by_case = {(str(c["station"]), int(c["map_unit"]), str(c["treatment"])): c for c in cases}
    triplets = list(itertools.product(STATIONS, MAP_UNITS))
    expected = {(station, soil, treatment) for station, soil in triplets
                for _, _, triple in groups for treatment in triple}
    failed = failed_identities(failed_cases)
    require(len(cases) == len(by_case) and not failed.intersection(by_case) and (set(by_case) | failed) == expected,
            f"Expected {len(expected)} unique cases across verified results and documented failures")
    comparisons = []
    scored = [r for r in annual if int(r["simulation_year"]) >= first]
    by_year = {(str(r["station"]), int(r["map_unit"]), str(r["treatment"]), int(r["simulation_year"])): r
               for r in scored}
    expected_years = {(*key, y) for key in by_case for y in range(first, 31)}
    require(len(scored) == len(by_year) and set(by_year) == expected_years,
            f"Expected {len(expected_years)} unique scored records")
    for station in STATIONS:
        require(len({r["climate_hash"] for r in cases if str(r["station"]) == station}) <= 1,
                f"Unmatched climate for station {station}")
    require(len({r["slope_hash"] for r in cases}) == 1, "Geometry varies across matrix")
    for soil in MAP_UNITS:
        require(len({(r["cokey"], r["survey_release"], r["soil_profile"]) for r in cases
                     if int(r["map_unit"]) == soil}) <= 1, f"Survey source varies for {soil}")
    if fallow_matrix:
        for station, soil in triplets:
            for pairs in FALLOW_TREATMENTS.values():
                for ref, red in pairs:
                    if any((station, soil, k) in failed for k in (ref, red)):
                        continue
                    a, b = by_case[station, soil, ref], by_case[station, soil, red]
                    require(all(a[k] == b[k] for k in ("physical_management", "physical_soil", "area_ha",
                                                       "slope_hash", "climate_hash", "start_year")),
                            f"Fertilizer pair has mismatched physical inputs: {station}/{soil}/{ref}/{red}")
                    for year in range(first, 31):
                        n = float(by_year[station, soil, ref, year]["applied_n_kg_ha"])
                        reduced = float(by_year[station, soil, red, year]["applied_n_kg_ha"])
                        require(math.isclose(n / 2, reduced, abs_tol=1e-6), "Rate pair differs from half N")
    for (station, soil), (count, level, keys) in itertools.product(triplets, groups):
        if any((station, soil, k) in failed for k in keys):
            continue
        triple = [by_case[station, soil, k] for k in keys]
        for shared in ("area_ha", "soil_profile", "start_year", "climate_hash", "slope_hash", "fertilizer_hash"):
            require(len({r[shared] for r in triple}) == 1, f"Unmatched {shared} for {station}/{soil}")
        n, m, t = [float(r["applied_mm_h"]) for r in triple]
        require(n == float(triple[0]["source_mm_h"]) and math.isclose(m, (n + t)/2, abs_tol=.00011),
                f"Surface treatment mismatch for {station}/{soil}")
        for row in triple:
            treatment = str(row["treatment"])
            for metric in ("runoff_mm", "sediment_t_ha"):
                values = [float(by_year[station, soil, treatment, i][metric]) for i in range(first, 31)]
                require(all(math.isfinite(v) and v >= 0 for v in values) and
                        mean(values) == float(row[metric]), "Case mean differs from retained annual records")
        for year in [0, *range(first, 31)]:
            rows = [by_year[station, soil, k, year] for k in keys] if year else triple
            if year:
                require(len({(r["phase"], r["year"]) for r in rows}) == 1, "Unmatched annual phase")
            for metric in ("runoff_mm", "sediment_t_ha"):
                a, b, c = [float(r[metric]) for r in rows]
                identifiers = {"fallow_years_per_decade": count, "n_level": level} if fallow_matrix else {}
                comparisons.append(dict(**identifiers, station=station, map_unit=soil, simulation_year=year,
                    phase=rows[0]["phase"] if year else f"{31-first}-year mean", metric=metric,
                    no_till=a, mulch=b, conventional=c, mulch_minus_no_till=b-a,
                    conventional_minus_mulch=c-b, order=direction((a,b,c))))
    return comparisons


def harvest_summary(annual):
    """Group measured harvests by climate and N level over two complete rotation decades."""
    levels = {key: level for pairs in FALLOW_TREATMENTS.values() for pair in pairs
              for key, level in zip(pair, ("Reference", "Reduced"), strict=True)}
    names = {"winter wheat": "W", "spring barley": "B", "spring lentil": "L"}
    grouped = defaultdict(list)
    for row in annual:
        if int(row["simulation_year"]) <= 10:
            continue
        crop, grain = row["harvest_crop"], row["grain_t_ha"]
        if row["phase"] == "summer fallow":
            require(crop in ("", None) and grain in ("", None), "Unexpected grain harvest during fallow")
            continue
        require(crop == names[row["phase"]] and grain not in ("", None), "Missing or mismatched grain harvest")
        value = float(grain)
        require(math.isfinite(value) and value > 0, "Invalid grain yield")
        grouped[str(row["station"]), crop, levels[str(row["treatment"])]].append(value)
    return grouped


def append_harvest_results(lines, annual):
    grouped = harvest_summary(annual)
    lines.extend(["", "## Harvested grain and pulse yields", "",
                  "Entries give the mean and range in metric tonnes per harvested hectare for years 11–30. "
                  "Each simulated harvest counts once. Comparisons span the same soils, tillage treatments "
                  "and crop years at both N levels. Fallow years contribute zero harvests.", "",
                  "| Climate | Crop | Harvests per N level | Reference N, mean (range) | Reduced N, mean (range) |",
                  "| --- | --- | ---: | --- | --- |"])
    climates = {"454338": "LaCrosse", "456789": "Pullman", "106152": "Moscow"}
    for station in STATIONS:
        for code, crop in (("W", "Winter wheat"), ("B", "Spring barley"), ("L", "Spring lentil")):
            cells = []
            for level in ("Reference", "Reduced"):
                values = grouped[station, code, level]
                require(values, f"Missing scored harvests for {station}/{crop}/{level}")
                cells.append(f"{mean(values):.2f} ({min(values):.2f}–{max(values):.2f})")
            ref = grouped[station, code, "Reference"]
            reduced = grouped[station, code, "Reduced"]
            require(len(ref) == len(reduced), "Unpaired harvest counts")
            lines.append(f"| {climates[station]} | {crop} | {len(ref)} | {cells[0]} | {cells[1]} |")
    lines.extend(["", "Pacific Northwest Extension reports regional average winter wheat yields of about "
                  "3.0–6.1 t/ha in the intermediate rainfall zone and 6.4–7.1 t/ha in the high rainfall zone. "
                  "For spring barley the corresponding ranges are about 1.9–4.0 and 2.7–4.0 t/ha. "
                  "These regional averages give context for the fixed simulated crop calendars and fertilizer rates. "
                  "Individual harvests can fall outside them. "
                  "[Pacific Northwest Extension, Table 1](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4475-sku-PNW730.pdf#page=6)"])


def append_fertilizer_results(lines, cases):
    by_key = {(str(r["station"]), int(r["map_unit"]), str(r["treatment"])): r for r in cases}
    pairs = [(by_key[s, m, a], by_key[s, m, b]) for s in STATIONS for m in MAP_UNITS
             for treatments in FALLOW_TREATMENTS.values() for a, b in treatments]
    lines.extend(["", "## Response to halving cereal nitrogen", "",
                  "Each pair shares climate, soil, crop sequence and tillage. Means weight all paired "
                  "cases equally. The last column counts pairs with a higher 20-year mean under Reduced N.", "",
                  "| Annual measure | Reference N | Reduced N | Higher under Reduced N |",
                  "| --- | ---: | ---: | ---: |"])
    measures = [
        ("runoff_mm", "Runoff (mm/yr)"), ("sediment_t_ha", "Delivered sediment (t/ha/yr)"),
        ("uptake_n_kg_ha", "Crop N uptake (kg/ha/yr)"),
        ("runoff_n_kg_ha", "Dissolved N in runoff (kg/ha/yr)"),
        ("sediment_n_kg_ha", "Sediment-associated N (kg/ha/yr)"),
        ("vertical_n_kg_ha", "N crossing the bottom soil layer (kg/ha/yr)"),
        ("runoff_p_kg_ha", "Dissolved P in runoff (kg/ha/yr)"),
        ("sediment_p_kg_ha", "Sediment-associated P (kg/ha/yr)"),
    ]
    for metric, label in measures:
        values = [(float(ref[metric]), float(red[metric])) for ref, red in pairs]
        require(all(math.isfinite(x) and x >= 0 for pair in values for x in pair), f"Invalid {label}")
        ref_mean, red_mean = (mean(column) for column in zip(*values))
        higher = sum(red > ref for ref, red in values)
        lines.append(f"| {label} | {ref_mean:.3f} | {red_mean:.3f} | {higher} / {len(pairs)} |")
    lines.extend(["", "Sediment-associated nutrients move with eroded soil. A lower fertilizer dose can "
                  "coincide with more sediment loss when modeled crop growth and ground cover decline. "
                  "Dissolved runoff and deep drainage follow different pathways. These paired outcomes "
                  "include the model's crop and water responses over two full decades."])


def plot_fallow_comparisons(output, comparisons):
    """Show modeled site-to-site spread beside the mean for each tillage and fertilizer combination."""
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10.5, 6.5), layout="constrained")
    axes = fig.subplots(2, 3, sharey="row", sharex=True)
    means = [r for r in comparisons if r["simulation_year"] == 0]
    columns = ("no_till", "mulch", "conventional")
    for col, frequency in enumerate(FALLOW_TREATMENTS):
        axes[0, col].set_title(f"{frequency} fallow years in 10")
        for row, (metric, label) in enumerate((("runoff_mm", "Runoff (mm/year)"),
                                              ("sediment_t_ha", "Delivered sediment (t/ha/year)"))):
            axis = axes[row, col]
            for level, offset, color in (("Reference", -0.07, "#195380"), ("Reduced", 0.07, "#ad4a17")):
                sites = [r for r in means if r["metric"] == metric and r["fallow_years_per_decade"] == frequency
                         and r["n_level"] == level]
                x = [j + offset for j in range(3)]
                for site in sites:
                    axis.scatter(x, [site[key] for key in columns], color=color, s=12, alpha=0.3)
                axis.plot(x, [mean(site[key] for site in sites) for key in columns],
                          color=color, marker="D", linewidth=2, label=f"{level} N")
            axis.set_xticks(range(3), ["No-till", "Mulch", "Conventional"])
            axis.grid(axis="y", alpha=0.2)
            if col == 0:
                axis.set_ylabel(label)
    if all(r[k] > 0 for r in means if r["metric"] == "sediment_t_ha" for k in columns):
        axes[1, 0].set_yscale("log")
        axes[1, 0].set_ylabel("Delivered sediment (t/ha/year, log scale)")
    axes[0, 0].legend(frameon=False)
    fig.savefig(output / "tillage-comparisons.png", dpi=155)


def pcw_section(output):
    """Show the independently scored Pullman annual trials when their receipts are present."""
    with (output / "pcw-annual.csv").open() as stream:
        annual = list(csv.DictReader(stream))
    receipts = json.loads((output / "pcw-receipts.json").read_text())
    sites = {(str(station), int(soil)) for station in STATIONS for soil in MAP_UNITS}
    expected = {(station, soil, key) for station, soil in sites for key in range(223, 229)}
    groups = defaultdict(list)
    for row in annual:
        groups[row["station"], int(row["map_unit"]), int(row["treatment"])].append(row)
    require(set(groups) == expected and all(
        [int(r["year"]) for r in years] == list(range(1, 31)) for years in groups.values()),
        "Incomplete PCW annual case inventory")
    require(len(receipts) == len(expected) and
            {(str(r["station"]), int(r["map_unit"]), int(r["treatment"])) for r in receipts} == expected,
            "Incomplete PCW receipts")
    lines = ["## Annual cropping · winter wheat, spring barley and field pea", "",
             "Each case begins with winter wheat. Means include ten harvests of each crop over 30 years, "
             "including the initial wheat. Reference applies 90 lb N/ac to wheat after pea and 60 to barley "
             "after wheat. Reduced applies 45 and 30. Pea receives zero direct N. The wheat rates are provisional.", ""]
    for title, selected in (("Regional means across twelve climate–soil combinations", sites),
                            ("Pullman on SSURGO map unit 68563", {("456789", 68563)})):
        lines.extend(["### " + title, "",
                      "| Key | Tillage | N | Wheat (t/ha) | Barley (t/ha) | Pea (t/ha) | "
                      "Runoff (mm/yr) | Sediment (t/ha/yr) |", "|---:|---|---|---:|---:|---:|---:|---:|"])
        for key in range(223, 229):
            years = [row for station, soil in sorted(selected) for row in groups[station, soil, key]]
            yields = [mean(float(r["grain_t_ha"]) for r in years if r["crop"] == crop)
                      for crop in ("winter wheat", "spring barley", "field pea")]
            lines.append(f"| {key} | {years[0]['tillage']} | {years[0]['level']} | "
                         f"{yields[0]:.2f} | {yields[1]:.2f} | {yields[2]:.2f} | "
                         f"{mean(float(r['runoff_mm']) for r in years):.1f} | "
                         f"{mean(float(r['sediment_t_ha']) for r in years):.3f} |")
        lines.append("")
    passed = sum(s["period"] == "passed" and s["daily"] == "passed"
                 for r in receipts for s in r["closure"].values())
    positive = sum(all(float(r[k]) > 0 for k in ("grain_t_ha", "harvest_n_kg_ha", "harvest_p_kg_ha"))
                   for r in annual)
    autumns = [float(r["autumn_wheat_max_live_kg_m2"]) for r in annual if r["crop"] == "field pea"]
    lines.extend([f"Of {len(annual):,} harvests, {positive:,} produced measurable grain and exported N and P. "
                  f"{passed} of {2*len(receipts)} nutrient checks passed both daily and full-period tolerances. "
                  f"After pea harvest, wheat showed autumn growth in {sum(v > 0 for v in autumns)} of "
                  f"{len(autumns)} seasons. Runoff and sediment are 30-year means from event output at the "
                  "hillslope outlet. PCW cropped rows are 0.8–1.2 m wide. The regional fallow decks use narrower "
                  "drills. Sowing dates and geometry vary with tillage, and the modeled yields lack field calibration. "
                  "[Annual harvests](pcw-annual.csv) · [Native receipts](pcw-receipts.json)", "",
                  "## Annual cropping · spring lentil and winter wheat", "",
                  "The Hangman mixed-tillage pair remains a separate annual option (222 Reference, 221 Reduced). "
                  "The earlier yield investigation found that the original calendar planted and harvested wheat "
                  "on the same simulated day. Correcting the calendar restored wheat yield. "
                  "The regional PCW comparison above uses the supplied three-crop sequence.", ""])
    return lines


def publish(output, cases, annual, *, fallow_matrix=False, failed_cases=()):
    comparisons = summarize(cases, annual, fallow_matrix=fallow_matrix, failed_cases=failed_cases)
    write_csv(output / "comparisons.csv", comparisons)
    lines = ["# Palouse tillage validation", "", "The comparison scores years 4–30 of the wheat, barley and fallow rotation. "
             "Each treatment includes its catalog field operations, residue management, reference fertilizer and soil conductivity.",
             "", "| Outcome | Window | Strict order | Ordered with ties | Reversals |",
             "|---|---|---:|---:|---:|"]
    mean_label = "27-year mean"
    if fallow_matrix:
        mean_label = "20-year mean"
        eligible = sum(r["simulation_year"] == 0 and r["metric"] == "runoff_mm" for r in comparisons)
        status = (f"{len(failed_cases)} {'run' if len(failed_cases) == 1 else 'runs'} failed. Regional qualification is incomplete. "
                  "Each comparison uses only station–soil combinations with all three tillage systems. "
                  "The failed-case register identifies every excluded run and its failed stage."
                  if failed_cases else "All regional runs completed.")
        lines = ["# Palouse fallow rotation tillage study", "",
                 "The study crosses three station climates, four SSURGO soils, three fallow frequencies, "
                 f"three tillage systems and two fertilizer rates. {len(cases)} of 216 thirty-year runs supplied "
                 f"usable production outputs, yielding {eligible} of 72 matched tillage comparisons. {status} "
                 "Results below use years 11–30, two complete ten-year cycles after "
                 "a ten-year warm-up. The native field operations and production surface conductivities "
                 "vary together across tillage systems.", "",
                 "| Outcome | Window | Strict order | Ordered with ties | Reversals |",
                 "|---|---|---:|---:|---:|"]
    if cases and "replay_release" in cases[0]:
        releases = {(r["replay_release"], str(r["release_revision"])) for r in cases}
        require(len(releases) == 1, "Mixed native releases in the replay report")
        binary, revision = releases.pop()
        lines[2:2] = [f"**{binary}, revision {revision}.** Each case replays the regional project's prepared "
                      "inputs with the vendored hillslope and watershed binaries. Climate and soil come from "
                      "the archived project. Crop management and fertilizer schedules were regenerated from "
                      "the selected catalog and checked against the prepared inputs.", ""]
    for metric, label in [("runoff_mm", "Runoff (mm)"), ("sediment_t_ha", "Sediment (t/ha)")]:
        for yearly, period in [(False, mean_label), (True, "Annual")]:
            counts = Counter(r["order"] for r in comparisons if r["metric"] == metric
                             and bool(r["simulation_year"]) == yearly)
            lines.append(f"| {label} | {period} | {counts['strict']} | {counts['ordered tie']} | {counts['reversal']} |")
    if fallow_matrix:
        if (output / "pcw-annual.csv").exists():
            lines[0] = "# Palouse Agriculture crop rotation study"
            lines[2:2] = pcw_section(output) + ["## Regional study of cropping with managed fallow", ""]
        lines += ["", "## Treatment means by crop rotation", "",
                  "Entries average the same eligible station–soil combinations across the three tillage treatments within each frequency and N rate. "
                  "Annual N applications are grouped by calendar year. "
                  "Water and sediment refer to hillslope delivery. Surface N export combines dissolved "
                  "runoff and sediment-associated N, and vertical N is flux across the bottom soil layer."]
        header = ["| Fallows per decade | N level | Matched sites (of 12) | Tillage | N applied (kg/ha/yr) | Runoff (mm/yr) | "
                  "Sediment (t/ha/yr) | Plant N uptake (kg/ha/yr) | Surface N (kg/ha/yr) | Vertical N (kg/ha/yr) |",
                  "|---:|---|---:|---|---:|---:|---:|---:|---:|---:|"]
        titles = {2: "Wheat, barley, lentil, barley and fallow · two fallows in ten",
                  3: "Wheat and barley · three fallows in ten",
                  5: "Winter wheat alternating with fallow · five fallows in ten"}
        for count, pairs in FALLOW_TREATMENTS.items():
            lines += ["", "### " + titles[count], "", *header]
            for level, keys in zip(("Reference", "Reduced"), zip(*pairs), strict=True):
                sites = {(str(r["station"]), int(r["map_unit"])) for r in comparisons
                         if not r["simulation_year"] and r["metric"] == "runoff_mm"
                         and r["fallow_years_per_decade"] == count and r["n_level"] == level}
                if not sites:
                    lines.append(f"| {count} | {level} | 0 | — | — | — | — | — | — | — |")
                    continue
                for tillage, key in zip(("No-till", "Mulch", "Conventional"), keys, strict=True):
                    rows = [r for r in cases if str(r["treatment"]) == key
                            and (str(r["station"]), int(r["map_unit"])) in sites]
                    def avg(field):
                        return mean(float(r[field]) for r in rows)
                    surface_n = avg("runoff_n_kg_ha") + avg("sediment_n_kg_ha")
                    lines.append(f"| {count} | {level} | {len(sites)} | {tillage} | {avg('applied_n_kg_ha'):.2f} | "
                                 f"{avg('runoff_mm'):.2f} | {avg('sediment_t_ha'):.4f} | "
                                 f"{avg('uptake_n_kg_ha'):.2f} | {surface_n:.3f} | {avg('vertical_n_kg_ha'):.3f} |")
    lines += ["", "### Largest annual reversals", ""]
    for metric, unit in (("runoff_mm", "mm"), ("sediment_t_ha", "t/ha")):
        reversals = [row for row in comparisons if row["metric"] == metric and row["simulation_year"]
                     and row["order"] == "reversal"]
        if reversals:
            diff, row, step = min((row[field], i, step) for i, row in enumerate(reversals)
                                  for field, step in (("mulch_minus_no_till", "mulch minus no-till"),
                                                      ("conventional_minus_mulch", "conventional minus mulch")))
            row = reversals[row]
            treatment = (f", {row['fallow_years_per_decade']} fallows in ten, {row['n_level']} N"
                         if fallow_matrix else "")
            lines.append(f"- {step.capitalize()} was {diff:.5g} {unit} at station {row['station']}, "
                         f"map unit {row['map_unit']}, year {row['simulation_year']} ({row['phase']}{treatment}).")
    lines += ["", "Strict order means no-till < mulch till < conventional till. Ordered ties include equal zeroes. "
              "Runoff is delivered event volume normalized by modeled area. Daily WAT also records runoff on days below the delivery threshold.",
              "", "See [case means](cases.csv), [annual records including warm-up](annual.csv), "
              "[signed comparisons and crop phases](comparisons.csv) and the [artifact manifest](manifest.json).",
              "", "The three station realizations share a fixed delineated hillslope. The comparison tests modeled treatment direction. "
              "Absolute field accuracy and the separate contribution of conductivity require independent observations."]
    if failed_cases:
        lines += ["", "## Cases with incomplete production outputs", "",
                  "| Run | Failed stage | Reason |", "|---|---|---|"]
        for record in failed_cases:
            lines.append(f"| {record['runid']} | {record['stage']} | {record['reason']} |")
        lines += ["", "The [failed-case register](failed-cases.json) retains individual receipts, "
                  "including any independent checks possible on completed raw hillslope outputs."]
    if fallow_matrix and not failed_cases and any("grain_t_ha" in r for r in annual):
        if all("summer_fallow_interrill_cover_pct" in c for c in cases):
            cover = [mean(float(c["summer_fallow_interrill_cover_pct"]) for c in cases if c["tillage"] == till)
                     for till in ("no-till", "mulch", "conventional")]
            lines.extend(["", "## Summer fallow cover", "",
                          f"Mean May–August interrill cover was {cover[0]:.1f}% for no-till, {cover[1]:.1f}% "
                          f"for mulch till and {cover[2]:.1f}% for conventional till. These are observations "
                          "from the model's element output on sampled days, averaged within fallow year and "
                          "then across years and cases. Live aboveground biomass was zero at those observations. "
                          "Surface residue protects soil from raindrop detachment. The upper 200 mm also uses "
                          "a treatment-specific conductivity, so these results measure the combined response."])
        plot_fallow_comparisons(output, comparisons)
        lines.extend(["", "## Variation across climates and soils", "",
                      "Each small dot is a 20-year mean for one of the twelve climate–soil combinations. "
                      "Diamonds show their arithmetic mean at each tillage and N level.", "",
                      "![Runoff and delivered sediment by fallow frequency, tillage and fertilizer rate]"
                      "(tillage-comparisons.png)"])
        append_fertilizer_results(lines, cases)
        append_harvest_results(lines, annual)
    (output / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--budget-checker", type=Path, help="check_wepp_wq_budget.py from the native release")
    parser.add_argument("--failed-cases", type=Path,
                        help="Explicit JSON register of failed cases with selection, stage and diagnostic")
    parser.add_argument("--fallow-tillage", action="store_true",
                        help="Collect the 216-case expanded matrix and score years 11–30")
    parser.add_argument("--witness", type=Path, help="Independent Pullman/68563/mulch queued project")
    parser.add_argument("--projects", nargs="+", type=Path)
    args = parser.parse_args()
    register = args.failed_cases
    if register is None and not args.projects and (args.output / "failed-cases.json").exists():
        register = args.output / "failed-cases.json"
    failures = json.loads(register.read_text()) if register is not None else []
    if not args.projects:
        with (args.output / "cases.csv").open() as c, (args.output / "annual.csv").open() as a:
            publish(args.output, list(csv.DictReader(c)), list(csv.DictReader(a)), fallow_matrix=args.fallow_tillage, failed_cases=failures)
        return
    if args.fallow_tillage and not args.budget_checker:
        parser.error("--fallow-tillage with --projects requires --budget-checker")
    cases, annual, manifest = [], [], []
    for root in args.projects:
        case, rows, record = collect(root.absolute(), args.budget_checker)
        cases.append(case)
        annual.extend(rows)
        manifest.append(record)
    save_study(args.output, cases, annual, manifest, args.projects, args.witness,
               fallow_matrix=args.fallow_tillage, checker=args.budget_checker, failed_cases=failures)
    require(not failures, f"Regional qualification incomplete. See {args.output / 'failed-cases.json'}")


def save_study(output, cases, annual, manifest, projects, witness, *, fallow_matrix, checker, failed_cases=()):
    summarize(cases, annual, fallow_matrix=fallow_matrix, failed_cases=failed_cases)
    if witness is None:
        raise ValueError("A separate --witness project is required")
    witness_key = "241" if fallow_matrix else "82"
    sentinel = next(p for p, c in zip(projects, cases, strict=True)
                    if (c["station"], c["map_unit"], c["treatment"]) == ("456789", 68563, witness_key))
    parity = compare_witness(sentinel.absolute(), witness.absolute(), checker)
    output.mkdir(parents=True, exist_ok=False)
    if failed_cases:
        (output / "failed-cases.json").write_text(json.dumps(failed_cases, indent=2) + "\n")
    (output / "witness.json").write_text(json.dumps(parity, indent=2) + "\n")
    write_csv(output / "cases.csv", cases)
    write_csv(output / "annual.csv", annual)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    publish(output, cases, annual, fallow_matrix=fallow_matrix, failed_cases=failed_cases)
    if fallow_matrix:
        rejected = [(m["runid"], kind, result) for m in manifest
                    for kind, result in m["native_budget"]["closure"].items()
                    if result["period"] != "passed" or result["daily"] != "passed"]
        require(not rejected, f"Native N/P budget failures (retained in manifest): {rejected}")


if __name__ == "__main__":
    main()
