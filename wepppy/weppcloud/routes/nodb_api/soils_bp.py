"""Routes for soils controller blueprint."""

from __future__ import annotations


import uuid
from wepppy.nodb.base import NoDbAlreadyLockedError

from wepppy.nodb.single_input_policy import SingleInputPolicyError, single_input_uploads_enabled
from wepppy.rq.single_input_admission import input_submission
from wepppy.rq.submission_recovery import RqSubmissionConflict
from wepppy.wepp.single_input import SingleInputError
from flask import Response

from .._common import (
    Blueprint,
    error_factory,
    exception_factory,
    jsonify,
    load_run_context,
    parse_request_payload,
    render_template,
    request,
    success_factory,
)

from wepppy.nodb.core import Ron, Soils, SoilsMode
from wepppy.nodb.project_config_capabilities import (
    BuilderRegistryUnavailableError,
    CapabilityAuthorityInvalidError,
    LocaleAuthorityInvalidError,
    soil_capability_modes,
)
from wepppy.nodb.mods.disturbed import Disturbed
from wepppy.weppcloud.utils.cap_guard import requires_cap
from wepppy.weppcloud.utils.helpers import authorize_and_handle_with_exception_factory


soils_bp = Blueprint('soils', __name__)


@soils_bp.route('/runs/<string:runid>/<config>/tasks/set_soil_mode/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def set_soil_mode(runid: str, config: str) -> Response:
    """Persist soil mode selections for the active run."""
    payload = parse_request_payload(request)

    try:
        mode_raw = payload.get('mode')
        mode = int(mode_raw) if mode_raw is not None else None

        single_selection_raw = payload.get('soil_single_selection', None)
        single_selection = None
        if single_selection_raw not in (None, '', []):
            single_selection = int(single_selection_raw)

        single_dbselection_raw = payload.get('soil_single_dbselection', None)
        if isinstance(single_dbselection_raw, list):
            single_dbselection = single_dbselection_raw[0] if single_dbselection_raw else None
        else:
            single_dbselection = single_dbselection_raw
    except (TypeError, ValueError):
        return exception_factory('mode and soil_single_selection must be provided', runid=runid)

    if mode is None:
        return exception_factory('mode and soil_single_selection must be provided', runid=runid)

    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)

    try:
        soils = Soils.getInstance(wd)
        with input_submission(soils, "soils", runid):
            allowed_modes = soil_capability_modes(soils)
            if (
                allowed_modes is not None
                and mode != int(soils.mode)
                and mode not in allowed_modes
            ):
                return error_factory(
                    'Soil builder is not supported by this project.',
                    status_code=400,
                    code='unsupported_capability',
                    details=f'Unsupported soil builder mode: {mode}',
                )
            soils.mode = SoilsMode(mode)
            if single_selection is not None:
                soils.single_selection = single_selection
            soils.single_dbselection = single_dbselection
    except SingleInputError as exc:
        return error_factory(str(exc), status_code=exc.status_code, code=exc.code)
    except NoDbAlreadyLockedError:
        return error_factory("Soils is busy; retry after the current mutation finishes.", status_code=409, code="conflict")
    except RqSubmissionConflict as exc:
        return error_factory(str(exc), status_code=409, code="job_active")
    except LocaleAuthorityInvalidError as exc:
        return error_factory(
            "Run locale authority is invalid.",
            status_code=409,
            code="locale_authority_invalid",
            details=str(exc),
            error_id=uuid.uuid4().hex,
        )
    except CapabilityAuthorityInvalidError as exc:
        return error_factory(
            "Project capability authority is invalid.",
            status_code=409,
            code="capability_authority_invalid",
            details=str(exc),
            error_id=uuid.uuid4().hex,
        )
    except BuilderRegistryUnavailableError as exc:
        response = error_factory(
            "Builder registry is unavailable.",
            status_code=503,
            code="builder_registry_error",
            details=str(exc),
            error_id=uuid.uuid4().hex,
        )
        response.headers["Retry-After"] = "5"
        return response
    except SingleInputPolicyError as exc:
        return error_factory(str(exc), status_code=400, code="unsupported_capability")
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/soils_bp.py:61", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('error setting soils mode', runid=runid)

    return success_factory()


