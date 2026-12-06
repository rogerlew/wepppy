"""Qualify the eight Palouse fallow-frequency cases through native and report outputs."""

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

from tools.palouse_tillage_report import digest, require, selected_rows, verify_drill_geometry, write_csv
from tools.palouse_tillage_validation import FREQUENCY_PAIRS
from wepp_runner.wepp_runner import _hillslope_environment, _resolve_wepp_cmd
from wepppy.wepp.management.managements import load_map
from wepppy.wepp.reports.agriculture import _assignments
from wepppy.wepp.soils.utils import WeppSoilUtil
from wepppy.wepp.reports.agriculture_fertilizer import _applications, _calendar, fertilizer_series

# Harvest-year acceptance criteria, independent of the catalog's fertilizer labels.
ROTATIONS = ("LW", "WBLBFWBLBF", "WBFWBFWBBF", "WF")
PLANTS = {"L": {"L97_Pea_"}, "W": {"Whe_27068", "SEG2_L166_Whea"}, "B": {"Bar_9949"}}
HARVEST_DAY = {"L": 237, "W": 227, "B": 227}
YEARS = range(1, 31)
PERIOD = [date(1, 1, 1) + timedelta(days=i) for i in range(10957)]


def model_date(year, day):
    return date(year, 1, 1) + timedelta(days=day - 1)


def check_harvests(runs, rotation):
    calendar = _calendar(runs / "p2.man")
    require(len(calendar) == len(YEARS), "Incomplete prepared management")
    expected = {}
    for year, operations in zip(YEARS, calendar, strict=True):
        phase = rotation[(year - 1) % len(rotation)]
        if phase != "F":
            plant, mode, _, harvest_day = operations[0]
            require(plant in PLANTS[phase] and mode == 1 and int(harvest_day) == HARVEST_DAY[phase],
                    f"Wrong prepared harvest in year {year}")
            expected[model_date(year, int(harvest_day))] = phase

    harvests = {}
    year = None
    text = (runs / "p2.err").read_text()
    require(text.count("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY") == 1, "Hillslope incomplete")
    for line in text.splitlines():
        if match := re.search(r"SIMULATION YEAR\s*=\s*(\d+)", line):
            year = int(match[1])
        if match := re.search(r"ANNUAL CROP HARVEST DATE\s+(\d+).*yield\s+([\d.]+)", line):
            day = model_date(year, int(match[1]))
            require(day not in harvests and float(match[2]) > 0, f"Invalid physical harvest {day}")
            harvests[day] = float(match[2])
    require(harvests.keys() == expected.keys(), "Executed harvest dates differ from the required crop years")
    return expected, harvests


def check_closure(ledger, checker):
    """Use the paired Forest budget checker independently for each constituent."""
    with ledger.open() as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        rows = list(reader)
    closure = {}
    for species, name in ((1, "N"), (2, "P")):
        source = ledger.with_name(f"budget-{name}.csv")
        with source.open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=header)
            writer.writeheader()
            writer.writerows(r for r in rows if int(r["species"]) == species)
        cmd = [sys.executable, str(checker), str(source), "--start", PERIOD[0].isoformat(),
               "--end", PERIOD[-1].isoformat(), "--ofes", "1", "--species", str(species)]
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=60)
        if result.returncode:
            message = result.stderr.strip().splitlines()[-1]
            if not message.startswith("ValueError: "):
                raise RuntimeError(result.stderr)
            closure[name] = {"daily": "passed" if "Period residual" in message else "unverified",
                             "period": "failed", "diagnostic": message}
        else:
            metrics = json.loads(result.stdout)[str(species)]
            closure[name] = {"daily": "passed", "period": "passed",
                             "max_daily_abs_kg_ha": metrics["max_daily_abs_kg_ha"],
                             "period_residual_kg": metrics["residual_kg"]}
    return closure


