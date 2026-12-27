"""NoDb adapter for the installed Forest pair."""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import tempfile
import time
import uuid

from wepp_runner import wepp_runner
from wepp_runner.forest_controls import CHANNEL, OPTIONAL, input_identity, input_target, inspect_controls, make_control, trace_threshold, write_control
from wepp_runner.forest_release import MODEL, PREVIOUS_RELEASE, RELEASE, digest, trusted_model
from wepp_runner.wepp_rs_runner import ANNUAL, DAILY, watershed_tables, ForestRunner, Generation, file_identity, retained_report


def selected(wepp):
    return getattr(wepp, "wepp_bin", None) == RELEASE


def is_forest_binary(binary):
    """Recognize the reserved family for rejection, never for authorizing a run."""
    return isinstance(binary, str) and binary.startswith("wepp_forest_rs_")


def selected_for_execution(wepp):
    """Reject a retired selection before positional preparation or cleanup."""
    binary = getattr(wepp, "wepp_bin", None)
    if is_forest_binary(binary) and binary != RELEASE:
        raise ValueError("Choose an installed WEPP Exec release before running WEPP.")
    return binary == RELEASE


def tracing_supported(binary):
    """Read the advertised feature only for the Forest pair already admitted by inventory."""
    if binary != RELEASE:
        return False
    from wepp_runner.forest_release import SIDECARS

    try:
        raw = (Path(wepp_runner.wepp_bin_dir) / (RELEASE + ".json")).read_bytes()
    except OSError:
        return False
    if sha256(raw).hexdigest() != SIDECARS[RELEASE]:
        return False
    features = json.loads(raw)["features"]
    version = features.get("hillslope_sediment_tracing_version")
    return (features.get("hillslope_sediment_tracing_supported") is True
            and type(version) is int and version == 1
            and features.get("hillslope_sediment_event_threshold_supported") is True)


def sediment_routing(wepp, binary, payload=None):
    """Resolve proposed or saved attribution without changing physical routing."""
    payload = payload or {}
    # A switch to another executable leaves saved Forest preferences dormant.
    saved = getattr(wepp, "trace_hillslope_sediment", False) if binary == RELEASE else False
    enabled = payload.get("trace_hillslope_sediment", saved)
    if enabled is False and "hillslope_event_threshold_kg" not in payload:
        return None
    if not tracing_supported(binary):
        raise ValueError("Choose a WEPP Exec version with hillslope sediment tracing support.")
    routing = {
        "trace_hillslope_sediment": enabled,
        "hillslope_event_threshold_kg": payload.get(
            "hillslope_event_threshold_kg", getattr(wepp, "hillslope_event_threshold_kg", 0.0)),
    }
    try:
        trace_threshold({"routing": routing})
    except (ValueError, OverflowError) as exc:
        raise ValueError("Correct the minimum daily export or turn off hillslope sediment tracing.") from exc
    return routing if enabled else None


def snow_albedo(wepp, *, binary=None, payload=None, snow=None):
    """Resolve the proposed or saved fraction before applying or preparing inputs."""
    from .wepp import SnowOpts

    payload = payload or {}
    if snow is None:
        snow = payload.get("checkbox_wepp_snow")
    if not isinstance(snow, bool):  # Blank and null routine fields preserve saved state.
        snow = getattr(wepp, "run_snow", False)
    if not snow:
        return 0.5
    saved = getattr(getattr(wepp, "snow_opts", None), "albedo", 0.5)
    value = SnowOpts.parse_albedo(payload.get("snow_opts_albedo", saved))
    if value != 0.5:
        from wepp_runner.forest_release import verify_files
        if ((binary or getattr(wepp, "wepp_bin", None)) != RELEASE or
                verify_files(Path(wepp_runner.wepp_bin_dir)).get("snow_albedo_supported") is not True):
            raise ValueError("Choose a WEPP-Forest build with snow albedo support or reset snow albedo to 0.50.")
    return value


def _verify_soils(wepp, runs, ids, controls=None):
    from wepppy.soils import forest_rs
    if forest_rs.configured(wepp):
        from wepppy.soils.forest_rs.profiles import verify_pairs
        if controls is not None:
            for i in ids:
                if controls[f"p{i}"]["inputs"]["soil"] != f"p{i}.sol":
                    raise ValueError(f"Expected generated Forest soil p{i}.sol")
        verify_pairs(runs, ids)


