"""Routes for wepp blueprint extracted from app.py."""

from wepppy.nodb.mods.weppwq import management_owns_wq
from wepppy.observability.safe_traceback import render_current_exception, safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WEB

import logging
import os
import pathlib
from wepppy.query_engine.catalog_refresh import catalog_lifecycle_guard, invalidate_catalog_incarnation
import math

from datetime import datetime
from numbers import Real
import uuid
from wepppy.nodb.single_input_policy import EXCLUDED_FEATURES, single_input_uploads_enabled
from wepppy.weppcloud.utils.runid import generate_runid
import json
from urllib.parse import unquote, urlsplit
import redis
from itsdangerous import BadSignature, Signer
from markupsafe import escape

from .._common import *  # noqa: F401,F403
from .features_export_presentation import (
    _build_features_export_bootstrap_payload,
    _build_features_export_catalog_payload,
    _resolve_features_export_utm_epsg,
)
from .fork_status import finish_fork_page, fork_page_status
from flask import current_app, session
from werkzeug.exceptions import HTTPException

import wepppy
from wepppy.nodb.wepp_binary_policy import project_wepp_binary_options
from wepp_runner.forest_release import MODEL as FOREST_MODEL, RELEASE as FOREST_RELEASE
from wepp_runner.wepp_runner import get_linux_wepp_bin_opts
from wepppy.all_your_base import isint
from wepppy.config.secrets import get_secret
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.base import NoDbStaleWriteError, get_configs
from wepppy.nodb.core import (
    Climate,
    Landuse,
    LanduseCustomMappingError,
    Ron,
    Soils,
    Topaz,
    Watershed,
    Wepp,
)
from wepppy.nodb.unitizer import Unitizer
from wepppy.nodb.locales import (
    CLIMATE_SPATIAL_METHOD_RUNTIME,
    CLIMATE_STATION_METHOD_RUNTIME,
    LanduseDataset,
    get_climate_dataset,
    get_landcover_entry,
    landcover_catalog_id,
)
from wepppy.nodb.project_config_capabilities import (
    BuilderRegistryUnavailableError,
    CapabilityAuthorityInvalidError,
    LocaleAuthorityInvalidError,
    RunCapabilityMode,
    capability_authority,
    capability_ids,
    landuse_capability_modes,
    resolve_run_capability_authority,
    soil_capability_modes,
)
from wepppy.nodb.project_config_reader import project_config_manifest_source_kind
from wepppy.weppcloud.user_preferences import (
    PreferenceResolutionError,
    preference_resolution_error_response,
    resolve_unitizer_presentation,
)
from wepppy.nodb.mods.observed import Observed
from wepppy.nodb.mods.rangeland_cover import RangelandCover
from wepppy.nodb.mods.rhem import Rhem
from wepppy.nodb.mods.treatments import Treatments
from wepppy.nodb.mods.ash_transport import Ash
from wepppy.nodb.mods.baer import Baer
from wepppy.nodb.mods.disturbed import Disturbed
from wepppy.nodb.mods.debris_flow import DebrisFlow
from wepppy.nodb.mods.roads import Roads
from wepppy.nodb.mods.roads._constants import ROADS_UPLOAD_GEOJSON_MAX_BYTES
from wepppy.nodb.mods.geneva import Geneva
from wepppy.nodb.mods.rusle import Rusle
from wepppy.nodb.mods.swat import Swat
from wepppy.nodb.mods.swat.print_prt import mask_to_tokens
from wepppy.nodb.mods.openet import OpenET_TS
from wepppy.nodb.mods.omni import Omni, OmniScenario
import wepppy.nodb.mods.omni as omni_mod
from wepppy.nodb.core.climate import Climate
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.runtime_paths.parquet_sidecars import pick_existing_parquet_relpath
from wepppy.weppcloud.routes.nodb_api.landuse_bp import build_landuse_report_context
from wepppy.weppcloud.utils.cap_guard import requires_cap
from wepppy.weppcloud.utils import auth_tokens
from wepppy.weppcloud.utils.helpers import (
    get_wd, authorize, get_run_owners_lazy,
    is_omni_child_run,
    authorize_and_handle_with_exception_factory,
    handle_with_exception_factory
)
from wepppy.weppcloud.feature_registry.runtime import (
    build_header_mod_options,
    config_maturity_badge,
    config_registry_by_id,
    feature_maturity_badge,
    feature_registry_by_id,
    load_feature_registry,
    user_meets_min_role,
)
from wepppy.weppcloud.utils.browse_cookie import (
    browse_cookie_name,
    browse_cookie_path,
)


run_0_bp = Blueprint('run_0', __name__,
                     template_folder='templates')

SESSION_TOKEN_TTL_SECONDS = 4 * 24 * 60 * 60
SESSION_TOKEN_SCOPES = ["rq:status", "rq:enqueue", "rq:export"]
DEFAULT_BROWSE_JWT_COOKIE_NAME = "wepp_browse_jwt"
BROWSE_JWT_COOKIE_NAME_ENV = "WEPP_BROWSE_JWT_COOKIE_NAME"
DEFAULT_SITE_PREFIX = "/weppcloud"
_SYSTEM_LANDUSE_CUSTOM_MAPPING_RELPATH = "landuse/landuse_user_defined_mapping.json"


def _resolve_run_config_maturity_label(config, wd, runid, run_config_spec):
    label = config_maturity_badge(run_config_spec) if run_config_spec is not None else None
    if (
        config == "config"
        and project_config_manifest_source_kind(wd, "config.cfg", run_id=runid) == "builder"
    ):
        return "Preview"
    return label


_CONFIG_SUMMARY_UNAVAILABLE = "Not available"


def _config_summary_text(value):
    if not isinstance(value, str):
        return _CONFIG_SUMMARY_UNAVAILABLE
    normalized = value.strip()
    return normalized or _CONFIG_SUMMARY_UNAVAILABLE


def _config_summary_cellsize(value):
    if isinstance(value, bool) or not isinstance(value, Real):
        return _CONFIG_SUMMARY_UNAVAILABLE
    numeric = float(value)
    if not math.isfinite(numeric) or numeric <= 0:
        return _CONFIG_SUMMARY_UNAVAILABLE
    return str(int(numeric)) if numeric.is_integer() else str(numeric)


def _build_run_config_summary(config, authority, ron, watershed, wepp):
    """Build the read-only Config Builder run-summary presentation model."""

    if config != "config":
        return None

    locale_id = _config_summary_text(getattr(authority, "locale_profile", None))

    backend_value = getattr(watershed, "delineation_backend", None)
    backend_name = getattr(backend_value, "name", backend_value)
    backend_id = _config_summary_text(backend_name)
    if backend_id != _CONFIG_SUMMARY_UNAVAILABLE:
        backend_id = backend_id.casefold()

    stored_defaults = {}
    if (
        getattr(authority, "mode", None) == RunCapabilityMode.STORED
        and getattr(authority, "graph", None) is not None
    ):
        stored_defaults = authority.graph.defaults

    multi_ofe = getattr(wepp, "multi_ofe", None)
    if isinstance(multi_ofe, bool):
        representation = "Multiple OFE" if multi_ofe else "Single OFE"
    else:
        representation = _CONFIG_SUMMARY_UNAVAILABLE
    rows = (
        ("Locale", locale_id),
        ("Delineation Backend", backend_id),
        ("Representation", representation),
        ("DEM Data Source", _config_summary_text(stored_defaults.get("dem_source"))),
        ("Cell Size (m)", _config_summary_cellsize(getattr(ron, "cellsize", None))),
        (
            "CLIGEN Database",
            _config_summary_text(stored_defaults.get("climate_station_database")),
        ),
    )
    return {
        "locale_id": None if locale_id == _CONFIG_SUMMARY_UNAVAILABLE else locale_id,
        "rows": rows,
    }


def _load_run_config_summary(config, active_root):
    """Load summary values from the active top-level or nested/PUP root."""

    wd = str(active_root)
    ron = Ron.getInstance(wd)
    watershed = Watershed.getInstance(wd)
    wepp = Wepp.getInstance(wd)
    authority = resolve_run_capability_authority(wepp)
    return _build_run_config_summary(config, authority, ron, watershed, wepp), authority.graph

VAPID_PUBLIC_KEY = ''
_VAPID_PATH = pathlib.Path('/workdir/weppcloud2/microservices/wepppush/vapid.json')
if _VAPID_PATH.exists():
    with _VAPID_PATH.open() as fp:
        vapid = json.load(fp)
        VAPID_PUBLIC_KEY = vapid.get('publicKey', '')

