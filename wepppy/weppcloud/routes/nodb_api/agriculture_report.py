"""Project-authorized Palouse report and its shared economic assumption."""
from functools import wraps
from pathlib import Path

from flask import abort, jsonify, make_response, render_template, request
from flask_security import current_user

from wepppy.declarative.records import marker as declarative_marker
from wepppy.nodb.base import NoDbAlreadyLockedError, NoDbStaleWriteError
from wepppy.nodb.core import Landuse, Ron
from wepppy.nodb.core.ron import RonViewModel
from wepppy.nodb.mods.omni import Omni
from wepppy.nodb.mods.omni.omni import OmniScenario, _scenario_name_from_scenario_definition
from wepppy.nodb.mods.weppwq import DEFAULT_NITROGEN_PRICE_USD_PER_KG_N, WeppWq, management_owns_wq
from wepppy.nodb.unitizer import precisions
from wepppy.nodb.version import inspect_existing_version
from wepppy.weppcloud.routes._common import parse_json_payload
from wepppy.weppcloud.user_preferences import resolve_unitizer_presentation
from wepppy.weppcloud.utils import helpers as run_helpers
from wepppy.weppcloud.utils.helpers import (
    authorize_and_handle_with_exception_factory, error_factory, get_run_owners_lazy,
    url_for_run,
)

_PRICE_KEY = "nitrogen_fertilizer_price_usd_per_kg_n"


def _checked_parent_root(runid):
    """Bind the ordinary parent slug to its authorized project and physical mount."""
    if ";;" in runid or "pup" in request.args:
        abort(404)
    try:
        lexical = Path(run_helpers.get_wd(runid, prefer_active=False, read_only=True))
        authorized = Path(run_helpers.get_wd(runid, prefer_active=False))
    except ValueError:
        abort(404)
    locations = [
        (Path(run_helpers.PRIMARY_RUNS_ROOT), Path(runid[:2]) / runid),
        (Path(run_helpers.LEGACY_RUNS_ROOT), Path(runid)),
    ]
    if run_helpers._PLAYBACK_USE_CLONE:
        locations.append((Path(run_helpers._playback_path("PROFILE_PLAYBACK_RUN_ROOT", "runs")), Path(runid)))
    for mount, relative in locations:
        if lexical == mount / relative and authorized == lexical:
            physical = mount.resolve() / relative
            if lexical.is_dir() and lexical.resolve() == physical:
                return physical
    abort(404)


def _parent_report_route(view):
    authorized = authorize_and_handle_with_exception_factory(view)

    @wraps(view)
    def bound(runid, config):
        root = _checked_parent_root(runid)
        if request.method in ("GET", "HEAD"):
            # The shared report shell hydrates several additional controllers.
            with inspect_existing_version(root):
                return authorized(runid, config, root)
        return authorized(runid, config, root)

    return bound


def _project(root):
    ron = Ron.tryGetInstance(str(root), allow_nonexistent=False)
    if ron is None or not management_owns_wq(ron) or "omni" not in (ron.mods or ()):
        abort(404)
    return ron


def _price_controller(root):
    path = root / WeppWq.filename
    if path.is_symlink():
        abort(409, description="Project fertilizer pricing is unavailable.")
    return WeppWq.load_detached(str(root), allow_nonexistent=True) if path.is_file() else None


def _can_edit(runid, ron):
    if not current_user.is_authenticated or ron.readonly or declarative_marker(ron.wd) is not None:
        return False
    return current_user.has_role("Admin") or current_user in get_run_owners_lazy(runid)


def _has_local_results(root):
    interchange = root / "wepp" / "output" / "interchange"
    for name in ("loss_pw0.all_years.hill.parquet", "H.wq.daily.parquet", "loss_pw0.out.parquet"):
        path = interchange / name
        if path.is_file() and path.resolve() == path:
            return True
    return False