def verify_native_ledger(root, binary, events, harvests, checker, ledger_dir):
    """Replay the exact hillslope in isolation with the optional native nutrient ledger."""
    runs = root / "wepp/runs"
    cmd = _resolve_wepp_cmd(binary, prefer_hill=True)
    log = (runs / "p2.err").read_text()
    require(f"binary_sha256={digest(Path(cmd[0]))}" in log, "Replay binary differs from the queued run")
    with TemporaryDirectory(prefix="palouse-ledger-") as temp:
        stage = Path(temp) / "runs"
        stage.mkdir()
        (stage.parent / "output").mkdir()
        for name in ("crop", "fert", "pest", "p2.run", "p2.slp", "p2.man", "p2.cli", "p2.sol", "p2.wq",
                     "p2.chm", "p2.chmmgt", "cropReferenceNumbers.dat", "palouse.air",
                     "pmetpara.txt", "wepp_ui.txt", "gwcoeff.txt", "tc.txt"):
            shutil.copyfile(runs / name, stage / name)
        for name in ("chan.inp", "chntyp.txt", "snow.txt"):
            if (runs / name).is_file():
                shutil.copyfile(runs / name, stage / name)
        ledger = stage / "budget.csv"
        env = _hillslope_environment(cmd, stage, stage / "p2.run", "p2.wq")
        env["WEPP_WQ_BUDGET_FILE"] = str(ledger)
        with (stage / "p2.run").open() as control:
            replay = subprocess.run(cmd, cwd=stage, stdin=control, capture_output=True, env=env,
                                    timeout=180, check=True)
        require(b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in replay.stdout, "Native replay incomplete")
        for artifact in ("runs/p2.wq.dailyChemicals.txt", "output/H2.wat.dat", "output/H2.element.dat"):
            require(digest(stage.parent / artifact) == digest(root / "wepp" / artifact),
                    f"Diagnostic replay differs from queued {artifact}")
        applied = {}
        exports = {1: {}, 2: {}}
        dates = {1: [], 2: []}
        with ledger.open() as stream:
            for row in csv.DictReader(stream):
                species = int(row["species"])
                if species not in dates:
                    continue
                require(row["ofe"] == "1", "Unexpected ledger OFE")
                day = date(*[int(row[k]) for k in ("year", "month", "day")])
                dates[species].append(day)
                dose, mass = float(row["applied"]), float(row["harvest"])
                require(math.isfinite(dose) and math.isfinite(mass) and min(dose, mass) >= 0,
                        f"Invalid applied or harvested nutrient on {day}")
                if dose:
                    require(species == 1, f"Unexpected purchased phosphorus on {day}")
                    applied[day] = dose
                if mass:
                    exports[species][day] = mass
        require(all(days == PERIOD for days in dates.values()), "Incomplete or duplicate daily N/P ledger")
        require(all(values.keys() == harvests.keys() for values in exports.values()),
                "Harvest N/P export dates differ from physical harvests")
        require(events.keys() == applied.keys() and all(math.isclose(v, applied[d], rel_tol=2e-6)
                                                        for d, v in events.items()),
                "Native N application dates or doses differ from prepared fertilizer")
        if ledger_dir:
            ledger_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ledger, ledger_dir / f"{root.name}.csv")
        return applied, exports, digest(ledger), check_closure(ledger, checker)


