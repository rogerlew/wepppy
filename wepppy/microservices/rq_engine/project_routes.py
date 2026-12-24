from __future__ import annotations

from wepppy.query_engine.catalog_refresh import (
    catalog_lifecycle_guard, invalidate_catalog_incarnation,
)

import ast
import asyncio
import errno
import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Mapping, Sequence
import uuid

import redis
import requests
from .payloads import PayloadRoute
from wepppy.request_payload import RequestPayloadError

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.exc import SQLAlchemyError

from wepppy.cligen_selection import reserved_selection_key
from wepppy.config.creation_policy import allow_anonymous_project_creation
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.config.secrets import get_secret
from wepppy.nodb.core import Ron
from wepppy.nodb.project_config_reader import project_config_reader_enabled
from wepppy.nodb.project_config_snapshot import (
    PresetPolicyError,
    PresetSnapshotError,
    materialize_preset_snapshot,
    preset_writer_enabled,
    resolve_preset_snapshot,
)
from wepppy.weppcloud.routes.readme_md import ensure_readme_on_create
from wepppy.weppcloud.utils import auth_tokens
from wepppy.weppcloud.utils.helpers import get_wd
from wepppy.weppcloud.utils.runid import generate_runid
from wepppy.weppcloud.user_preferences import (
    PreferenceIdentityError,
    PreferenceValidationError,
    cleanup_new_run_directory,
    register_owned_run,
    resolve_creation_actor,
    validate_creation_values,
)

from wepppy.weppcloud.feature_registry.runtime import config_registry_by_id
from .feature_access import require_feature_access
from .auth import AuthError, _check_revocation, _check_session_revocation, require_jwt
from .creation_idempotency import (
    CreationIdempotencyError,
    CreationReservation,
    build_creation_fingerprint,
    complete_creation,
    release_creation,
    reserve_creation,
)
from .openapi import agent_route_responses, rq_operation_id
from .payloads import parse_request_payload
from .responses import error_response

logger = logging.getLogger(__name__)

router = APIRouter(route_class=PayloadRoute)

RQ_CREATE_SCOPES = ["rq:enqueue"]
_ICREWS_PRESETS = frozenset({"i-crews", "i-crews-mofe"})
_CREATE_TRANSPORT_FIELDS = frozenset(
    {"cap_token", "config", "creation_idempotency_key", "rq_token"}
)


class CapVerificationError(RuntimeError):
    """Raised when CAPTCHA verification fails or cannot be performed."""


def _creation_error_id() -> str:
    return uuid.uuid4().hex


def _log_creation_exception(message: str, error_id: str) -> None:
    logger.exception("%s [error_id=%s]", message, error_id, extra={"error_id": error_id})


def _creation_failure_details(exc: BaseException, operation: str) -> str:
    """Classify public causes without forwarding arbitrary initializer diagnostics."""
    cause = exc
    seen: set[int] = set()
    while id(cause) not in seen:
        seen.add(id(cause))
        if isinstance(cause, FileNotFoundError):
            reason = "A required file or directory is missing. The administrator must restore the required server data before retrying."
        elif isinstance(cause, PermissionError):
            reason = "The server does not have permission to access required files. The administrator must repair the storage permissions before retrying."
        elif isinstance(cause, OSError) and cause.errno in {errno.ENOSPC, errno.EDQUOT}:
            reason = "Server storage is full or its quota is exhausted. The administrator must free storage or increase the quota before retrying."
        elif isinstance(cause, ImportError):
            reason = "A required Python dependency could not be loaded. The administrator must repair the server installation before retrying."
        elif isinstance(cause, redis.RedisError):
            reason = "The creation state service could not complete an operation. The administrator must check the Redis service before retrying."
        elif isinstance(cause, SQLAlchemyError):
            reason = "A database operation failed. The administrator must check the project ownership database before retrying."
        elif isinstance(cause, PreferenceIdentityError):
            reason = "The signed-in account could not be used for project ownership. Sign in again; if the problem persists, ask the administrator to check the account."
        else:
            # Ron's legacy signature is the only permitted dynamic diagnostic.
            module = re.fullmatch(r"unknown mod ([A-Za-z0-9_][A-Za-z0-9_-]{0,63})", str(cause))
            if module:
                reason = (
                    f"Required module '{module.group(1)}' is unavailable on this server. "
                    "Check the configured module name, or ask the administrator to install or enable the required module before retrying."
                )
            elif cause.__cause__ is not None:
                cause = cause.__cause__
                continue
            else:
                reason = (
                    "The cause could not be safely identified. "
                    "Ask the administrator to investigate using the error reference included in this response."
                )
        return f"{operation} failed. {reason}"
    return f"{operation} failed. The cause could not be safely identified. Ask the administrator to investigate using the error reference included in this response."