# Preflight TOC Emoji Mapping
# Maps TOC anchor hrefs to TaskEnum members for emoji display.
# TaskEnum.emoji() is the single source of truth for all task emojis.
# See docs/ui-docs/control-ui-styling/preflight_behavior.md for architecture.
TOC_TASK_ANCHOR_TO_TASK = {
    '#map': TaskEnum.fetch_dem,
    '#disturbed-sbs': TaskEnum.init_sbs_map,
    '#channel-delineation': TaskEnum.build_channels,
    '#set-outlet': TaskEnum.set_outlet,
    '#subcatchments-delineation': TaskEnum.build_subcatchments,
    '#rangeland-cover': TaskEnum.build_rangeland_cover,
    '#landuse': TaskEnum.build_landuse,
    '#climate': TaskEnum.build_climate,
    '#rap-ts': TaskEnum.fetch_rap_ts,
    '#openet-ts': TaskEnum.fetch_openet_ts,
    '#soils': TaskEnum.build_soils,
    '#treatments': TaskEnum.build_treatments,
    '#wepp': TaskEnum.run_wepp_watershed,
    '#ag-fields': TaskEnum.run_ag_fields,
    '#rusle': TaskEnum.build_rusle,
    '#postfire-debris-flow': TaskEnum.run_postfire_debris_flow,
    '#ash': TaskEnum.run_watar,
    '#rhem': TaskEnum.run_rhem,
    '#omni-scenarios': TaskEnum.run_omni_scenarios,
    '#omni-contrasts': TaskEnum.run_omni_contrasts,
    '#observed': TaskEnum.run_observed,
    '#debris-flow': TaskEnum.run_debris,
    '#roads': TaskEnum.run_roads,
    '#geneva': TaskEnum.run_geneva,
    '#features-export': TaskEnum.run_features_export,
    '#dss-export': TaskEnum.dss_export,
    '#path-cost-effective': TaskEnum.run_path_cost_effective,
    '#team': TaskEnum.project_init,  # Using project init emoji as placeholder
}

TOC_TASK_EMOJI_MAP = {anchor: task.emoji() for anchor, task in TOC_TASK_ANCHOR_TO_TASK.items()}

def _feature_spec(mod_name: str):
    return feature_registry_by_id().get(mod_name)


def _feature_role_display(min_role: str) -> str:
    display = {
        "user": "User",
        "poweruser": "PowerUser",
        "dev": "Dev",
        "admin": "Admin",
        "root": "Root",
    }
    return display.get(min_role, min_role)


def _feature_role_enabled(mod_name: str, *, playwright_load_all: bool) -> bool:
    spec = _feature_spec(mod_name)
    if spec is None:
        return False
    if spec.access_group:
        from wepppy.weppcloud.utils.feature_access_flask import feature_decision
        return feature_decision(mod_name, operation="inspect", protected_read=mod_name == "weppwq").allowed
    if bool(playwright_load_all):
        return True
    return user_meets_min_role(current_user, spec.min_role)


def _observed_visible(mods_list, observed, *, playwright_load_all: bool) -> bool:
    # Ron initializes Observed for every project; only enabled state or retained
    # results justify rendering its section (including legacy unselected results).
    return (
        'observed' in mods_list
        or playwright_load_all
        or (observed is not None and observed.results is not None)
    )


def _omni_contrasts_visible(
    mods_list,
    omni,
    *,
    is_omni_child: bool,
    playwright_load_all: bool,
) -> bool:
    return (
        (('omni_contrasts' in mods_list) or playwright_load_all)
        and (('omni' in mods_list) or playwright_load_all)
        and _feature_role_enabled(
            "omni_contrasts",
            playwright_load_all=playwright_load_all,
        )
        and ((omni is not None) or playwright_load_all)
        and not is_omni_child
    )


def _feature_role_restriction_message(mod_name: str) -> str:
    spec = _feature_spec(mod_name)
    if spec is None:
        return f"Unknown module '{mod_name}'."
    return f"{spec.label} is restricted to {_feature_role_display(spec.min_role)} users"


def _openet_admin_enabled(*, playwright_load_all: bool) -> bool:
    return _feature_role_enabled("openet_ts", playwright_load_all=playwright_load_all)


def _query_arg_is_true(name: str) -> bool:
    return str(request.args.get(name, "")).strip().lower() in {"true", "1", "yes"}


def _playwright_load_all_enabled() -> bool:
    if not _query_arg_is_true("playwright_load_all"):
        return False
    if not bool(current_app.config.get("TEST_SUPPORT_ENABLED")):
        return False
    return user_meets_min_role(current_user, "admin")


