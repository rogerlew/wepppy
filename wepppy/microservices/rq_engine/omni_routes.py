from __future__ import annotations

import copy
from contextlib import nullcontext
from dataclasses import dataclass
import json
import logging
import os
import shutil
from pathlib import Path
from typing import Any
from uuid import uuid4
from types import SimpleNamespace

import redis
from .payloads import request_form, PayloadRoute
from wepppy.request_payload import RequestPayloadError

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from rq import Queue
from starlette.datastructures import FormData, UploadFile
from starlette.concurrency import run_in_threadpool
from werkzeug.utils import secure_filename

from wepppy.nodb.single_input_policy import single_input_uploads_enabled
from wepppy.nodb.base import NoDbAlreadyLockedError
from wepppy.nodb.core import Ron
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.mods.omni import Omni, OmniScenario
from wepppy.nodb.mods.omni.omni_contrast_build_service import OmniContrastBuildService
from wepppy.nodb.mods.omni.omni_sbs_freshness import child_source
from wepppy.nodb.core import Watershed
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.runtime_paths.errors import NoDirError
from wepppy.runtime_paths.fs import resolve as _nodir_resolve
from wepppy.rq.omni_rq import (
    _compile_hillslope_summaries_rq,
    _finalize_omni_scenarios_rq,
    _finalize_omni_contrasts_rq,
    delete_omni_contrasts_rq,
    run_omni_scenario_rq,
    run_omni_contrasts_rq,
    run_omni_contrast_rq,
    run_omni_scenarios_rq,
)
from wepppy.rq.submission_recovery import RqSubmissionConflict, enqueue_tracked_rq_job
from wepppy.rq.wepp_rq_stage_helpers import recover_mixed_nodir_roots as _recover_mixed_nodir_roots
from wepppy.weppcloud.utils.helpers import get_wd
from wepppy.microservices.upload_boundary import RasterUploadIdentity
from wepppy.microservices.vector_upload_normalization import (
    PreparedVectorUpload,
    RetentionActor,
    VectorUploadError,
    prepare_vector_upload,
    validate_feature_collection_geometries,
)
from wepppy.rq.auth_actor import current_auth_actor

from .feature_access import require_feature_access
from .auth import AuthError, authorize_run_access, require_jwt
from .openapi import agent_route_responses, rq_operation_id
from .payloads import parse_request_payload
from .responses import error_response, error_response_with_traceback
from .upload_helpers import (
    UploadError,
    assert_validated_raster_identity,
    prevalidate_raster_upload_file,
    resolve_run_owned_raster_path,
    save_upload_file,
    validate_raster_upload,
)
from .webhooks import reject_unsupported as reject_unsupported_webhook, reject_unsupported_payload

logger = logging.getLogger(__name__)

router = APIRouter(route_class=PayloadRoute)

RQ_TIMEOUT = int(os.getenv("RQ_ENGINE_RQ_TIMEOUT", "216000"))
RQ_ENQUEUE_SCOPES = ["rq:enqueue"]
SBS_ALLOWED_EXTENSIONS = ("tif", "tiff", "img")
SBS_MAX_BYTES = 100 * 1024 * 1024
GEOJSON_ALLOWED_EXTENSIONS = ("geojson", "json", "zip", "parquet", "geoparquet")
GEOJSON_MAX_BYTES = 100 * 1024 * 1024
CONTRAST_SELECTION_MODE_DEFAULT = "cumulative"
SCENARIO_FILTER_MIN_SLOPE_FIELD = "filter_hill_min_slope_pct"
SCENARIO_FILTER_MAX_SLOPE_FIELD = "filter_hill_max_slope_pct"
SCENARIO_FILTER_BURN_FIELD = "filter_burn_severities"


def _maybe_nodir_error_response(exc: Exception):
    if isinstance(exc, NoDirError):
        return error_response(exc.message, status_code=exc.http_status, code=exc.code)
    return None


def recover_mixed_nodir_roots(_wd: str, *, roots: tuple[str, ...]) -> tuple[str, ...]:
    return _recover_mixed_nodir_roots(_wd, roots=roots)


def nodir_resolve(_wd: str, _root: str, *, view: str = "effective") -> None:
    return _nodir_resolve(_wd, _root, view=view)


def _require_directory_root(wd: str, root: str) -> None:
    resolved = nodir_resolve(wd, root, view="effective")
    if resolved is not None and getattr(resolved, "form", "dir") != "dir":
        raise NoDirError(
            http_status=409,
            code="NODIR_ARCHIVE_ACTIVE",
            message=f"{root} root is archive-backed; directory root required",
        )


def _is_base_project_context(runid: str, config: str) -> bool:
    runid_leaf = runid.split(";;")[-1].strip().lower() if runid else ""
    config_token = str(config).strip().lower() if config is not None else ""
    return runid_leaf == "_base" or config_token == "_base"


