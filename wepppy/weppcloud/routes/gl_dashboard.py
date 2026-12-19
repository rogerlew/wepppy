"""Run-scoped deck.gl dashboard stub."""

from __future__ import annotations

from wepppy.observability.safe_traceback import safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WEB

import logging
import os
from flask import current_app, make_response
from werkzeug.exceptions import HTTPException

from .gl_dashboard_flow_duration import flow_duration_context
from .nodb_api.pollutants import map_targets
from .gl_dashboard_water_quality import water_quality_targets
from ._common import *  # noqa: F401,F403
from wepppy.nodb.core import Ron, Climate
from wepppy.nodb.mods.omni import Omni
from wepppy.wepp.reports.output_scope import normalize_output_scope, scoped_dataset_path
from wepppy.weppcloud.utils.helpers import error_factory, is_omni_child_run


gl_dashboard_bp = Blueprint("gl_dashboard", __name__)
logger = logging.getLogger(__name__)


def _coerce_bool_setting(value: object, *, default: bool = False) -> bool:
    """Normalize config booleans that may arrive as strings from env-backed settings."""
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
    return default


def _build_wepp_paths(output_scope: str) -> dict[str, str]:
    """Build scope-aware WEPP dataset relpaths for gl-dashboard query payloads."""
    return {
        "lossHill": scoped_dataset_path("wepp/output/interchange/loss_pw0.hill.parquet", output_scope),
        "lossChannel": scoped_dataset_path("wepp/output/interchange/loss_pw0.chn.parquet", output_scope),
        "lossAllYearsOutlet": scoped_dataset_path("wepp/output/interchange/loss_pw0.all_years.out.parquet", output_scope),
        "lossAllYearsHill": scoped_dataset_path("wepp/output/interchange/loss_pw0.all_years.hill.parquet", output_scope),
        "lossAllYearsChannel": scoped_dataset_path("wepp/output/interchange/loss_pw0.all_years.chn.parquet", output_scope),
        "hWat": scoped_dataset_path("wepp/output/interchange/H.wat.parquet", output_scope),
        "hSoil": scoped_dataset_path("wepp/output/interchange/H.soil.parquet", output_scope),
        "hPass": scoped_dataset_path("wepp/output/interchange/H.pass.parquet", output_scope),
    }


def _get_omni_scenarios(wd: str):
    """Get list of omni scenarios if the project has the omni mod.
    
    Returns a list of scenario dicts with 'name' and 'path' keys, or None if not omni-enabled.
    """
    omni_nodb_path = os.path.join(wd, 'omni.nodb')
    if not os.path.exists(omni_nodb_path):
        return None
    
    scenarios_dir = os.path.join(wd, '_pups', 'omni', 'scenarios')
    if not os.path.isdir(scenarios_dir):
        return None
    
    scenarios = []
    for name in sorted(os.listdir(scenarios_dir)):
        scenario_path = os.path.join(scenarios_dir, name)
        if os.path.isdir(scenario_path):
            # Check for valid scenario by presence of wepp.nodb
            if os.path.exists(os.path.join(scenario_path, 'wepp.nodb')):
                scenarios.append({
                    'name': name,
                    'path': f'_pups/omni/scenarios/{name}'
                })
    
    return scenarios if scenarios else None


def _get_omni_contrasts(wd: str):
    """Get list of omni contrasts if the project has the omni mod.

    Returns a list of contrast dicts with 'id', 'name', and 'path' keys, or None if not omni-enabled.
    """
    omni_nodb_path = os.path.join(wd, 'omni.nodb')
    if not os.path.exists(omni_nodb_path):
        return None

    contrasts_dir = os.path.join(wd, '_pups', 'omni', 'contrasts')
    if not os.path.isdir(contrasts_dir):
        return None

    try:
        omni = Omni.getInstance(wd)
        contrast_names = omni.contrast_names or []
    except (OSError, RuntimeError, ValueError):
        logger.warning("gl_dashboard: failed to load omni contrasts for %s", wd, exc_info=True)
        return None

    if not contrast_names:
        return None

    contrasts = []
    for contrast_id, contrast_name in enumerate(contrast_names, start=1):
        if not contrast_name:
            continue
        contrast_path = os.path.join(contrasts_dir, str(contrast_id))
        if not os.path.isdir(contrast_path):
            continue
        marker = os.path.join(contrast_path, 'wepp', 'output', 'interchange', 'README.md')
        if not os.path.exists(marker):
            continue
        contrasts.append({
            'id': contrast_id,
            'name': contrast_name,
            'path': f'_pups/omni/contrasts/{contrast_id}'
        })

    return contrasts if contrasts else None