def check_before_preparation(wepp, *, snow=None):
    """Check the installed pair before removing any earlier run products."""
    if selected_for_execution(wepp):
        require_installed(wepp)
        from wepppy.soils import forest_rs
        if forest_rs.configured(wepp):
            soils = wepp.soils_instance
            from .soils import SoilsMode
            forest_rs.preflight(soils, soils.mode == SoilsMode.Gridded)
    snow_albedo(wepp, snow=snow)


def require_installed(wepp):
    if not selected(wepp):
        raise ValueError("Forest executable selection changed")
    require_compatible(wepp)


def require_compatible(wepp, payload=None):
    from wepppy.nodb.single_input_policy import single_input_uploads_enabled

    def option(name, default=None):
        value = (payload or {}).get(name, default)
        if isinstance(value, (list, tuple, set)):
            return next((v for v in value if v not in ("", None)), default)
        return value

    if RELEASE not in wepp_runner.get_linux_wepp_bin_opts():
        raise ValueError("WEPP-Forest is unavailable. Choose an installed WEPP Exec release.")
    if set(getattr(wepp, "mods", ()) or ()) & {"swat", "roads"} or single_input_uploads_enabled(wepp):
        raise ValueError("Forest does not support SWAT recall, Roads or single-input uploads")
    climate = getattr(wepp, "climate_instance", None)
    if getattr(climate, "is_single_storm", False):
        raise ValueError("Forest requires continuous climate")
    if getattr(climate, "cli_fn", None) and Path(climate.cli_path).is_file() and climate.is_breakpoint:
        raise ValueError("Forest requires non-breakpoint climate")
    step = option("dtchr_override") or getattr(wepp, "dtchr_override", None)
    if step is not None and float(step) != 600:
        raise ValueError("Forest requires a 600 second channel timestep")
    reject_legacy_phosphorus(payload or {})
    if not option("checkbox_wepp_watershed", getattr(wepp, "run_wepp_watershed", True)):
        raise ValueError("Native hillslope-only completion is unavailable")


def reject_legacy_phosphorus(payload):
    # Preserve saved coefficients for a later switch back. Check both aliases,
    # even if a blank unprefixed value accompanies the prefixed field.
    for key in ("surf_runoff", "lateral_flow", "baseflow", "sediment"):
        for name in (key, "phosphorus_opts_" + key):
            if payload.get(name) not in (None, ""):
                raise ValueError("Selected WEPP executable does not support simple phosphorus inputs")


def hill_ids(wepp):
    return tuple(sorted(int(i) for i in wepp.watershed_instance.translator_factory().iter_wepp_sub_ids()))


def _manual_controls(wepp):
    from wepppy.nodb.mods.weppwq import WeppWq, management_owns_wq

    # Wepp.clean also initializes new projects before delineation and mod creation.
    wd = getattr(wepp, "wd", None)
    if not wd or not (Path(wd) / WeppWq.filename).is_file():
        return {}
    wq = WeppWq.for_run(wd)
    if wq is not None and management_owns_wq(wq):
        return None
    return wq.controls if wq is not None else {}


def require_manual_support(wepp, binary):
    if binary != RELEASE and _manual_controls(wepp) and not wepp_runner.hillslope_supports_wq(binary):
        raise ValueError(f"Saved WEPP-WQ inputs require a compatible WEPP Exec. Choose {RELEASE}.")


