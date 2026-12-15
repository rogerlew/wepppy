from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import DebugUndefined, Environment, FileSystemLoader

REPO_ROOT = Path(__file__).resolve().parents[4]
WEPPCLOUD_ROOT = REPO_ROOT / "wepppy" / "weppcloud"
ROUTES_ROOT = WEPPCLOUD_ROOT / "routes"
TEMPLATE_ROOT = WEPPCLOUD_ROOT / "templates"
COMMAND_BAR_TEMPLATE_ROOT = ROUTES_ROOT / "command_bar" / "templates"
RUN_0_TEMPLATE_ROOT = ROUTES_ROOT / "run_0" / "templates"
TEMPLATE_SEARCH_PATH = (
    TEMPLATE_ROOT,
    COMMAND_BAR_TEMPLATE_ROOT,
    RUN_0_TEMPLATE_ROOT,
    ROUTES_ROOT / "rq/job_dashboard/templates",
    ROUTES_ROOT / "readme_md/templates",
    ROUTES_ROOT / "rq/info_details/templates",
    ROUTES_ROOT / "fork_console/templates",
    ROUTES_ROOT / "archive_dashboard/templates",
    ROUTES_ROOT / "run_sync_dashboard/templates",
)


def _template_user(*roles: str, authenticated: bool) -> SimpleNamespace:
    return SimpleNamespace(
        has_role=lambda role: role in roles,
        roles=list(roles),
        is_authenticated=authenticated,
    )


def _run_request() -> SimpleNamespace:
    return SimpleNamespace(view_args={"runid": "test-run", "config": "test-config"})


def _migration_status() -> SimpleNamespace:
    return SimpleNamespace(
        needs_migration=True,
        migrations=[
            SimpleNamespace(
                would_apply=True,
                name="migration_001",
                description="Test migration",
                message="Pending",
            )
        ],
    )


def _omni_defaults() -> SimpleNamespace:
    return SimpleNamespace(
        contrast_selection_mode="cumulative",
        control_scenario="uniform_low",
        contrast_scenario="mulch",
        contrast_object_param="Runoff_mm",
        contrast_cumulative_obj_param_threshold_fraction=0.8,
        contrast_hillslope_limit=None,
        contrast_hill_min_slope=None,
        contrast_hill_max_slope=None,
        contrast_select_burn_severities=[],
        contrast_select_topaz_ids=[],
        contrast_pairs=[],
        contrast_geojson_path=None,
        contrast_geojson_name_key="",
        contrast_order_reduction_passes=1,
    )


def _features_export_context() -> dict:
    return dict(
        features_export_submit_url="/rq-engine/api/runs/test-run/test-config/export/features",
        features_export_profile_resolve_url="/rq-engine/api/runs/test-run/test-config/export/features/profile/resolve",
        features_export_download_url_template="/runs/test-run/test-config/download/__ARTIFACT_RELPATH__",
        features_export_catalog_payload={"metadata": {}, "family_order": [], "family_labels": {}, "layers": [], "load_error": None},
        features_export_bootstrap_payload={
            "defaults": {"format": "geopackage", "units": "project", "crs": "wgs", "output_scopes": ["baseline"]},
            "profiles": {"post_wepp": {"layers": []}},
            "profile_buttons": [{"key": "post_wepp", "label": "Post Wepp"}],
            "default_profile_key": "post_wepp",
            "omni": {"scenarios": [], "contrasts": []},
            "swat": {"preferred_run_id": "latest", "runs": [], "tables_by_run": {}, "all_tables": []},
        },
        features_export_utm_epsg=None,
    )


def _build_jinja_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATE_SEARCH_PATH),
        undefined=DebugUndefined,
    )
    stub_user = _template_user(authenticated=False)
    stub_unitizer = SimpleNamespace(is_english=False, preferences={})
    stub_watershed = SimpleNamespace(delineation_backend_is_wbt=True)
    from wepppy.weppcloud.routes.utilities import TOOLS

    env.globals.update(
        public_utilities=TOOLS,
        url_for=lambda *args, **kwargs: "",
        url_for_run=lambda *args, **kwargs: "",
        static_url=lambda *args, **kwargs: "",
        site_prefix="",
        disturbed_lookup_variant=lambda wd: "base",
        usersum_doc_link=lambda category, filename, label, *args, **kwargs: (
            f'<a href="/usersum/view/{category}/{filename}" target="_blank" rel="noopener">📄 {label}</a>'
        ),
        user=stub_user,
        current_user=stub_user,
        ron=SimpleNamespace(mods=set(), runid="test-run", config_stem="test-config", name="", scenario=""),
        current_ron=SimpleNamespace(
            runid="test-run",
            config_stem="test-config",
            nodb_version=None,
            name="",
            scenario="",
            readonly=False,
            public=False,
            pup_relpath=None,
        ),
        get_last_modified=lambda runid: None,
        pup_relpath=None,
        runid="test-run",
        config="test-config",
        unitizer_nodb=stub_unitizer,
        precisions={},
        cls_units=lambda value: value,
        str_units=lambda value: value,
        omni_scenarios=[],
        **_features_export_context(),
        omni=_omni_defaults(),
        watershed=stub_watershed,
        base_scenario_label="Base",
        migration_status=_migration_status(),
        can_migrate=True,
        is_readonly=False,
        is_owner=True,
        is_admin=False,
        initial_markdown="# Initial README",
        initial_html="<h1>Initial README</h1>",
        editor_client_uuid="client-fixture",
        readme_html="<h1>README View</h1>",
        generated=None,
        can_edit=True,
        subtitle="Static snapshot",
        actions=[],
        active_job_groups=[],
        recent_jobs=[],
        failed_jobs=[],
        failed_lookback_seconds=86400,
        job_status="queued",
        job_id="job-fixture",
        job_dashboard_url="/rq/job/job-fixture",
        refresh_url="/runs/test-run/test-config/report/deval_details",
        skip_cache=False,
    )
    return env


@pytest.fixture(scope="module")
def jinja_env() -> Environment:
    """Share the template cache across cases that read the default context."""
    return _build_jinja_env()


@pytest.fixture
def mutable_jinja_env() -> Environment:
    """Provide fresh globals, filters, and nested context for cases that modify them."""
    return _build_jinja_env()
