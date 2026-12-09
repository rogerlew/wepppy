"""Replay the retained Palouse regional inputs with a vendored release and regenerate the study."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
import shutil

from tools.palouse_annual_trial import run_matrix as run_annual_matrix
from tools.palouse_establishment_report import collect as establishment
from tools.palouse_native_budget import digest, require
from tools.palouse_tillage_report import collect, publish, save_study, write_csv
from tools.palouse_tillage_validation import FALLOW_TREATMENTS, MAP_UNITS, STATIONS
from wepp_runner.wepp_runner import run_hillslope, run_watershed, wepp_bin_dir
from wepppy.nodb.mods.weppwq.fertilizer import chemical_management
from wepppy.wepp.interchange import (
    run_wepp_hillslope_element_interchange, run_wepp_hillslope_pass_interchange,
    run_wepp_hillslope_wat_interchange, run_wepp_watershed_loss_interchange,
)
from wepppy.wepp.interchange.hill_chemistry import finalize_chemistry
from wepppy.wepp.management.managements import get_management_summary, load_map, read_management
from wepppy.wepp.management.pmetpara import pmetpara_prep


def verify_inputs(runs, key):
    """Regenerate both management inputs at the study's fixed crop coefficients."""
    path = runs / "p2.man"
    prepared = read_management(str(path))
    expected = digest(path)
    source = get_management_summary(key, "palouse-agriculture").get_management()
    source.set_bdtill(prepared.inis[0].data.bdtill)
    path.write_text(str(source.build_multiple_year_man(30)))
    pmetpara_prep(str(runs), 0.95, 0.8)
    require(digest(path) == expected, f"Current management differs from the qualified deck for {key}")
    record = load_map("palouse-agriculture")[key]
    fractions = {int(row.split()[0]): float(row.split()[2]) for row in (runs / "fert").read_text().splitlines()[10:]}
    schedule = chemical_management(record["FertilizerProgram"], 1, 30, fractions)
    require(schedule == (runs / "p2.chmmgt").read_text(), f"Fertilizer program differs for {key}")


def replay(name, projects, staging, binary, checker):
    source = projects / name
    root = staging / name
    root.mkdir()
    selection = json.loads((source / "validation-selection.json").read_text())
    selection.update(binary=binary, replay="native replay of archived RQ inputs", input_job=selection["job"])
    (root / "validation-selection.json").write_text(json.dumps(selection))
    soil = selection["map_unit"]
    for relative in ("config-manifest.json", "palouse-agriculture.cfg", "landuse/landuse.parquet",
                     "watershed/hillslopes.parquet", f"soils/{soil}.sol", f"soils/{soil}.sol.provenance.json",
                     "climate/cligen_wepp.log", "climate/wepp.inp"):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / relative, target)
    for par in (source / "climate").glob("*.par"):
        shutil.copyfile(par, root / "climate" / par.name)

    runs, output = root / "wepp/runs", root / "wepp/output"
    runs.mkdir(parents=True)
    output.mkdir()
    archived = source / "wepp/runs"
    common = ("crop", "fert", "pest", "palouse.air", "cropReferenceNumbers.dat", "pmetpara.txt",
              "gwcoeff.txt", "tc.txt", "wepp_ui.txt", "chan.inp", "chntyp.txt", "wq-selected-hillslopes.txt",
              "p2.chm", "p2.chmmgt", "p2.wq", "pw0.str", "pw0.chn", "pw0.imp")
    for filename in common:
        shutil.copyfile(archived / filename, runs / filename)
    for prefix in ("p1", "p2", "p3", "pw0"):
        for suffix in ("cli", "slp", "sol", "man", "run"):
            filename = f"{prefix}.{suffix}"
            shutil.copyfile(archived / filename, runs / filename)
    # Generate crop aliases for the treated hillslope in isolation and use the common
    # project coefficient table when executing all three slopes.
    check = root / "render"
    check.mkdir()
    for filename in ("p2.man", "p2.chmmgt", "fert"):
        shutil.copyfile(runs / filename, check / filename)
    verify_inputs(check, selection["treatment"])
    shutil.copyfile(check / "p2.man", runs / "p2.man")
    for hill in (1, 2, 3):
        run_hillslope(hill, str(runs), binary, wq_config="p2.wq" if hill == 2 else None, timeout=180)
    run_watershed(str(runs), binary)
    run_wepp_hillslope_wat_interchange(output, expected_hillslopes=3)
    run_wepp_hillslope_element_interchange(output, expected_hillslopes=3)
    run_wepp_hillslope_pass_interchange(output, pass_family="hbp", expected_hillslopes=3)
    run_wepp_watershed_loss_interchange(output)
    finalize_chemistry(output)
    case, annual, manifest = collect(root, checker)
    for role, filename in (("hillslope", binary + "_hill"), ("watershed", binary)):
        manifest[role + "_sha256"] = digest(Path(wepp_bin_dir) / filename)
    case["replay_release"] = binary
    case["release_revision"] = json.loads((Path(wepp_bin_dir) / (binary + ".json")).read_text())["release_revision"]
    autumns = establishment(root)
    require(all(r["max_live_biomass_kg_m2"] > 0 and r["max_top_layer_plant_n_kg_ha"] > 0 for r in autumns),
            f"{name} has an unestablished fallow autumn")
    return case, annual, manifest, autumns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projects", type=Path, required=True, help="Qualified regional ft-* project directory")
    parser.add_argument("--staging", type=Path, required=True, help="New directory for native replays")
    parser.add_argument("--binary", default="wepp_261204_wqbeta5", help="Vendored watershed release name")
    parser.add_argument("--budget-checker", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New report directory")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.output.exists() or args.workers < 1:
        parser.error("Supply a new report directory and at least one worker")
    staging = args.staging.resolve()
    staging.mkdir()
    names = [f"ft-{s}-{m}-{k}" for s in STATIONS for m in MAP_UNITS
             for groups in FALLOW_TREATMENTS.values() for pair in groups for k in pair]
    checker = args.budget_checker.resolve()
    run = partial(replay, projects=args.projects.resolve(), staging=staging, binary=args.binary, checker=checker)
    with ProcessPoolExecutor(args.workers) as pool:
        results = list(pool.map(run, [*names, "ft-witness"]))
    cases, years, manifest, autumns = zip(*results[:-1], strict=True)
    save_study(args.output, list(cases), [row for rows in years for row in rows], list(manifest),
               [staging / name for name in names], staging / "ft-witness", fallow_matrix=True, checker=checker)
    if args.binary == "wepp_261204_wqbeta5" and int(cases[0]["release_revision"]) == 6:
        run_annual_matrix(staging, staging / "annual", args.output, checker, args.workers)
        publish(args.output, list(cases), [row for rows in years for row in rows], fallow_matrix=True)
    write_csv(args.output / "autumns.csv", [row for case in autumns for row in case])


if __name__ == "__main__":
    main()
