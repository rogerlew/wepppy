from __future__ import annotations

import logging
import os

import redis
from .payloads import PayloadRoute

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from rq import Queue

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.base import NoDbAlreadyLockedError
from wepppy.nodb.core import Ron, Soils, Watershed, Wepp
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.rq.job_id import new_rq_job_id
from wepppy.rq.wepp_rq import (
    WeppSingleFlightConflict,
    ensure_no_active_wepp_job,
    prep_wepp_watershed_rq,
    reconcile_deferred_wepp_jobs,
    run_wepp_rq,
    run_wepp_watershed_rq,
)
from wepppy.rq.submission_recovery import RqSubmissionConflict, rq_submission_lock
from wepppy.weppcloud.utils.helpers import get_wd

from .auth import AuthError, authorize_run_access, require_jwt
from .openapi import agent_route_responses, rq_operation_id
from .payloads import parse_request_payload
from .responses import error_response, error_response_with_traceback
from . import webhooks
from .wepp_run_payload import (
    WEPP_BOOLEAN_FIELDS,
    validate_wepp_payload,
    WeppRunPayloadValidationError,
    apply_wepp_run_payload,
)

logger = logging.getLogger(__name__)

router = APIRouter(route_class=PayloadRoute)

RQ_TIMEOUT = int(os.getenv("RQ_ENGINE_RQ_TIMEOUT", "216000"))
RQ_ENQUEUE_SCOPES = ["rq:enqueue"]
NODB_LOCK_CONFLICT_CLIENT_MESSAGE = "Run inputs are currently locked; retry shortly."
WATERSHED_ABSTRACTION_INVALID_MESSAGE = "Watershed Abstraction is not in Valid state"
WATERSHED_ABSTRACTION_INVALID_CODE = "invalid_watershed_abstraction_state"


def _persist_wepp_job_hint(wepp: Wepp, *, job_id: str, job_key: str) -> None:
    """Persist a last-known WEPP controller job hint without failing enqueue."""
    try:
        wepp.persist_job_hint(job_id=job_id, job_key=job_key)
    except NoDbAlreadyLockedError:
        logger.warning("rq-engine run-wepp hint persistence lock contention after enqueue")
    except RuntimeError:
        # Boundary catch: enqueue already succeeded; keep response stable even
        # if NoDb hint persistence fails.
        logger.exception("rq-engine run-wepp failed to persist NoDb WEPP job hint")
    except Exception:
        # Boundary catch: enqueue already succeeded; keep response stable even
        # for unexpected post-enqueue persistence faults.
        logger.exception("rq-engine run-wepp failed to persist NoDb WEPP job hint (unexpected)")


def _is_base_project_context(runid: str, config: str) -> bool:
    runid_leaf = runid.split(";;")[-1].strip().lower() if runid else ""
    config_token = str(config).strip().lower() if config is not None else ""
    return runid_leaf == "_base" or config_token == "_base"


def _nodb_lock_conflict_response(*, route_label: str) -> JSONResponse:
    logger.warning("rq-engine %s payload apply lock conflict", route_label)
    return error_response(
        NODB_LOCK_CONFLICT_CLIENT_MESSAGE,
        status_code=409,
        code="conflict",
    )


def _watershed_abstraction_state_response(wd: str, *, route_label: str) -> JSONResponse | None:
    watershed = Watershed.getInstance(wd)
    ready = bool(getattr(watershed, "has_subcatchments", False))
    if ready:
        try:
            prep = RedisPrep.getInstance(wd)
            ready = all(
                prep[str(task)] is not None
                for task in (
                    TaskEnum.build_subcatchments,
                    TaskEnum.abstract_watershed,
                )
            )
        except FileNotFoundError:
            ready = False
    if ready:
        return None
    logger.warning(
        "rq-engine %s rejected because watershed abstraction is not ready",
        route_label,
    )
    return error_response(
        WATERSHED_ABSTRACTION_INVALID_MESSAGE,
        status_code=409,
        code=WATERSHED_ABSTRACTION_INVALID_CODE,
    )


def _apply_run_payload(wd: str, payload: dict, *, job_key: str) -> Wepp | JSONResponse:
    """Keep payload error translation identical for saves and admitted execution."""
    try:
        return apply_wepp_run_payload(
            wd,
            payload,
            wepp_cls=Wepp,
            soils_cls=Soils,
            watershed_cls=Watershed,
            ron_cls=Ron,
        )
    except WeppRunPayloadValidationError as exc:
        return error_response(
            str(exc),
            status_code=409 if exc.code == "capability_authority_invalid" else 400,
            code=exc.code,
            details=exc.details,
        )
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except NoDbAlreadyLockedError:
        return _nodb_lock_conflict_response(route_label=job_key)
    except RuntimeError:
        logger.exception("rq-engine run-wepp parse failed")
        return error_response_with_traceback("Error preparing WEPP run request")


