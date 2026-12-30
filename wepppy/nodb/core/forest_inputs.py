"""Private qualification job for paired Forest and CLIGEN inputs.

The deployment supplies the trusted inventory and frozen native catalog.
Project files describe data only. One pointer publishes the entire result.
"""

import fcntl
import json
import re
import shutil
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from wepp_runner import forest_controls as controls
from wepp_runner import forest_groundwater as runner
from wepp_runner.forest_release import digest
from wepppy.cligen_selection import RECONSTRUCTION, _read_selection
from wepppy.climates.forest_weather import generate
from wepppy.forest_inventory import Inventory
from wepppy.soils.forest_rs import evidence, project


def _files(root):
    result = {}
    for item in sorted(root.rglob("*")):
        if item.is_symlink():
            raise ValueError(f"Linked project data {item.name}")
        if item.is_file():
            result[str(item.relative_to(root))] = digest(item)
    return result


def _read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=evidence._unique)


def _root(controller):
    root = Path(controller.wd) / "forest-inputs"
    if root.is_symlink():
        raise ValueError("Linked generation root")
    return root


def current(controller):
    root = _root(controller)
    pointer = root / "current"
    if not pointer.exists():
        return None
    token = _read(pointer)
    if not re.fullmatch("[0-9a-f]{64}", token):
        raise ValueError("Invalid generation identity")
    generation = root / token
    if generation.is_symlink() or digest(generation / "receipt.json") != token:
        raise ValueError("Damaged Forest receipt")
    return _read(generation / "receipt.json")


def admit(climate, soils, inventory: Inventory):
    """Freeze the project and trusted worker inventory before dispatch."""
    selection = _read_selection(climate, paired=True)
    choice = selection.get(RECONSTRUCTION)
    if (
        not choice
        or selection.get("cligen_binary") != "cligen-rs-" + inventory.generator_tag
    ):
        raise ValueError(
            "Require an explicit reconstruction and matching CLIGEN release"
        )
    source = Path(climate.wd) / "forest-source"
    if source.is_symlink() or digest(project.MAPPING) != inventory.mapping_sha:
        raise ValueError("Invalid source root or Disturbed mapping")
    plan = _read(source / "plan.json")
    hills = plan["hills"]
    if not hills or set(hills) != {str(i + 1) for i in range(len(hills))}:
        raise ValueError("Expected contiguous hills from one")
    series = plan["series"]
    if (
        set(plan["bindings"]) != {"pw0", *("p" + i for i in hills)}
        or set(plan["bindings"].values()) != set(series)
        or not all(re.fullmatch("[a-zA-Z0-9_-]+", s) for s in series)
    ):
        raise ValueError("Incomplete hill or channel weather bindings")
    providers = {s["source"] for s in series.values()}
    if len(providers) != 1 or not providers <= {"Daymet", "PRISM", "gridMET"}:
        raise ValueError("Expected one supported provider")
    from .climate import ClimateMode, ClimateSpatialMode

    provider = providers.pop()
    modes = {
        "Daymet": (ClimateMode.Observed, ClimateMode.ObservedPRISM),
        "gridMET": (ClimateMode.GridMetPRISM,),
        "PRISM": (ClimateMode.Prism800m,),
    }
    if (
        climate.climate_mode not in modes[provider]
        or (
            climate.climate_spatialmode == ClimateSpatialMode.Single
            and len(series) != 1
        )
        or climate.climate_spatialmode == ClimateSpatialMode.Undefined
    ):
        raise ValueError("Series disagree with project climate mode")
    if (
        not soils.forest_rs_soils
        or Path(soils.wd) != Path(climate.wd)
        or plan["saturation"] != soils.initial_sat
    ):
        raise ValueError("Stale soil configuration")
    if climate.cligen_seed is None or any(
        s["burn"] != climate.cligen_seed for s in series.values()
    ):
        raise ValueError("Stale CLIGEN seed")
    inventory.verify(choice, provider)
    if plan["catalog"] != inventory.catalog:
        raise ValueError("Stale survey catalog")
    files = _files(source)
    for name, record in series.items():
        required = {"daily", "station"} | ({"hourly"} if choice == "hourly" else set())
        if not required <= record.keys() or any(
            record[k] not in files for k in required
        ):
            raise ValueError(f"Missing prepared inputs for {name}")
    pins = json.loads(json.dumps(asdict(inventory), default=str))
    prior = _root(climate) / "current"
    state = {n: digest(Path(climate.wd) / n) for n in ("climate.nodb", "soils.nodb")}
    return {
        "selection": selection,
        "files": files,
        "inventory": pins,
        "state": state,
        "years": [int(climate.observed_start_year), int(climate.observed_end_year)],
        "parent": _read(prior) if prior.exists() else None,
    }