def _normalize_prefix(prefix: str | None) -> str:
    if not prefix:
        return ""
    trimmed = prefix.strip()
    if not trimmed or trimmed == "/":
        return ""
    return "/" + trimmed.strip("/")


def _site_prefix() -> str:
    return _normalize_prefix(os.getenv("SITE_PREFIX", "/weppcloud"))


def _run_url(runid: str, config: str) -> str:
    prefix = _site_prefix()
    path = f"/runs/{runid}/{config}"
    return f"{prefix}{path}" if prefix else path


def _resolve_cap_config(request: Request) -> tuple[str, str, str]:
    base_url = os.getenv("CAP_BASE_URL")
    site_key = os.getenv("CAP_SITE_KEY")
    secret = get_secret("CAP_SECRET")

    if not base_url:
        raise CapVerificationError("CAP_BASE_URL is required for CAPTCHA verification.")
    if not site_key:
        raise CapVerificationError("CAP_SITE_KEY is required for CAPTCHA verification.")
    if not secret:
        raise CapVerificationError("CAP_SECRET is required for CAPTCHA verification.")

    base_url = base_url.rstrip("/")
    if base_url.startswith("/"):
        base_url = f"{request.url.scheme}://{request.url.netloc}{base_url}"

    return base_url, site_key, secret


