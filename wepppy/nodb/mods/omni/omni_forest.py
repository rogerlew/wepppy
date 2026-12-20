"""Native execution for Omni children. Forest owns simulation and pass decoding."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import uuid

from wepp_runner.wepp_rs_runner import sediment_current
from wepp_runner.forest_controls import read_watershed, trace_threshold
from wepppy.nodb.core import forest, pollutant_deck


def execution_selection(wepp):
    """Never let a retired Rust pair fall through to destructive Fortran preparation."""
    binary = getattr(wepp, "wepp_bin", None)
    if isinstance(binary, str) and binary.startswith("wepp_forest_rs_"):
        if not forest.selected(wepp):
            raise ValueError("Choose an installed WEPP Exec release before running Omni.")
        forest.require_installed(wepp)
        return True
    return False


def native(omni, *, execution=False):
    from wepppy.nodb.core import Wepp

    wd = getattr(omni, "wd", None)
    if not wd or not (Path(wd) / "wepp.nodb").is_file():
        return False
    wepp = Wepp.getInstance(wd)
    if not execution:
        return forest.selected(wepp)
    if not execution_selection(wepp):
        return False
    # A corrected selector alone cannot upgrade the parent's passes. Check
    # the receipt before a batch can skip a child or a leaf can reset one.
    try:
        baseline = forest._read(forest._state(wd))
        if baseline.get("completed"):
            return True
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise ValueError("Run the baseline with the selected WEPP Exec release before running Omni.") from exc
    raise ValueError("Finish the Forest baseline before running Omni.")


def child_root(wd, kind, name=None):
    """Disallow redirected reset targets. Climate and watershed links inside are intentional."""
    if name is not None and (not name or Path(name).name != name or name in (".", "..") or "\\" in name):
        raise ValueError("Invalid Omni child name")
    root = Path(wd)
    for part in ("_pups", "omni", kind, name):
        if part is None:
            break
        root /= part
        if root.is_symlink():
            raise ValueError("Redirected Omni workspace")
    return root


def run_scenario(omni, wepp):
    from rq import get_current_job
    from wepppy.nodb.core import Wepp

    parent = Wepp.getInstance(omni.wd)
    runs = Path(wepp.runs_dir)
    runs.mkdir(parents=True, exist_ok=True)
    # Clone copies NoDb state but manual chemistry files belong to the parent's deck.
    _, files = forest._manual_inputs(parent)
    for name in files:
        (runs / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(parent.runs_dir) / name, runs / name)

    baseline = forest._read(forest._state(omni.wd))
    if not baseline.get("completed"):
        raise ValueError("Finish the Forest baseline before preparing scenarios")
    with pollutant_deck.scenario_inputs(wepp.wd, baseline.get("tracers", {})):
        job = get_current_job()
        previous = job.meta.get("forest") if job else None
        if job:
            # Sequential Omni runs multiple children in one job. Each has its own attempt.
            admission = forest.admission(wepp, prepared=False, watershed_only=False)
            job.meta["forest"] = dict(admission, attempt=uuid.uuid4().hex)
        try:
            workers = omni.rq_job_pool_max_worker_per_scenario_task
            wepp.prep_hillslopes(max_workers=workers)
            wepp.run_hillslopes(max_workers=workers)
            wepp.prep_watershed()
            wepp.run_watershed()
        finally:
            if job:
                if previous is None:
                    job.meta.pop("forest", None)
                else:
                    job.meta["forest"] = previous


def source_root(omni, key):
    from .omni import _scenario_name_from_scenario_definition

    if key == str(omni.base_scenario):
        return Path(omni.wd)
    if not any(_scenario_name_from_scenario_definition(s) == key for s in omni.scenarios):
        raise ValueError(f"Unknown Omni source {key}")
    return child_root(omni.wd, "scenarios", key)


def source_token(root):
    # The application replaces its generation record atomically on every publication.
    return forest.file_identity(forest._state(root))


def binding(omni, index, name, *, previous=None):
    """Compact enough for queue metadata and the existing dependency tree."""
    from .omni import _hash_file_sha1

    keys = omni._contrast_scenario_keys(name)
    roots = {key: source_root(omni, key) for key in keys}
    roots.setdefault(str(omni.base_scenario), Path(omni.wd))
    for key in roots:
        if key != str(omni.base_scenario) and not current_child(omni, key):
            raise ValueError(f"Rerun stale Forest scenario {key} before routing")
    sidecar = omni._contrast_sidecar_path(index)
    identity = forest.file_identity(Path(sidecar))
    if previous and previous.get("sidecar_identity") == identity:
        digest = previous["forest"]["sidecar_sha1"]
    else:
        # The builder rewrites unchanged selections. Compare content on replacement.
        digest = _hash_file_sha1(sidecar)
        if digest is None:
            raise ValueError("Cannot read contrast selection")
    return {
        "release": forest.RELEASE,
        "index": index,
        "name": name,
        "sidecar_sha1": digest,
        "options": omni.contrast_output_options(),
        "sources": {key: source_token(root) for key, root in roots.items()},
        "order": omni._resolve_order_reduction_passes() if omni._contrast_selection_mode == "stream_order" else None,
    }


def contrast_completed(wd, *, expected=None):
    base = Path(wd) / "wepp"
    try:
        receipt = base / "forest-contrast.json"
        tables = base / "output/interchange"
        if any(path.is_symlink() for path in (base, tables.parent, tables)):
            return False
        forest.file_identity(receipt)
        saved = json.loads(receipt.read_bytes())
        if expected is not None and saved != expected:
            return False
        release = saved["forest"]["release"]
        if release == forest.RELEASE:
            if saved.get("model") != forest.MODEL or not sediment_current(tables, saved):
                return False
        elif release != forest.PREVIOUS_RELEASE or any(k in saved for k in ("model", "routed", "trace_threshold_kg")):
            return False
        return saved["loss"] == forest.file_identity(tables / "loss_pw0.out.parquet")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
        return False


def contrast_status(omni, index, name, *, historical=False):
    entry = omni.contrast_dependency_tree.get(name, {})
    try:
        root = child_root(omni.wd, "contrasts", str(index))
        if "forest" not in entry:
            return "needs_run"
        current = binding(omni, index, name, previous=entry)
        if historical and entry["forest"].get("release") == forest.PREVIOUS_RELEASE:
            current["release"] = forest.PREVIOUS_RELEASE
        if entry["forest"] != current:
            return "needs_run"
        status = omni._load_contrast_run_status(index)
        if status and status.get("status") != "completed":
            return "needs_run"
        if not contrast_completed(root, expected=entry):
            return "needs_run"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "needs_run"
    return "up_to_date"


def _selected_passes(mapping, sources, topaz_ids):
    """Use only expected paths, never a path supplied by the selection file."""
    if len(mapping) != len(topaz_ids):
        raise ValueError("Incomplete Forest contrast selection")
    passes = {}
    for hill, topaz in enumerate(topaz_ids, 1):
        stem = mapping.get(str(topaz), mapping.get(topaz))
        for root, data in sources.items():
            path = root / "wepp/output" / f"H{hill}.hbp"
            if str(path.with_suffix("")) != stem:
                continue
            record = data["record"]
            identity = forest.file_identity(path)
            if identity != record.get("identities", {}).get(path.name):
                if forest.digest(path) != record["hashes"][path.name]:
                    raise ValueError(f"Changed Forest pass for hill {hill}")
            passes[path] = identity
            break
        else:
            raise ValueError(f"Unexpected source for TOPAZ {topaz}, WEPP {hill}")
    return passes


def prepare_contrast(omni, keys, mapping, options):
    """Resolve and validate the selection before resetting the child."""
    from wepppy.nodb.core import Wepp

    if options.get("plot_pw0"):
        raise ValueError("WEPP-Forest does not produce plot_pw0.txt. Uncheck Plot output.")
    baseline = Path(omni.wd)
    parent = Wepp.getInstance(omni.wd)
    forest.require_installed(parent)
    roots = {source_root(omni, key) for key in keys}
    data = {}
    for root in roots | {baseline}:
        if (root / "wepp/output").is_symlink():
            raise ValueError("Redirected Forest source")
        data[root] = forest._read(forest._state(root))
        if not data[root].get("completed"):
            raise ValueError(f"Run the incomplete Forest source {root.name} before routing")
    base = data[baseline]
    ids = tuple(base["record"]["ids"])
    translator = parent.watershed_instance.translator_factory()
    topaz_ids = [int(translator.top(wepp=i)) for i in ids]
    if any(d["mapping"] != topaz_ids or d["record"]["ids"] != list(ids) for d in data.values()):
        raise ValueError("Forest source hillslope mapping changed")
    metadata = base["record"].get("pollutants", {})
    if metadata and not pollutant_deck.current_geometry(baseline, base["geometry"]):
        raise ValueError("Delineation changed. Regenerate the Forest baseline.")
    for source in data.values():
        if (source["record"].get("pollutants", {}) != metadata
                or source.get("tracers", {}) != base.get("tracers", {})
                or (metadata and not pollutant_deck.current_geometry(baseline, source["geometry"]))):
            raise ValueError("Rerun Omni sources with the same pollutant configuration and calendar")
    passes = _selected_passes(mapping, {root: data[root] for root in roots}, topaz_ids)
    runs = baseline / "wepp/runs"
    files = base["watershed_inputs"]
    identities = forest._check_inputs(forest._state(baseline), files, base.get("watershed_identities"))
    control = read_watershed(runs)
    if forest.file_identity(runs / "pw0.run.toml") != identities["pw0.run.toml"]:
        raise ValueError("Watershed control changed during admission")
    sources = {}
    if metadata:
        for i, path in enumerate(passes, start=1):
            sources.setdefault(path.parents[2], []).append(i)
        for root in sources:
            _check_hill_source(root, data[root])
    return runs, control, files, passes, base, [(root, data[root], hills) for root, hills in sources.items()]


def _check_hill_source(root, data):
    from wepp_runner.pollutant_tables import HILL

    record = data["record"]
    name = "interchange/" + HILL
    path = root / "wepp/output" / name
    if path.parent.is_symlink() or path.parent.parent.is_symlink():
        raise ValueError("Redirected Forest source table")
    if (forest.file_identity(path) != record["identities"][name]
            and forest.digest(path) != record["hashes"][name]):
        raise ValueError("Changed pollutant hillslope table")
    return path


def _contrast_tracers(runner, base, sources, hashes):
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    from wepp_runner.pollutant_tables import HILL

    folder = runner.output / "interchange"
    target = folder / HILL
    metadata = base["record"]["pollutants"]
    count = 0
    # Filter streamed batches by the same element IDs that supplied each pass.
    schema = pq.ParquetFile(_check_hill_source(*sources[0][:2])).schema_arrow
    with pq.ParquetWriter(target, schema) as writer:
        for root, source, hills in sources:
            selected = pa.array(hills, type=pa.int32())
            table = pq.ParquetFile(_check_hill_source(root, source))
            for batch in table.iter_batches():
                filtered = batch.filter(pc.is_in(batch.column("wepp_id"), value_set=selected))
                if len(filtered):
                    writer.write_batch(filtered)
                    count += len(filtered)
            _check_hill_source(root, source)
    if count != len(base["record"]["ids"]) * len(metadata["ids"]) * len(metadata["years"]):
        raise ValueError("Missing Forest contrast pollutant hill rows")
    hashes[HILL] = forest.digest(target)
    panel = base["tracers"]
    result = dict(metadata, geometry=base["geometry"], generation=uuid.uuid4().hex, constituents=pollutant_deck.labels(panel),
                  spatial=bool(panel["overrides"]), hashes=hashes, tracer_digest=base["tracer_digest"],
                  identities={key: forest.file_identity(folder / key) for key in hashes})
    forest._write(runner.output.parent / "forest-contrast-pollutants.json", result)


def route_contrast(wepp, prepared, options, workers):
    from wepp_runner.forest_controls import write_control
    from wepppy.wepp.interchange.interchange_documentation import generate_interchange_documentation

    inputs, control, files, passes, base, sources = prepared
    runner = forest._runner(wepp, workers)
    runner.runs.mkdir(parents=True, exist_ok=True)
    for name, (_, expected) in files.items():
        if name == "pw0.run.toml":
            continue
        target = runner.runs / name
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(inputs / name, target)
        if forest.digest(target) != expected:
            raise ValueError("Baseline watershed input changed during staging")
    paths = tuple(passes)
    for block in control["inputs"]["hillslopes_block"]:
        block["pass_file"] = os.path.relpath(paths[block["hillslope_id"] - 1], runner.runs)
    if options.get("tcr_out"):
        control["outputs"]["outlet_timing"] = True
    write_control(runner.runs, "pw0", control)
    if sources:
        hashes = runner.contrast(pollutants=base["record"]["pollutants"])
        _contrast_tracers(runner, base, sources, hashes)
    else:
        runner.contrast()
    if any(forest.file_identity(p) != identity for p, identity in passes.items()):
        raise ValueError("Selected pass changed while routing")
    generate_interchange_documentation(str(runner.output / "interchange"), forest_contrast=True)


def contrast_entry(omni, index, name, expected, wd):
    current = type(omni).getInstance(omni.wd)
    names = current.contrast_names or []
    selection = forest.file_identity(Path(current._contrast_sidecar_path(index)))
    if index > len(names) or names[index - 1] != name or binding(current, index, name) != expected:
        raise ValueError("Omni sources or selection changed during routing")
    base = Path(wd) / "wepp"
    threshold = trace_threshold(read_watershed(base / "runs"))
    tables = base / "output/interchange"
    hashes, identities = {}, {}
    for name in (forest.DAILY, forest.ANNUAL):
        if name == forest.ANNUAL and threshold is None:
            continue
        path = tables / name
        identities[name] = forest.file_identity(path)
        hashes[name] = forest.digest(path)
    # Parent NoDb uses jsonpickle. Each entry must remain self-contained in
    # its raw JSON for comparison with the child receipt during ZIP restore.
    details = {"model": deepcopy(forest.MODEL), "trace_threshold_kg": threshold,
               "routed": hashes, "routed_identities": identities}
    manifest = base / "forest-contrast-pollutants.json"
    if manifest.exists() or (base / "output/interchange/pollutant.outlet.parquet").exists():
        forest.file_identity(manifest)
        details["tracers"] = json.loads(manifest.read_bytes())
    return {
        **details,
        "forest": expected,
        "sidecar_identity": selection,
        "loss": forest.file_identity(base / "output/interchange/loss_pw0.out.parquet"),
    }


def publish_contrast(wd, entry):
    forest.refresh_interchange(wd)
    forest._write(Path(wd) / "wepp/forest-contrast.json", entry)


def scenario_binding(omni, dependency):
    key = omni._normalize_scenario_key(dependency)
    baseline = source_token(omni.wd)
    source = baseline if key == str(omni.base_scenario) else source_token(source_root(omni, key))
    return {"source": source, "baseline": baseline}


def scenario_current(omni, name, dependency):
    root = child_root(omni.wd, "scenarios", name)
    try:
        saved = json.loads((root / "wepp/forest-scenario.json").read_bytes())
        return (saved == dict(scenario_binding(omni, dependency), child=source_token(root))
                and (root / "wepp/output/interchange/loss_pw0.out.parquet").is_file())
    except (OSError, ValueError):
        return False


def current_child(omni, name):
    from .omni import OmniScenario, _scenario_name_from_scenario_definition

    for definition in omni.scenarios:
        if _scenario_name_from_scenario_definition(definition) == name:
            dependency = omni._scenario_dependency_target(OmniScenario.parse(definition["type"]), definition)
            return scenario_current(omni, name, dependency)
    return False


def visible_scenario(omni, name):
    root = child_root(omni.wd, "scenarios", name)
    if (root / "wepp/runs/pw0.run.toml").is_file() or forest._state(root).exists():
        return current_child(omni, name)
    return True


def native_contrast(wd):
    base = Path(wd) / "wepp"
    return (base / "forest-contrast.json").exists() or (base / "runs/pw0.run.toml").exists()