def _coerce_omni_scenario_list(payload: dict[str, Any], raw_json: Any) -> list[dict[str, Any]] | None:
    if isinstance(raw_json, list):
        return raw_json

    scenarios_raw = payload.get("scenarios")
    if scenarios_raw is None:
        return None

    if isinstance(scenarios_raw, list):
        if len(scenarios_raw) == 1 and isinstance(scenarios_raw[0], str):
            scenarios_raw = scenarios_raw[0]
        else:
            return scenarios_raw  # type: ignore[return-value]

    if isinstance(scenarios_raw, dict):
        return [scenarios_raw]

    if isinstance(scenarios_raw, str):
        try:
            parsed = json.loads(scenarios_raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Scenarios data must be valid JSON") from exc
        if not isinstance(parsed, list):
            raise ValueError("Scenarios data must be a list")
        return parsed

    raise ValueError("Scenarios data must be a list")


def _coerce_contrast_pairs(payload: dict[str, Any], raw_json: Any) -> list[dict[str, str]] | None:
    raw_pairs: Any = None
    if isinstance(raw_json, dict):
        raw_pairs = raw_json.get("contrast_pairs") or raw_json.get("omni_contrast_pairs")
    if raw_pairs is None:
        raw_pairs = payload.get("omni_contrast_pairs") or payload.get("contrast_pairs")
    if raw_pairs is None:
        return None

    if isinstance(raw_pairs, str):
        try:
            parsed = json.loads(raw_pairs)
        except json.JSONDecodeError as exc:
            raise ValueError("contrast_pairs must be valid JSON") from exc
    else:
        parsed = raw_pairs

    if isinstance(parsed, dict):
        parsed_list = [parsed]
    elif isinstance(parsed, list):
        parsed_list = parsed
    else:
        raise ValueError("contrast_pairs must be a list")

    normalized: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for idx, entry in enumerate(parsed_list, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"contrast_pairs[{idx}] must be an object")
        control_raw = entry.get("control_scenario")
        contrast_raw = entry.get("contrast_scenario")
        if control_raw in (None, "") or contrast_raw in (None, ""):
            raise ValueError("contrast_pairs entries require control_scenario and contrast_scenario")
        control = str(control_raw).strip()
        contrast = str(contrast_raw).strip()
        if not control or not contrast:
            raise ValueError("contrast_pairs entries require control_scenario and contrast_scenario")
        key = (control, contrast)
        if key in seen:
            continue
        normalized.append({"control_scenario": control, "contrast_scenario": contrast})
        seen.add(key)

    return normalized or None


def _extract_upload(form: FormData, key: str) -> UploadFile | None:
    if len(form.getlist(key)) > 1:
        raise RequestPayloadError()
    upload = form.get(key)
    if isinstance(upload, UploadFile):
        return upload
    return None


def _upload_status(exc: UploadError | ValueError) -> int:
    if isinstance(exc, UploadError):
        return int(getattr(exc, "status_code", 400))
    return 400


def _retention_actor() -> RetentionActor:
    actor = current_auth_actor() or {}
    token_class = str(actor.get("token_class") or "").strip().lower()
    if token_class in {"user", "session"}:
        try:
            user_id = int(actor.get("user_id"))
        except (TypeError, ValueError):
            user_id = 0
        if user_id > 0:
            return RetentionActor("human", user_id)
    if token_class in {"service", "mcp"}:
        subject = str(actor.get("sub") or "").strip()
        if subject:
            return RetentionActor(token_class, subject)
    return RetentionActor("unattributed", None)


def _run_evidence_roots(wd: str) -> tuple[Path, ...]:
    root = Path(wd)
    return (
        root / "roads" / "vector_upload_attempts",
        root / "ag_fields" / "vector_upload_attempts",
        root / "_pups" / "omni" / "contrasts" / "vector_upload_attempts",
        root / "archives" / "private",
    )


def _normalize_contrast_selection_mode(value: Any) -> str:
    if value is None:
        return CONTRAST_SELECTION_MODE_DEFAULT
    token = str(value).strip().lower()
    if not token:
        return CONTRAST_SELECTION_MODE_DEFAULT
    aliases = {
        "objective": "cumulative",
        "objective_parameter": "cumulative",
        "cumulative_objective": "cumulative",
        "cumulative_obj_param": "cumulative",
        "stream_order_pruning": "stream_order",
        "stream-order-pruning": "stream_order",
        "user-defined-hillslope-groups": "user_defined_hillslope_groups",
        "user-defined-hillslope-group": "user_defined_hillslope_groups",
    }
    return aliases.get(token, token)


def _coerce_optional_float(value: Any, field_name: str) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a number") from exc


def _coerce_optional_int(value: Any, field_name: str) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer") from exc


def _coerce_optional_slope_percent(value: Any, field_name: str) -> int | None:
    if value is None or value == "":
        return None

    raw_token = None
    if isinstance(value, str):
        raw_token = value.strip()
        if not raw_token:
            return None
        raw_token = raw_token.replace("%", "")
        numeric_source: Any = raw_token
    else:
        numeric_source = value

    try:
        parsed = float(numeric_source)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer percentage") from exc

    if parsed < 0:
        raise ValueError(f"{field_name} must be >= 0")

    # Backward-compatible legacy support: historical clients sent fractional
    # slopes (0..1). Promote those to integer percentages.
    if parsed <= 1.0:
        if isinstance(value, float):
            parsed = parsed * 100.0
        elif raw_token is not None and "." in raw_token:
            parsed = parsed * 100.0

    if int(parsed) != parsed:
        raise ValueError(f"{field_name} must be an integer percentage")

    return int(parsed)


def _coerce_optional_int_list(value: Any, field_name: str) -> list[int] | None:
    if value is None or value == "":
        return None
    raw_values: list[Any]
    if isinstance(value, str):
        raw_values = [item.strip() for item in value.split(",") if item.strip()]
    elif isinstance(value, (list, tuple, set)):
        raw_values = list(value)
    else:
        raw_values = [value]

    parsed: list[int] = []
    for item in raw_values:
        if item is None or item == "":
            continue
        try:
            parsed.append(int(item))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{field_name} entries must be integers") from exc
    return parsed or None


def _coerce_optional_bool(value: Any, field_name: str) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        token = value.strip().lower()
        if token in {"1", "true", "yes", "on"}:
            return True
        if token in {"0", "false", "no", "off"}:
            return False
    raise ValueError(f"{field_name} must be a boolean")


def _preflight_omni_roots(wd: str) -> None:
    recovered_roots = recover_mixed_nodir_roots(
        wd,
        roots=("climate", "watershed", "landuse", "soils"),
    )
    if recovered_roots:
        logger.warning(
            "Recovered mixed NoDir roots before omni preflight for wd=%s: %s",
            wd,
            ", ".join(recovered_roots),
        )

    _require_directory_root(wd, "climate")
    _require_directory_root(wd, "watershed")
    _require_directory_root(wd, "landuse")
    _require_directory_root(wd, "soils")


@dataclass
class _SavedSbsInput:
    source: Path
    identity: RasterUploadIdentity
    staged: Path


def _contained_omni_path(path: Path, root: Path, wd: str) -> Path:
    """Check existing and not-yet-created paths before reading or publishing."""
    trusted = Path(wd).resolve(strict=True)
    try:
        root.resolve().relative_to(trusted)
        path.resolve().relative_to(root.resolve())
        relative = path.absolute().relative_to(Path(wd).absolute())
    except ValueError as exc:
        raise UploadError("Stored raster is outside the trusted run root.") from exc
    current = Path(wd)
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise UploadError("Stored raster path must not contain symlinks.")
    return path


def _saved_sbs_staging_path(wd: str, saved_path: str) -> Path:
    # Forks can retain an old absolute prefix. Only a server-owned saved
    # definition reaches this helper; rebase its staging suffix locally.
    marker = "/omni/_limbo/"
    prefix, separator, suffix = saved_path.rpartition(marker)
    parts = suffix.split("/")
    if not separator or not prefix or len(parts) != 2 or any(
        part in ("", ".", "..") or "\\" in part for part in parts
    ):
        raise UploadError("Saved SBS map has an invalid staging path; upload it again.")
    root = Path(wd) / "omni" / "_limbo"
    return _contained_omni_path(root.joinpath(*parts), root, wd)


def _restore_saved_sbs(receipt: _SavedSbsInput, wd: str) -> Path:
    if receipt.source == receipt.staged:
        return receipt.staged
    _contained_omni_path(receipt.staged, Path(wd) / "omni/_limbo", wd)
    assert_validated_raster_identity(receipt.source, receipt.identity)
    def _validate_copy(candidate: Path) -> None:
        identity = validate_raster_upload(candidate)
        if identity.sha256 != receipt.identity.sha256:
            raise UploadError("Saved SBS map changed while restoring it; retry the submission.")
        assert_validated_raster_identity(receipt.source, receipt.identity)

    with receipt.source.open("rb") as stream:
        restored = save_upload_file(
            UploadFile(stream, filename=receipt.staged.name),
            allowed_extensions=SBS_ALLOWED_EXTENSIONS,
            dest_dir=receipt.staged.parent,
            filename_transform=lambda _name: receipt.staged.name,
            max_bytes=SBS_MAX_BYTES,
            overwrite=False,
            post_save=_validate_copy,
            isolated_post_save=True,
        )
    assert_validated_raster_identity(receipt.source, receipt.identity)
    restored_identity = validate_raster_upload(restored)
    if restored_identity.sha256 != receipt.identity.sha256:
        raise UploadError("Saved SBS map changed while restoring it; retry the submission.")
    receipt.source = restored
    receipt.identity = restored_identity
    return restored


def _prepare_omni_scenarios(
    payload: dict[str, Any],
    raw_json: Any,
    form: FormData,
    *,
    runid: str,
    config: str,
    wd: str,
    reuse_receipts: dict[int, _SavedSbsInput] | None = None,
) -> list[tuple[OmniScenario, dict[str, Any]]]:
    scenarios_payload = _coerce_omni_scenario_list(payload, raw_json)
    if scenarios_payload is None:
        raise ValueError("Missing scenarios data")
    if not isinstance(scenarios_payload, list):
        raise ValueError("Scenarios data must be a list")

    limbo_dir = Path(wd) / "omni" / "_limbo"

    parsed_inputs: list[tuple[OmniScenario, dict[str, Any]]] = []
    for idx, scenario in enumerate(scenarios_payload):
        if not isinstance(scenario, dict):
            raise ValueError(f"Scenario {idx} must be an object")

        scenario_type = scenario.get("type")
        if not scenario_type:
            raise ValueError(f"Scenario {idx} is missing type")

        scenario_enum = OmniScenario.parse(scenario_type)
        scenario_params: dict[str, Any] = dict(scenario)
        scenario_params["type"] = scenario_type

        if str(scenario_enum) in {"mulch", "thinning", "prescribed_fire"}:
            min_slope = _coerce_optional_slope_percent(
                scenario_params.get(SCENARIO_FILTER_MIN_SLOPE_FIELD),
                SCENARIO_FILTER_MIN_SLOPE_FIELD,
            )
            max_slope = _coerce_optional_slope_percent(
                scenario_params.get(SCENARIO_FILTER_MAX_SLOPE_FIELD),
                SCENARIO_FILTER_MAX_SLOPE_FIELD,
            )
            if min_slope is not None and max_slope is not None and min_slope > max_slope:
                raise ValueError(
                    f"{SCENARIO_FILTER_MIN_SLOPE_FIELD} must be <= {SCENARIO_FILTER_MAX_SLOPE_FIELD}"
                )

            burn_severities = _coerce_optional_int_list(
                scenario_params.get(SCENARIO_FILTER_BURN_FIELD),
                SCENARIO_FILTER_BURN_FIELD,
            )
            if burn_severities is not None:
                invalid_burns = sorted({value for value in burn_severities if value not in {0, 1, 2, 3}})
                if invalid_burns:
                    raise ValueError(
                        f"{SCENARIO_FILTER_BURN_FIELD} entries must be integers in 0-3; got {invalid_burns}"
                    )
                burn_severities = sorted(set(burn_severities))

            if min_slope is not None:
                scenario_params[SCENARIO_FILTER_MIN_SLOPE_FIELD] = min_slope
            else:
                scenario_params.pop(SCENARIO_FILTER_MIN_SLOPE_FIELD, None)

            if max_slope is not None:
                scenario_params[SCENARIO_FILTER_MAX_SLOPE_FIELD] = max_slope
            else:
                scenario_params.pop(SCENARIO_FILTER_MAX_SLOPE_FIELD, None)

            if burn_severities:
                scenario_params[SCENARIO_FILTER_BURN_FIELD] = burn_severities
            else:
                scenario_params.pop(SCENARIO_FILTER_BURN_FIELD, None)
        else:
            scenario_params.pop(SCENARIO_FILTER_MIN_SLOPE_FIELD, None)
            scenario_params.pop(SCENARIO_FILTER_MAX_SLOPE_FIELD, None)
            scenario_params.pop(SCENARIO_FILTER_BURN_FIELD, None)

        if scenario_enum == OmniScenario.SBSmap:
            _contained_omni_path(limbo_dir, limbo_dir, wd)
            file_key = f"scenarios[{idx}][sbs_file]"
            upload = _extract_upload(form, file_key)
            if upload and upload.filename:
                try:
                    upload_path = save_upload_file(
                        upload,
                        allowed_extensions=SBS_ALLOWED_EXTENSIONS,
                        dest_dir=limbo_dir / uuid4().hex,
                        max_bytes=SBS_MAX_BYTES,
                        overwrite=True,
                        post_save=validate_raster_upload,
                        isolated_post_save=True,
                    )
                except UploadError as exc:
                    raise UploadError(
                        f"Invalid SBS file for scenario {idx}: {exc}",
                        status_code=exc.status_code,
                    ) from exc
                scenario_params["sbs_file_path"] = str(upload_path)
                if reuse_receipts is not None:
                    reuse_receipts[idx] = _SavedSbsInput(
                        upload_path, validate_raster_upload(upload_path), upload_path
                    )
            elif scenario_params.get("sbs_file_path"):
                receipt = (reuse_receipts or {}).get(idx)
                if receipt is None:
                    raise ValueError(
                        f"Scenario {idx} requires a new SBS upload; stored raster was not validated."
                    )
                upload_path = _restore_saved_sbs(receipt, wd)
                scenario_params["sbs_file_path"] = str(upload_path)
            else:
                raise ValueError(f"Missing SBS file for scenario {idx}")

            scenario_params.pop("sbs_file", None)

        parsed_inputs.append((scenario_enum, scenario_params))

    return parsed_inputs


def _prevalidate_omni_sbs_inputs(
    payload: dict[str, Any], raw_json: Any, form: FormData, *, wd: str,
    saved_scenarios: list[dict[str, Any]] | tuple = (),
) -> dict[int, _SavedSbsInput]:
    """Validate every new or associated SBS input before publishing any upload."""
    scenarios = _coerce_omni_scenario_list(payload, raw_json)
    if not isinstance(scenarios, list):
        return {}
    receipts: dict[int, _SavedSbsInput] = {}
    saved_sbs = [item for item in saved_scenarios
                 if item.get("type") in ("sbs_map", 8) and item.get("sbs_file_path")]
    for idx, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict) or not scenario.get("type"):
            continue
        if OmniScenario.parse(scenario["type"]) != OmniScenario.SBSmap:
            continue
        key = f"scenarios[{idx}][sbs_file]"
        upload = _extract_upload(form, key)
        if upload is not None and upload.filename:
            prevalidate_raster_upload_file(
                upload, allowed_extensions=SBS_ALLOWED_EXTENSIONS, max_bytes=SBS_MAX_BYTES,
            )
            continue
        claimed = scenario.get("sbs_file_path")
        if not claimed:
            raise ValueError(f"Missing SBS file for scenario {idx}; upload a map.")
        matches = [item for item in saved_sbs if item["sbs_file_path"] == claimed]
        if len(matches) != 1:
            raise ValueError(f"Scenario {idx} saved SBS association is missing or ambiguous; reload or upload a map.")
        saved = matches[0]
        staged = _saved_sbs_staging_path(wd, saved["sbs_file_path"])
        source = staged
        # Only absence permits child recovery. Invalid/present sources fail.
        if not staged.exists():
            owner = SimpleNamespace(wd=wd)
            source = child_source(owner, saved)
            if any(item["sbs_file_path"] != claimed and child_source(owner, item) == source
                   for item in saved_sbs):
                raise ValueError(f"Scenario {idx} saved SBS child is ambiguous; upload a replacement map.")
            root = source.parent
            _contained_omni_path(source, root, wd)
            if not source.exists():
                raise ValueError(f"Scenario {idx} saved SBS map is missing; upload a replacement map.")
        else:
            root = Path(wd) / "omni/_limbo"
        source = resolve_run_owned_raster_path(source, root, trusted_run_root=Path(wd))
        identity = validate_raster_upload(source)
        if identity.size > SBS_MAX_BYTES:
            raise UploadError("Saved SBS map exceeds 100 MB; upload a smaller map.", status_code=413)
        receipts[idx] = _SavedSbsInput(source, identity, staged)
    return receipts


