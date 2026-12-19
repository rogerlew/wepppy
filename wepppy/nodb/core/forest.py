"""NoDb adapter for the staged Forest pair. Discovery remains closed pending qualification."""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import time
import uuid

from wepp_runner import wepp_runner
from wepp_runner.forest_controls import OPTIONAL, input_identity, inspect_controls, make_control, write_control
from wepp_runner.forest_release import RELEASE, digest, verify_pair
from wepp_runner.wepp_rs_runner import ForestRunner, Generation


def selected(wepp):
    return getattr(wepp, "wepp_bin", None) == RELEASE


def require_installed(wepp):
    if not selected(wepp) or RELEASE not in wepp_runner.get_linux_wepp_bin_opts():
        raise ValueError("WEPP-Forest 1.2.1 is unavailable. Choose an installed WEPP Exec release.")
    if any(mod in getattr(wepp, "mods", ()) for mod in ("swat", "ag_fields", "agfields")):
        raise ValueError("Forest does not support SWAT recall or weighted AgFields routing")
    if not getattr(wepp, "run_wepp_watershed", True):
        raise ValueError("Native hillslope-only completion is unavailable")
    verify_pair(Path(wepp_runner.wepp_bin_dir))


def hill_ids(wepp):
    return tuple(sorted(int(i) for i in wepp.watershed_instance.translator_factory().iter_wepp_sub_ids()))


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
    years = int(climate.input_years)
    ids = hill_ids(wepp)
    if watershed:
        write_control(runs, *make_control(years=years, options=opts, ids=ids))
        return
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
                                          hourly=wepp.run_wepp_ui if wepp_ui is None else wepp_ui,
                                          chemistry=i in enabled))


def _fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def admission(wepp, *, prepared, watershed_only):
    """Keep bounded identifiers on the queue. Leave physical file content in the checkout."""
    require_installed(wepp)
    ids = hill_ids(wepp)
    result = dict(release=RELEASE, mapping=_fingerprint([ids, _mapping(wepp, ids)]))
    if watershed_only:
        prior = load_generation(wepp.wd, wepp=wepp)
        result["prior"] = prior.receipt
        result["attempt"] = _read(_state(wepp.wd))["attempt"]
    if prepared:
        runs = Path(wepp.runs_dir)
        if not watershed_only:
            result["hills"] = _fingerprint(inspect_controls(runs, ids)["files"])
        if wepp.run_wepp_watershed:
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
                        cancelled=lambda: bool(job and job.is_canceled),
                        progress=lambda event: wepp.logger.info("Forest %s", event),
                        log=lambda data: wepp.logger.info("Forest stderr %s", data.decode(errors="replace")))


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


def _read(state):
    if state.is_symlink() or state.parent.is_symlink() or not state.is_file():
        raise ValueError("Invalid Forest provenance location")
    data = json.loads(state.read_bytes())
    if data["release"] != RELEASE or not data["attempt"]:
        raise ValueError("Forest release or attempt changed")
    return data


def _check_inputs(state, inputs):
    current = {}
    runs = state.parent / "runs"
    if runs.is_symlink() or not inputs:
        raise ValueError("Missing Forest admission")
    for name in inputs:
        input_identity(runs.resolve(strict=True), name, current)
    if current != inputs:
        raise ValueError("Forest inputs changed during execution")


def load_generation(wd, *, wepp=None, routed=False, completed=False):
    state = _state(wd)
    data = _read(state)
    record = data["record"]
    record["ids"] = tuple(record["ids"])
    generation = Generation(**record)
    output = state.parent / "output"
    generation.verify(output)
    if wepp is not None:
        _check_job(wepp, generation.ids, attempt=data["attempt"])
        if data["mapping"] != _mapping(wepp, generation.ids):
            raise ValueError("Forest project mapping changed")
        _check_inputs(state, data["inputs"])
        if routed or completed:
            _check_inputs(state, data["watershed_inputs"])
    if routed or completed:
        if data["routed"] != ForestRunner.watershed_hashes(output):
            raise ValueError("Forest watershed publication changed")
    if completed:
        summary = output / "interchange/totalwatsed3.parquet"
        if data["completed"] != digest(summary):
            raise ValueError("Incomplete Forest publication")
        ForestRunner.verify_summary(generation, summary, generation.ids)
    return generation


def complete(wepp):
    state = _state(wepp.wd)
    data = _read(state)
    generation = load_generation(wepp.wd, wepp=wepp, routed=True)
    path = state.parent / "output/interchange/totalwatsed3.parquet"
    ForestRunner.verify_summary(generation, path, generation.ids)
    data["completed"] = digest(path)
    if _read(state)["attempt"] != data["attempt"]:
        raise ValueError("Superseded Forest run")
    _write(state, data)


def has_run(output):
    try:
        load_generation(Path(output).parent.parent, completed=True)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False
    return True


def run_hills(wepp, workers):
    runner = _runner(wepp, workers)
    ids = hill_ids(wepp)
    admitted = inspect_controls(runner.runs, ids)
    mapping = _mapping(wepp, ids)
    state = _state(wepp.wd)
    if state.parent != runner.runs.parent:
        raise ValueError("Conflicting Forest project roots")
    attempt = _check_job(wepp, ids, inputs=admitted["files"], role="hills")
    result = runner.hillslopes(ids, admitted=admitted)
    _check_inputs(state, admitted["files"])
    _write(state, dict(record=asdict(result), release=RELEASE, inputs=admitted["files"],
                       mapping=mapping, attempt=attempt or uuid.uuid4().hex))


def run_watershed(wepp):
    start = time.monotonic()
    runner = _runner(wepp, 1)
    state = _state(wepp.wd)
    data = _read(state)
    generation = load_generation(wepp.wd, wepp=wepp)
    admitted = inspect_controls(runner.runs, generation.ids, watershed=True)
    _check_job(wepp, generation.ids, inputs=admitted["files"], role="watershed")
    if data.get("routed"):
        raise ValueError("Previous watershed results require explicit retirement")
    routed = runner.watershed(generation, admitted=admitted)
    _check_inputs(state, admitted["files"])
    if _read(state)["attempt"] != data["attempt"]:
        raise ValueError("Superseded Forest run")
    data.pop("completed", None)
    data.update(routed=routed, watershed_inputs=admitted["files"])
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