@soils_bp.route('/runs/<string:runid>/<config>/query/soils')
@soils_bp.route('/runs/<string:runid>/<config>/query/soils/')
def query_soils(runid: str, config: str) -> Response:
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    return jsonify(Soils.getInstance(wd).domsoil_d)


@soils_bp.route('/runs/<string:runid>/<config>/query/soils/subcatchments')
@soils_bp.route('/runs/<string:runid>/<config>/query/soils/subcatchments/')
def query_soils_subcatchments(runid: str, config: str) -> Response:
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    return jsonify(Soils.getInstance(wd).subs_summary)


@soils_bp.route('/runs/<string:runid>/<config>/query/soils/channels')
@soils_bp.route('/runs/<string:runid>/<config>/query/soils/channels/')
def query_soils_channels(runid: str, config: str) -> Response:
    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)
    return jsonify(Soils.getInstance(wd).chns_summary)


@soils_bp.route('/runs/<string:runid>/<config>/report/soils')
@soils_bp.route('/runs/<string:runid>/<config>/report/soils/')
@requires_cap(gate_reason="Complete verification to view soils reports.")
def report_soils(runid: str, config: str) -> Response:
    try:
        ctx = load_run_context(runid, config)
        wd = str(ctx.active_root)
        soils = Soils.getInstance(wd)
        return render_template(
            'reports/soils.htm',
            runid=runid,
            config=config,
            report=soils.report if soils.soil_summary_ready else [],
            esdac_fallback=soils.esdac_fallback_count,
            soils=soils,
            disturbed=Disturbed.getInstance(wd) if "disturbed" in (getattr(soils, "mods", ()) or ()) else None,
        )
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/soils_bp.py:104", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Building Soil Failed', runid=runid)


@soils_bp.route('/runs/<string:runid>/<config>/tasks/set_soils_ksflag', methods=['POST'])
@soils_bp.route('/runs/<string:runid>/<config>/tasks/set_soils_ksflag/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_soils_ksflag(runid: str, config: str) -> Response:
    payload = parse_request_payload(request, boolean_fields={'ksflag'})
    state = payload.get('ksflag', None)

    if state is None:
        return exception_factory('Error parsing state', runid=runid)

    try:
        ctx = load_run_context(runid, config)
        wd = str(ctx.active_root)
        soils = Soils.getInstance(wd)
        soils.ksflag = bool(state)
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/soils_bp.py:122", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error setting state', runid=runid)

    return success_factory()


@soils_bp.route('/runs/<string:runid>/<config>/tasks/set_disturbed_sol_ver', methods=['POST'])
@soils_bp.route('/runs/<string:runid>/<config>/tasks/set_disturbed_sol_ver/', methods=['POST'])
@authorize_and_handle_with_exception_factory
def task_set_disturbed_sol_ver(runid: str, config: str) -> Response:
    payload = parse_request_payload(request)
    state_raw = payload.get('sol_ver', None)

    if state_raw is None:
        return error_factory('state is None')

    try:
        state = float(state_raw)
    except (TypeError, ValueError):
        return exception_factory('Error parsing state', runid=runid)

    try:
        ctx = load_run_context(runid, config)
        wd = str(ctx.active_root)
        if single_input_uploads_enabled(Ron.getInstance(wd)):
            return jsonify({"error": {"message": "Disturbed is unavailable for single-input upload projects.", "code": "unsupported_capability"}}), 400
        disturbed = Disturbed.getInstance(wd)
        disturbed.sol_ver = state
    except Exception:  # broad-except: boundary contract
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/nodb_api/soils_bp.py:147", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory('Error setting state', runid=runid)

    return success_factory()