def _prepare_omni_contrasts(
    payload: dict[str, Any],
    raw_json: Any,
    form: FormData,
    *,
    runid: str,
    config: str,
    wd: str,
    prepared_uploads: list[tuple[PreparedVectorUpload, Path]] | None = None,
) -> dict[str, Any]:
    selection_mode = _normalize_contrast_selection_mode(payload.get("omni_contrast_selection_mode"))
    contrast_pairs = _coerce_contrast_pairs(payload, raw_json)
    control_scenario = payload.get("omni_control_scenario")
    contrast_scenario = payload.get("omni_contrast_scenario")
    hillslope_groups = payload.get("omni_contrast_hillslope_groups")

    if selection_mode == "cumulative":
        if not control_scenario:
            raise ValueError("Missing control scenario")
        if not contrast_scenario:
            raise ValueError("Missing contrast scenario")
    if selection_mode == "user_defined_areas":
        if not contrast_pairs:
            raise ValueError("contrast_pairs is required for user-defined contrasts")
    if selection_mode == "user_defined_hillslope_groups":
        if not contrast_pairs:
            raise ValueError("contrast_pairs is required for user-defined hillslope groups")
        if hillslope_groups is None:
            raise ValueError(
                "omni_contrast_hillslope_groups is required for user-defined hillslope groups"
            )
        if isinstance(hillslope_groups, str) and not hillslope_groups.strip():
            raise ValueError(
                "omni_contrast_hillslope_groups is required for user-defined hillslope groups"
            )
        if isinstance(hillslope_groups, (list, tuple)) and not hillslope_groups:
            raise ValueError(
                "omni_contrast_hillslope_groups is required for user-defined hillslope groups"
            )
    if selection_mode == "stream_order":
        if not contrast_pairs:
            raise ValueError("contrast_pairs is required for stream-order contrasts")
        watershed = Watershed.getInstance(wd)
        if not watershed.delineation_backend_is_wbt:
            raise ValueError("Stream-order pruning requires the WBT delineation backend.")

    objective_parameter = payload.get("omni_contrast_objective_parameter")
    threshold_fraction = None
    hillslope_limit = None
    hill_min_slope = None
    hill_max_slope = None
    burn_severities = None
    topaz_ids = None
    order_reduction_passes = None

    if selection_mode == "cumulative":
        if not objective_parameter:
            objective_parameter = "Runoff_mm"
        threshold_fraction = _coerce_optional_float(
            payload.get("omni_contrast_cumulative_obj_param_threshold_fraction"),
            "omni_contrast_cumulative_obj_param_threshold_fraction",
        )
        hillslope_limit = _coerce_optional_int(
            payload.get("omni_contrast_hillslope_limit"),
            "omni_contrast_hillslope_limit",
        )
        hill_min_slope = _coerce_optional_slope_percent(
            payload.get("omni_contrast_hill_min_slope"),
            "omni_contrast_hill_min_slope",
        )
        hill_max_slope = _coerce_optional_slope_percent(
            payload.get("omni_contrast_hill_max_slope"),
            "omni_contrast_hill_max_slope",
        )
        burn_severities = _coerce_optional_int_list(
            payload.get("omni_contrast_select_burn_severities"),
            "omni_contrast_select_burn_severities",
        )
        topaz_ids = _coerce_optional_int_list(
            payload.get("omni_contrast_select_topaz_ids"),
            "omni_contrast_select_topaz_ids",
        )
    elif selection_mode == "stream_order":
        order_reduction_passes = _coerce_optional_int(
            payload.get("order_reduction_passes"),
            "order_reduction_passes",
        )
        if order_reduction_passes is None or order_reduction_passes == 0:
            order_reduction_passes = 1
        if order_reduction_passes < 0:
            raise ValueError("order_reduction_passes must be >= 1")

    geojson_name_key = payload.get("omni_contrast_geojson_name_key")
    geojson_path = payload.get("omni_contrast_geojson_path")
    prepared: PreparedVectorUpload | None = None
    upload = _extract_upload(form, "omni_contrast_geojson")
    if upload and upload.filename:
        contrasts_root = Path(wd) / "_pups" / "omni" / "contrasts"
        contrasts_root.mkdir(parents=True, exist_ok=True)
        attempt_root = contrasts_root / "vector_upload_attempts"
        accepted_dir = contrasts_root / "_uploads" / uuid4().hex
        accepted_name = f"{Path(secure_filename(upload.filename)).stem}.geojson"
        accepted_path = accepted_dir / accepted_name

        def validate_candidate(path: Path, candidate: dict[str, object]) -> dict[str, object]:
            result = validate_feature_collection_geometries(
                candidate,
                ("Polygon", "MultiPolygon"),
            )
            OmniContrastBuildService.prevalidate_user_defined_geojson(str(path))
            return result

        prepared = prepare_vector_upload(
            raw_filename=upload.filename,
            stream=upload.file,
            endpoint_max_bytes=GEOJSON_MAX_BYTES,
            attempt_root=attempt_root,
            evidence_roots=_run_evidence_roots(wd),
            filesystem_root=Path(wd),
            project_key=f"run:{runid}",
            workflow="omni_contrasts",
            project_identity=runid,
            actor=_retention_actor(),
            validator=validate_candidate,
        )
        if prepared_uploads is None:
            prepared.reject("workflow_integration_missing")
            raise RuntimeError("Omni upload preparation requires a publication owner.")
        prepared_uploads.append((prepared, accepted_path))
        geojson_path = str(prepared.candidate_path)
    if selection_mode == "user_defined_areas" and not geojson_path:
        raise ValueError("GeoJSON upload or path is required for user-defined contrasts.")

    output_options: dict[str, Any] = {}
    try:
        for key in (
            "omni_contrast_output_chan_out",
            "omni_contrast_output_tcr_out",
            "omni_contrast_output_chnwb",
            "omni_contrast_output_soil_pw0",
            "omni_contrast_output_plot_pw0",
            "omni_contrast_output_ebe_pw0",
        ):
            if key in payload:
                output_options[key] = _coerce_optional_bool(payload.get(key), key)
    except (TypeError, ValueError):
        if prepared is not None:
            prepared.reject("invalid_contrast_output_option")
        raise

    return {
        "omni_contrast_selection_mode": selection_mode,
        "omni_control_scenario": control_scenario,
        "omni_contrast_scenario": contrast_scenario,
        "omni_contrast_pairs": contrast_pairs,
        "omni_contrast_hillslope_groups": hillslope_groups,
        "omni_contrast_objective_parameter": objective_parameter,
        "omni_contrast_cumulative_obj_param_threshold_fraction": threshold_fraction,
        "omni_contrast_hillslope_limit": hillslope_limit,
        "omni_contrast_hill_min_slope": hill_min_slope,
        "omni_contrast_hill_max_slope": hill_max_slope,
        "omni_contrast_select_burn_severities": burn_severities,
        "omni_contrast_select_topaz_ids": topaz_ids,
        "omni_contrast_geojson_name_key": geojson_name_key,
        "omni_contrast_geojson_path": geojson_path,
        "order_reduction_passes": order_reduction_passes,
        **output_options,
    }


