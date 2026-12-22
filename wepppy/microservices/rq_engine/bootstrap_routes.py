from __future__ import annotations

import logging
import os
from collections.abc import Sequence
from typing import Any, Mapping

import redis
from .payloads import PayloadRoute

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from rq import Queue

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.base import NoDbAlreadyLockedError
from wepppy.nodb.core import Wepp
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.rq.job_id import new_rq_job_id
from wepppy.rq.swat_rq import run_swat_noprep_rq
from wepppy.rq.wepp_rq import (
    WeppSingleFlightConflict,
    ensure_no_active_wepp_job,
    reconcile_deferred_wepp_jobs,
    run_wepp_noprep_rq,
    run_wepp_watershed_noprep_rq,
)
from wepppy.rq.submission_recovery import RqSubmissionConflict, rq_submission_lock
from wepppy.weppcloud.bootstrap.api_shared import (
    BootstrapOperationError,
    bootstrap_checkout_operation,
    bootstrap_commits_operation,
    bootstrap_current_ref_operation,
    enable_bootstrap_operation,
    mint_bootstrap_token_operation,
)
from wepppy.weppcloud.utils.auth_tokens import get_jwt_config
from wepppy.weppcloud.utils.helpers import get_wd

from .auth import AuthError, authorize_run_access, require_jwt
from .openapi import agent_route_responses, rq_operation_id
from .payloads import parse_request_payload
from .responses import error_response
from .wepp_run_payload import (
    WEPP_BOOLEAN_FIELDS,
    validate_wepp_payload,
    WeppRunPayloadValidationError,
    apply_wepp_run_payload,
)
from .webhooks import reject_unsupported as reject_unsupported_webhook

logger = logging.getLogger(__name__)

router = APIRouter(route_class=PayloadRoute)

RQ_TIMEOUT = int(os.getenv("RQ_ENGINE_RQ_TIMEOUT", "216000"))
RQ_ENQUEUE_SCOPES = ["rq:enqueue"]

BOOTSTRAP_ENABLE_SCOPE = "bootstrap:enable"
BOOTSTRAP_TOKEN_MINT_SCOPE = "bootstrap:token:mint"
BOOTSTRAP_READ_SCOPE = "bootstrap:read"
BOOTSTRAP_CHECKOUT_SCOPE = "bootstrap:checkout"
NODB_LOCK_CONFLICT_CLIENT_MESSAGE = "Run inputs are currently locked; retry shortly."


def _persist_wepp_job_hint(wepp: Wepp, *, job_id: str, job_key: str) -> None:
    """Persist a last-known WEPP/SWAT job hint without failing enqueue."""
    try:
        wepp.persist_job_hint(job_id=job_id, job_key=job_key)
    except NoDbAlreadyLockedError:
        logger.warning("rq-engine bootstrap hint persistence lock contention after enqueue")
    except RuntimeError:
        # Boundary catch: enqueue already succeeded; keep response stable even
        # if NoDb hint persistence fails.
        logger.exception("rq-engine bootstrap enqueue failed to persist NoDb WEPP job hint")
    except Exception:  # broad-except: boundary contract
        # Boundary catch: enqueue already succeeded; keep response stable even
        # for unexpected post-enqueue persistence faults.
        logger.exception(
            "rq-engine bootstrap enqueue failed to persist NoDb WEPP job hint (unexpected)"
        )


def _extract_scopes(claims: Mapping[str, Any]) -> set[str]:
    raw = claims.get("scope")
    separator = get_jwt_config().scope_separator

    def _split_scope_text(text: str) -> set[str]:
        parts: list[str] = []
        for chunk in text.split(separator):
            parts.extend(chunk.split())
        return {part for part in parts if part}

    if raw is None:
        return set()
    if isinstance(raw, str):
        return _split_scope_text(raw)
    if isinstance(raw, Sequence):
        scopes: set[str] = set()
        for item in raw:
            if isinstance(item, str):
                scopes.update(_split_scope_text(item))
        return scopes
    return set()


def _require_bootstrap_claims(request: Request, *, required_scope: str) -> Mapping[str, Any]:
    claims = require_jwt(request)
    scopes = _extract_scopes(claims)
    if required_scope in scopes:
        return claims

    raise AuthError(f"Token missing required scope(s): {required_scope}", status_code=403, code="forbidden")


