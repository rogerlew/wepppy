"""Compare a queued Palouse hillslope run with its native N/P budget replay."""
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from wepp_runner.wepp_runner import _hillslope_environment, _resolve_wepp_cmd
from wepppy.wepp.reports.agriculture_fertilizer import _calendar


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


# Harvest-year acceptance criteria, independent of the catalog's fertilizer labels.
FALLOW_CYCLES = {2: "WBLBFWBLBF", 3: "WBFWBFWBBF", 5: "WF"}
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


def check_internal_burial(rows, nutrient):
    """Tillage moves existing residue nutrient pools within the field boundary."""
    for row in rows:
        require(float(row["burial"]) == 0, f"External {nutrient} burial on "
                f"{row['year']}-{row['month']}-{row['day']}: {row['burial']} kg/ha")
    return {"checked_days": len(rows), "nonzero_days": 0}


def check_closure(ledger, checker, *, internal_burial=True):
    """Use the paired Forest budget checker independently for each constituent."""
    with ledger.open() as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        rows = list(reader)
    closure = {}
    for species, name in ((1, "N"), (2, "P")):
        source = ledger.with_name(f"budget-{name}.csv")
        species_rows = [row for row in rows if int(row["species"]) == species]
        with source.open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=header)
            writer.writeheader()
            writer.writerows(species_rows)
        planes = max(int(row["ofe"]) for row in species_rows)
        cmd = [sys.executable, str(checker), str(source), "--start", PERIOD[0].isoformat(),
               "--end", PERIOD[-1].isoformat(), "--ofes", str(planes), "--species", str(species)]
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
        if internal_burial:
            closure[name]["external_burial"] = check_internal_burial(species_rows, name)
    return closure


def verify_native_ledger(root, binary, events, harvests, checker, ledger_dir):
    """Replay the exact hillslope in isolation with the optional native nutrient ledger."""
    runs = root / "wepp/runs"
    cmd = _resolve_wepp_cmd(binary, prefer_hill=True)
    log = (runs / "p2.err").read_text()
    executable = Path(cmd[0])
    checksum = digest(executable)
    metadata = json.loads(executable.with_name(executable.name + ".json").read_text())
    require(metadata["sha256"] == checksum and f"binary_sha256={checksum}" in log,
            "Release metadata or replay binary differs from the queued run")
    internal_burial = (metadata["release_tag"] != "261204_wqbeta5"
                       or int(metadata["release_revision"]) >= 5)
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
        return applied, exports, digest(ledger), check_closure(ledger, checker, internal_burial=internal_burial)