def _manual_inputs(wepp, ids=None):
    """Bind only saved controls and their explicitly named chemistry inputs."""
    from wepppy.wepp.wq_manifest import ordered_ofes, parse_wq_manifest

    controls = _manual_controls(wepp)
    if not controls:
        return controls, {}
    if ids is None:
        ids = hill_ids(wepp)
    unknown = set(controls) - {str(i) for i in ids}
    if unknown:
        raise ValueError(f"Unknown WEPP-WQ hillslopes: {sorted(unknown)}")
    names = {"cropReferenceNumbers.dat"}
    for text in controls.values():
        manifest = parse_wq_manifest(text)
        files = manifest.get("files")
        required = {"crop_database", "pesticide_database", "fertilizer_database", "atmospheric_deposition"}
        if not isinstance(files, dict) or set(files) != required:
            raise ValueError("Supply all four WEPP-WQ database and deposition paths in [files].")
        paths = list(files.values())
        for plane in ordered_ofes(manifest):
            paths.extend([plane.get("management"), plane.get("soil_chemistry")])
        if any(not isinstance(name, str) or not name.strip() for name in paths):
            raise ValueError("Supply a relative file path for each WEPP-WQ input.")
        names.update(paths)

    runs = Path(wepp.runs_dir)
    if runs.is_symlink() or runs.parent.is_symlink():
        raise ValueError("Expected a real WEPP-WQ runs directory")
    runs = runs.resolve()
    identities = {}
    reserved = {
        *OPTIONAL.values(), *CHANNEL.values(), "tc.txt", "tcr.txt", "wepp_ui.txt", "phosphorus.txt",
        "snow.txt", "cancov.txt", "simfire.txt", "firedate.txt",
    }
    for name in sorted(names):
        relative = Path(name)
        if (not relative.parts or relative.is_absolute() or any(p.startswith(".") for p in relative.parts)
                or relative.parts[0] in reserved or re.match(r"^p(?:w0|[0-9]+)\.(?!chm(?:mgt)?$)", relative.parts[0])):
            raise ValueError(f"Unsafe or reserved WEPP-WQ input: {name}")
        path = runs / relative
        if (any(p.is_symlink() for p in _relative_chain(runs, relative))
                or not path.is_file() or path.stat().st_nlink != 1):
            raise ValueError(f"Stage a regular, unlinked WEPP-WQ file in wepp/runs: {name}")
        input_identity(runs, name, identities)
    return controls, identities


def _relative_chain(runs, relative):
    for part in relative.parts:
        runs = runs / part
        yield runs


def clean_manual_runs(wepp):
    """Leave user chemistry in place while clearing the rest of a prepared deck."""
    if not selected(wepp):
        require_manual_support(wepp, wepp.wepp_bin)
        return False
    _, files = _manual_inputs(wepp)
    if not files:
        return False
    runs = Path(wepp.runs_dir)
    keep = {runs / name for name in files}
    parents = {parent for file in keep for parent in file.parents}
    for root, dirs, names, fd in os.fwalk(runs, topdown=False, follow_symlinks=False):
        for name in names:
            if Path(root) / name not in keep:
                os.unlink(name, dir_fd=fd)
        for name in dirs:
            path = Path(root) / name
            if path.is_symlink():
                os.unlink(name, dir_fd=fd)
            elif path not in parents:
                os.rmdir(name, dir_fd=fd)
    return True


def prepare(wepp, *, watershed=False, frost=None, baseflow=None, pmet=None, snow=None, wepp_ui=None):
    """Run only after all optional inputs have been finalized."""
    require_installed(wepp)
    from wepppy.nodb.mods.weppwq import WeppWq, management_owns_wq

    runs = Path(wepp.runs_dir)
    climate = wepp.climate_instance
    if climate.is_single_storm or runs.is_symlink() or runs.parent.is_symlink():
        raise ValueError("Forest requires a continuous project and a real runs directory")
    flags = {"frost": wepp.run_frost if frost is None else frost,
             "gwcoeff": wepp.run_baseflow if baseflow is None else baseflow,
             "pmetpara": wepp.run_pmet if pmet is None else pmet}
    opts = {key: OPTIONAL[key] for key, enabled in flags.items() if enabled}
    if (wepp.run_snow if snow is None else snow):
        opts["snow"] = {key: getattr(wepp.snow_opts, key) for key in ("rst", "newsnw", "ssd")}
        albedo = snow_albedo(wepp, snow=True)
        if albedo != 0.5:
            opts["snow"]["albedo"] = albedo
    years = int(climate.input_years)
    ids = hill_ids(wepp)
    if watershed:
        stem, control = make_control(years=years, options=opts, ids=ids)
        routing = sediment_routing(wepp, wepp.wepp_bin)
        if routing:
            control["routing"] = routing
        write_control(runs, stem, control)
        return
    from . import pollutant_deck
    hourly = wepp.run_wepp_ui if wepp_ui is None else wepp_ui
    _check_panel_job(wepp)
    configured = pollutant_deck.prepare(wepp, ids, hourly=hourly)
    wq = WeppWq.for_run(wepp.wd)
    enabled = set()
    if wq and management_owns_wq(wq):
        from wepppy.nodb.mods.weppwq.palouse import prepare_inputs
        ws = wepp.watershed_instance
        enabled.update(prepare_inputs(wepp, wepp.landuse_instance, ws, ws.translator_factory(), runs, "", climate))
    elif wq:
        for i in ids:
            if wq.materialize(i, runs, forest=True):
                enabled.add(i)
    for i in ids:
        write_control(runs, *make_control(years=years, options=opts, hill=i,
                                          hourly=hourly, pollutants=configured,
                                          chemistry=i in enabled))