@gl_dashboard_bp.route(
    "/runs/<string:runid>/<config>/gl-dashboard", strict_slashes=False
)
def gl_dashboard(runid: str, config: str):
    try:
        authorize(runid, config)
    except HTTPException as exc:
        response = exc.get_response()
        payload = response.get_json(silent=True) or {}
        if response.status_code != 409 or payload.get("code") not in {"roads_results_unavailable", "roads_operation_busy"}:
            raise
        # Authorization ran first. Preserve the lifecycle status/code while giving
        # a user opening a stale Roads bookmark a usable Baseline escape.
        response = make_response(render_template(
            "gl_dashboard_unavailable.htm", runid=runid, config=config,
            reason=payload.get("error"), code=payload["code"],
        ), 409)
        response.headers["Cache-Control"] = "no-store"
        return response
    try:
        output_scope = normalize_output_scope(request.args.get("output_scope"))
    except ValueError as exc:
        response = error_factory(safe_text(exc, source_profile=current_profile(WEB)))
        response.status_code = 400
        return response

    ctx = load_run_context(runid, config)
    wd = str(ctx.active_root)

    from wepppy.wepp.interchange import _roads_lifecycle as roads_lifecycle
    try:
        with roads_lifecycle.current_read(wd):
            roads_scope = {"available": True, "reason": None}
    except roads_lifecycle.RoadsResultsUnavailable as exc:
        roads_scope = {"available": False, "reason": safe_text(exc, source_profile=current_profile(WEB))}
    except (OSError, ValueError):
        logger.warning("Cannot inspect Roads scope readiness", exc_info=True)
        roads_scope = {"available": False, "reason": "Roads readiness could not be read. Reload or contact support."}

    site_prefix = current_app.config.get("SITE_PREFIX", "/weppcloud")
    tile_url = current_app.config.get(
        "GL_DASHBOARD_BASE_TILE_URL", "https://c.tile.openstreetmap.org/{z}/{x}/{y}.png"
    )
    batch_mode_enabled = _coerce_bool_setting(
        current_app.config.get("GL_DASHBOARD_BATCH_ENABLED", False),
        default=False,
    )
    
    # Check for omni scenarios (skip when viewing omni child runs).
    is_omni_child = is_omni_child_run(runid, wd=wd, pup_relpath=ctx.pup_relpath)
    omni_scenarios = None if is_omni_child else _get_omni_scenarios(wd)
    omni_contrasts = _get_omni_contrasts(wd) if not is_omni_child else None

    # Get map extent/center/zoom from Ron if available
    reference_overlays = []
    map_extent = None
    map_center = None
    map_zoom = None
    try:
        ron = Ron.getInstance(wd)
        reference_overlays = ron.reference_overlays
        if ron.map is not None:
            map_extent = ron.map.extent  # [west, south, east, north]
            map_center = ron.map.center  # [longitude, latitude]
            map_zoom = ron.map.zoom
    except (OSError, RuntimeError, ValueError):
        pass

    # Get climate context for year slider
    climate_context = None
    try:
        climate = Climate.getInstance(wd)
        has_observed = climate.has_observed
        if has_observed:
            # Observed climate: use calendar years
            start_year = climate.observed_start_year
            end_year = climate.observed_end_year
            # Normalize to int if valid
            if isinstance(start_year, str) and start_year.strip() == '':
                start_year = None
            if isinstance(end_year, str) and end_year.strip() == '':
                end_year = None
            if start_year is not None:
                start_year = int(start_year)
            if end_year is not None:
                end_year = int(end_year)
        else:
            # CLIGEN/stochastic: years start at 1
            input_years = climate.input_years
            start_year = 1
            end_year = input_years if input_years else 100
        
        climate_context = {
            'hasObserved': bool(has_observed),
            'startYear': start_year,
            'endYear': end_year,
        }
    except (OSError, RuntimeError, TypeError, ValueError):
        pass

    native_wq = {}
    targets = water_quality_targets(ctx, omni_scenarios, output_scope, native=native_wq)
    return render_template(
        "gl_dashboard.htm",
        runid=runid,
        config=config,
        site_prefix=site_prefix,
        tile_url=tile_url,
        map_extent=map_extent,
        reference_overlays=reference_overlays,
        map_center=map_center,
        map_zoom=map_zoom,
        climate_context=climate_context,
        omni_scenarios=omni_scenarios,
        water_quality_targets=targets,
        pollutant_targets=map_targets(ctx, omni_scenarios, omni_contrasts, output_scope),
        native_wq=native_wq,
        flow_duration=flow_duration_context(wd, omni_scenarios, output_scope, query_run_is_child=runid.split(";;")[-2:-1] == ["omni"]),
        omni_contrasts=omni_contrasts,
        is_omni_child=is_omni_child,
        roads_scope=roads_scope,
        output_scope=output_scope,
        wepp_paths=_build_wepp_paths(output_scope),
        mode="run",
        batch=None,
        batch_mode_enabled=batch_mode_enabled,
    )
