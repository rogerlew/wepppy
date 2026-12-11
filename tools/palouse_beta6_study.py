"""Generate regional beta 6 decks from revision 6 forcing and the active crop catalog."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace

from tools.palouse_native_budget import digest
from tools.palouse_tillage_validation import STATIONS, MAP_UNITS
from wepppy.nodb.mods.palouse_ag.calibration import apply_prepared_calibration
from wepppy.nodb.mods.weppwq.palouse import prepare_inputs
from wepppy.wepp.management.managements import (
    get_management_summary,
    read_management,
    load_map,
)
from wepppy.wepp.management.pmetpara import pmetpara_prep

BINARY = (
    Path(__file__).resolve().parents[1] / "wepp_runner/bin/wepp_261210_wqbeta6_hill"
)


def replay(case, *, archive, staging, lookup):
    station, soil, key, model = case
    catalog = load_map("palouse-agriculture")
    record = catalog[key]
    # The archive supplies identical geometry and a prepared soil per tillage.
    # Mixed tillage retains surveyed conductivity, as does the no-till donor.
    donor = {"conventional": 243, "mulch": 241, "no-till": 231}[
        record.get("SoilTillage", "no-till")
    ]
    src = archive / f"ft-{station}-{soil}-{donor}/wepp/runs"
    root = staging / f"{station}-{soil}-{key}-{model}"
    runs = root / "wepp/runs"
    runs.mkdir(parents=True)
    (root / "wepp/output").mkdir()
    for name in ("p2.cli", "p2.sol", "p2.slp", "gwcoeff.txt", "tc.txt", "wepp_ui.txt"):
        shutil.copyfile(src / name, runs / name)
    man = get_management_summary(key, "palouse-agriculture").get_management()
    man.set_bdtill(read_management(str(src / "p2.man")).inis[0].data.bdtill)
    (runs / "p2.man").write_text(str(man.build_multiple_year_man(30)))
    settings = json.loads(lookup.read_text())
    settings["denitrification"]["model"] = model
    apply_prepared_calibration(runs, 2, [key], settings)
    pmetpara_prep(str(runs), 0.95, 0.8)
    (root / "palouse_ag").mkdir()
    (root / "palouse_ag/calibration.json").write_text(json.dumps(settings))
    landuse = SimpleNamespace(
        source_mapping="palouse-agriculture",
        custom_mapping_relpath=None,
        domlc_d={"22": key},
        get_mapping_dict=lambda: catalog,
    )
    prepare_inputs(
        SimpleNamespace(wepp_bin="wepp_261210_wqbeta6", multi_ofe=False),
        landuse,
        SimpleNamespace(_subs_summary=["22"]),
        SimpleNamespace(wepp=lambda top: 2),
        runs,
        "",
        SimpleNamespace(year0=1, input_years=30),
    )
    deck = (src / "p2.run").read_text().splitlines()
    pos = deck.index("p2.man") - 1
    if deck[pos] != "No":
        raise ValueError("Expected the revision 6 donor yield prompt")
    deck[pos : pos + 1] = ["Yes", "../output/yield.txt"]
    (runs / "p2.run").write_text("\n".join(deck) + "\n")
    with (runs / "p2.run").open() as stdin, (runs / "p2.err").open("w") as stdout:
        subprocess.run(
            [BINARY],
            cwd=runs,
            stdin=stdin,
            stdout=stdout,
            stderr=subprocess.STDOUT,
            env={
                **os.environ,
                "WEPP_WQ_CONFIG": str(runs / "p2.wq"),
                "WEPP_WQ_BUDGET_FILE": str(runs / "budget.csv"),
            },
            timeout=240,
            check=True,
        )
    if (
        "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
        not in (runs / "p2.err").read_text()
    ):
        raise RuntimeError(str(root))
    inputs = {
        name: digest(runs / name)
        for name in (
            "p2.cli",
            "p2.sol",
            "p2.slp",
            "p2.man",
            "p2.run",
            "p2.wq",
            "p2.chm",
            "p2.chmmgt",
            "crop",
            "fert",
            "pest",
            "palouse.air",
            "cropReferenceNumbers.dat",
        )
    }
    receipt = dict(
        station=station,
        soil=soil,
        treatment=key,
        model=model,
        inputs=inputs,
        executable=digest(BINARY),
        budget=digest(runs / "budget.csv"),
        daily=digest(runs / "p2.wq.dailyChemicals.txt"),
        yield_sha256=digest(root / "wepp/output/yield.txt"),
    )
    (root / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return root.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "staging", "lookup"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--keys", nargs="+")
    parser.add_argument("--stations", nargs="+", default=STATIONS)
    parser.add_argument("--soils", nargs="+", default=MAP_UNITS)
    parser.add_argument(
        "--models", nargs="+", choices=("stock", "soiln"), default=("stock", "soiln")
    )
    args = parser.parse_args()
    catalog = load_map("palouse-agriculture")
    keys = args.keys or [k for k, r in catalog.items() if "FertilizerProgram" in r]
    cases = [
        (s, u, k, m)
        for s in args.stations
        for u in args.soils
        for k in keys
        for m in args.models
    ]
    worker = partial(
        replay,
        archive=args.archive.resolve(),
        staging=args.staging.resolve(),
        lookup=args.lookup.resolve(),
    )
    with ProcessPoolExecutor(args.workers) as pool:
        for name in pool.map(worker, cases):
            print(name, flush=True)


if __name__ == "__main__":
    main()