def _fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _panel_binding(wepp, payload=None):
    from .pollutant_deck import effective
    hourly = (payload or {}).get("checkbox_hourly_seepage", getattr(wepp, "run_wepp_ui", False))
    return _fingerprint([bool(hourly), effective(wepp, payload)])


def _check_panel_job(wepp):
    from rq import get_current_job
    job = get_current_job()
    bound = job.meta.get("forest", {}) if job else {}
    if "panel" in bound and bound["panel"] != _panel_binding(wepp):
        raise ValueError("Pollutants or hourly setting changed after admission")
    return bound


def admission(wepp, *, prepared, watershed_only, requested=None, payload=None):
    """Keep bounded identifiers on the queue. Leave physical file content in the checkout."""
    if requested is None:
        require_installed(wepp)
    elif requested == RELEASE:
        require_compatible(wepp, payload)
    else:
        raise ValueError("Expected the Forest pair")
    ids = hill_ids(wepp)
    result = dict(release=RELEASE, mapping=_fingerprint([ids, _mapping(wepp, ids)]))
    if not prepared and not watershed_only:
        result["manual_wq"] = _fingerprint(_manual_inputs(wepp, ids))
        result["panel"] = _panel_binding(wepp, payload)
    if watershed_only:
        prior = load_generation(wepp.wd, wepp=wepp)
        result["prior"] = prior.receipt
        data = _read(_state(wepp.wd))
        result["attempt"] = data["attempt"]
        if not prepared:
            from .pollutant_deck import effective
            saved = data.get("tracers", {})
            proposed = effective(wepp, payload)
            if proposed.get("rows") != saved.get("rows"):
                raise ValueError("Regenerate hillslopes before changing pollutants.")
    if prepared:
        runs = Path(wepp.runs_dir)
        if watershed_only:
            _verify_soils(wepp, runs, ids)
        else:
            result["hills"] = _fingerprint(_hill_controls(wepp, runs, ids)["files"])
        result["watershed"] = _fingerprint(inspect_controls(runs, ids, watershed=True)["files"])
    return result


def bind_queue(parent, wepp, *, prepared, watershed_only):
    original = parent.meta.get("forest")
    if not selected(wepp):
        if original:
            raise ValueError("Forest selection changed before execution")
        return
    current = admission(wepp, prepared=prepared, watershed_only=watershed_only)
    if original is not None and original != current:
        raise ValueError("Forest checkout changed after submission")
    current.setdefault("attempt", parent.id)
    parent.meta["forest"] = current


def _check_job(wepp, ids, *, attempt=None, inputs=None, role=None):
    from rq import get_current_job
    job = get_current_job()
    if job is None:
        return
    bound = job.meta.get("forest")
    if (not bound or not selected(wepp) or bound.get("release") != RELEASE
            or bound["mapping"] != _fingerprint([ids, _mapping(wepp, ids)])
            or (attempt is not None and bound["attempt"] != attempt)
            or (role in bound and bound[role] != _fingerprint(inputs))):
        raise ValueError("Forest job no longer matches its admission")
    return bound["attempt"]


def _runner(wepp, workers):
    require_installed(wepp)
    from rq import get_current_job
    job = get_current_job()
    deadline = float("inf")
    if job and job.timeout and job.timeout > 0:
        elapsed = time.time() - job.started_at.timestamp() if job.started_at else 0
        deadline = time.monotonic() + job.timeout - elapsed
    return ForestRunner(wepp_runner.wepp_bin_dir, wepp.runs_dir,
                        threads=min(16, max(1, workers)), deadline=deadline,
                        cancelled=lambda: bool(job and job.is_canceled))