def _parse_inputs_with_prepared_upload(
    *,
    omni: Omni,
    parsed_inputs: dict[str, Any],
    wd: str,
    prepared_upload: tuple[PreparedVectorUpload, Path] | None,
) -> None:
    if prepared_upload is None:
        omni.parse_inputs(parsed_inputs)
        return
    prepared, accepted_path = prepared_upload

    def publish_candidate(candidate_path: Path) -> None:
        accepted_path.parent.mkdir(parents=True, exist_ok=False)
        published = False
        try:
            shutil.copy2(candidate_path, accepted_path)
            OmniContrastBuildService.prevalidate_user_defined_geojson(str(accepted_path))
            parsed_inputs["omni_contrast_geojson_path"] = str(accepted_path)
            omni.parse_inputs(parsed_inputs)
            published = True
        finally:
            if not published:
                accepted_path.unlink(missing_ok=True)
                try:
                    accepted_path.parent.rmdir()
                except OSError:
                    pass

    publish_candidate(prepared.candidate_path)


@dataclass
class _OmniUploadTransaction:
    guard: Any
    prior_state: dict[str, Any]
    closed: bool = False

    def close(self, exc_type=None, exc=None, traceback=None) -> None:
        if self.closed:
            return
        self.closed = True
        self.guard.__exit__(exc_type, exc, traceback)