async def _handle_run_wepp_request(
    runid: str,
    config: str,
    request: Request,
    *,
    job_fn,
    job_key: str,
    require_watershed_abstraction: bool = False,
    claims: dict | None = None,
) -> JSONResponse:
    try:
        wd = get_wd(runid)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)

    if require_watershed_abstraction:
        try:
            invalid_abstraction_response = _watershed_abstraction_state_response(
                wd, route_label=job_key
            )
        except RuntimeError:
            logger.exception("rq-engine %s watershed abstraction state check failed", job_key)
            return error_response_with_traceback("Error preparing WEPP run request")
        if invalid_abstraction_response is not None:
            return invalid_abstraction_response

    callback = None
    try:
        operation = request.url.path.rstrip('/').rsplit('/', 1)[-1]
        options = await webhooks.request_options(request, operation=operation)
        if options and (_is_base_project_context(runid, config)
                        or getattr(Wepp.getInstance(wd), 'run_group', '') == 'batch'):
            raise webhooks.AdmissionError('webhook_not_supported', 400)
        payload = await parse_request_payload(request, boolean_fields=WEPP_BOOLEAN_FIELDS,
                                              blank_false_fields={field for field in WEPP_BOOLEAN_FIELDS if not field.startswith("checkbox_") and field != "delete_after_interchange"})
        if "replace_pollutant_spatial" in payload:
            raw = getattr(request, "_json", None)
            token = raw.get("replace_pollutant_spatial") if isinstance(raw, dict) else None
            if job_key == "run_wepp_watershed_rq" or not isinstance(token, str) or not token:
                return error_response("Invalid spatial replacement confirmation.", status_code=400)
            payload["replace_pollutant_spatial"] = token
        if "pollutants" in payload:
            if job_key == "run_wepp_watershed_rq":
                return error_response("Regenerate hillslopes to change pollutants.", status_code=400)
            # The shared scalar normalizer collapses singleton lists. Preserve only this
            # raw JSON subtree, including invalid nested containers, before validation.
            raw = getattr(request, "_json", None)
            if not isinstance(raw, dict):
                return error_response("Send pollutants as nested JSON.", status_code=400)
            payload["pollutants"] = raw["pollutants"]
        validate_wepp_payload(payload, raw_json=getattr(request, "_json", None))
        if options:
            with redis.Redis(**redis_connection_kwargs(RedisDB.RQ)) as connection:
                callback = webhooks.Submission(connection, options=options, claims=claims or {},
                                               operation=operation, resource={'type': 'run', 'id': runid},
                                               payload={key: value for key, value in payload.items() if key != 'webhook_url'})
                request.state.webhook_submission = callback
                replay = callback.replay()
                if replay is not None:
                    return replay
        payload.pop('webhook_url', None)
    except webhooks.AdmissionError as exc:
        return webhooks.response_error(exc)
    except redis.RedisError:
        return webhooks.response_error(webhooks.AdmissionError('webhook_unavailable', 503))
    try:
        wepp = Wepp.getInstance(wd)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except NoDbAlreadyLockedError:
        return _nodb_lock_conflict_response(route_label=job_key)
    except RuntimeError:
        logger.exception("rq-engine run-wepp parse failed")
        return error_response_with_traceback("Error preparing WEPP run request")

    if getattr(wepp, "run_group", "") == "batch" or _is_base_project_context(runid, config):
        if "replace_pollutant_spatial" in payload or "replace_spatial" in payload.get("pollutants", {}):
            return error_response("Configuration saves cannot replace spatial inputs.", status_code=400)
        result = _apply_run_payload(wd, payload, job_key=job_key)
        if isinstance(result, JSONResponse):
            return result
        return JSONResponse({"message": "Set wepp inputs for batch processing"})

    try:
        prep = RedisPrep.getInstance(wd)
        job = None
        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with redis.Redis(**conn_kwargs) as redis_conn:
            try:
                lock_context = rq_submission_lock(redis_conn, f"{runid}:wepp", lifecycle_key=runid)
                lease = lock_context.__enter__()
            except RqSubmissionConflict as exc:
                raise WeppSingleFlightConflict(str(exc)) from exc
            try:
                reconcile_deferred_wepp_jobs(
                    runid, prep, redis_conn, lease_checkpoint=lease.checkpoint
                )
                lease.checkpoint()
                ensure_no_active_wepp_job(runid, prep, redis_conn)
                lease.checkpoint()
                from wepppy.nodb.wepp_binary_policy import submission_metadata
                from wepppy.nodb.core.pollutant_bootstrap import ReplacementRequired
                try:
                    meta = submission_metadata(wepp, payload, prepared=False,
                                               watershed_only=job_key == "run_wepp_watershed_rq")
                except ReplacementRequired as exc:
                    return error_response(str(exc), status_code=409,
                                          code="pollutants_spatial_confirmation_required",
                                          details={"replace_spatial": exc.fingerprint})
                except (OSError, KeyError, ValueError) as exc:
                    return error_response(str(exc), status_code=400, code="unsupported_capability")
                wepp = _apply_run_payload(wd, payload, job_key=job_key)
                if isinstance(wepp, JSONResponse):
                    return wepp
                lease.checkpoint()
                prep.remove_timestamp(TaskEnum.run_wepp_hillslopes)
                prep.remove_timestamp(TaskEnum.run_wepp_watershed)
                prep.remove_timestamp(TaskEnum.run_omni_scenarios)
                prep.remove_timestamp(TaskEnum.run_path_cost_effective)
                q = Queue(connection=redis_conn)
                replacement_job_id = callback.job_id if callback else new_rq_job_id()
                prep.set_rq_job_id(job_key, replacement_job_id)
                _persist_wepp_job_hint(wepp, job_id=replacement_job_id, job_key=job_key)
                lease.checkpoint()
                if callback:
                    callback.connection = redis_conn
                    callback.store.connection = redis_conn
                    callback.enqueue(q, job_fn, args=(runid,), timeout=RQ_TIMEOUT, meta=meta)
                    return JSONResponse({'job_id': callback.job_id, 'webhook': {'status': 'accepted'}})
                else:
                    job = q.enqueue_call(
                        job_fn,
                        (runid,),
                        timeout=RQ_TIMEOUT,
                        job_id=replacement_job_id, meta=meta,
                    )
            finally:
                lock_context.__exit__(None, None, None)
        if job is None:
            raise RuntimeError("WEPP enqueue returned no job object")
        return JSONResponse({"job_id": job.id})
    except webhooks.AdmissionError as exc:
        return webhooks.response_error(exc)
    except WeppSingleFlightConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except (OSError, redis.RedisError):
        logger.exception("rq-engine run-wepp enqueue failed")
        return error_response_with_traceback("Error Handling Request")
    except RuntimeError:
        logger.exception("rq-engine run-wepp enqueue failed")
        return error_response_with_traceback("Error Handling Request")