def _verify_cap_token(request: Request, token: str) -> Mapping[str, Any]:
    if not token:
        raise CapVerificationError("CAP token is required for verification.")

    base_url, site_key, secret = _resolve_cap_config(request)
    verify_url = f"{base_url}/{site_key}/siteverify"

    try:
        response = requests.post(
            verify_url,
            json={"secret": secret, "response": token},
            timeout=6,
        )
    except requests.RequestException as exc:
        raise CapVerificationError(f"CAP siteverify request failed: {exc}") from exc

    if response.status_code != 200:
        raise CapVerificationError(f"CAP siteverify returned status {response.status_code}.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise CapVerificationError("CAP siteverify returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        raise CapVerificationError("CAP siteverify returned unexpected payload.")

    return payload


def _normalize_scopes(raw: Any, separator: str) -> set[str]:
    if raw is None:
        return set()
    if isinstance(raw, str):
        return {scope for scope in raw.split(separator) if scope}
    if isinstance(raw, Sequence):
        scopes: set[str] = set()
        for item in raw:
            if isinstance(item, str):
                scopes.update(scope for scope in item.split(separator) if scope)
        return scopes
    return set()


def _require_rq_token(token: str, *, required_scopes: Sequence[str]) -> Mapping[str, Any]:
    audience = (os.getenv("RQ_ENGINE_JWT_AUDIENCE") or "rq-engine").strip() or None

    try:
        claims = auth_tokens.decode_token(token, audience=audience)
    except auth_tokens.JWTConfigurationError as exc:
        raise AuthError(f"JWT configuration error: {exc}", status_code=500) from exc
    except auth_tokens.JWTDecodeError as exc:
        raise AuthError(f"Token validation failed. {exc}") from exc

    _check_revocation(str(claims.get("jti") or ""))
    if str(claims.get("token_class") or "").strip().lower() == "session":
        _check_session_revocation(
            str(claims.get("session_id") or claims.get("sub") or "")
        )

    scope_separator = auth_tokens.get_jwt_config().scope_separator
    scopes = _normalize_scopes(claims.get("scope"), scope_separator)
    missing = [scope for scope in required_scopes if scope not in scopes]
    if missing:
        raise AuthError(
            f"Token missing required scope(s): {', '.join(missing)}",
            status_code=403,
            code="forbidden",
        )

    return claims


def _is_expired_rq_token_error(exc: AuthError) -> bool:
    message = str(getattr(exc, "message", "")).lower()
    return exc.status_code == 401 and exc.code == "unauthorized" and "token has expired" in message


def _claims_from_session_cookie(request: Request) -> Mapping[str, Any]:
    from . import session_routes

    if not session_routes._is_same_origin_cookie_request(request):
        raise AuthError("Cross-origin request blocked.", status_code=403, code="forbidden")

    _session_id, payload = session_routes._resolve_session_from_cookie(request)
    user_id, roles = session_routes._identity_from_session_payload(payload)
    if user_id is None:
        raise AuthError("Session expired or invalid", status_code=401, code="unauthorized")

    claims: dict[str, Any] = {"sub": str(user_id), "token_class": "user"}
    if roles:
        claims["roles"] = roles
    return claims


def _create_run_dir(user_email: str | None) -> tuple[str, str]:
    runs_root = "/wc1/runs"
    if not os.path.exists(runs_root):
        os.makedirs(runs_root, exist_ok=True)
    if not os.path.isdir(runs_root):
        raise RuntimeError(f"Runs root is not a directory: {runs_root}")
    if not os.access(runs_root, os.W_OK | os.X_OK):
        raise PermissionError(f"Runs root is not writable: {runs_root}")

    while True:
        runid = generate_runid(user_email or "")
        wd = get_wd(runid)
        with catalog_lifecycle_guard(wd, allow_missing=True):
            if os.path.exists(wd):
                continue
            os.makedirs(wd)
            invalidate_catalog_incarnation(wd)
            return runid, wd


def _merge_creation_values(
    payload: Mapping[str, Any],
    query_params: Mapping[str, Any],
) -> dict[str, Any]:
    data: dict[str, Any] = {}
    for key, value in query_params.items():
        data[key] = value
    for key, value in payload.items():
        data[key] = value
    return data


def _collect_overrides(data: Mapping[str, Any]) -> str:
    overrides: list[str] = []
    for key, value in data.items():
        if key in _CREATE_TRANSPORT_FIELDS:
            continue
        if value is None or value == "":
            continue
        if isinstance(value, (list, tuple)) and value:
            value = value[0]
        if isinstance(value, bool):
            serialized = "true" if value else "false"
        else:
            serialized = str(value)
        overrides.append(f"{key}={serialized}")

    return "&".join(overrides)


def _overrides_select_water_quality(config_token: str) -> bool:
    """Keep beta module activation on the governed entry points in legacy writer mode."""
    for override in config_token.partition("?")[2].split("&"):
        key, _, value = override.partition("=")
        key = key.strip().casefold()
        if key in {"weppwq:input_source", "default:input_source"}:
            return True
        if key in {"nodb:mods", "default:mods"}:
            try:
                mods = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                return True
            if not isinstance(mods, (tuple, list)) or "weppwq" in mods:
                return True
    return False


def _durable_override_values(data: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in data.items()
        if key not in _CREATE_TRANSPORT_FIELDS and value not in (None, "")
    }


def _creation_idempotency_client() -> redis.Redis:
    return redis.Redis(**redis_connection_kwargs(RedisDB.LOCK))


def _creation_actor_scope(actor: object | None) -> str | None:
    user_id = getattr(actor, "user_id", None)
    return f"user:{user_id}" if isinstance(user_id, int) and user_id > 0 else None


def _release_creation_safely(
    client: object | None,
    reservation: CreationReservation | None,
    error_id: str | None = None,
) -> None:
    if client is None or reservation is None:
        return
    try:
        release_creation(client, reservation)  # type: ignore[arg-type]
    except (CreationIdempotencyError, redis.RedisError):
        if error_id is None:  # Builder retains the existing two-argument helper contract.
            logger.exception("rq-engine create idempotency release failed")
        else:
            _log_creation_exception("rq-engine create idempotency release failed", error_id)


@router.post(
    "/create/",
    summary="Create a new run",
    description=(
        "Creates a run and redirects (303). Accepts rq_token, Bearer (rq:enqueue), "
        "same-origin login cookie, or CAPTCHA. WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION=false "
        "rejects CAPTCHA-only and session-token callers; user/service/mcp auth remains allowed."
    ),
    tags=["rq-engine", "project"],
    operation_id=rq_operation_id("create"),
    responses=agent_route_responses(
        success_code=303,
        success_description="Run created and redirect issued to the new run URL.",
        extra={
            400: "Create payload validation failed. Returns the canonical error payload.",
            403: "Authorization denied, including anonymous_creation_disabled when creation is restricted.",
            503: "Invalid creation policy configuration or creation service unavailable.",
        },
    ),
)
async def create(request: Request) -> Response:
    # HTTP boundary: every application failure must retain a canonical response
    # and searchable correlation, including exceptions missed by stage handlers.
    try:
        response = await _create(request)
    except RequestPayloadError:
        raise
    except Exception as exc:  # broad-except: boundary contract
        error_id = _creation_error_id()
        _log_creation_exception("rq-engine create unexpected failure", error_id)
        response = error_response(
            "Could not create project.",
            code="run_creation_failed",
            details=_creation_failure_details(exc, "Project creation"),
            error_id=error_id,
            log_exception=False,
        )
    if isinstance(response, JSONResponse) and response.status_code >= 400:
        payload = json.loads(response.body)
        # Only contract metadata: request values and diagnostics may be sensitive.
        logger.warning(
            "rq-engine create response [error_id=%s status=%s code=%s]",
            payload["error_id"], response.status_code, payload["error"]["code"],
        )
    return response


async def _create(request: Request) -> Response:
    try:
        allow_anonymous = allow_anonymous_project_creation()
    except ValueError:
        logger.error("Invalid anonymous project creation policy configuration")
        return error_response(
            "Project creation policy is misconfigured.", status_code=503,
            code="creation_policy_configuration_error",
            details="The administrator must correct WEPPCLOUD_ALLOW_ANONYMOUS_PROJECT_CREATION before creating projects.",
        )

    try:
        payload = await parse_request_payload(request)
    except RequestPayloadError:
        raise
    except Exception:  # broad-except: boundary contract
        error_id = _creation_error_id()
        _log_creation_exception("rq-engine create payload parse failed", error_id)
        return error_response(
            "Could not read request payload",
            status_code=500,
            code="internal_error",
            details="The request payload could not be parsed.",
            error_id=error_id,
            log_exception=False,
        )

    config = str(payload.get("config") or "").strip()
    if not config:
        return error_response("config is required", status_code=400, code="validation_error")

    rq_token = str(payload.get("rq_token") or "").strip()
    cap_token = str(payload.get("cap_token") or "").strip()
    claims: Mapping[str, Any] | None = None

    if rq_token:
        try:
            claims = await asyncio.to_thread(
                _require_rq_token,
                rq_token,
                required_scopes=RQ_CREATE_SCOPES,
            )
        except AuthError as exc:
            if not _is_expired_rq_token_error(exc):
                return error_response(exc.message, status_code=exc.status_code, code=exc.code, log_exception=True)
            try:
                claims = await asyncio.to_thread(_claims_from_session_cookie, request)
            except AuthError as session_exc:
                return error_response(
                    session_exc.message,
                    status_code=session_exc.status_code,
                    code=session_exc.code,
                    details=exc.message,
                    log_exception=True,
                )
            except Exception:  # broad-except: boundary contract
                error_id = _creation_error_id()
                _log_creation_exception(
                    "rq-engine create session reauth failed",
                    error_id,
                )
                return error_response(
                    "Failed to authorize request",
                    status_code=401,
                    code="unauthorized",
                    details="The server could not complete authorization. Sign in again; if this persists, ask the administrator to check the error reference.",
                    error_id=error_id,
                    log_exception=False,
                )
    elif "authorization" in {key.lower() for key in request.headers.keys()}:
        try:
            claims = await asyncio.to_thread(
                require_jwt,
                request,
                required_scopes=RQ_CREATE_SCOPES,
            )
        except AuthError as exc:
            return error_response(exc.message, status_code=exc.status_code, code=exc.code, log_exception=True)
        except Exception:  # broad-except: boundary contract
            error_id = _creation_error_id()
            _log_creation_exception("rq-engine create auth failed", error_id)
            return error_response(
                "Failed to authorize request",
                status_code=401,
                code="unauthorized",
                details="The server could not complete authorization. Sign in again; if this persists, ask the administrator to check the error reference.",
                error_id=error_id,
                log_exception=False,
            )
    else:
        if cap_token and allow_anonymous:
            try:
                verification = await asyncio.to_thread(_verify_cap_token, request, cap_token)
            except CapVerificationError:
                error_id = _creation_error_id()
                _log_creation_exception("rq-engine create CAPTCHA verification failed", error_id)
                return error_response(
                    "CAPTCHA verification failed.", status_code=500,
                    details="The CAPTCHA service could not verify the request. Retry verification; if this persists, ask the administrator to check the CAPTCHA service.",
                    error_id=error_id,
                    log_exception=False,
                )
            if not verification.get("success"):
                logger.warning(
                    "CAPTCHA rejected for create/%s (errors=%s)",
                    config,
                    verification.get("error-codes"),
                )
                return error_response("CAPTCHA verification failed.", status_code=403)
        else:
            try:
                claims = await asyncio.to_thread(_claims_from_session_cookie, request)
            except AuthError as exc:
                if exc.status_code in {401, 403} and exc.code in {"unauthorized", "forbidden"}:
                    if not allow_anonymous:
                        return error_response(
                            "Sign in to create a project.", status_code=403,
                            code="anonymous_creation_disabled",
                            log_exception=True,
                        )
                    return error_response("CAPTCHA token is required.", status_code=403, log_exception=True)
                return error_response(exc.message, status_code=exc.status_code, code=exc.code, log_exception=True)
            except Exception:  # broad-except: boundary contract
                error_id = _creation_error_id()
                _log_creation_exception(
                    "rq-engine create session-cookie auth failed",
                    error_id,
                )
                return error_response(
                    "Failed to authorize request",
                    status_code=401,
                    code="unauthorized",
                    details="The server could not complete authorization. Sign in again; if this persists, ask the administrator to check the error reference.",
                    error_id=error_id,
                    log_exception=False,
                )

    if not allow_anonymous and str((claims or {}).get("token_class") or "").strip() not in {
        "user", "service", "mcp",
    }:
        return error_response(
            "Sign in to create a project.", status_code=403,
            code="anonymous_creation_disabled",
        )

    from wepppy.nodb.reference_overlays import (
        OverlayConfigError, packaged_preset_settings, preset_reference_overlays, reserved_key,
    )

    selected_preset = Path(config.partition("?")[0]).name.removesuffix(".cfg")
    palouse_ag = selected_preset in {"palouse-agriculture", "palouse-agriculture-mofe"}
    preset = config_registry_by_id().get(selected_preset)
    if palouse_ag and (
        preset is None or preset.access_group != "palouse-agriculture" or preset.access_mode != "group_only"
    ):
        return error_response("Palouse Agriculture access is unavailable.", status_code=503,
                              code="feature_access_configuration_error")
    if preset and preset.access_group:
        try:
            await asyncio.to_thread(require_feature_access, claims, preset.id, check_capabilities=False)
        except AuthError as exc:
            return error_response(exc.message, status_code=exc.status_code, code=exc.code)
        if config != selected_preset:
            return error_response("Use the canonical interface preset name.",
                                  status_code=400, code="project_config_validation_failed")

    merged_values = _merge_creation_values(payload, request.query_params)
    token_keys = [part.partition("=")[0] for part in config.partition("?")[2].split("&")]
    if any(reserved_selection_key(key) for key in (*merged_values, *token_keys)):
        return error_response("Choose CLIGEN settings in Config Builder.", status_code=400,
                              code="project_config_validation_failed")
    if any(reserved_key(key) for key in (*merged_values, *token_keys)):
        return error_response("Reference overlays are preset-owned.", status_code=400,
                              code="project_config_validation_failed")
    if any(
        str(key).strip().casefold() in {"general:locales", "general.locales"}
        for key in merged_values
    ):
        return error_response(
            "Locale is owned by the selected configuration.",
            status_code=400,
            code="project_config_validation_failed",
            details="Legacy creation overrides may not set general.locales.",
        )
    try:
        creation_values = validate_creation_values(merged_values)
    except PreferenceValidationError:
        return error_response(
            "unitizer:is_english must be exactly true or false.",
            status_code=400,
            code="invalid_unitizer_override",
            log_exception=True,
        )
    try:
        writer_enabled = preset_writer_enabled()
    except ValueError:
        return error_response(
            "Project configuration writer is misconfigured.",
            status_code=500,
            code="preset_writer_flag_invalid",
            details="The administrator must correct WEPPPY_PROJECT_CONFIG_PRESET_WRITER_ENABLED before creating projects.",
        )

    def _create_run_blocking() -> str | Response:
        try:
            actor = resolve_creation_actor(claims)
        except (PreferenceIdentityError, SQLAlchemyError) as exc:
            error_id = _creation_error_id()
            _log_creation_exception(
                "rq-engine create owner resolution failed",
                error_id,
            )
            return error_response(
                "Could not resolve project owner.",
                code="run_ownership_failed",
                details=_creation_failure_details(exc, "Project owner resolution"),
                error_id=error_id,
                log_exception=False,
            )

        candidate = None
        overlays = []
        idempotency_client = None
        reservation = None
        cfg = f"{config}.cfg"
        icrews_preset = selected_preset in _ICREWS_PRESETS
        if icrews_preset and config != selected_preset:
            return error_response(
                "Use the canonical I-CREWS preset name.",
                status_code=400,
                code="project_config_validation_failed",
            )
        source_revision = str(os.getenv("RQ_ENGINE_DEPLOYMENT_REVISION") or "dev").strip() or "dev"
        if writer_enabled or icrews_preset or palouse_ag:
            try:
                candidate = resolve_preset_snapshot(
                    config,
                    _durable_override_values(creation_values),
                    source_revision=source_revision,
                )
                if candidate.cligen_selections and not (writer_enabled and project_config_reader_enabled()):
                    return error_response(
                        "CLIGEN settings require the project configuration writer and reader.",
                        status_code=503, code="project_config_disabled",
                    )
                overlays = candidate.reference_overlays
            except PresetPolicyError:
                return error_response(
                    "Invalid project creation request.",
                    status_code=400,
                    code="project_config_validation_failed",
                    details="The server's preset configuration policy could not be loaded or validated. The administrator must repair the preset policy before retrying.",
                    log_exception=True,
                )
            except PresetSnapshotError as exc:
                return error_response(
                    "Invalid project creation request.",
                    status_code=400,
                    code="project_config_validation_failed",
                    details=str(exc),
                    log_exception=True,
                )

        if writer_enabled:
            idempotency_key = str(creation_values.get("creation_idempotency_key") or "").strip()
            try:
                fingerprint = build_creation_fingerprint(
                    mode="preset",
                    preset_id=config,
                    normalized_overrides={
                        **candidate.normalized_overrides, **candidate.cligen_selections,
                    },
                    registry_revision=source_revision,
                )
                idempotency_client = _creation_idempotency_client()
                reservation = reserve_creation(
                    idempotency_client,
                    idempotency_key=idempotency_key,
                    actor_scope=_creation_actor_scope(actor),
                    fingerprint=fingerprint,
                )
            except CreationIdempotencyError as exc:
                return error_response(
                    "Invalid project creation request.",
                    status_code=400,
                    code="project_config_validation_failed",
                    details=str(exc),
                    log_exception=True,
                )
            except redis.RedisError as exc:
                error_id = _creation_error_id()
                _log_creation_exception("rq-engine create idempotency unavailable", error_id)
                return error_response(
                    "Project creation is temporarily unavailable.",
                    status_code=503,
                    code="creation_idempotency_unavailable",
                    details=_creation_failure_details(exc, "Creation reservation"),
                    error_id=error_id,
                    log_exception=False,
                )
            if reservation.status == "conflict":
                return error_response(
                    "Creation idempotency key was already used for different input.",
                    status_code=409,
                    code="idempotency_key_conflict",
                )
            if reservation.status == "in_progress":
                response = error_response(
                    "Project creation is already in progress.",
                    status_code=409,
                    code="creation_in_progress",
                )
                response.headers["Retry-After"] = "2"
                return response
            if reservation.status == "replay":
                return RedirectResponse(str(reservation.location), status_code=303)
        else:
            if candidate is not None:
                # Both I-CREWS creation modes share the named preset allowlist.
                allowed_values = {
                    key.replace(".", ":", 1): value
                    for key, value in candidate.normalized_overrides.items()
                }
                overrides = _collect_overrides(allowed_values)
                candidate = None
            else:
                overrides = _collect_overrides(creation_values)
            if overrides:
                cfg = f"{cfg}?{overrides}"

        if any(reserved_selection_key(part.partition("=")[0]) for part in cfg.partition("?")[2].split("&")):
            return error_response("Choose CLIGEN settings in Config Builder.", status_code=400,
                                  code="project_config_validation_failed")
        if any(reserved_key(part.partition("=")[0]) for part in cfg.partition("?")[2].split("&")):
            return error_response("Reference overlays are preset-owned.", status_code=400,
                                  code="project_config_validation_failed")
        if not (writer_enabled or icrews_preset or palouse_ag):
            try:
                settings = packaged_preset_settings(cfg)
                if any(reserved_selection_key(key) for section in settings.values() for key in section):
                    return error_response(
                        "CLIGEN settings require the project configuration writer and reader.",
                        status_code=503, code="project_config_disabled",
                    )
                overlays = preset_reference_overlays(settings)
            except OverlayConfigError as exc:
                return error_response(str(exc), status_code=400, code="project_config_validation_failed")

        if candidate is None and _overrides_select_water_quality(cfg):
            return error_response("Select the Palouse interface or enable WEPP-WQ from Mods.",
                                  status_code=400, code="project_config_validation_failed")

        try:
            runid, wd = _create_run_dir(actor.email if actor else None)
        except PermissionError as exc:
            error_id = _creation_error_id()
            _release_creation_safely(idempotency_client, reservation, error_id)
            _log_creation_exception(
                "rq-engine create run directory permission error",
                error_id,
            )
            return error_response(
                "Could not create run directory.",
                code="run_directory_failed",
                details=_creation_failure_details(exc, "Run directory creation"),
                error_id=error_id,
                log_exception=False,
            )
        except Exception as exc:  # broad-except: boundary contract
            error_id = _creation_error_id()
            _release_creation_safely(idempotency_client, reservation, error_id)
            _log_creation_exception(
                "rq-engine create run directory failed",
                error_id,
            )
            return error_response(
                "Could not create run directory.",
                code="run_directory_failed",
                details=_creation_failure_details(exc, "Run directory creation"),
                error_id=error_id,
                log_exception=False,
            )

        if candidate is not None:
            try:
                materialize_preset_snapshot(wd, candidate)
            except PresetSnapshotError as exc:
                error_id = _creation_error_id()
                _log_creation_exception(
                    "rq-engine create project config materialization failed",
                    error_id,
                )
                try:
                    cleanup_new_run_directory(runid, wd)
                except (OSError, redis.RedisError, RuntimeError, ValueError):
                    logger.exception(
                        "rq-engine create project config cleanup failed [error_id=%s]", error_id,
                        extra={"error_id": error_id, "runid": runid},
                    )
                _release_creation_safely(idempotency_client, reservation, error_id)
                return error_response(
                    "Could not materialize project configuration.",
                    code="project_config_materialization_failed",
                    details=_creation_failure_details(exc, "Project configuration persistence"),
                    error_id=error_id,
                    log_exception=False,
                )

        try:
            Ron(wd, cfg, reference_overlays=overlays)
        except Exception as exc:  # broad-except: boundary contract
            error_id = _creation_error_id()
            _log_creation_exception("rq-engine create Ron failed", error_id)
            try:
                cleanup_new_run_directory(runid, wd)
            except (OSError, redis.RedisError, RuntimeError, ValueError):
                logger.exception(
                    "rq-engine create Ron cleanup failed [error_id=%s]", error_id,
                    extra={"error_id": error_id, "runid": runid},
                )
            _release_creation_safely(idempotency_client, reservation, error_id)
            return error_response(
                "Could not create run",
                code="run_initialization_failed",
                details=_creation_failure_details(exc, "Run initialization"),
                error_id=error_id,
                log_exception=False,
            )

        try:
            from wepppy.weppcloud.utils.run_ttl import initialize_ttl

            initialize_ttl(wd)
        except Exception:  # broad-except: boundary contract
            logger.exception("rq-engine create TTL initialization failed")

        if actor is not None:
            try:
                register_owned_run(runid, config, actor.user_id)
            except (PreferenceIdentityError, SQLAlchemyError) as exc:
                error_id = _creation_error_id()
                _log_creation_exception(
                    "rq-engine create run owner failed",
                    error_id,
                )
                try:
                    cleanup_new_run_directory(runid, wd)
                except (OSError, redis.RedisError, RuntimeError, ValueError):
                    logger.exception(
                        "rq-engine create directory cleanup failed [error_id=%s]", error_id,
                        extra={"error_id": error_id, "runid": runid},
                    )
                _release_creation_safely(idempotency_client, reservation, error_id)
                return error_response(
                    "Could not register project ownership.",
                    code="run_ownership_failed",
                    details=_creation_failure_details(exc, "Project ownership registration"),
                    error_id=error_id,
                    log_exception=False,
                )

        try:
            ensure_readme_on_create(runid, config)
        except Exception:  # broad-except: boundary contract
            logger.exception("rq-engine create README failed")

        if reservation is not None and idempotency_client is not None:
            try:
                complete_creation(
                    idempotency_client,
                    reservation,
                    run_id=runid,
                    location=_run_url(runid, config),
                )
            except (CreationIdempotencyError, redis.RedisError) as exc:
                error_id = _creation_error_id()
                _log_creation_exception("rq-engine create idempotency completion failed", error_id)
                try:
                    cleanup_new_run_directory(runid, wd)
                except (OSError, redis.RedisError, RuntimeError, ValueError):
                    logger.exception(
                        "rq-engine create idempotency cleanup failed [error_id=%s]", error_id,
                        extra={"error_id": error_id, "runid": runid},
                    )
                _release_creation_safely(idempotency_client, reservation, error_id)
                return error_response(
                    "Could not complete project creation.",
                    code="creation_idempotency_failed",
                    details=_creation_failure_details(exc, "Project creation completion"),
                    error_id=error_id,
                    log_exception=False,
                )

        return runid

    create_result = await asyncio.to_thread(_create_run_blocking)
    if isinstance(create_result, Response):
        return create_result

    return RedirectResponse(_run_url(create_result, config), status_code=303)


__all__ = ["router"]