def surface_state(root, rotation, key):
    output = root / "wepp/output/interchange"
    fields = ("surface_residue", "plant_available_water", "nitrate_n", "ammonium_n", "uptake_n", "plant_n", "fixed_n")
    table = pq.read_table(output / "H.wq.daily.parquet", columns=["date", *fields],
                          filters=[("wepp_id", "=", 2), ("soil_layer", "=", 1), ("ofe_id", "=", 1)])
    rows = table.to_pylist()
    require([r["date"] for r in rows] == PERIOD, "Incomplete treated top-layer daily chemistry")
    by_date = {r["date"]: r for r in rows}
    fallow = {y for y in YEARS if rotation[(y - 1) % len(rotation)] == "F"}
    water = selected_rows(output, "H.wat", ["year", "julian", "Ep"])
    summer = [r for r in water if r["year"] in fallow and 116 <= r["julian"] <= 273]
    require(len(summer) == len(fallow) * 158 and all(r["Ep"] == 0 for r in summer),
            "Growing-season transpiration during fallow")
    element = selected_rows(output, "H.element", ["year", "julian", "LivBio", "Cancov", "IntCov", "DeadBio"])
    midseason = [r for r in element if r["year"] in fallow and 116 <= r["julian"] <= 273]
    require({r["year"] for r in midseason} == fallow and all(r["LivBio"] == r["Cancov"] == 0 for r in midseason),
            "No fallow observations or live summer canopy on a sampled day")
    for year in fallow:
        for doy in range(116, 274):
            row = by_date[model_date(year, doy)]
            require(row["uptake_n"] == row["plant_n"] == 0, "Plant nitrogen during summer fallow")
    snapshots = []
    physical_samples = {model_date(r["year"], r["julian"]): r for r in element}
    sample_days = sorted(physical_samples)

    def retain(day, label):
        row = by_date[day]
        require(all(math.isfinite(row[k]) for k in fields), f"Nonfinite state on {day}")
        index = (bisect_left(sample_days, day) if label == "after lentil harvest"
                 else bisect_right(sample_days, day) - 1)
        sampled_day = sample_days[index]
        require(abs((sampled_day - day).days) <= 16, f"No nearby physical residue observation at {day}")
        sample = physical_samples[sampled_day]
        snapshots.append(dict(key=key, date=day.isoformat(), event=label, **{f: row[f] for f in fields[:4]},
                              physical_sample=sampled_day.isoformat(), interrill_cover_pct=sample["IntCov"],
                              dead_biomass_kg_m2=sample["DeadBio"]))
    for year in (10, 20):
        retain(date(year, 12, 31), "decade end")
        retain(date(year + 1, 1, 1), "next decade")
    if "LB" in rotation:
        for year in YEARS:
            if rotation[(year - 1) % len(rotation)] == "L":
                for day, label in [(model_date(year, 238), "after lentil harvest"), (date(year + 1, 1, 1), "winter"),
                                   (model_date(year + 1, 114), "before barley sowing")]:
                    retain(day, label)
                    require(by_date[day]["surface_residue"] > 0, f"Missing post-lentil surface residue on {day}")
    summer_fixation = {}
    for year in YEARS:
        fixation = sum(by_date[model_date(year, day)]["fixed_n"] for day in range(121, 235))
        pulse = rotation[(year - 1) % len(rotation)] == "L"
        require(fixation > 0 if pulse else fixation == 0, f"Unexpected summer N fixation in year {year}")
        summer_fixation[year] = fixation
    profile = pq.read_table(output / "H.wq.daily.parquet", columns=["date", "uptake_n"],
                            filters=[("wepp_id", "=", 2), ("ofe_id", "=", 1)])
    profile_uptake = dict.fromkeys(fallow, 0.0)
    for row in profile.to_pylist():
        day = row["date"]
        if day.year in fallow:
            doy = day.timetuple().tm_yday
            if doy <= 115:
                profile_uptake[day.year] += row["uptake_n"]
            elif doy <= 273:
                require(row["uptake_n"] == 0, f"Summer fallow N uptake on {day}")
    early_fallow = {
        year: (sum(r["Ep"] for r in water if r["year"] == year and r["julian"] <= 115),
               sum(by_date[model_date(year, doy)]["uptake_n"] for doy in range(1, 116)), profile_uptake[year])
        for year in fallow
    }
    return snapshots, summer_fixation, early_fallow