def _snapshot_omni_nodb(
    omni: Omni,
    prepared_upload: tuple[PreparedVectorUpload, Path] | None,
) -> _OmniUploadTransaction | None:
    if prepared_upload is None:
        return None
    prepared, _accepted_path = prepared_upload
    guard_factory = getattr(omni, "workflow_transaction", None)
    guard = guard_factory(prepared.lease) if callable(guard_factory) else nullcontext()
    guard.__enter__()
    try:
        prior_state = copy.deepcopy({
            key: value
            for key, value in omni.__dict__.items()
            if key.startswith("_contrast") or key == "_control_scenario"
        })
    except BaseException:  # broad-except: release workflow fence on cancellation too
        guard.__exit__(*__import__("sys").exc_info())
        raise
    return _OmniUploadTransaction(guard=guard, prior_state=prior_state)


def _finalize_prepared_omni_upload(
    prepared_upload: tuple[PreparedVectorUpload, Path] | None,
    *,
    wd: str,
) -> None:
    if prepared_upload is None:
        return
    prepared, accepted_path = prepared_upload
    prepared.publish(
        mutation=lambda _candidate: None,
        canonical_path=accepted_path,
        canonical_relative_path=os.path.relpath(accepted_path, wd),
    )


def _rollback_prepared_omni_upload(
    prepared_upload: tuple[PreparedVectorUpload, Path] | None,
    *,
    omni: Omni,
    wd: str,
    nodb_backup: _OmniUploadTransaction | None,
    code: str,
) -> None:
    if prepared_upload is None:
        return
    prepared, accepted_path = prepared_upload
    try:
        if prepared.receipt.get("status") in {"accepted", "incomplete"}:
            return
        if nodb_backup is not None:
            lock_factory = getattr(omni, "locked", nullcontext)
            with lock_factory():
                for key in tuple(omni.__dict__):
                    if key.startswith("_contrast") or key == "_control_scenario":
                        omni.__dict__.pop(key, None)
                omni.__dict__.update(copy.deepcopy(nodb_backup.prior_state))
        accepted_path.unlink(missing_ok=True)
        try:
            accepted_path.parent.rmdir()
        except OSError:
            pass
        if not prepared.is_terminal:
            prepared.reject(code)
    finally:
        if nodb_backup is not None:
            nodb_backup.close()


async def _run_omni(
    runid: str,
    config: str,
    request: Request,
) -> JSONResponse:
    payload = await parse_request_payload(request, allow_list=True)
    wd = get_wd(runid)
    ron = Ron.getInstance(wd)
    palouse_ag = False
    if "weppwq" in (getattr(ron, "mods", None) or ()):
        from wepppy.nodb.mods.weppwq import management_owns_wq
        palouse_ag = management_owns_wq(ron)
        if palouse_ag:
            try:
                claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
                require_feature_access(claims, "palouse-agriculture", runid=runid)
            except AuthError as exc:
                return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    if single_input_uploads_enabled(ron):
        return error_response("omni is unavailable for single-input upload projects.", status_code=400, code="unsupported_capability")
    _preflight_omni_roots(wd)
    omni = Omni.getInstance(wd)

    webhook_error = reject_unsupported_payload(payload)
    if webhook_error is not None:
        return webhook_error
    raw_json = getattr(request, "_json", None)
    form = await request_form(request)

    is_batch_run = getattr(omni, "run_group", "") == "batch" or _is_base_project_context(
        runid,
        config,
    )
    has_scenarios_payload = (
        (isinstance(raw_json, dict) and raw_json.get("scenarios") is not None)
        or payload.get("scenarios") is not None
        or isinstance(raw_json, list)
    )
    if is_batch_run and not has_scenarios_payload:
        return JSONResponse({"message": "Set omni inputs for batch processing"})

    if not is_batch_run:
        conflict = _native_omni_conflict(omni, runid, retry_key="run_omni_rq")
        if conflict is not None:
            return conflict

    try:
        if palouse_ag:
            definitions = _coerce_omni_scenario_list(payload, raw_json) or []
            if any(not isinstance(row, dict) or str(OmniScenario.parse(row.get("type"))) != "agriculture"
                   for row in definitions):
                raise ValueError("Palouse Agriculture supports Agriculture scenarios.")
        saved_scenarios = copy.deepcopy(omni.scenarios)
        reuse_receipts = _prevalidate_omni_sbs_inputs(
            payload, raw_json, form, wd=wd, saved_scenarios=saved_scenarios
        )
        has_saved_inputs = bool(reuse_receipts)
        parsed_inputs = _prepare_omni_scenarios(
            payload,
            raw_json,
            form,
            runid=runid,
            config=config,
            wd=wd,
            reuse_receipts=reuse_receipts,
        )
        def _reassert_reused_rasters() -> None:
            if has_saved_inputs:
                durable = Omni.load_detached(wd)
                if durable is None or durable.scenarios != saved_scenarios:
                    raise ValueError("Saved Omni scenarios changed; reload before submitting again.")
            for receipt in reuse_receipts.values():
                assert_validated_raster_identity(receipt.source, receipt.identity)

        omni.parse_scenarios(
            parsed_inputs,
            precommit_validator=_reassert_reused_rasters,
        )
    except UploadError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except ValueError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except Exception as exc:  # broad-except: boundary contract
        # API boundary: translate unexpected parse failures into canonical error payload.
        logger.exception("rq-engine run-omni scenario parse failed", extra={"runid": runid, "config": config})
        return error_response("Error parsing omni inputs", status_code=500)

    if is_batch_run:
        return JSONResponse({"message": "Set omni inputs for batch processing"})

    try:
        prep = RedisPrep.getInstance(wd)
        prep.remove_timestamp(TaskEnum.run_omni_scenarios)

        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with redis.Redis(**conn_kwargs) as redis_conn:
            q = Queue("batch", connection=redis_conn)
            job = enqueue_tracked_rq_job(
                q,
                run_omni_scenarios_rq,
                prep=prep,
                job_key="run_omni_rq",
                runid=runid,
                args=(runid,),
                timeout=RQ_TIMEOUT,
                allowed_origins=("batch",),
                allowed_workflow_funcs=(
                    run_omni_scenario_rq,
                    _compile_hillslope_summaries_rq,
                    _finalize_omni_scenarios_rq,
                ),
            )
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="job_active")
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine run-omni enqueue failed")
        return error_response("Error Handling Request", status_code=500)

    status_url = f"/rq-engine/api/jobstatus/{job.id}"
    return JSONResponse(
        {"job_id": job.id, "message": "Job enqueued.", "status_url": status_url},
        status_code=202,
    )