def _normalize_landuse_custom_mapping_relpath(value: object) -> str | None:
    token = str(value or "").strip()
    if not token:
        return None

    normalized = token.replace("\\", "/").lstrip("/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    normalized = normalized.strip().lower()
    return normalized or None


def _recover_stale_system_landuse_custom_mapping_reference(
    landuse: object,
    exc: Exception | None = None,
) -> bool:
    relpath = None
    details = getattr(exc, "details", None)
    if isinstance(details, dict):
        relpath = details.get("custom_mapping_relpath")
    if relpath in (None, ""):
        relpath = getattr(landuse, "custom_mapping_relpath", None)

    normalized_relpath = _normalize_landuse_custom_mapping_relpath(relpath)
    if normalized_relpath != _SYSTEM_LANDUSE_CUSTOM_MAPPING_RELPATH:
        return False

    raw_relpath = str(relpath).strip() if relpath not in (None, "") else _SYSTEM_LANDUSE_CUSTOM_MAPPING_RELPATH
    current_app.logger.warning(
        "Recovering stale system landuse custom mapping reference during run load: %s",
        raw_relpath,
    )

    clear_stale = getattr(landuse, "_clear_stale_system_custom_mapping_reference", None)
    if callable(clear_stale):
        try:
            return bool(clear_stale(raw_relpath))
        except Exception:
            current_app.logger.exception(
                "Failed stale system custom map cleanup via Landuse helper",
                extra={"custom_mapping_relpath": raw_relpath},
            )

    # Recovery boundary fallback: keep run pages loadable even if helper wiring
    # drifts on legacy instances.
    try:
        setattr(landuse, "_custom_mapping_relpath", None)
        islocked = getattr(landuse, "islocked", None)
        if callable(islocked) and islocked():
            return True
        locked = getattr(landuse, "locked", None)
        if callable(locked):
            try:
                with locked():
                    setattr(landuse, "_custom_mapping_relpath", None)
            except Exception:
                current_app.logger.exception(
                    "Failed to persist stale custom map cleanup during run load; "
                    "continuing with in-memory recovery",
                    extra={"custom_mapping_relpath": raw_relpath},
                )
        return True
    except Exception:
        current_app.logger.exception(
            "Failed stale custom map recovery during run load",
            extra={"custom_mapping_relpath": raw_relpath},
        )
        return False


def _call_landuse_with_stale_mapping_recovery(landuse: object, producer):
    try:
        return producer()
    except LanduseCustomMappingError as exc:
        if not _recover_stale_system_landuse_custom_mapping_reference(landuse, exc):
            raise
        return producer()
    except NoDbStaleWriteError:
        if not _recover_stale_system_landuse_custom_mapping_reference(landuse):
            raise
        return producer()

def _mod_ui_definitions() -> dict[str, dict[str, object]]:
    definitions: dict[str, dict[str, object]] = {}
    for entry in load_feature_registry():
        definitions[entry.id] = {
            "label": entry.nav_label,
            "section_id": entry.section_id,
            "section_class": entry.section_class,
            "template": entry.section_template,
        }
    return definitions


MOD_UI_DEFINITIONS = _mod_ui_definitions()


@run_0_bp.route('/sw.js')
def service_worker():
    from flask import make_response, send_from_directory
    response = make_response(send_from_directory('static/js', 'webpush_service_worker.js'))
    response.headers['Service-Worker-Allowed'] = '/'
    return response


# Redirect to the correct to the full run path
@run_0_bp.route('/runs/<string:runid>/')
@handle_with_exception_factory
def runs0_nocfg(runid):
    run_root = pathlib.Path(get_wd(runid)).resolve()
    pup_relpath = request.args.get('pup')
    active_root = run_root

    if pup_relpath:
        pups_root = (run_root / '_pups').resolve()
        candidate = (pups_root / pup_relpath).resolve()
        try:
            candidate.relative_to(pups_root)
        except ValueError:
            abort(404)

        if not candidate.is_dir():
            abort(404)

        active_root = candidate

    try:
        ron = Ron.getInstance(str(active_root))
    except FileNotFoundError:
        abort(404)

    target_args = {'runid': runid, 'config': ron.config_stem}
    if pup_relpath:
        target_args['pup'] = pup_relpath

    next_target = _sanitize_runs0_next_target(request.args.get("next"), runid, ron.config_stem)
    if next_target:
        response = redirect(next_target)
        if _set_run_session_jwt_cookie(
            response,
            runid=runid,
            config=ron.config_stem,
            require_root=_next_target_requires_root(next_target, runid, ron.config_stem),
        ):
            return response
        target_args['next'] = next_target
        return redirect(url_for_run('run_0.runs0', **target_args))

    return redirect(url_for_run('run_0.runs0', **target_args))


def _bool_env(name: str, *, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    token = raw.strip().lower()
    if token in {"1", "true", "yes", "on"}:
        return True
    if token in {"0", "false", "no", "off"}:
        return False
    return default


def _normalize_site_prefix(prefix: str | None) -> str:
    if not prefix:
        return ""
    trimmed = prefix.strip()
    if not trimmed or trimmed == "/":
        return ""
    return "/" + trimmed.strip("/")


def _site_prefix() -> str:
    configured = current_app.config.get("SITE_PREFIX", DEFAULT_SITE_PREFIX)
    return _normalize_site_prefix(configured)


def _browse_jwt_cookie_name() -> str:
    value = (os.getenv(BROWSE_JWT_COOKIE_NAME_ENV) or "").strip()
    return value or DEFAULT_BROWSE_JWT_COOKIE_NAME


def _browse_jwt_cookie_key(runid: str, config: str) -> str:
    return browse_cookie_name(_browse_jwt_cookie_name(), runid, config)


def _browse_jwt_cookie_path(runid: str, config: str) -> str:
    return browse_cookie_path(_site_prefix(), runid, config)


def _batch_browse_compat_cookie_path() -> str:
    prefix = _site_prefix()
    return prefix or "/"


def _cookie_samesite() -> str:
    value = (os.getenv("WEPP_AUTH_SESSION_COOKIE_SAMESITE") or "lax").strip().lower()
    if value in {"lax", "strict", "none"}:
        return value
    return "lax"


def _request_is_secure() -> bool:
    forwarded_proto = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    if forwarded_proto in {"https", "http"}:
        return forwarded_proto == "https"

    forwarded_ssl = (request.headers.get("X-Forwarded-Ssl") or "").strip().lower()
    if forwarded_ssl in {"on", "off"}:
        return forwarded_ssl == "on"

    return bool(request.is_secure)


def _session_cookie_secure() -> bool:
    default_secure = _request_is_secure()
    if os.getenv("WEPP_AUTH_SESSION_COOKIE_SECURE") is None:
        return default_secure
    return _bool_env("WEPP_AUTH_SESSION_COOKIE_SECURE", default=default_secure)


def _parse_user_id(raw: object) -> int | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return None


def _normalize_role_names(raw: object) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        candidates = [part.strip() for part in raw.split(",") if part.strip()]
    elif isinstance(raw, (list, tuple, set)):
        candidates = [str(item).strip() for item in raw if str(item).strip()]
    else:
        candidates = [str(raw).strip()] if str(raw).strip() else []

    names: list[str] = []
    seen: set[str] = set()
    for role in candidates:
        key = role.lower()
        if key in seen:
            continue
        seen.add(key)
        names.append(role)
    return names


def _session_identity_claims() -> tuple[int | None, list[str]]:
    user_id = _parse_user_id(session.get("_user_id") or session.get("user_id"))
    roles = _normalize_role_names(
        session.get("_roles_mask") or session.get("_roles") or session.get("roles")
    )
    return user_id, roles


def _owner_matches_user(owner: object, user_id: int) -> bool:
    owner_id = getattr(owner, "id", None)
    if owner_id is None:
        return False
    try:
        return int(owner_id) == int(user_id)
    except (TypeError, ValueError):
        return False


def _request_current_user_identity() -> tuple[int | None, set[str]]:
    try:
        user_obj = current_user
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:330", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return None, set()

    try:
        if not bool(getattr(user_obj, "is_authenticated", False)):
            return None, set()
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:336", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return None, set()

    user_id = _parse_user_id(getattr(user_obj, "id", None))
    if user_id is None:
        get_id = getattr(user_obj, "get_id", None)
        if callable(get_id):
            try:
                user_id = _parse_user_id(get_id())
            except Exception:
                # Boundary catch: preserve contract behavior while logging unexpected failures.
                __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:345", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
                user_id = None

    elevated_roles: set[str] = set()
    has_role = getattr(user_obj, "has_role", None)
    if callable(has_role):
        for role_name in ("Admin", "Root"):
            try:
                if has_role(role_name):
                    elevated_roles.add(role_name.lower())
            except Exception:
                # Boundary catch: preserve contract behavior while logging unexpected failures.
                __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:355", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
                continue

    return user_id, elevated_roles


def _authorization_runid(runid: str) -> str:
    raw = str(runid or "")
    parts = raw.split(";;")
    if len(parts) >= 3 and parts[-2] in {"omni", "omni-contrast"} and parts[-1]:
        return ";;".join(parts[:-2])
    return raw


def _session_user_authorized_for_run(runid: str, user_id: int | None, roles: list[str]) -> bool:
    auth_runid = _authorization_runid(runid)
    wd = get_wd(auth_runid, prefer_active=False)
    if Ron.ispublic(wd):
        return True

    role_set = {role.lower() for role in roles}
    fallback_user_id: int | None = None
    fallback_roles: set[str] = set()
    if user_id is None or not {"admin", "root"} & role_set:
        fallback_user_id, fallback_roles = _request_current_user_identity()
        role_set.update(fallback_roles)

    if "admin" in role_set or "root" in role_set:
        return True

    owners = get_run_owners_lazy(auth_runid)
    if not owners:
        if auth_runid.startswith("batch;;"):
            from wepppy.weppcloud.utils.feature_access_flask import feature_decision
            return feature_decision("batch_runner", operation="inspect", protected_read=True).allowed
        return True

    effective_user_id = user_id if user_id is not None else fallback_user_id
    if effective_user_id is None:
        return False
    return any(_owner_matches_user(owner, effective_user_id) for owner in owners)


def _resolve_session_id_from_request() -> str | None:
    sid = getattr(session, "sid", None)
    if sid:
        return str(sid)

    cookie_name = current_app.config.get("SESSION_COOKIE_NAME", "session")
    raw_cookie = request.cookies.get(cookie_name)
    if not raw_cookie:
        return None

    use_signer = current_app.config.get("SESSION_USE_SIGNER", True)
    if not use_signer:
        return str(raw_cookie)

    secret = current_app.config.get("SECRET_KEY") or get_secret("SECRET_KEY")
    if not secret:
        return None

    signer = Signer(secret, salt="flask-session", key_derivation="hmac")
    try:
        return signer.unsign(raw_cookie).decode("utf-8")
    except BadSignature:
        return None


def _store_session_marker(runid: str, session_id: str) -> None:
    key = f"auth:session:run:{runid}:{session_id}"
    conn_kwargs = redis_connection_kwargs(RedisDB.SESSION)
    redis_conn = redis.Redis(**conn_kwargs)
    try:
        redis_conn.setex(key, SESSION_TOKEN_TTL_SECONDS, "1")
    finally:
        close_fn = getattr(redis_conn, "close", None)
        if callable(close_fn):
            close_fn()


def _set_run_session_jwt_cookie(response, *, runid: str, config: str, require_root: bool = False) -> bool:
    user_id, roles = _session_identity_claims()
    fallback_user_id: int | None = None
    fallback_roles: set[str] = set()
    role_set = {role.lower() for role in roles}
    if user_id is None or not {"admin", "root"} & role_set:
        fallback_user_id, fallback_roles = _request_current_user_identity()
        if user_id is None and fallback_user_id is not None:
            user_id = fallback_user_id
        if fallback_roles:
            roles = _normalize_role_names([*roles, *sorted(fallback_roles)])
            role_set = {role.lower() for role in roles}

    if require_root and "root" not in role_set:
        return False

    session_id = _resolve_session_id_from_request()
    if not session_id:
        if _session_user_authorized_for_run(runid, user_id, roles):
            session_id = uuid.uuid4().hex
        else:
            return False

    if not _session_user_authorized_for_run(runid, user_id, roles):
        return False

    from wepppy.weppcloud.utils.feature_access_runtime import workflow_features
    from wepppy.weppcloud.utils.feature_access_flask import require_feature
    for feature in workflow_features(runid):
        if feature == "batch_runner" and Ron.ispublic(get_wd(_authorization_runid(runid))):
            continue
        require_feature(feature, operation="inspect", protected_read=True)
    from wepppy.weppcloud.utils.feature_access_identity import principal_claim
    from wepppy.weppcloud.utils.feature_access import VerifiedPrincipal
    origin = principal_claim(VerifiedPrincipal("human", user_id) if user_id is not None else VerifiedPrincipal())
    extra_claims: dict[str, object] = {
        "token_class": "session",
        "feature_access_principal": origin,
        "session_id": session_id,
        "runid": runid,
        "config": config,
        "jti": uuid.uuid4().hex,
    }
    if user_id is not None:
        extra_claims["user_id"] = user_id
    if roles:
        extra_claims["roles"] = roles

    token_payload = auth_tokens.issue_token(
        session_id,
        scopes=SESSION_TOKEN_SCOPES,
        audience="rq-engine",
        expires_in=SESSION_TOKEN_TTL_SECONDS,
        extra_claims=extra_claims,
    )
    token_value = token_payload.get("token")
    if not isinstance(token_value, str) or not token_value:
        return False

    _store_session_marker(runid, session_id)
    response.set_cookie(
        key=_browse_jwt_cookie_key(runid, config),
        value=token_value,
        max_age=SESSION_TOKEN_TTL_SECONDS,
        httponly=True,
        secure=_session_cookie_secure(),
        samesite=_cookie_samesite(),
        path=_browse_jwt_cookie_path(runid, config),
    )
    if str(runid).startswith("batch;;"):
        response.set_cookie(
            key=_browse_jwt_cookie_name(),
            value=token_value,
            max_age=SESSION_TOKEN_TTL_SECONDS,
            httponly=True,
            secure=_session_cookie_secure(),
            samesite=_cookie_samesite(),
            path=_batch_browse_compat_cookie_path(),
        )
    from wepppy.weppcloud.utils.query_cookie import set_query_cookie
    set_query_cookie(response, runid, config)
    return True


def _next_target_requires_root(next_target: str, runid: str, config: str) -> bool:
    try:
        parsed = urlsplit(str(next_target))
    except ValueError:
        # Malformed next targets should not escalate cookie claims.
        return False

    path = parsed.path or ""
    expected_prefix = f"{_site_prefix()}/runs/{runid}/{config}/"
    if not path.startswith(expected_prefix):
        return False

    relpath = path[len(expected_prefix):].lstrip("/")
    if not relpath:
        return False

    route, _, subpath = relpath.partition("/")
    if route not in {"browse", "download", "gdalinfo", "dtale", "files", "schema"}:
        return False

    from wepppy.microservices.browse.auth import is_root_only_path

    return is_root_only_path(subpath)


def _sanitize_runs0_next_target(next_value: str | None, runid: str, config: str) -> str | None:
    if not next_value:
        return None

    try:
        parsed = urlsplit(str(next_value))
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:486", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return None

    if parsed.scheme or parsed.netloc:
        return None

    path = parsed.path or ""
    if not path:
        return None
    if path.startswith("//"):
        return None
    if not path.startswith("/"):
        path = "/" + path.lstrip("/")
    if _path_has_unsafe_segments(path):
        return None

    run_base = f"{_site_prefix()}/runs/{runid}/"
    if not path.startswith(run_base):
        return None

    remainder = path[len(run_base):]
    if not remainder or remainder == config:
        normalized_path = f"{run_base}{config}/"
    elif remainder.startswith(f"{config}/"):
        normalized_path = f"{run_base}{remainder}"
    else:
        normalized_path = f"{run_base}{config}/{remainder.lstrip('/')}"

    expected_prefix = f"{run_base}{config}/"
    if not normalized_path.startswith(expected_prefix):
        return None

    if parsed.query:
        normalized_path = f"{normalized_path}?{parsed.query}"
    if parsed.fragment:
        normalized_path = f"{normalized_path}#{parsed.fragment}"
    return normalized_path


def _path_has_unsafe_segments(path: str) -> bool:
    normalized = path.replace("\\", "/")
    for segment in normalized.split("/"):
        if not segment:
            continue
        decoded = _fully_unquote_segment(segment).strip()
        if decoded in {".", ".."}:
            return True
        if "/" in decoded or "\\" in decoded:
            return True
    return False


def _fully_unquote_segment(segment: str, *, max_rounds: int = 8) -> str:
    decoded = str(segment)
    for _ in range(max_rounds):
        candidate = unquote(decoded)
        if candidate == decoded:
            break
        decoded = candidate
    return decoded

def _log_access(wd, current_user, ip):
    assert _exists(wd)

    fn, runid = _split(wd.rstrip('/'))
    fn = _join(fn, '.{}'.format(runid))
    with open(fn, 'a') as fp:
        email = getattr(current_user, 'email', '<anonymous>')
        fp.write('{},{},{}\n'.format(email, ip, datetime.now()))


def _wepp_binary_options(config, backend=None):
    choices = project_wepp_binary_options(config, backend=backend)
    if choices is None:
        choices = get_linux_wepp_bin_opts()
    options = [(value, value) for value in choices]
    current = config.wepp_bin
    disabled = []
    if current and current not in choices:
        options.append((current, current))
        disabled.append(current)
    return options, disabled


def _landuse_method_modes_for_current(
    authority,
    landuse,
    representation: str,
    current_descriptor,
    current_runtime: str | None = None,
):
    current_runtime = str(
        current_runtime
        if current_runtime is not None
        else getattr(landuse, "nlcd_db", "") or ""
    ).strip()
    if not current_runtime:
        return landuse_capability_modes(
            landuse, authority.defaults["landuse_dataset"], representation
        )
    if (
        current_descriptor is not None
        and current_descriptor.catalog_id in authority.landuse_datasets
    ):
        return landuse_capability_modes(
            landuse, current_descriptor.catalog_id, representation
        )
    return frozenset({int(getattr(landuse.mode, "value", landuse.mode))})


def _apply_current_dataset_compatibility(
    authority,
    landuse,
    climate,
    climate_catalog,
    landcover_datasets,
    representation: str,
):
    """Add exact outside-axis current options without crossing dataset types."""

    current_landcover = str(getattr(landuse, "nlcd_db", "") or "").strip()
    if tuple(getattr(authority, "locale_profiles", ())) == ("australia",):
        default_entry = get_landcover_entry(
            authority.defaults["landuse_dataset"]
        )
        if default_entry is not None:
            current_landcover = default_entry.runtime_value
    current_landcover_descriptor = next(
        (
            item
            for item in landuse.available_datasets
            if item.kind == "landcover" and item.key == current_landcover
        ),
        None,
    )
    if current_landcover and current_landcover_descriptor is None:
        try:
            current_landcover_catalog_id = landcover_catalog_id(current_landcover)
        except ValueError:
            current_landcover_catalog_id = None
        catalog_entry = (
            get_landcover_entry(current_landcover_catalog_id)
            if current_landcover_catalog_id is not None
            else None
        )
        current_landcover_descriptor = LanduseDataset(
            key=current_landcover,
            description=(catalog_entry.label if catalog_entry is not None else current_landcover),
            management_file="",
            metadata={},
            kind="landcover",
            catalog_id=current_landcover_catalog_id,
            support_state=(
                catalog_entry.support_state if catalog_entry is not None else None
            ),
        )
    landuse_method_modes = _landuse_method_modes_for_current(
        authority,
        landuse,
        representation,
        current_landcover_descriptor,
        current_landcover,
    )

    current_climate_catalog_id = climate.catalog_id
    if (
        current_climate_catalog_id
        and current_climate_catalog_id not in authority.climate_datasets
    ):
        current_climate_descriptor = get_climate_dataset(current_climate_catalog_id)
        if current_climate_descriptor is not None:
            current_station_mode = int(
                getattr(climate.climatestation_mode, "value", climate.climatestation_mode)
            )
            current_spatial_mode = int(
                getattr(climate.climate_spatialmode, "value", climate.climate_spatialmode)
            )
            station_method_id = next(
                (
                    method_id
                    for method_id, runtime_value in CLIMATE_STATION_METHOD_RUNTIME.items()
                    if runtime_value == current_station_mode
                ),
                None,
            )
            spatial_method_id = next(
                (
                    method_id
                    for method_id, runtime_value in CLIMATE_SPATIAL_METHOD_RUNTIME.items()
                    if runtime_value == current_spatial_mode
                ),
                None,
            )
            current_payload = current_climate_descriptor.to_mapping()
            current_payload.update({
                "station_modes": [current_station_mode],
                "default_station_mode": current_station_mode,
                "disabled_station_modes": [current_station_mode],
                "spatial_modes": [current_spatial_mode],
                "default_spatial_mode": current_spatial_mode,
                "disabled_spatial_modes": [current_spatial_mode],
                "current_selection_disabled": True,
            })
            if station_method_id is not None:
                current_payload.update({
                    "station_method_ids": [station_method_id],
                    "default_station_method_id": station_method_id,
                })
            if spatial_method_id is not None:
                current_payload.update({
                    "spatial_method_ids": [spatial_method_id],
                    "default_spatial_method_id": spatial_method_id,
                })
            for payload in climate_catalog:
                if payload.get("catalog_id") == current_climate_catalog_id:
                    payload.update(current_payload)
                    break
            else:
                climate_catalog.append(current_payload)

    current_climate_payload = next(
        (
            payload
            for payload in climate_catalog
            if payload.get("catalog_id") == current_climate_catalog_id
        ),
        None,
    )
    if current_climate_payload is not None:
        current_station_mode = int(
            getattr(climate.climatestation_mode, "value", climate.climatestation_mode)
        )
        current_spatial_mode = int(
            getattr(climate.climate_spatialmode, "value", climate.climate_spatialmode)
        )
        station_modes = list(current_climate_payload.get("station_modes") or [])
        spatial_modes = list(current_climate_payload.get("spatial_modes") or [])
        if current_station_mode not in station_modes:
            current_climate_payload["station_modes"] = [
                *station_modes, current_station_mode,
            ]
            current_climate_payload["disabled_station_modes"] = [
                current_station_mode
            ]
        if current_spatial_mode not in spatial_modes:
            current_climate_payload["spatial_modes"] = [
                *spatial_modes, current_spatial_mode,
            ]
            current_climate_payload["disabled_spatial_modes"] = [
                current_spatial_mode
            ]

    disabled_landcover_datasets = []
    if (
        current_landcover
        and current_landcover_descriptor is not None
        and current_landcover_descriptor.catalog_id not in authority.landuse_datasets
    ):
        if all(
            item.key != current_landcover_descriptor.key
            for item in landcover_datasets
        ):
            landcover_datasets.append(current_landcover_descriptor)
        disabled_landcover_datasets.append(current_landcover_descriptor.key)
    return landuse_method_modes, disabled_landcover_datasets, current_landcover


def _build_runs0_context(runid, config, playwright_load_all, fork_root=None):
    global VAPID_PUBLIC_KEY
    from wepppy.nodb.mods.revegetation import Revegetation
    from wepppy.wepp.soils import soilsdb
    from wepppy.wepp import management
    from wepppy.wepp.management.managements import landuse_management_mapping_options
    from wepppy.weppcloud.app import db, Run

    if fork_root is None:
        ctx = load_run_context(runid, config)
    else:
        ctx = load_run_context(runid, config, get_wd_fn=lambda *_a, **_kw: fork_root)
    wd = str(ctx.active_root)
    base_wd = str(ctx.run_root)
    ron = Ron.getInstance(wd)
    map_object_payload = ron.map.to_payload() if ron.map is not None else None
    map_object_json = json.dumps(map_object_payload, indent=2) if map_object_payload else ""

    # check config from url matches config from Ron
    if config != ron.config_stem:
        target_args = {'runid': runid, 'config': ron.config_stem}
        if ctx.pup_relpath:
            target_args['pup'] = ctx.pup_relpath
        return {'redirect': url_for_run('run_0.runs0', **target_args)}

    if ctx.pup_root and not ron.readonly:
        try:
            ron.readonly = True
        except Exception as exc:
            current_app.logger.warning('Failed to mark pup project as readonly: %s', exc)

    landuse = Landuse.load_detached(wd, allow_nonexistent=True)
    if landuse is None:
        landuse = Landuse.getInstance(wd)
    soils = Soils.getInstance(wd)
    climate = Climate.getInstance(wd)
    wepp = Wepp.getInstance(wd)
    watershed = Watershed.getInstance(wd)
    unitizer = resolve_unitizer_presentation(wd)
    site_prefix = current_app.config['SITE_PREFIX']

    # Browse links should follow truth-on-disk: prefer canonical WD-level sidecars,
    # fall back to legacy in-tree parquets when present, otherwise hide.
    browse_watershed_hillslopes_parquet = pick_existing_parquet_relpath(
        wd, "watershed/hillslopes.parquet"
    )
    browse_watershed_channels_parquet = pick_existing_parquet_relpath(
        wd, "watershed/channels.parquet"
    )
    browse_landuse_parquet = pick_existing_parquet_relpath(wd, "landuse/landuse.parquet")
    browse_soils_parquet = pick_existing_parquet_relpath(wd, "soils/soils.parquet")

    if watershed.delineation_backend_is_topaz:
        topaz = Topaz.getInstance(wd)
    else:
        topaz = None

    single_input_uploads = single_input_uploads_enabled(ron)
    mods_list = ron.mods or []
    openet_role_enabled = _feature_role_enabled(
        "openet_ts",
        playwright_load_all=playwright_load_all,
    )
    show_openet_ts = openet_role_enabled and ('openet_ts' in mods_list or playwright_load_all)

    observed = Observed.tryGetInstance(wd)
    rangeland_cover = RangelandCover.tryGetInstance(wd)
    rhem = Rhem.tryGetInstance(wd)
    openet_ts = OpenET_TS.tryGetInstance(wd) if show_openet_ts else None
    disturbed = None if single_input_uploads else Disturbed.tryGetInstance(wd)
    baer = Baer.tryGetInstance(wd) if 'baer' in ron.mods else None
    ash = Ash.tryGetInstance(wd)
    skid_trails = wepppy.nodb.mods.SkidTrails.tryGetInstance(wd)
    reveg = None if single_input_uploads else Revegetation.tryGetInstance(wd)
    omni = None if single_input_uploads else Omni.tryGetInstance(wd)
    treatments = None if single_input_uploads else Treatments.tryGetInstance(wd)
    redis_prep = RedisPrep.tryGetInstance(wd)
    debris_flow = DebrisFlow.tryGetInstance(wd) if 'debris_flow' in ron.mods else None
    roads = Roads.tryGetInstance(wd) if 'roads' in mods_list else None
    geneva = Geneva.tryGetInstance(wd) if 'geneva' in mods_list else None
    rusle = Rusle.tryGetInstance(wd) if 'rusle' in mods_list else None
    swat = Swat.tryGetInstance(wd) if 'swat' in ron.mods else None
    swat_print_prt_rows = []
    swat_print_prt_meta = {}
    if swat is not None and swat.print_prt is not None:
        swat_print_prt_meta = {
            "nyskip": int(swat.print_prt.nyskip),
            "day_start": int(swat.print_prt.day_start),
            "yrc_start": int(swat.print_prt.yrc_start),
            "day_end": int(swat.print_prt.day_end),
            "yrc_end": int(swat.print_prt.yrc_end),
            "interval": int(swat.print_prt.interval),
        }
        try:
            rows = swat.print_prt.objects.iter_rows(swat.print_prt.object_order)
        except Exception:
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:637", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            rows = swat.print_prt.objects.iter_rows()
        for object_name, mask in rows:
            daily, monthly, yearly, avann = mask_to_tokens(int(mask))
            swat_print_prt_rows.append(
                {
                    "object": object_name,
                    "daily": daily == "y",
                    "monthly": monthly == "y",
                    "yearly": yearly == "y",
                    "avann": avann == "y",
                }
            )

    if redis_prep is not None:
        rq_job_ids = redis_prep.get_rq_job_ids()
    else:
        rq_job_ids = {}

    from wepppy.rq.climate_attempt import resolve_climate_attempt

    climate_job_id, climate_job_unavailable = resolve_climate_attempt(runid, rq_job_ids)

    landuseoptions = _call_landuse_with_stale_mapping_recovery(
        landuse,
        lambda: landuse.landuseoptions,
    )
    landuse_report_context = _call_landuse_with_stale_mapping_recovery(
        landuse,
        lambda: build_landuse_report_context(landuse),
    )
    soildboptions = soilsdb.load_db()

    critical_shear_options = management.load_channel_d50_cs()
    reveg_cover_transform_options = [
        ("", "Observed"),
        ("20-yr_Recovery.csv", "20-Year Recovery"),
        ("20-yr_PartialRecovery.csv", "20-Year Partial Recovery"),
        ("user_cover_transform", "User-Defined Transform")
    ]
    disabled_wepp_bin_options = []
    run_config_summary, run_capability_authority = _load_run_config_summary(
        config,
        ctx.active_root,
    )
    backend_value = getattr(watershed, "delineation_backend", None)
    backend_name = getattr(backend_value, "name", backend_value)
    wepp_bin_options, disabled_wepp_bin_options = _wepp_binary_options(
        wepp, backend=str(backend_name or "").strip().lower() or None,
    )
    landuse_method_modes = None
    climate_default_catalog_id = None
    climate_catalog = climate.catalog_datasets_payload(include_hidden=True)
    landcover_datasets = landuse.landcover_datasets
    disabled_landcover_datasets = []
    selected_landcover_dataset = landuse.nlcd_db
    if run_capability_authority is not None:
        climate_default_catalog_id = run_capability_authority.defaults["climate_dataset"]
        (
            landuse_method_modes,
            disabled_landcover_datasets,
            selected_landcover_dataset,
        ) = (
            _apply_current_dataset_compatibility(
                run_capability_authority,
                landuse,
                climate,
                climate_catalog,
                landcover_datasets,
                "multiple-ofe" if wepp.multi_ofe else "single-ofe",
            )
        )

    _log_access(base_wd, current_user, request.remote_addr)
    timestamp = datetime.now()
    run_record = Run.query.filter(Run.runid == runid).first()
    if run_record is not None:
        run_record.last_accessed = timestamp
    else:
        Run.query.filter_by(runid=runid).update({'last_accessed': timestamp})
    db.session.commit()

    show_rap_ts = 'rap_ts' in mods_list or playwright_load_all
    show_treatments = 'treatments' in mods_list or playwright_load_all
    show_ash = (('ash' in mods_list) and (ash is not None)) or playwright_load_all
    is_omni_child = is_omni_child_run(runid, wd=wd, pup_relpath=ctx.pup_relpath)
    show_omni = (
        (('omni' in mods_list) or playwright_load_all)
        and ((omni is not None) or playwright_load_all)
        and not is_omni_child
    )
    show_omni_contrasts = _omni_contrasts_visible(
        mods_list,
        omni,
        is_omni_child=is_omni_child,
        playwright_load_all=playwright_load_all,
    )
    show_observed = _observed_visible(
        mods_list, observed, playwright_load_all=playwright_load_all,
    )
    management_wq = "weppwq" in mods_list and management_owns_wq(ron)
    show_weppwq = "weppwq" in mods_list and not management_wq and _feature_role_enabled("weppwq", playwright_load_all=False)
    from wepppy.nodb.core.pollutants import editor_context

    from wepppy.nodb.core.forest import tracing_supported

    enabled_binaries = [key for key, _ in wepp_bin_options if key not in disabled_wepp_bin_options]
    pollutant_editor = editor_context(wepp, enabled_binaries)
    wq_controls = {}
    wq_binaries = []
    if show_weppwq:
        from wepppy.nodb.mods.weppwq import WeppWq
        from wepp_runner.wepp_runner import hillslope_supports_wq
        wq_model = WeppWq.tryGetInstance(wd)
        if wq_model is not None:
            wq_controls = wq_model.controls
        wq_binaries = [
            name for name, _ in wepp_bin_options
            if name not in disabled_wepp_bin_options and name != "latest" and hillslope_supports_wq(name)
        ]
    show_ag_fields = (
        _feature_role_enabled("ag_fields", playwright_load_all=playwright_load_all)
        and ('ag_fields' in mods_list or playwright_load_all)
    )
    allow_debris_flow = (
        _feature_role_enabled("debris_flow", playwright_load_all=playwright_load_all)
    )
    show_debris_flow = allow_debris_flow and (debris_flow is not None or playwright_load_all)
    show_roads = 'roads' in mods_list or playwright_load_all
    show_geneva = ('geneva' in mods_list and geneva is not None) or playwright_load_all
    show_features_export = 'features_export' in mods_list or playwright_load_all
    show_dss_export = 'dss_export' in mods_list or playwright_load_all
    show_path_ce = 'path_ce' in mods_list or playwright_load_all
    rusle_backend_supported = bool(getattr(watershed, "delineation_backend_is_wbt", False))
    show_rusle = (
        (('rusle' in mods_list) or playwright_load_all)
        and (('disturbed' in mods_list) or playwright_load_all)
        and (rusle_backend_supported or playwright_load_all)
        and ((rusle is not None) or playwright_load_all)
    )
    postfire_authority = resolve_run_capability_authority(ron)
    show_postfire_debris_flow = (
        'postfire_debris_flow' in mods_list and 'disturbed' in mods_list
        and rusle_backend_supported and postfire_authority.locale_profile == 'continental-us'
    ) or playwright_load_all
    if single_input_uploads:
        show_treatments = show_omni = show_omni_contrasts = False
        show_debris_flow = show_path_ce = show_rusle = show_postfire_debris_flow = False
    rusle_rap_year_options = rusle.available_rap_years() if rusle is not None else []

    bootstrap_admin_disabled = bool(getattr(run_record, "bootstrap_disabled", False)) if run_record else False
    bootstrap_is_anonymous = not bool(getattr(run_record, "owner_id", None)) if run_record else True
    
    omni_has_ran_scenarios = bool(omni and omni.has_ran_scenarios)
    omni_has_ran_contrasts = bool(show_omni_contrasts and omni and omni.has_ran_contrasts)

    feature_registry_entries = load_feature_registry()
    from wepppy.weppcloud.utils.feature_access_flask import feature_decision
    feature_actions = {entry.id: feature_decision(entry.id, wd=wd)
                       for entry in feature_registry_entries if entry.access_group}
    if management_wq:
        feature_actions["palouse-agriculture"] = feature_decision("palouse-agriculture", wd=wd)
    mod_visibility = {entry.id: False for entry in feature_registry_entries}
    mod_visibility.update(
        {
            'rap_ts': show_rap_ts,
            'openet_ts': show_openet_ts,
            'treatments': show_treatments,
            'ash': show_ash,
            'omni': show_omni,
            'omni_contrasts': show_omni_contrasts,
            'observed': show_observed,
            'weppwq': show_weppwq,
            'ag_fields': show_ag_fields,
            'debris_flow': show_debris_flow,
            'roads': show_roads,
            'geneva': show_geneva,
            'features_export': show_features_export,
            'dss_export': show_dss_export,
            'path_ce': show_path_ce,
            'rusle': show_rusle,
            'postfire_debris_flow': show_postfire_debris_flow,
        }
    )
    if single_input_uploads:
        for feature in EXCLUDED_FEATURES:
            mod_visibility[feature] = False
    header_mod_options = build_header_mod_options(
        active_mods=set(mods_list),
        user=current_user,
        is_wbt=rusle_backend_supported,
        include_all=bool(playwright_load_all),
        excluded_features=(EXCLUDED_FEATURES if single_input_uploads else frozenset())
        | ({"weppwq"} if management_wq else set()),
        feature_decisions=feature_actions,
    )
    maturity_definition_href = (
        url_for('usersum.view_markdown', category='weppcloud', filename='user-guide.md')
        + '#feature-maturity-labels'
    )
    feature_maturity_labels = {
        entry.id: feature_maturity_badge(entry)
        for entry in feature_registry_entries
    }
    run_config_spec = config_registry_by_id().get(config)
    run_config_maturity_label = _resolve_run_config_maturity_label(
        config,
        wd,
        runid,
        run_config_spec,
    )

    features_export_catalog_payload = {}
    features_export_bootstrap_payload = {}
    features_export_utm_epsg = None
    if show_features_export:
        features_export_utm_epsg = _resolve_features_export_utm_epsg(ron)
        features_export_catalog_payload = _build_features_export_catalog_payload(wd)
        features_export_bootstrap_payload = _build_features_export_bootstrap_payload(
            wd,
            ron,
            features_export_utm_epsg,
        )

    context = dict(
        user=current_user,
        site_prefix=site_prefix,
        playwright_load_all=playwright_load_all,
        topaz=topaz,
        soils=soils,
        ron=ron,
        landuse=landuse,
        climate=climate,
        wepp=wepp,
        wepp_bin_options=wepp_bin_options,
        forest_release=FOREST_RELEASE,
        available_forest_model=FOREST_MODEL if FOREST_RELEASE in enabled_binaries else None,
        tracing_binary=next((key for key in enabled_binaries if tracing_supported(key)), None),
        pollutant_editor=pollutant_editor,
        rhem=rhem,
        openet_ts=openet_ts,
        disturbed=disturbed,
        baer=baer,
        ash=ash,
        skid_trails=skid_trails,
        reveg=reveg,
        watershed=watershed,
        unitizer_nodb=unitizer,
        observed=observed,
        rangeland_cover=rangeland_cover,
        omni=omni,
        OmniScenario=OmniScenario,
        treatments=treatments,
        debris_flow=debris_flow,
        roads=roads,
        geneva=geneva,
        rusle=rusle,
        rusle_rap_year_options=rusle_rap_year_options,
        swat=swat,
        swat_print_prt_rows=swat_print_prt_rows,
        swat_print_prt_meta=swat_print_prt_meta,
        rq_job_ids=rq_job_ids,
        climate_job_id=climate_job_id,
        climate_job_unavailable=climate_job_unavailable,
        agriculture_treatments=landuse.agriculture_treatments() if management_wq else {},
        landuseoptions=landuseoptions,
        landcover_datasets=landcover_datasets,
        disabled_landcover_datasets=disabled_landcover_datasets,
        landuse_report_rows=landuse_report_context['report_rows'],
        landuse_dataset_options=landuse_report_context['dataset_options'],
        selected_landcover_dataset=selected_landcover_dataset,
        landuse_method_modes=landuse_method_modes,
        disabled_wepp_bin_options=disabled_wepp_bin_options,
        landuse_coverage_percentages=landuse_report_context['coverage_percentages'],
        landuse_management_mapping_options=(
            [{"Key": "palouse-agriculture", "Description": "Palouse Agriculture"}]
            if management_wq else landuse_management_mapping_options
        ),
        soildboptions=soildboptions,
        critical_shear_options=critical_shear_options,
        reveg_cover_transform_options=reveg_cover_transform_options,
        climate_catalog=climate_catalog,
        climate_default_catalog_id=climate_default_catalog_id,
        **_soil_editor_context(soils),
        precisions=wepppy.nodb.unitizer.precisions,
        run_id=runid,
        runid=runid,
        config=config,
        map_object_payload=map_object_payload,
        map_object_json=map_object_json,
        toc_task_emojis=TOC_TASK_EMOJI_MAP,
        pup_relpath=ctx.pup_relpath,
        VAPID_PUBLIC_KEY=VAPID_PUBLIC_KEY,
        show_rap_ts=show_rap_ts,
        show_openet_ts=show_openet_ts,
        openet_admin_enabled=feature_actions["openet_ts"].allowed,
        feature_actions=feature_actions,
        roads_upload_cap_mb=ROADS_UPLOAD_GEOJSON_MAX_BYTES // (1024 * 1024),
        roads_download_access=feature_decision("roads", wd=wd) if show_roads else None,
        show_treatments=show_treatments,
        show_ash=show_ash,
        show_omni=show_omni,
        show_omni_contrasts=show_omni_contrasts,
        show_observed=show_observed,
        wq_controls=wq_controls,
        wq_binaries=wq_binaries,
        wq_supported=wepp.wepp_bin in wq_binaries,
        show_ag_fields=show_ag_fields,
        show_debris_flow=show_debris_flow,
        allow_debris_flow=allow_debris_flow,
        show_roads=show_roads,
        show_geneva=show_geneva,
        show_features_export=show_features_export,
        show_dss_export=show_dss_export,
        show_path_ce=show_path_ce,
        show_rusle=show_rusle,
        show_postfire_debris_flow=show_postfire_debris_flow,
        rusle_backend_supported=rusle_backend_supported,
        maturity_definition_href=maturity_definition_href,
        feature_maturity_labels=feature_maturity_labels,
        run_config_maturity_label=run_config_maturity_label,
        run_config_maturity_href=maturity_definition_href,
        run_config_summary=run_config_summary,
        header_mod_options=header_mod_options,
        omni_user_defined_contrast_limit=int(getattr(omni_mod, "USER_DEFINED_CONTRAST_LIMIT", 200)),
        is_omni_child=is_omni_child,
        omni_has_ran_scenarios=omni_has_ran_scenarios,
        omni_has_ran_contrasts=omni_has_ran_contrasts,
        mod_visibility=mod_visibility,
        bootstrap_admin_disabled=bootstrap_admin_disabled,
        bootstrap_is_anonymous=bootstrap_is_anonymous,
        browse_watershed_hillslopes_parquet=browse_watershed_hillslopes_parquet,
        browse_watershed_channels_parquet=browse_watershed_channels_parquet,
        browse_landuse_parquet=browse_landuse_parquet,
        browse_soils_parquet=browse_soils_parquet,
        features_export_catalog_payload=features_export_catalog_payload,
        features_export_bootstrap_payload=features_export_bootstrap_payload,
        features_export_utm_epsg=features_export_utm_epsg,
        features_export_submit_url=f"/rq-engine/api/runs/{runid}/{config}/export/features",
        features_export_profile_resolve_url=(
            f"/rq-engine/api/runs/{runid}/{config}/export/features/profile/resolve"
        ),
        features_export_download_url_template=(
            f"{current_app.config.get('SITE_PREFIX', '').rstrip('/')}/runs/{runid}/{config}/download/__ARTIFACT_RELPATH__"
        ),
    )
    from wepppy.declarative.records import marker, read
    context["is_declarative"] = marker(wd) is not None
    context["declarative_build"] = read(wd, "provenance/build.json") if context["is_declarative"] else None
    return context

@run_0_bp.route('/runs/<string:runid>/<config>/')
@requires_cap(gate_reason="Complete verification to view this run.")
def runs0(runid, config):
    assert config is not None

    fork_status = None
    verify_roads = str(request.args.get('output_scope', '')).strip().lower() == 'roads'
    try:
        if verify_roads:
            authorize(runid, config, guard_output_scope=False)
        else:
            authorize(runid, config)

        fork_status = fork_page_status(runid, config)
        if not fork_status.show_project or (verify_roads and fork_status.message):
            return finish_fork_page(runid, config, fork_status)
        if verify_roads:
            authorize(runid, config)

        # A protected fork is opened for recovery and inspection.
        skip_migration_check = bool(fork_status.message) or _query_arg_is_true("skip_migration_check")
        playwright_load_all = _playwright_load_all_enabled()

        if not skip_migration_check and not playwright_load_all:
            wd = get_wd(runid)
            if _exists(wd):
                from wepppy.tools.migrations.runner import check_migrations_needed

                migration_status = check_migrations_needed(wd)
                gated_migrations = {
                    "nodb_version",
                    "watersheds",
                    "landuse_parquet",
                    "soils_parquet",
                }
                needs_migration = any(
                    entry.get("name") in gated_migrations and entry.get("would_apply")
                    for entry in migration_status.get("migrations", [])
                )
                if needs_migration:
                    # Redirect to migration page
                    response = redirect(url_for_run('run_0.migration_page', runid=runid, config=config))
                    return finish_fork_page(runid, config, fork_status, response)

        if fork_status.project_root is None:
            context = _build_runs0_context(runid, config, playwright_load_all)
        else:
            context = _build_runs0_context(runid, config, playwright_load_all, fork_status.project_root)
        if 'redirect' in context:
            response = redirect(context['redirect'])
        else:
            response = render_template(
                'runs0_pure.htm', fork_status=fork_status if fork_status.message else None, **context,
            )
        return finish_fork_page(runid, config, fork_status, response)
    except HTTPException as exc:
        if exc.code == 404 and fork_status is not None:
            response = finish_fork_page(runid, config, fork_status, exc)
            if response is not exc:
                return response
        raise
    except PreferenceResolutionError:
        response = preference_resolution_error_response(runid)
        return finish_fork_page(runid, config, fork_status, response) if fork_status is not None else response
    except LocaleAuthorityInvalidError as exc:
        response = _render_run_authority_error_page(
            runid,
            config,
            status=409,
            code="locale_authority_invalid",
            details=str(exc),
        )
        return finish_fork_page(runid, config, fork_status, response) if fork_status is not None else response
    except CapabilityAuthorityInvalidError as exc:
        response = _render_run_authority_error_page(
            runid,
            config,
            status=409,
            code="capability_authority_invalid",
            details=str(exc),
        )
        return finish_fork_page(runid, config, fork_status, response) if fork_status is not None else response
    except BuilderRegistryUnavailableError as exc:
        response = _render_run_authority_error_page(
            runid,
            config,
            status=503,
            code="builder_registry_error",
            details=str(exc),
        )
        response.headers["Retry-After"] = "5"
        return finish_fork_page(runid, config, fork_status, response) if fork_status is not None else response
    except Exception as exc:
        stacktrace = render_current_exception(source_profile=current_profile(WEB))
        # Reuse exception_factory for logging + run exception log side effects.
        exception_factory(msg=exc, stacktrace=stacktrace, runid=runid, details=stacktrace)
        response = _render_run_internal_error_page(runid, config, stacktrace)
        return finish_fork_page(runid, config, fork_status, response) if fork_status is not None else response


# Fork status must run before the destination directory is resolved.
runs0._loads_run_context = True


@run_0_bp.route('/runs/<string:runid>/<config>/migrate')
@authorize_and_handle_with_exception_factory
def migration_page(runid, config):
    """Display migration status page for a run that needs migrations."""
    from wepppy.tools.migrations.runner import check_migrations_needed
    from wepppy.weppcloud.app import get_run_owners
    
    wd = get_wd(runid)
    if not _exists(wd):
        abort(404)
    
    ron = Ron.getInstance(wd)
    migration_status = check_migrations_needed(wd)
    if not migration_status.get("needs_migration"):
        return redirect(url_for_run('run_0.runs0', runid=runid, config=config))
    
    # Check if user can migrate (owner or admin)
    is_owner = False
    is_admin = False
    try:
        owners = get_run_owners(runid)
        is_owner = current_user in owners if owners else False
        is_admin = current_user.has_role('Admin') if hasattr(current_user, 'has_role') else False
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:857", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        is_owner = False
    
    can_migrate = is_owner or is_admin
    is_readonly = ron.readonly
    
    context = {
        'runid': runid,
        'config': config,
        'ron': ron,
        'migration_status': migration_status,
        'can_migrate': can_migrate,
        'is_readonly': is_readonly,
        'is_owner': is_owner,
        'is_admin': is_admin,
        'user': current_user,
        'url_for_run': url_for_run,
    }
    return render_template('run_0/rq-migration-status.htm', **context)


@run_0_bp.route('/runs/<string:runid>/<config>/view/mod/<string:mod_name>')
@authorize_and_handle_with_exception_factory
def view_mod_section(runid, config, mod_name):
    mod_info = MOD_UI_DEFINITIONS.get(mod_name)
    if not mod_info:
        return error_factory('Unknown module')
    if not _feature_role_enabled(mod_name, playwright_load_all=False):
        return error_factory(_feature_role_restriction_message(mod_name))

    context = _build_runs0_context(runid, config, playwright_load_all=False)
    if 'redirect' in context:
        return redirect(context['redirect'])

    if not context['mod_visibility'].get(mod_name):
        return error_factory('Module is not enabled for this run')

    section_inner = render_template(mod_info['template'], **context)
    section_html = render_template(
        'run_0/mod_section_wrapper.htm',
        section_id=mod_info['section_id'],
        section_class=mod_info.get('section_class', 'wc-stack'),
        section_html=section_inner,
    )
    return success_factory({
        'mod': mod_name,
        'section_id': mod_info['section_id'],
        'html': section_html,
    })

@run_0_bp.route('/create', strict_slashes=False)
@login_required
@handle_with_exception_factory
def create_index():
    try:
        rq_engine_token = _issue_rq_engine_token()
    except auth_tokens.JWTConfigurationError as exc:
        current_app.logger.exception("Failed to issue rq-engine token for create index")
        return exception_factory(f"JWT configuration error: {exc}")
    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/weppcloud/routes/run_0/run_0_bp.py:914", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        return exception_factory()

    cap_base_url = None
    cap_asset_base_url = None
    cap_site_key = None
    if current_user.is_anonymous:
        cap_base_url = (current_app.config.get("CAP_BASE_URL") or os.getenv("CAP_BASE_URL", "/cap")).rstrip("/")
        cap_asset_base_url = (
            current_app.config.get("CAP_ASSET_BASE_URL")
            or os.getenv("CAP_ASSET_BASE_URL", f"{cap_base_url}/assets")
        ).rstrip("/")
        cap_site_key = current_app.config.get("CAP_SITE_KEY") or os.getenv("CAP_SITE_KEY", "")

    return render_template(
        "run_0/create_index.htm",
        configs=sorted(get_configs()),
        cap_base_url=cap_base_url,
        cap_asset_base_url=cap_asset_base_url,
        cap_site_key=cap_site_key,
        rq_engine_token=rq_engine_token,
    )

def create_run_dir(current_user):
    wd = None
    dir_created = False
    while not dir_created:
        email = getattr(current_user, "email", "")
        runid = generate_runid(email)

        wd = get_wd(runid)
        with catalog_lifecycle_guard(wd, allow_missing=True):
            if _exists(wd):
                continue

            os.makedirs(wd)
            invalidate_catalog_incarnation(wd)
            dir_created = True

    return runid, wd


def _issue_rq_engine_token() -> str:
    # Creation ownership and user preferences bind to the canonical positive
    # database User ID, not Flask-Security's fs_uniquifier session identity.
    subject = getattr(current_user, "id", None)
    if type(subject) is not int or subject <= 0:
        raise RuntimeError(
            "Unable to resolve a positive numeric user subject for rq-engine token"
        )

    roles = [
        str(getattr(role, "name", role)).strip()
        for role in (getattr(current_user, "roles", None) or [])
        if str(getattr(role, "name", role)).strip()
    ]

    token_payload = auth_tokens.issue_token(
        str(subject),
        scopes=["rq:enqueue"],
        audience="rq-engine",
        extra_claims={
            "roles": roles,
            "token_class": "user",
            "email": getattr(current_user, "email", None),
            "jti": uuid.uuid4().hex,
        },
    )
    token = token_payload.get("token")
    if not token:
        raise RuntimeError("Failed to issue rq-engine token")
    return token


def _soil_editor_context(soils: Soils) -> dict:
    """Omit an ineligible editor and reserve None for a profile needing correction."""
    from wepppy.eu.soils.esdac.subsoil import InvalidSubsoilProfile
    from wepppy.nodb.core import SoilsMode

    modes = soil_capability_modes(soils)
    context: dict[str, object] = {"soil_capability_modes": modes}
    if (modes is None or SoilsMode.Gridded in modes) and soils.uses_esdac(SoilsMode.Gridded):
        try:
            context["esdac_subsoil"] = soils.esdac_subsoil_defaults
        except InvalidSubsoilProfile:
            logging.getLogger(__name__).warning(
                "Invalid saved ESDAC subsoil profile for run %s. Showing empty editor fields.", soils.runid,
            )
            context["esdac_subsoil"] = None
    return context


def _render_run_not_found_page() -> Response:
    view_args = getattr(request, "view_args", {}) or {}
    runid = view_args.get("runid") or request.args.get("runid") or ""
    config = view_args.get("config") or request.args.get("config") or ""
    context = {
        "runid": runid,
        "config": config,
        "diff_runid": "",
        "project_href": "",
        "breadcrumbs_html": "",
        "error_message": "This run either doesn't exist or you don't have access to it.",
        "page_title": "Run Not Found",
    }
    return make_response(render_template("browse/not_found.htm", **context), 404)


def _render_run_internal_error_page(runid: str, config: str, stacktrace: str) -> Response:
    context = {
        "runid": runid,
        "config": config,
        "stacktrace": stacktrace,
    }
    return make_response(render_template("errors/run_0_internal_error.htm", **context), 500)


def _render_run_authority_error_page(
    runid: str,
    config: str,
    *,
    status: int,
    code: str,
    details: str,
) -> Response:
    error_id = uuid.uuid4().hex
    escaped_runid = escape(runid)
    escaped_config = escape(config)
    escaped_code = escape(code)
    escaped_details = escape(safe_text(details, source_profile=current_profile(WEB)))
    escaped_error_id = escape(error_id)
    body = f"""<!doctype html>
<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"robots\"
content=\"noindex,nofollow,noarchive\"><title>{status} - Run authority error</title></head>
<body><main><h1>{status} - Run authority error</h1>
<p>Run <code>{escaped_runid}</code> (config <code>{escaped_config}</code>) could not load.</p>
<p>Error code: <code>{escaped_code}</code></p>
<p>Error ID: <code>{escaped_error_id}</code></p>
<h2>Diagnostic details</h2><pre>{escaped_details}</pre></main></body></html>"""
    return make_response(body, status)


@run_0_bp.app_errorhandler(403)
def _runs0_forbidden(error):  # pragma: no cover - flask error hook
    return _render_run_not_found_page()


@run_0_bp.app_errorhandler(404)
def _runs0_not_found(error):  # pragma: no cover - flask error hook
    return _render_run_not_found_page()