def agriculture_targets(root):
    """Enumerate declared completed Agriculture children in the parent's Omni order."""
    from wepppy.wepp.reports.agriculture import project_treatment_label

    targets = [("base", project_treatment_label(root), root)] if _has_local_results(root) else []
    omni = Omni.tryGetInstance(str(root), allow_nonexistent=False)
    if omni is None:
        return targets
    landuse = Landuse.tryGetInstance(str(root), allow_nonexistent=False)
    labels = landuse.agriculture_treatments() if landuse else {}
    latest = {row["scenario"]: row["status"] for row in omni.scenario_run_state}
    for definition in omni.scenarios:
        if OmniScenario.parse(definition["type"]) != OmniScenario.Agriculture:
            continue
        key = _scenario_name_from_scenario_definition(definition)
        if latest.get(key) not in (None, "executed", "skipped"):
            continue
        child = root / "_pups" / "omni" / "scenarios" / key
        if child.resolve() != child or not _has_local_results(child):
            continue
        targets.append((key, labels.get(str(definition["treatment_key"]), key), child))
    if targets and targets[0][0] == "base":
        key, label, path = targets[0]
        if any(child_label == label for _, child_label, _ in targets[1:]):
            targets[0] = (key, f"{label} (project run)", path)
    return targets


def _uncached(value):
    response = make_response(value)
    response.cache_control.no_store = True
    return response


@_parent_report_route
def agriculture_report(runid, config, root):
    from wepppy.wepp.reports.agriculture import build_report

    ron = _project(root)
    price_controller = _price_controller(root)
    if not (root / "unitizer.nodb").is_file():
        abort(409, description="Project unit preferences are unavailable.")
    unitizer = resolve_unitizer_presentation(str(root))
    available = agriculture_targets(root)
    requested = request.args.getlist("omni_scenario")
    selected = set(requested)
    if selected.difference(key for key, _, _ in available):
        return error_factory("Choose a completed scenario from this project.", status_code=400)
    targets = [target for target in available if not requested or target[0] in selected]
    scope = dict(runid=runid, config=config)
    return _uncached(render_template(
        "reports/omni/agriculture_scenario_report.htm", **scope, ron=ron,
        current_ron=RonViewModel(ron), user=current_user, unitizer_nodb=unitizer,
        precisions=precisions, report=build_report(targets),
        available_targets=[(key, label) for key, label, _ in available],
        selected_targets=[key for key, _, _ in targets],
        default_price=DEFAULT_NITROGEN_PRICE_USD_PER_KG_N,
        price=None if price_controller is None else price_controller.nitrogen_fertilizer_price_usd_per_kg_n,
        can_edit_price=price_controller is not None and _can_edit(runid, ron),
        save_price_url=url_for_run("omni.agriculture_report_price", **scope),
        read_price_url=url_for_run("omni.agriculture_report_price_read", **scope),
    ))


@_parent_report_route
def agriculture_report_price_read(runid, config, root):
    _project(root)
    controller = _price_controller(root)
    price = None if controller is None else controller.nitrogen_fertilizer_price_usd_per_kg_n
    return _uncached(jsonify({_PRICE_KEY: price}))


@_parent_report_route
def agriculture_report_price(runid, config, root):
    payload = parse_json_payload(request)
    with inspect_existing_version(root):
        ron = _project(root)
        if not _can_edit(runid, ron):
            abort(403)
        controller = _price_controller(root)
    if controller is None:
        return error_factory("Project fertilizer pricing is unavailable.", status_code=409)
    if not isinstance(payload, dict) or set(payload) != {_PRICE_KEY}:
        return error_factory("Supply the nitrogen price in USD per kg N.", status_code=400)
    try:
        controller.set_nitrogen_fertilizer_price(payload[_PRICE_KEY])
    except ValueError as exc:
        return error_factory(str(exc), status_code=400)
    except (NoDbAlreadyLockedError, NoDbStaleWriteError):
        return error_factory("The project is being updated. Reload the saved price and try again.", status_code=409)
    return _uncached(jsonify({_PRICE_KEY: controller.nitrogen_fertilizer_price_usd_per_kg_n}))