def _reconcile_omni_retry(conn, job_id, runid, functions):
    from wepppy.rq.job_dependencies import reconcile_deferred_workflow

    names = {f"{func.__module__}.{func.__qualname__}" for func in functions}
    root_name = f"{functions[0].__module__}.{functions[0].__qualname__}"

    def associated(job):
        return (job.origin == "batch" and job.args and job.args[0] == runid
                and (job.meta.get("runid") or runid) == runid and job.func_name in names)

    return reconcile_deferred_workflow(
        job_id, connection=conn, association=associated,
        root_association=lambda job: associated(job) and job.func_name == root_name,
    ).state in {"terminal", "missing", "canceled"}


def _native_omni_conflict(omni, runid, contrast_options=None, *, retry_key=None):
    """Under the request lifecycle lock, protect source scenarios and selections used by queued leaves."""
    from rq.job import Job
    from rq.exceptions import NoSuchJobError
    from wepppy.nodb.mods.omni.omni_forest import native

    try:
        if not native(omni, execution=True):
            return None
    except ValueError as exc:
        return error_response(str(exc), status_code=400)
    if contrast_options is not None:
        key = "omni_contrast_output_plot_pw0"
        try:
            plot = _coerce_optional_bool(contrast_options.get(key, omni.contrast_output_plot_pw0), key)
        except ValueError as exc:
            return error_response(str(exc), status_code=400)
        if plot:
            return error_response("Forest does not support plot_pw0.txt. Uncheck Plot output.", status_code=400)
        if (_normalize_contrast_selection_mode(contrast_options.get("omni_contrast_selection_mode")) == "cumulative"
                and str(contrast_options.get("omni_contrast_objective_parameter")).strip().lower() == "total_phosphorus_kg"):
            return error_response("Select a water or sediment objective for Forest.", status_code=400)
    prep = RedisPrep.getInstance(omni.wd)
    with redis.Redis(**redis_connection_kwargs(RedisDB.RQ)) as conn:
        for key in ("run_omni_rq", "run_omni_contrasts_rq", "delete_omni_contrasts_rq"):
            job_id = prep.get_rq_job_id(key)
            if not job_id:
                continue
            try:
                root = Job.fetch(job_id, connection=conn)
            except NoSuchJobError:
                continue
            if root.args and root.args[0] == runid:
                ids = [root.id, *(v for k, v in root.meta.items() if k.startswith("jobs:") and v)]
                with conn.pipeline(transaction=False) as pipe:
                    for jid in ids:
                        pipe.hget(Job.key_for(jid), "status")
                    statuses = {s.decode() if isinstance(s, bytes) else s for s in pipe.execute()}
                if statuses.isdisjoint({"queued", "started", "scheduled", "deferred"}):
                    continue
                if key == retry_key and statuses.isdisjoint({"queued", "started", "scheduled"}):
                    # Strict dependencies can remain deferred after a failed leaf.
                    functions = ((run_omni_scenarios_rq, run_omni_scenario_rq,
                                  _compile_hillslope_summaries_rq, _finalize_omni_scenarios_rq)
                                 if key == "run_omni_rq" else
                                 (run_omni_contrasts_rq, run_omni_contrast_rq, _finalize_omni_contrasts_rq))
                    if _reconcile_omni_retry(conn, job_id, runid, functions):
                        continue
                return error_response("An Omni job is active. Wait for it to finish before submitting.", status_code=409, code="job_active")
    return None


async def _run_omni_contrasts(
    runid: str,
    config: str,
    request: Request,
) -> JSONResponse:
    payload = await parse_request_payload(request, boolean_fields={"omni_contrast_output_" + suffix for suffix in ("chan_out", "tcr_out", "chnwb", "soil_pw0", "plot_pw0", "ebe_pw0")})
    wd = get_wd(runid)
    if single_input_uploads_enabled(Ron.getInstance(wd)):
        return error_response("omni is unavailable for single-input upload projects.", status_code=400, code="unsupported_capability")
    _preflight_omni_roots(wd)
    omni = Omni.getInstance(wd)

    conflict = _native_omni_conflict(omni, runid, payload, retry_key="run_omni_contrasts_rq")
    if conflict is not None:
        return conflict
    webhook_error = reject_unsupported_payload(payload)
    if webhook_error is not None:
        return webhook_error
    raw_json = getattr(request, "_json", None)
    form = await request_form(request)

    prepared_uploads: list[tuple[PreparedVectorUpload, Path]] = []
    try:
        parsed_inputs = await run_in_threadpool(
            _prepare_omni_contrasts,
            payload,
            raw_json,
            form,
            runid=runid,
            config=config,
            wd=wd,
            prepared_uploads=prepared_uploads,
        )
    except VectorUploadError as exc:
        return error_response(str(exc), status_code=exc.status_code, code=exc.code)
    except UploadError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except ValueError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except Exception as exc:  # broad-except: boundary contract
        # API boundary: translate unexpected parse failures into canonical error payload.
        logger.exception(
            "rq-engine run-omni-contrasts input parse failed",
            extra={"runid": runid, "config": config},
        )
        return error_response("Error parsing omni contrast inputs", status_code=500)

    selection_mode = parsed_inputs.get("omni_contrast_selection_mode") or CONTRAST_SELECTION_MODE_DEFAULT
    if selection_mode not in {
        "cumulative",
        "user_defined_areas",
        "user_defined_hillslope_groups",
        "stream_order",
    }:
        if prepared_uploads:
            prepared_uploads[0][0].reject("unsupported_contrast_selection_mode")
        return error_response(
            f'Contrast selection mode "{selection_mode}" is not implemented yet.',
            status_code=400,
        )

    prepared_upload = prepared_uploads[0] if prepared_uploads else None
    try:
        nodb_backup = _snapshot_omni_nodb(omni, prepared_upload)
    except NoDbAlreadyLockedError as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    try:
        _parse_inputs_with_prepared_upload(
            omni=omni,
            parsed_inputs=parsed_inputs,
            wd=wd,
            prepared_upload=prepared_upload,
        )
        if getattr(omni, "run_group", "") == "batch" or _is_base_project_context(
            runid,
            config,
        ):
            _finalize_prepared_omni_upload(prepared_upload, wd=wd)
            if nodb_backup is not None:
                nodb_backup.close()
            return JSONResponse({"message": "Set omni inputs for batch processing"})
        if selection_mode == "cumulative":
            threshold_fraction = parsed_inputs.get("omni_contrast_cumulative_obj_param_threshold_fraction")
            if threshold_fraction is None:
                threshold_fraction = 0.8
            objective_parameter = parsed_inputs.get("omni_contrast_objective_parameter") or "Runoff_mm"
            hillslope_limit = parsed_inputs.get("omni_contrast_hillslope_limit")
            hill_min_slope = parsed_inputs.get("omni_contrast_hill_min_slope")
            hill_max_slope = parsed_inputs.get("omni_contrast_hill_max_slope")
            burn_severities = parsed_inputs.get("omni_contrast_select_burn_severities")
            topaz_ids = parsed_inputs.get("omni_contrast_select_topaz_ids")
        else:
            threshold_fraction = getattr(
                omni, "contrast_cumulative_obj_param_threshold_fraction", None
            )
            if threshold_fraction is None:
                threshold_fraction = 0.8
            objective_parameter = getattr(omni, "contrast_object_param", None) or "Runoff_mm"
            hillslope_limit = getattr(omni, "contrast_hillslope_limit", None)
            hill_min_slope = getattr(omni, "contrast_hill_min_slope", None)
            hill_max_slope = getattr(omni, "contrast_hill_max_slope", None)
            burn_severities = getattr(omni, "contrast_select_burn_severities", None)
            topaz_ids = getattr(omni, "contrast_select_topaz_ids", None)
        contrast_pairs = parsed_inputs.get("omni_contrast_pairs")
        if selection_mode in {"user_defined_areas", "user_defined_hillslope_groups", "stream_order"}:
            control_def = None
            contrast_def = None
        else:
            control_def = {"type": parsed_inputs.get("omni_control_scenario")}
            contrast_def = {"type": parsed_inputs.get("omni_contrast_scenario")}
        omni.build_contrasts(
            control_scenario_def=control_def,
            contrast_scenario_def=contrast_def,
            obj_param=objective_parameter,
            contrast_cumulative_obj_param_threshold_fraction=threshold_fraction,
            contrast_hillslope_limit=hillslope_limit,
            hill_min_slope=hill_min_slope,
            hill_max_slope=hill_max_slope,
            select_burn_severities=burn_severities,
            select_topaz_ids=topaz_ids,
            contrast_pairs=contrast_pairs,
        )
        _finalize_prepared_omni_upload(prepared_upload, wd=wd)
        if nodb_backup is not None:
            nodb_backup.close()
    except ValueError as exc:
        _rollback_prepared_omni_upload(
            prepared_upload, omni=omni, wd=wd, nodb_backup=nodb_backup,
            code="omni_build_failed",
        )
        return error_response(str(exc), status_code=400)
    except Exception as exc:  # broad-except: boundary contract
        _rollback_prepared_omni_upload(
            prepared_upload, omni=omni, wd=wd, nodb_backup=nodb_backup,
            code="omni_build_failed",
        )
        # API boundary: translate unexpected build failures into canonical error payload.
        logger.exception("rq-engine run-omni-contrasts build failed", extra={"runid": runid, "config": config})
        return error_response("Error building omni contrasts", status_code=500)

    try:
        prep = RedisPrep.getInstance(wd)
        prep.remove_timestamp(TaskEnum.run_omni_contrasts)

        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with redis.Redis(**conn_kwargs) as redis_conn:
            q = Queue("batch", connection=redis_conn)
            job = enqueue_tracked_rq_job(
                q,
                run_omni_contrasts_rq,
                prep=prep,
                job_key="run_omni_contrasts_rq",
                runid=runid,
                args=(runid,),
                timeout=RQ_TIMEOUT,
                conflict_keys=("run_omni_contrasts_rq", "delete_omni_contrasts_rq"),
                allowed_origins=("batch",),
                allowed_root_funcs=(run_omni_contrasts_rq, delete_omni_contrasts_rq),
                allowed_workflow_funcs=(
                    run_omni_contrast_rq,
                    _finalize_omni_contrasts_rq,
                ),
            )
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="job_active")
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine run-omni-contrasts enqueue failed")
        return error_response("Error Handling Request", status_code=500)

    status_url = f"/rq-engine/api/jobstatus/{job.id}"
    return JSONResponse(
        {"job_id": job.id, "message": "Job enqueued.", "status_url": status_url},
        status_code=202,
    )