def _state(wd):
    return Path(wd) / "wepp" / "forest-generation.json"


def _write(state, data):
    with tempfile.NamedTemporaryFile(dir=state.parent, mode="w", delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(data, stream)
            stream.close()
            temp.replace(state)
        finally:
            temp.unlink(missing_ok=True)


def _mapping(wepp, ids):
    translator = wepp.watershed_instance.translator_factory()
    values = [int(translator.top(wepp=i)) for i in ids]
    if len(set(values)) != len(ids) or ids != hill_ids(wepp):
        raise ValueError("Invalid Forest hillslope mapping")
    return values


def _read(state, *, allow_previous=False):
    if state.is_symlink() or state.parent.is_symlink() or not state.is_file():
        raise ValueError("Invalid Forest provenance location")
    data = json.loads(state.read_bytes())
    previous = allow_previous and data["release"] == PREVIOUS_RELEASE and "model" not in data
    if not previous and (
        (not allow_previous and data["release"] != RELEASE)
        or trusted_model(data["release"], data.get("model")) is None
    ):
        raise ValueError("Forest release or source provenance changed")
    if not data["attempt"]:
        raise ValueError("Forest release or attempt changed")
    return data


def _check_inputs(state, inputs, previous=None):
    runs = state.parent / "runs"
    if runs.is_symlink() or not inputs:
        raise ValueError("Missing Forest admission")
    runs = runs.resolve(strict=True)
    current = {}
    for name, (relative, expected) in inputs.items():
        target = input_target(runs, name)
        if str(target.relative_to(runs)) != relative:
            raise ValueError("Forest inputs changed during execution")
        current[name] = file_identity(target)
        if (previous is None or previous.get(name) != current[name]) and digest(target) != expected:
            raise ValueError("Forest inputs changed during execution")
    return current


def check_skipped_stage(wepp, *, routed=False):
    """Bind legacy no-op stages to their attempt without rereading model files."""
    data = _read(_state(wepp.wd))
    _check_job(wepp, tuple(data["record"]["ids"]), attempt=data["attempt"])
    if routed and not data.get("routed"):
        raise ValueError("Missing Forest routing")


def load_generation(wd, *, wepp=None, routed=False, completed=False):
    state = _state(wd)
    # Historical results and verified retirement can read the previous inventory.
    # Execution always passes the live project and requires the current pair.
    data = _read(state, allow_previous=wepp is None)
    if completed and not data.get("completed"):
        raise ValueError("Incomplete Forest publication")
    record = data["record"]
    record["ids"] = tuple(record["ids"])
    generation = Generation(**record)
    output = state.parent / "output"
    generation.verify(output)
    if wepp is not None:
        _check_job(wepp, generation.ids, attempt=data["attempt"])
        if data["mapping"] != _mapping(wepp, generation.ids):
            raise ValueError("Forest project mapping changed")
        _check_inputs(state, data["inputs"], data.get("input_identities"))
        if routed or completed:
            _check_inputs(state, data["watershed_inputs"], data.get("watershed_identities"))
    if routed or completed:
        expected_tables = watershed_tables(generation.pollutants, data.get("trace_threshold_kg"))
        if data["release"] == PREVIOUS_RELEASE:
            expected_tables = expected_tables - {DAILY, ANNUAL}
        if (set(data["routed"]) != expected_tables
                or os.path.lexists(output / "interchange" / ANNUAL) != (ANNUAL in expected_tables)):
            raise ValueError("Incomplete Forest watershed publication")
        identities = data.get("routed_identities", {})
        for name, expected in data["routed"].items():
            path = output / "interchange" / name
            if file_identity(path) != identities.get(name) and digest(path) != expected:
                raise ValueError("Forest watershed publication changed")
    if completed:
        summary = output / "interchange/totalwatsed3.parquet"
        if file_identity(summary) != data.get("summary_identity") and data["completed"] != digest(summary):
            raise ValueError("Incomplete Forest publication")
        ForestRunner.verify_summary(generation, summary, generation.ids)
    return generation


def refresh_interchange(wd):
    """Refresh all native products after publication or retirement."""
    from wepppy.query_engine import request_catalog_refresh

    request_catalog_refresh(wd, "wepp/output/interchange")


def complete(wepp):
    state = _state(wepp.wd)
    data = _read(state)
    generation = load_generation(wepp.wd, wepp=wepp, routed=True)
    path = state.parent / "output/interchange/totalwatsed3.parquet"
    data["summary_identity"] = file_identity(path)
    ForestRunner.verify_summary(generation, path, generation.ids)
    _check_panel_job(wepp)
    refresh_interchange(wepp.wd)
    data["completed"] = digest(path)
    output = state.parent / "output"
    data["reports"] = {name: digest(output / name) for name in REPORTS if (output / name).exists()}
    if _read(state)["attempt"] != data["attempt"]:
        raise ValueError("Superseded Forest run")
    _write(state, data)


def has_run(output):
    try:
        load_generation(Path(output).parent.parent, completed=True)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False
    return True


ROUTING_REPORTS = ("interchange/return_period_events.parquet", "interchange/return_period_event_ranks.parquet")
REPORTS = ("interchange/README.md", *ROUTING_REPORTS)


def _hill_controls(wepp, runs, ids):
    state = _state(wepp.wd)
    prior = None
    if (state.parent / "output/interchange/H.reporting.json").is_file():
        prior = _read(state, allow_previous=True)
    controls = inspect_controls(runs, ids, owned_csv=prior and prior.get("diagnostics"))
    _verify_soils(wepp, runs, ids, controls["controls"])
    return controls


def _retire_hills(wepp, runner, admitted):
    """Replace only a complete, unchanged set of owned products after admission."""
    output = runner.output
    if not output.exists() or all(retained_report(p) for p in output.iterdir()):
        return
    state = _state(wepp.wd)
    data = _read(state, allow_previous=True)
    generation = load_generation(wepp.wd, completed=True)
    files = dict(generation.hashes)
    files["interchange/H.reporting.json"] = generation.receipt
    files["interchange/totalwatsed3.parquet"] = data["completed"]
    files.update(("interchange/" + name, sha) for name, sha in data["routed"].items())
    files.update((name, data["reports"][name]) for name in REPORTS if name in data.get("reports", {}))
    expected = {output / name: sha for name, sha in files.items()}
    tables = output / "interchange"
    contents = {p for p in output.iterdir() if not retained_report(p)}
    if contents | set(tables.iterdir()) != set(expected) | {tables}:
        raise ValueError("Unexpected files in previous Forest publication")
    for name in admitted["diagnostics"]:
        path = runner.runs / name
        if path.exists():
            expected[path] = data["diagnostics"][name]
    if _read(state, allow_previous=True) != data or any(digest(path) != sha for path, sha in expected.items()):
        raise ValueError("Previous Forest publication changed")
    # Invalidate completion before removing anything. Retire the legacy success
    # signal first so interruption cannot expose a previous run as finished.
    data.pop("completed")
    _write(state, data)
    loss = tables / "loss_pw0.out.parquet"
    loss.unlink()
    for path in expected:
        if path != loss:
            path.unlink()
    tables.rmdir()
    refresh_interchange(wepp.wd)


def _verify_manual_deck(wepp, ids, expected, admitted):
    from wepppy.nodb.mods.weppwq import WeppWq

    controls, files = _manual_inputs(wepp, ids)
    if expected != _fingerprint((controls, files)):
        raise ValueError("Manual WEPP-WQ inputs changed after submission")
    if controls is None:  # Management supplies the selection and manifests.
        return
    for i in ids:
        name = f"p{i}.wq"
        text = controls.get(str(i))
        binding = admitted["controls"][f"p{i}"].get("water_quality")
        if binding != ({"config": name} if text else None):
            raise ValueError(f"WEPP-WQ hillslope selection changed for p{i}")
        if text:
            staged = sha256(WeppWq.forest_manifest(text).encode()).hexdigest()
            if admitted["files"].get(name) != [name, staged]:
                raise ValueError(f"Staged WEPP-WQ manifest changed for p{i}")


def run_hills(wepp, workers):
    runner = _runner(wepp, workers)
    ids = hill_ids(wepp)
    admitted = _hill_controls(wepp, runner.runs, ids)
    mapping = _mapping(wepp, ids)
    state = _state(wepp.wd)
    if state.parent != runner.runs.parent:
        raise ValueError("Conflicting Forest project roots")
    from rq import get_current_job
    job = get_current_job()
    expected = job.meta.get("forest", {}).get("manual_wq") if job else None
    if expected:
        _verify_manual_deck(wepp, ids, expected, admitted)
    attempt = _check_job(wepp, ids, inputs=admitted["files"], role="hills")
    from .pollutant_deck import geometry, snapshot
    bound = _check_panel_job(wepp)
    tracers = snapshot(runner.runs, admitted.get("pollutants"))
    if "panel" in bound and "hills" not in bound:
        if bound["panel"] != _fingerprint([bool(getattr(wepp, "run_wepp_ui", False)), tracers]):
            raise ValueError("Prepared pollutants differ from the admitted settings")
    mapping_files = geometry(wepp.wd) if tracers else {}
    _retire_hills(wepp, runner, admitted)
    result = runner.hillslopes(ids, admitted=admitted)
    input_ids = _check_inputs(state, admitted["files"])
    _check_panel_job(wepp)
    _write(state, dict(record=asdict(result), release=RELEASE, model=MODEL, hillslope_threads=runner.threads,
                       tracers=tracers, tracer_digest=_fingerprint(tracers), geometry=mapping_files,
                       inputs=admitted["files"], input_identities=input_ids,
                       diagnostics={name: digest(runner.runs / name) for name in admitted["diagnostics"]},
                       mapping=mapping, attempt=attempt or uuid.uuid4().hex))


def run_watershed(wepp):
    start = time.monotonic()
    state = _state(wepp.wd)
    data = _read(state)
    if "hillslope_threads" in data:
        workers = data["hillslope_threads"]
        if type(workers) is not int or not 1 <= workers <= 16:
            raise ValueError("Invalid Forest hillslope thread allocation")
    else:
        # Older generations predate the saved allocation.
        from wepppy.nodb.core.wepp_run_service import hillslope_worker_count
        workers = hillslope_worker_count()
    runner = _runner(wepp, workers)
    generation = load_generation(wepp.wd, wepp=wepp)
    _verify_soils(wepp, runner.runs, generation.ids)
    admitted = inspect_controls(runner.runs, generation.ids, watershed=True)
    _check_job(wepp, generation.ids, inputs=admitted["files"], role="watershed")
    if data.get("routed"):
        prior = runner.watershed_hashes(runner.output, pollutants=generation.pollutants,
                                        threshold=data.get("trace_threshold_kg"))
        if data["routed"] != prior or _read(state) != data:
            raise ValueError("Previous watershed products changed")
        reports = [name for name in REPORTS if (runner.output / name).exists()]
        if any(digest(runner.output / name) != data.get("reports", {}).get(name) for name in reports):
            raise ValueError("Previous Forest reports changed")
        data.pop("completed", None)
        previous = data.pop("routed")
        _write(state, data)
        for name in reports:
            (runner.output / name).unlink()
        for name in previous:
            (runner.output / "interchange" / name).unlink()
        # A failed reroute must not leave the removed products indexed.
        refresh_interchange(wepp.wd)
    identities = {}
    routed = runner.watershed(generation, admitted=admitted, identities=identities)
    input_ids = _check_inputs(state, admitted["files"])
    if _read(state)["attempt"] != data["attempt"]:
        raise ValueError("Superseded Forest run")
    data.pop("completed", None)
    _check_panel_job(wepp)
    data.update(trace_threshold_kg=trace_threshold(admitted["controls"]["pw0"]),
                routed=routed, routed_identities=identities, publication=uuid.uuid4().hex,
                watershed_inputs=admitted["files"], watershed_identities=input_ids)
    _write(state, data)
    return True, time.monotonic() - start


def aggregate(wepp):
    runner = _runner(wepp, 1)
    generation = load_generation(wepp.wd, wepp=wepp)
    path = runner.output / "interchange/totalwatsed3.parquet"
    if path.exists():
        runner.verify_summary(generation, path, generation.ids)
        return path
    return runner.totalwatsed3(generation)