def qualify(root, record, rotation, checker, ledger_dir):
    selection = json.loads((root / "validation-selection.json").read_text())
    key = selection["treatment"]
    runs = root / "wepp/runs"
    require((runs / "wq-selected-hillslopes.txt").read_text().split() == ["2"], "Wrong chemistry selection")
    require((runs / "pw0.err").read_text().count("WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY") == 1,
            "Watershed incomplete")
    assignments, mapping = _assignments(root, load_map("palouse-agriculture"))
    require(mapping == {2: 22} and assignments[2] == record, "Wrong treatment assignment")
    require(selection["station"] == "456789" and selection["map_unit"] == 68563,
            "Expected Pullman forcing and Palouse map unit 68563")
    with (runs / "p2.cli").open() as stream:
        header = [next(stream) for _ in range(5)]
    require("456789.par" in header[4] and "-r26109" in header[4], "Wrong weather station or seed")
    source_soil = root / "soils/68563.sol"
    provenance = json.loads(source_soil.with_suffix(".sol.provenance.json").read_text())
    require(provenance["mukey"] == 68563 and provenance["soil_sha256"] == digest(source_soil)
            and WeppSoilUtil(str(source_soil)).obj["ofes"] == WeppSoilUtil(str(runs / "p2.sol")).obj["ofes"],
            "Wrong source soil or prepared no-till/mixed-tillage profile")
    geometry = verify_drill_geometry(runs, key)
    expected, harvests = check_harvests(runs, rotation)
    staged, _ = _applications(runs, 2)
    catalog_events = {}
    phases = record["FertilizerProgram"]["phases"]
    for year in range(1, 32):
        for application in phases[(year - 1) % len(phases)]["applications"]:
            application_year = year + application["year_offset"]
            if application_year in YEARS:
                index = (model_date(application_year, application["model_day"]),
                         application["product_id"], application["surface_fraction"])
                require(index not in catalog_events, "Overlapping expected fertilizer events")
                catalog_events[index] = application["n_lb_ac"] * .45359237 / .40468564224
    require(catalog_events.keys() == staged.keys() and
            all(math.isclose(v, staged[k], abs_tol=1e-7) for k, v in catalog_events.items()),
            "Staged fertilizer inputs differ from the catalog N rates, dates, products or placements")
    events = {d: amount for (d, _, _), amount in staged.items()}
    require(len(events) == len(staged), "Multiple unexpected fertilizer products or placements on one day")
    identities = {}
    annual, _, verified = fertilizer_series(root, 2, record, list(YEARS), annual_identities=identities)
    require(verified and set(identities) == set(YEARS), "Unverified fertilizer report")
    applied, exports, ledger_hash, closure = verify_native_ledger(root, selection["binary"], events, harvests,
                                                                 checker, ledger_dir)
    snapshots, fixation, early_fallow = surface_state(root, rotation, key)
    physical = {name: digest(runs / name) for name in ("p2.man", "p2.slp", "p2.cli", "p2.run")}
    soil = "\n".join(line for line in (runs / "p2.sol").read_text().splitlines()
                     if not line.startswith("# Build Date:"))
    physical["p2.sol_excluding_build_timestamp"] = hashlib.sha256(soil.encode()).hexdigest()
    history = []
    for year in YEARS:
        day = next((d for d in harvests if d.year == year), None)
        doses = {d.isoformat(): round(n, 6) for d, n in applied.items() if d.year == year}
        require(math.isclose(sum(doses.values()), annual[year], abs_tol=.0001), "Report and ledger disagree")
        history.append(dict(key=key, year=year, crop=expected[day] if day else "F",
                            harvest_day=day.isoformat() if day else "", yield_kg_m2=harvests.get(day, 0),
                            fallow_d1_115_transpiration_mm=round(early_fallow[year][0], 6) if year in early_fallow else "",
                            fallow_d1_115_surface_uptake_n_kg_ha=round(early_fallow[year][1], 6) if year in early_fallow else "",
                            fallow_d1_115_profile_uptake_n_kg_ha=round(early_fallow[year][2], 6) if year in early_fallow else "",
                            summer_surface_fixed_n_kg_ha=round(fixation[year], 6),
                            harvested_n_kg_ha=round(exports[1].get(day, 0), 6),
                            harvested_p_kg_ha=round(exports[2].get(day, 0), 6),
                            applied_n_kg_ha=json.dumps(doses, separators=(",", ":"))))
    summary = dict(key=key, project=root.name, job=selection["job"], station=selection["station"], map_unit=68563,
                   source_deck=record["ManagementFile"], harvests=len(harvests),
                   fallow_years=[r["year"] for r in history if r["crop"] == "F"],
                   n_kg_ha_30yr=sum(applied.values()), physical=physical, nutrient_ledger_sha256=ledger_hash,
                   crop_geometry_m=geometry, native_budget_closure=closure, budget_checker_sha256=digest(checker))
    return summary, history, snapshots, staged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--projects", type=Path, nargs="+", required=True)
    parser.add_argument("--budget-checker", type=Path, required=True, help="check_wepp_wq_budget.py from the native release")
    parser.add_argument("--ledgers", type=Path, help="Retain untouched diagnostic nutrient ledgers in this directory")
    args = parser.parse_args()
    catalog = load_map("palouse-agriculture")
    by_key = {json.loads((p / "validation-selection.json").read_text())["treatment"]: p for p in args.projects}
    require(len(by_key) == len(args.projects) == 8 and set(by_key) == {k for pair in FREQUENCY_PAIRS for k in pair},
            "Supply exactly one project per frequency and fertilizer treatment")
    summaries, annual, observations = [], [], []
    for pair, rotation in zip(FREQUENCY_PAIRS, ROTATIONS, strict=True):
        reference, reduced = [qualify(by_key[key], catalog[key], rotation, args.budget_checker, args.ledgers) for key in pair]
        require(reference[0]["physical"] == reduced[0]["physical"], "Paired physical files differ")
        a, b = reference[3], reduced[3]
        require(a.keys() == b.keys() and all(math.isclose(v / 2, b[k], abs_tol=1e-7) for k, v in a.items()),
                "Paired fertilizer dates, product, placement or half-rate dose differ")
        for summary, history, snapshots, _ in (reference, reduced):
            summaries.append(summary)
            annual.extend(history)
            observations.extend(snapshots)
    for filename in ("p2.cli", "p2.slp", "p2.sol_excluding_build_timestamp"):
        require(len({s["physical"][filename] for s in summaries}) == 1, f"Unmatched {filename} across rotations")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "frequency-results.json").write_text(json.dumps(summaries, indent=2, allow_nan=False) + "\n")
    write_csv(args.output / "frequency-annual.csv", annual)
    write_csv(args.output / "frequency-state.csv", observations)
    failures = [(s["key"], k, r["diagnostic"]) for s in summaries for k, r in s["native_budget_closure"].items()
                if r["period"] == "failed"]
    require(not failures, f"Native mass accounting failed; receipts retained: {failures}")


if __name__ == "__main__":
    main()