async def _dry_run_omni_contrasts(
    runid: str,
    config: str,
    request: Request,
) -> JSONResponse:
    payload = await parse_request_payload(request, boolean_fields={"omni_contrast_output_" + suffix for suffix in ("chan_out", "tcr_out", "chnwb", "soil_pw0", "plot_pw0", "ebe_pw0")})
    wd = get_wd(runid)
    if single_input_uploads_enabled(Ron.getInstance(wd)):
        return error_response("omni is unavailable for single-input upload projects.", status_code=400, code="unsupported_capability")
    _preflight_omni_roots(wd)
    omni = Omni.getInstance(wd)

    conflict = _native_omni_conflict(omni, runid, payload)
    if conflict is not None:
        return conflict
    raw_json = getattr(request, "_json", None)
    form = await request_form(request)

    prepared_uploads: list[tuple[PreparedVectorUpload, Path]] = []
    try:
        parsed_inputs = await run_in_threadpool(
            _prepare_omni_contrasts,
            payload,
            raw_json,
            form,
            runid=runid,
            config=config,
            wd=wd,
            prepared_uploads=prepared_uploads,
        )
    except VectorUploadError as exc:
        return error_response(str(exc), status_code=exc.status_code, code=exc.code)
    except UploadError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except ValueError as exc:
        return error_response(str(exc), status_code=_upload_status(exc))
    except Exception as exc:  # broad-except: boundary contract
        # API boundary: translate unexpected parse failures into canonical error payload.
        logger.exception("rq-engine dry-run-omni-contrasts input parse failed", extra={"runid": runid, "config": config})
        return error_response("Error parsing omni contrast inputs", status_code=500)

    selection_mode = parsed_inputs.get("omni_contrast_selection_mode") or CONTRAST_SELECTION_MODE_DEFAULT
    if selection_mode not in {
        "cumulative",
        "user_defined_areas",
        "user_defined_hillslope_groups",
        "stream_order",
    }:
        if prepared_uploads:
            prepared_uploads[0][0].reject("unsupported_contrast_selection_mode")
        return error_response(
            f'Contrast selection mode "{selection_mode}" is not implemented yet.',
            status_code=400,
        )

    prepared_upload = prepared_uploads[0] if prepared_uploads else None
    try:
        nodb_backup = _snapshot_omni_nodb(omni, prepared_upload)
    except NoDbAlreadyLockedError as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    try:
        _parse_inputs_with_prepared_upload(
            omni=omni,
            parsed_inputs=parsed_inputs,
            wd=wd,
            prepared_upload=prepared_upload,
        )
        if selection_mode == "cumulative":
            threshold_fraction = parsed_inputs.get("omni_contrast_cumulative_obj_param_threshold_fraction")
            if threshold_fraction is None:
                threshold_fraction = 0.8
            objective_parameter = parsed_inputs.get("omni_contrast_objective_parameter") or "Runoff_mm"
            hillslope_limit = parsed_inputs.get("omni_contrast_hillslope_limit")
            hill_min_slope = parsed_inputs.get("omni_contrast_hill_min_slope")
            hill_max_slope = parsed_inputs.get("omni_contrast_hill_max_slope")
            burn_severities = parsed_inputs.get("omni_contrast_select_burn_severities")
            topaz_ids = parsed_inputs.get("omni_contrast_select_topaz_ids")
        else:
            threshold_fraction = getattr(
                omni, "contrast_cumulative_obj_param_threshold_fraction", None
            )
            if threshold_fraction is None:
                threshold_fraction = 0.8
            objective_parameter = getattr(omni, "contrast_object_param", None) or "Runoff_mm"
            hillslope_limit = getattr(omni, "contrast_hillslope_limit", None)
            hill_min_slope = getattr(omni, "contrast_hill_min_slope", None)
            hill_max_slope = getattr(omni, "contrast_hill_max_slope", None)
            burn_severities = getattr(omni, "contrast_select_burn_severities", None)
            topaz_ids = getattr(omni, "contrast_select_topaz_ids", None)
        contrast_pairs = parsed_inputs.get("omni_contrast_pairs")
        if selection_mode in {"user_defined_areas", "user_defined_hillslope_groups", "stream_order"}:
            control_def = None
            contrast_def = None
        else:
            control_def = {"type": parsed_inputs.get("omni_control_scenario")}
            contrast_def = {"type": parsed_inputs.get("omni_contrast_scenario")}
        report = omni.build_contrasts_dry_run_report(
            control_scenario_def=control_def,
            contrast_scenario_def=contrast_def,
            obj_param=objective_parameter,
            contrast_cumulative_obj_param_threshold_fraction=threshold_fraction,
            contrast_hillslope_limit=hillslope_limit,
            hill_min_slope=hill_min_slope,
            hill_max_slope=hill_max_slope,
            select_burn_severities=burn_severities,
            select_topaz_ids=topaz_ids,
            contrast_pairs=contrast_pairs,
        )
        _finalize_prepared_omni_upload(prepared_upload, wd=wd)
        if nodb_backup is not None:
            nodb_backup.close()
    except ValueError as exc:
        _rollback_prepared_omni_upload(
            prepared_upload, omni=omni, wd=wd, nodb_backup=nodb_backup,
            code="omni_dry_run_failed",
        )
        return error_response(str(exc), status_code=400)
    except Exception as exc:  # broad-except: boundary contract
        _rollback_prepared_omni_upload(
            prepared_upload, omni=omni, wd=wd, nodb_backup=nodb_backup,
            code="omni_dry_run_failed",
        )
        # API boundary: translate unexpected build failures into canonical error payload.
        logger.exception(
            "rq-engine dry-run-omni-contrasts report build failed",
            extra={"runid": runid, "config": config},
        )
        return error_response("Error building omni contrast dry-run", status_code=500)

    report = dict(report)
    report["runid"] = runid
    report["config"] = config

    return JSONResponse(
        {
            "message": "Dry run complete.",
            "result": report,
        }
    )