def _prepare(work, plan, inventory, choice, catalog):
    source = work / "source"
    runs = work / "runs"
    runs.mkdir()
    hills = plan["hills"]
    groups = _read(source / "survey.json")
    keys = {
        key
        for planes in hills.values()
        for plane in planes
        for key in plane["weights_m2"]
    }
    meta = _read(source / "metadata.json")
    if evidence.digest(meta) != evidence.METADATA or catalog[1] != inventory.catalog:
        raise ValueError("Stale survey provider or native catalog")
    tables = [
        evidence.verify(meta, [r["mukey"] for r in g["tables"]["mapunit"]], g)
        for g in groups
    ]
    units = evidence.resolve(tables, catalog[0])
    if set(units) != keys:
        raise ValueError("Survey keys differ from project footprints")
    project.build(
        work / "soils",
        hills,
        units,
        inventory,
        source / "lookup.csv",
        plan["raster_sha256"],
        saturation=plan["saturation"],
        frost=plan["frost"],
    )
    climates = {}
    for name, record in plan["series"].items():
        inputs = {
            k: source / record[k]
            for k in ("daily", "station", "hourly")
            if k != "hourly" or choice == "hourly"
        }
        directory = work / "weather" / name
        directory.parent.mkdir(exist_ok=True)
        climates[name] = generate(
            directory, inputs, record, choice, inventory.generator
        )
        shutil.copyfile(directory / "site.cli.parquet", runs / (name + ".cli.parquet"))
    spans = {(v["begin_year"], v["years"]) for v in climates.values()}
    if len(spans) != 1:
        raise ValueError("Inconsistent series dates")
    first, years = spans.pop()
    ids = list(range(1, len(hills) + 1))
    names = [*controls.CHANNEL.values(), "pmetpara.txt", "pw0.sol"]
    options = {"pmetpara": "pmetpara.txt"}
    if (source / "frost.txt").is_file():
        options["frost"] = "frost.txt"
        names.append("frost.txt")
    for i in [*ids, None]:
        stem, control = controls.make_control(
            years=years,
            hill=i,
            ids=ids,
            hourly=True,
            options=options,
        )
        incoming = control["inputs"]
        incoming["climate"] = plan["bindings"][stem] + ".cli.parquet"
        names.extend([incoming["management"], incoming["slope"]])
        if i:
            incoming["soil"] = stem + ".soil.yaml"
            shutil.copyfile(work / "soils" / incoming["soil"], runs / incoming["soil"])
        controls.write_control(runs, stem, control)
    for name in names:
        shutil.copyfile(source / name, runs / name)
    return climates, first


def run(
    climate, soils, inventory, catalog, submission, *, threads, deadline, cancelled
):
    """Recheck at worker admission and publication. Never reuse an earlier pass."""

    def check():
        if cancelled() or admit(climate, soils, inventory) != submission:
            raise ValueError("Canceled or stale Forest job")

    check()
    root = _root(climate)
    root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as private:
        work = Path(private)
        source = shutil.copytree(
            Path(climate.wd) / "forest-source", work / "source", symlinks=True
        )
        if _files(source) != submission["files"]:
            raise ValueError("Input changed during snapshot")
        plan = _read(source / "plan.json")
        choice = submission["selection"][RECONSTRUCTION]
        climates, first = _prepare(work, plan, inventory, choice, catalog)
        if submission["years"] != [
            first,
            first + next(iter(climates.values()))["years"] - 1,
        ]:
            raise ValueError("Series disagree with requested years")
        if cancelled():
            raise ValueError("Canceled Forest job")
        result = runner.run(
            work / "runs",
            work / "model",
            inventory.forest,
            first_year=first,
            generated_bed=None,
            threads=threads,
            deadline=deadline,
            cancelled=cancelled,
        )
        staged = _files(result / "runs")
        for stem, name in plan["bindings"].items():
            if staged[name + ".cli.parquet"] != climates[name]["climate_sha256"]:
                raise ValueError(f"Effective climate mismatch for {stem}")
            if stem != "pw0" and staged[stem + ".soil.yaml"] != digest(
                work / "soils" / (stem + ".soil.yaml")
            ):
                raise ValueError(f"Effective soil mismatch for {stem}")
        receipt = {
            "schema": "forest-project-v1",
            "admission": submission,
            "weather": climates,
            "bindings": plan["bindings"],
            "soils": _files(work / "soils"),
            "staged": staged,
            "model": result.name,
            "passes": _files(result / "passes"),
            "outputs": _files(result / "output"),
        }
        evidence.publish(work / "receipt.json", receipt)
        token = evidence.digest(receipt)
        with (root / "publish.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            check()
            work.rename(root / token)
            evidence.publish(root / "current", token)
        return root / token


def verify_current(climate, soils, inventory):
    """A historical receipt can be inspected even when its results are stale."""
    record = current(climate)
    if record is None:
        raise ValueError("Missing Forest generation")
    admitted = admit(climate, soils, inventory)
    token = evidence.digest(record)
    if (
        admitted["parent"] != token
        or dict(admitted, parent=record["admission"]["parent"]) != record["admission"]
    ):
        raise ValueError("Stale Forest generation")
    root = _root(climate) / token
    generation = runner._existing(root / "model", record["model"])
    for name, path in [
        ("soils", root / "soils"),
        ("staged", generation / "runs"),
        ("passes", generation / "passes"),
        ("outputs", generation / "output"),
    ]:
        if _files(path) != record[name]:
            raise ValueError(f"Damaged Forest {name}")
    return generation