@router.post(
    "/runs/{runid}/{config}/run-wepp",
    summary="Run WEPP hillslope workflow",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Mutates WEPP/soil/watershed run options from payload and, outside batch mode, "
        "asynchronously enqueues hillslope WEPP."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("run_wepp"),
    responses=agent_route_responses(
        success_code=200,
        success_description="WEPP inputs accepted; returns batch update message or enqueued `job_id`.",
        extra={
            400: "WEPP payload validation failed. Returns the canonical error payload.",
            409: "WEPP lock, watershed-state, or stored-capability conflict.",
        },
    ),
)
@webhooks.submission_boundary
async def run_wepp(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine run-wepp auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    return await _handle_run_wepp_request(
        runid,
        config,
        request,
        claims=claims,
        job_fn=run_wepp_rq,
        job_key="run_wepp_rq",
        require_watershed_abstraction=True,
    )


@router.post(
    "/runs/{runid}/{config}/run-wepp-watershed",
    summary="Run WEPP watershed workflow",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Mutates WEPP/watershed run options from payload and, outside batch mode, "
        "asynchronously enqueues watershed WEPP."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("run_wepp_watershed"),
    responses=agent_route_responses(
        success_code=200,
        success_description=(
            "WEPP watershed inputs accepted; returns batch update message or enqueued `job_id`."
        ),
        extra={
            400: "WEPP payload validation failed. Returns the canonical error payload.",
            409: "WEPP lock, watershed-state, or stored-capability conflict.",
        },
    ),
)
@webhooks.submission_boundary
async def run_wepp_watershed(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine run-wepp-watershed auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    return await _handle_run_wepp_request(
        runid,
        config,
        request,
        claims=claims,
        job_fn=run_wepp_watershed_rq,
        job_key="run_wepp_watershed_rq",
        require_watershed_abstraction=True,
    )


@router.post(
    "/runs/{runid}/{config}/prep-wepp-watershed",
    summary="Prepare WEPP hillslope and watershed inputs only",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Mutates WEPP/soil/watershed run options from payload and, outside batch mode, "
        "asynchronously enqueues prep-only hillslope + watershed input generation."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("prep_wepp_watershed"),
    responses=agent_route_responses(
        success_code=200,
        success_description=(
            "WEPP prep-only inputs accepted; returns batch update message or enqueued `job_id`."
        ),
        extra={
            400: "WEPP payload validation failed. Returns the canonical error payload.",
            409: (
                "WEPP lock contention (single-flight submit lock or payload-input lock). "
                "Returns the canonical error payload."
            ),
        },
    ),
)
@webhooks.submission_boundary
async def prep_wepp_watershed(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine prep-wepp-watershed auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    return await _handle_run_wepp_request(
        runid,
        config,
        request,
        claims=claims,
        job_fn=prep_wepp_watershed_rq,
        job_key="prep_wepp_watershed_rq",
    )


__all__ = ["router"]