def _authorize_bootstrap_request(request: Request, *, runid: str, required_scope: str) -> Mapping[str, Any]:
    try:
        claims = _require_bootstrap_claims(request, required_scope=required_scope)
        authorize_run_access(claims, runid, operation="inspect" if required_scope == BOOTSTRAP_READ_SCOPE else "act")
        return claims
    except AuthError:
        raise
    except (redis.RedisError, RuntimeError) as exc:
        logger.exception("rq-engine bootstrap auth failed")
        raise AuthError("Failed to authorize request", status_code=401) from exc


def _ensure_bootstrap_enabled(wepp: Wepp) -> None:
    if not wepp.bootstrap_enabled:
        raise ValueError("Bootstrap is not enabled for this run")


def _resolve_bootstrap_actor(claims: Mapping[str, Any]) -> str:
    token_class = str(claims.get("token_class") or "").strip()
    subject = str(claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    if token_class and (subject or email):
        identity = email or subject
        return f"{token_class}:{identity}"
    if email:
        return email
    if subject:
        return subject
    return "unknown"


def _nodb_lock_conflict_response(*, route_label: str) -> JSONResponse:
    logger.warning("rq-engine %s payload apply lock conflict", route_label)
    return error_response(
        NODB_LOCK_CONFLICT_CLIENT_MESSAGE,
        status_code=409,
        code="conflict",
    )


async def _safe_json(request: Request) -> dict[str, Any]:
    return await parse_request_payload(request)


def _enqueue_no_prep_job(
    runid: str,
    *,
    job_fn,
    job_key: str,
    reset_tasks: list[TaskEnum],
    enforce_wepp_singleflight: bool = False,
    wd: str | None = None,
    wepp: Wepp | None = None,
    payload: dict[str, Any] | None = None,
) -> JSONResponse:
    # Bootstrap no-prep contract: enqueue execution against the currently
    # checked-out tracked inputs exactly as they exist on disk. This helper is
    # allowed to save admitted controller metadata, but never run a prep/regeneration path
    # that would rewrite `wepp/runs/` or `swat/TxtInOut/`.
    resolved_wd = wd if wd is not None else get_wd(runid, prefer_active=False)
    resolved_wepp = wepp if wepp is not None else Wepp.getInstance(resolved_wd)
    _ensure_bootstrap_enabled(resolved_wepp)

    prep = RedisPrep.getInstance(resolved_wd)
    job = None
    conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
    with redis.Redis(**conn_kwargs) as redis_conn:
        try:
            lock_context = rq_submission_lock(redis_conn, f"{runid}:wepp", lifecycle_key=runid)
            lease = lock_context.__enter__()
        except RqSubmissionConflict as exc:
            raise WeppSingleFlightConflict(str(exc)) from exc
        try:
            if enforce_wepp_singleflight:
                reconcile_deferred_wepp_jobs(
                    runid, prep, redis_conn, lease_checkpoint=lease.checkpoint
                )
                ensure_no_active_wepp_job(runid, prep, redis_conn)
            lease.checkpoint()
            enqueue_options = {}
            if enforce_wepp_singleflight:
                from wepppy.nodb.core import forest
                from wepppy.nodb.wepp_binary_policy import submission_metadata
                if job_key == "run_swat_noprep_rq":
                    if forest.is_forest_binary(getattr(resolved_wepp, "wepp_bin", None)):
                        return error_response("SWAT recall requires a compatible positional WEPP run", status_code=400)
                else:
                    try:
                        enqueue_options["meta"] = submission_metadata(
                            resolved_wepp, payload or {}, prepared=True,
                            watershed_only=job_key == "run_wepp_watershed_noprep_rq",
                        )
                    except (OSError, KeyError, ValueError) as exc:
                        return error_response(str(exc), status_code=400)
            if payload:
                # Only controller metadata changes; checked-out prepared inputs stay intact.
                try:
                    apply_wepp_run_payload(resolved_wd, payload, prepared=True)
                except WeppRunPayloadValidationError as exc:
                    return error_response(str(exc), status_code=400, code=exc.code, details=exc.details)
                except ValueError as exc:
                    return error_response(str(exc), status_code=400)
                except NoDbAlreadyLockedError:
                    return _nodb_lock_conflict_response(route_label=job_key)
                except RuntimeError:
                    logger.exception("rq-engine %s payload apply failed", job_key)
                    return error_response("Error preparing WEPP no-prep request", status_code=500)
                lease.checkpoint()
            for task in reset_tasks:
                prep.remove_timestamp(task)
            q = Queue(connection=redis_conn)
            replacement_job_id = new_rq_job_id()
            prep.set_rq_job_id(job_key, replacement_job_id)
            _persist_wepp_job_hint(
                resolved_wepp,
                job_id=replacement_job_id,
                job_key=job_key,
            )
            lease.checkpoint()
            job = q.enqueue_call(
                job_fn,
                (runid,),
                timeout=RQ_TIMEOUT,
                job_id=replacement_job_id,
                **enqueue_options,
            )
        finally:
            lock_context.__exit__(None, None, None)
    if job is None:
        raise RuntimeError("No-prep enqueue returned no job object")
    return JSONResponse({"job_id": job.id})


@router.post(
    "/runs/{runid}/{config}/bootstrap/enable",
    summary="Enable bootstrap for a run",
    description=(
        "Requires JWT Bearer with scope `bootstrap:enable` and run access via `authorize_run_access`. "
        "Invokes bootstrap enable operation, which may synchronously report state or asynchronously enqueue enable work."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("bootstrap_enable"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Bootstrap state returned.",
        extra={
            202: "Bootstrap enable job accepted and `job_id` returned.",
            400: "Bootstrap business-rule validation failed. Returns the canonical error payload.",
            409: "Bootstrap lock contention (`bootstrap lock busy`). Returns the canonical error payload.",
        },
    ),
)
async def bootstrap_enable(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = _authorize_bootstrap_request(request, runid=runid, required_scope=BOOTSTRAP_ENABLE_SCOPE)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)

    await parse_request_payload(request)

    try:
        result = enable_bootstrap_operation(
            runid,
            actor=_resolve_bootstrap_actor(claims),
        )
        return JSONResponse(result.payload, status_code=result.status_code)
    except BootstrapOperationError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (OSError, redis.RedisError):
        logger.exception("rq-engine bootstrap-enable enqueue failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine bootstrap-enable enqueue failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/bootstrap/mint-token",
    summary="Mint bootstrap clone token",
    description=(
        "Requires JWT Bearer with scope `bootstrap:token:mint` and run access via `authorize_run_access`. "
        "Synchronously mints bootstrap clone credentials; no queue enqueue."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("bootstrap_mint_token"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Bootstrap clone token payload returned.",
        extra={
            400: "Bootstrap preconditions failed (run/user/bootstrap state). Returns the canonical error payload.",
        },
    ),
)
async def bootstrap_mint_token(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = _authorize_bootstrap_request(request, runid=runid, required_scope=BOOTSTRAP_TOKEN_MINT_SCOPE)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)

    await parse_request_payload(request)

    try:
        result = mint_bootstrap_token_operation(
            runid,
            user_email=str(claims.get("email") or "").strip(),
            user_id=claims["user_id"] if "user_id" in claims else claims.get("sub"),
        )
        return JSONResponse(result.payload, status_code=result.status_code)
    except BootstrapOperationError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (OSError, redis.RedisError):
        logger.exception("rq-engine bootstrap mint-token failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine bootstrap mint-token failed")
        return error_response("Error Handling Request", status_code=500)


@router.get(
    "/runs/{runid}/{config}/bootstrap/commits",
    summary="List bootstrap commits",
    description=(
        "Requires JWT Bearer with scope `bootstrap:read` and run access via `authorize_run_access`. "
        "Read-only bootstrap metadata fetch; no queue enqueue."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("bootstrap_commits"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Bootstrap commit list returned.",
        extra={
            400: "Bootstrap preconditions failed. Returns the canonical error payload.",
        },
    ),
)
async def bootstrap_commits(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        _authorize_bootstrap_request(request, runid=runid, required_scope=BOOTSTRAP_READ_SCOPE)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)

    try:
        result = bootstrap_commits_operation(runid)
        return JSONResponse(result.payload, status_code=result.status_code)
    except BootstrapOperationError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (OSError, redis.RedisError):
        logger.exception("rq-engine bootstrap commits failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine bootstrap commits failed")
        return error_response("Error Handling Request", status_code=500)


@router.get(
    "/runs/{runid}/{config}/bootstrap/current-ref",
    summary="Get bootstrap current ref",
    description=(
        "Requires JWT Bearer with scope `bootstrap:read` and run access via `authorize_run_access`. "
        "Read-only bootstrap metadata fetch; no queue enqueue."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("bootstrap_current_ref"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Bootstrap current ref returned.",
        extra={
            400: "Bootstrap preconditions failed. Returns the canonical error payload.",
        },
    ),
)
async def bootstrap_current_ref(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        _authorize_bootstrap_request(request, runid=runid, required_scope=BOOTSTRAP_READ_SCOPE)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)

    try:
        result = bootstrap_current_ref_operation(runid)
        return JSONResponse(result.payload, status_code=result.status_code)
    except BootstrapOperationError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except redis.RedisError:
        logger.exception("rq-engine bootstrap current-ref failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine bootstrap current-ref failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/bootstrap/checkout",
    summary="Checkout a bootstrap commit",
    description=(
        "Requires JWT Bearer with scope `bootstrap:checkout` and run access via `authorize_run_access`. "
        "Synchronously performs bootstrap git checkout under lock; no queue enqueue."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("bootstrap_checkout"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Bootstrap checkout completed.",
        extra={
            400: "Checkout request or bootstrap preconditions failed. Returns the canonical error payload.",
            409: "Bootstrap lock contention (`bootstrap lock busy`). Returns the canonical error payload.",
        },
    ),
)
async def bootstrap_checkout(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = _authorize_bootstrap_request(request, runid=runid, required_scope=BOOTSTRAP_CHECKOUT_SCOPE)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)

    payload = await _safe_json(request)
    try:
        result = bootstrap_checkout_operation(
            runid,
            sha=payload.get("sha"),
            actor=_resolve_bootstrap_actor(claims),
        )
        return JSONResponse(result.payload, status_code=result.status_code)
    except BootstrapOperationError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except redis.RedisError:
        logger.exception("rq-engine bootstrap checkout failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine bootstrap checkout failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/run-wepp-npprep",
    summary="Run WEPP without prep",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Requires bootstrap-enabled run state, then asynchronously enqueues no-prep WEPP execution."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("run_wepp_npprep"),
    responses=agent_route_responses(
        success_code=200,
        success_description="No-prep WEPP job accepted and `job_id` returned.",
        extra={
            400: "Bootstrap preconditions failed (for example bootstrap disabled). Returns the canonical error payload.",
            409: (
                "WEPP lock contention (single-flight submit lock or payload-input lock). "
                "Returns the canonical error payload."
            ),
        },
    ),
)
async def run_wepp_npprep(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine run-wepp-npprep auth failed")
        return error_response("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        wd = get_wd(runid, prefer_active=False)
        wepp = Wepp.getInstance(wd)
        _ensure_bootstrap_enabled(wepp)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except RuntimeError:
        logger.exception("rq-engine run-wepp-npprep bootstrap precheck failed")
        return error_response("Error preparing WEPP no-prep request", status_code=500)

    try:
        payload = await parse_request_payload(request, boolean_fields=WEPP_BOOLEAN_FIELDS,
                                              blank_false_fields={field for field in WEPP_BOOLEAN_FIELDS if not field.startswith("checkbox_") and field != "delete_after_interchange"})
        if "trace_hillslope_sediment" in payload or "hillslope_event_threshold_kg" in payload:
            return error_response("The prepared watershed file controls sediment tracing.", status_code=400)
        if "pollutants" in payload or "replace_pollutant_spatial" in payload:
            return error_response("Prepared pollutant files control runs without preparation.", status_code=400)
        validate_wepp_payload(payload, raw_json=getattr(request, "_json", None))
    except WeppRunPayloadValidationError as exc:
        return error_response(str(exc), status_code=400, code=exc.code, details=exc.details)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except NoDbAlreadyLockedError:
        return _nodb_lock_conflict_response(route_label="run-wepp-npprep")
    except RuntimeError:
        logger.exception("rq-engine run-wepp-npprep payload apply failed")
        return error_response("Error preparing WEPP no-prep request", status_code=500)

    try:
        return _enqueue_no_prep_job(
            runid,
            job_fn=run_wepp_noprep_rq,
            job_key="run_wepp_noprep_rq",
            reset_tasks=[
                TaskEnum.run_wepp_hillslopes,
                TaskEnum.run_wepp_watershed,
                TaskEnum.run_omni_scenarios,
                TaskEnum.run_path_cost_effective,
            ],
            enforce_wepp_singleflight=True,
            wd=wd,
            wepp=wepp,
            payload=payload,
        )
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except WeppSingleFlightConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except (OSError, redis.RedisError):
        logger.exception("rq-engine run-wepp-npprep enqueue failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine run-wepp-npprep enqueue failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/run-wepp-watershed-no-prep",
    summary="Run WEPP watershed without prep",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Requires bootstrap-enabled run state, then asynchronously enqueues no-prep watershed WEPP execution."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("run_wepp_watershed_noprep"),
    responses=agent_route_responses(
        success_code=200,
        success_description="No-prep watershed WEPP job accepted and `job_id` returned.",
        extra={
            400: "Bootstrap preconditions failed (for example bootstrap disabled). Returns the canonical error payload.",
            409: (
                "WEPP lock contention (single-flight submit lock or payload-input lock). "
                "Returns the canonical error payload."
            ),
        },
    ),
)
async def run_wepp_watershed_noprep(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine run-wepp-watershed-no-prep auth failed")
        return error_response("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        wd = get_wd(runid, prefer_active=False)
        wepp = Wepp.getInstance(wd)
        _ensure_bootstrap_enabled(wepp)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except RuntimeError:
        logger.exception("rq-engine run-wepp-watershed-no-prep bootstrap precheck failed")
        return error_response("Error preparing WEPP no-prep request", status_code=500)

    try:
        payload = await parse_request_payload(request, boolean_fields=WEPP_BOOLEAN_FIELDS,
                                              blank_false_fields={field for field in WEPP_BOOLEAN_FIELDS if not field.startswith("checkbox_") and field != "delete_after_interchange"})
        if "trace_hillslope_sediment" in payload or "hillslope_event_threshold_kg" in payload:
            return error_response("The prepared watershed file controls sediment tracing.", status_code=400)
        if "pollutants" in payload or "replace_pollutant_spatial" in payload:
            return error_response("Prepared pollutant files control runs without preparation.", status_code=400)
        validate_wepp_payload(payload, raw_json=getattr(request, "_json", None))
    except WeppRunPayloadValidationError as exc:
        return error_response(str(exc), status_code=400, code=exc.code, details=exc.details)
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except NoDbAlreadyLockedError:
        return _nodb_lock_conflict_response(route_label="run-wepp-watershed-no-prep")
    except RuntimeError:
        logger.exception("rq-engine run-wepp-watershed-no-prep payload apply failed")
        return error_response("Error preparing WEPP no-prep request", status_code=500)

    try:
        return _enqueue_no_prep_job(
            runid,
            job_fn=run_wepp_watershed_noprep_rq,
            job_key="run_wepp_watershed_noprep_rq",
            reset_tasks=[TaskEnum.run_wepp_watershed],
            enforce_wepp_singleflight=True,
            wd=wd,
            wepp=wepp,
            payload=payload,
        )
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except WeppSingleFlightConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except (OSError, redis.RedisError):
        logger.exception("rq-engine run-wepp-watershed-no-prep enqueue failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine run-wepp-watershed-no-prep enqueue failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/run-swat-noprep",
    summary="Run SWAT without prep",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Requires bootstrap-enabled run state, then asynchronously enqueues no-prep SWAT execution."
    ),
    tags=["rq-engine", "bootstrap"],
    operation_id=rq_operation_id("run_swat_noprep"),
    responses=agent_route_responses(
        success_code=200,
        success_description="No-prep SWAT job accepted and `job_id` returned.",
        extra={
            400: "Bootstrap preconditions failed (for example bootstrap disabled). Returns the canonical error payload.",
        },
    ),
)
async def run_swat_noprep(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (redis.RedisError, RuntimeError):
        logger.exception("rq-engine run-swat-noprep auth failed")
        return error_response("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        return _enqueue_no_prep_job(
            runid,
            job_fn=run_swat_noprep_rq,
            job_key="run_swat_noprep_rq",
            reset_tasks=[],
            enforce_wepp_singleflight=True,
        )
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    except (RqSubmissionConflict, WeppSingleFlightConflict) as exc:
        return error_response(str(exc), status_code=409, code="job_active")
    except (OSError, redis.RedisError):
        logger.exception("rq-engine run-swat-noprep enqueue failed")
        return error_response("Error Handling Request", status_code=500)
    except RuntimeError:
        logger.exception("rq-engine run-swat-noprep enqueue failed")
        return error_response("Error Handling Request", status_code=500)


__all__ = ["router"]