async def _delete_omni_contrasts(runid: str, config: str) -> JSONResponse:
    wd = get_wd(runid)
    if single_input_uploads_enabled(Ron.getInstance(wd)):
        return error_response("omni is unavailable for single-input upload projects.", status_code=400, code="unsupported_capability")
    try:
        prep = RedisPrep.getInstance(wd)
        prep.remove_timestamp(TaskEnum.run_omni_contrasts)
    except FileNotFoundError:
        prep = None

    try:
        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with redis.Redis(**conn_kwargs) as redis_conn:
            q = Queue("batch", connection=redis_conn)
            if prep is not None:
                job = enqueue_tracked_rq_job(
                    q,
                    delete_omni_contrasts_rq,
                    prep=prep,
                    job_key="delete_omni_contrasts_rq",
                    runid=runid,
                    args=(runid,),
                    timeout=RQ_TIMEOUT,
                    conflict_keys=("run_omni_contrasts_rq", "delete_omni_contrasts_rq"),
                    allowed_origins=("batch",),
                    allowed_root_funcs=(run_omni_contrasts_rq, delete_omni_contrasts_rq),
                    allowed_workflow_funcs=(
                        run_omni_contrast_rq,
                        _finalize_omni_contrasts_rq,
                    ),
                )
            else:
                return error_response(
                    "Run state is unavailable; no delete job was submitted.",
                    status_code=404,
                    code="run_not_found",
                )
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="job_active")
    except Exception as exc:  # broad-except: boundary contract
        logger.exception("rq-engine delete-omni-contrasts enqueue failed")
        return error_response_with_traceback(f"Error deleting omni contrasts: {exc}")

    return JSONResponse(
        {
            "message": "Delete contrasts job submitted.",
            "result": {"job_id": job.id, "queued": True},
        }
    )


@router.post(
    "/runs/{runid}/{config}/run-omni",
    summary="Run OMNI scenarios",
    description=(
        "Requires JWT Bearer scope `rq:enqueue` and run access via `authorize_run_access`. "
        "Validates OMNI scenario payload/upload inputs, mutates OMNI state, and, outside batch mode, "
        "asynchronously enqueues OMNI runs."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("run_omni"),
    responses=agent_route_responses(
        success_code=202,
        success_description="OMNI inputs accepted; returns batch update message or enqueued `job_id`.",
        extra={
            200: "OMNI batch/_base inputs accepted; no enqueue and message-only payload returned.",
            400: "OMNI scenario input validation failed. Returns the canonical error payload.",
        },
    ),
)
async def run_omni(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine run-omni auth failed")
        return error_response("Failed to authorize request", status_code=401)

    try:
        return await _run_omni(runid, config, request)
    except RequestPayloadError:
        raise
    except Exception as exc:  # broad-except: boundary contract
        nodir_response = _maybe_nodir_error_response(exc)
        if nodir_response is not None:
            return nodir_response
        logger.exception("rq-engine run-omni failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/run-omni-contrasts",
    summary="Run OMNI contrasts",
    description=(
        "Requires JWT Bearer scope `rq:enqueue`, run access via `authorize_run_access`, "
        "and contrast entitlement. "
        "Validates OMNI contrast inputs, mutates contrast configuration, and, outside batch mode, "
        "asynchronously enqueues contrast processing."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("run_omni_contrasts"),
    responses=agent_route_responses(
        success_code=202,
        success_description=(
            "OMNI contrast inputs accepted; returns batch update message or enqueued `job_id`."
        ),
        extra={
            200: "OMNI contrast batch/_base inputs accepted; no enqueue and message-only payload returned.",
            400: "OMNI contrast validation failed. Returns the canonical error payload.",
        },
    ),
)
async def run_omni_contrasts(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
        require_feature_access(claims, "omni_contrasts", runid=runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine run-omni-contrasts auth failed")
        return error_response("Failed to authorize request", status_code=401)

    try:
        return await _run_omni_contrasts(runid, config, request)
    except RequestPayloadError:
        raise
    except Exception as exc:  # broad-except: boundary contract
        nodir_response = _maybe_nodir_error_response(exc)
        if nodir_response is not None:
            return nodir_response
        logger.exception("rq-engine run-omni-contrasts failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/run-omni-contrasts-dry-run",
    summary="Dry-run OMNI contrasts",
    description=(
        "Requires JWT Bearer scope `rq:enqueue`, run access via `authorize_run_access`, "
        "and contrast entitlement. "
        "Validates OMNI contrast inputs and synchronously returns a dry-run contrast report; no queue enqueue."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("run_omni_contrasts_dry_run"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Dry-run contrast report returned.",
        extra={
            400: "OMNI contrast validation failed. Returns the canonical error payload.",
        },
    ),
)
async def run_omni_contrasts_dry_run(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
        require_feature_access(claims, "omni_contrasts", runid=runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine run-omni-contrasts-dry-run auth failed")
        return error_response("Failed to authorize request", status_code=401)

    try:
        return await _dry_run_omni_contrasts(runid, config, request)
    except RequestPayloadError:
        raise
    except Exception as exc:  # broad-except: boundary contract
        nodir_response = _maybe_nodir_error_response(exc)
        if nodir_response is not None:
            return nodir_response
        logger.exception("rq-engine run-omni-contrasts-dry-run failed")
        return error_response("Error Handling Request", status_code=500)


@router.post(
    "/runs/{runid}/{config}/delete-omni-contrasts",
    summary="Delete OMNI contrasts",
    description=(
        "Requires JWT Bearer scope `rq:enqueue`, run access via `authorize_run_access`, "
        "and contrast entitlement. "
        "Asynchronously enqueues OMNI contrast deletion and returns the queued job metadata."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("delete_omni_contrasts"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Delete-contrasts job accepted and returned in `result.job_id`.",
    ),
)
async def delete_omni_contrasts(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
        require_feature_access(claims, "omni_contrasts", runid=runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:  # broad-except: boundary contract
        logger.exception("rq-engine delete-omni-contrasts auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    return await _delete_omni_contrasts(runid, config)


__all__ = ["router"]
