from __future__ import annotations

import itertools
import re
from types import SimpleNamespace

import pytest
from jinja2 import Environment

from .environment import (
    COMMAND_BAR_TEMPLATE_ROOT,
    REPO_ROOT,
    ROUTES_ROOT,
    TEMPLATE_ROOT,
)


def test_readme_editor_renders_fixed_actions_state_and_safe_bootstrap(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("readme_editor.htm").render(
        runid='run-</script><script id="run-injection">',
        config='cfg-";window.configInjection=true;//',
        initial_markdown="# Project notes",
        initial_html="<h1>Project notes</h1>",
        editor_client_uuid='client-</script><script id="uuid-injection">',
        ron=SimpleNamespace(name="Named run", scenario="Base"),
    )

    assert 'id="readme-editor"' in rendered
    assert 'id="readme-preview"' in rendered
    assert 'id="readme-lock-overlay"' in rendered
    assert 'id="readme-lock-reload"' in rendered
    assert "># Project notes</textarea>" in rendered
    assert "<h1>Project notes</h1>" in rendered
    assert 'const runid = "run-\\u003c/script\\u003e' in rendered
    assert 'const clientUuid = "client-\\u003c/script\\u003e' in rendered
    assert "Changes are saved automatically and on Ctrl+S." in rendered


def test_readme_view_renders_permission_aware_action_and_safe_html(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("readme_view.htm").render(
        readme_html="<h1>Safe rendered README</h1>",
        can_edit=True,
        ron=SimpleNamespace(name="Named run", scenario="Scenario"),
    )

    assert "<h1>Safe rendered README</h1>" in rendered
    assert "README.md" in rendered
    assert ">Edit</a>" in rendered
    assert "Named run" in rendered
    assert "Scenario" in rendered
    assert rendered.count('data-command-bar') == 1

    view_only = jinja_env.get_template("readme_view.htm").render(
        readme_html="<p>View only</p>",
        can_edit=False,
        ron=SimpleNamespace(name="", scenario="", readonly=True),
    )
    assert ">Edit</a>" not in view_only


def test_rq_info_details_renders_separate_queue_panels_and_escaped_metadata(
    jinja_env: Environment,
) -> None:
    hostile = '<script id="rq-injection">alert(1)</script>'
    hostile_attribute = 'default" onmouseover="alert(1)'
    hostile_job_id = 'job-default" onclick="alert(1)'
    hostile_runid = 'run-default" onclick="alert(1)'
    rendered = jinja_env.overlay(autoescape=True).get_template("info_details.htm").render(
        subtitle="Static snapshot",
        actions=[],
        active_job_groups=[
            {
                "name": hostile_attribute,
                "jobs": [
                    {
                        "state": "started",
                        "queue": hostile_attribute,
                        "worker": hostile,
                        "job_id": hostile_job_id,
                        "func_name": hostile,
                        "runid": hostile_runid,
                        "submitter": hostile,
                        "enqueued_at": "2026-07-28T10:00:00Z",
                        "started_at": "2026-07-28T10:01:00Z",
                    }
                ],
            },
            {"name": "batch", "jobs": []},
        ],
        recent_jobs=[],
        failed_jobs=[],
        failed_lookback_seconds=86400,
        url_for_run=lambda endpoint, **kwargs: (
            f"/job/{kwargs['job_id']}"
            if "job_id" in kwargs
            else f"/run/{kwargs['runid']}"
        ),
    )

    assert 'data-active-queue="default&#34; onmouseover=&#34;alert(1)"' in rendered
    assert rendered.index("data-active-queue=") < rendered.index(
        'data-active-queue="batch"'
    )
    assert "Active Jobs - <code>default&#34; onmouseover=&#34;alert(1)</code> Queue" in rendered
    assert "Active Jobs - <code>batch</code> Queue" in rendered
    assert 'href="/job/job-default&#34; onclick=&#34;alert(1)"' in rendered
    assert 'href="/run/run-default&#34; onclick=&#34;alert(1)"' in rendered
    assert '" onmouseover="' not in rendered
    assert '" onclick="' not in rendered
    assert hostile not in rendered
    assert "&lt;script id=&#34;rq-injection&#34;&gt;" in rendered
    assert 'target="_blank" rel="noopener"' in rendered
    batch_panel = rendered.split('data-active-queue="batch"', 1)[1]
    assert "(none)" in batch_panel
    assert "<h2>Recently Completed Jobs</h2>" in rendered
    assert "<h2>Failed Jobs (Last 24 Hours)</h2>" in rendered


def test_command_bar_clear_locks_uses_csrf_protected_post() -> None:
    source = (
        ROUTES_ROOT / "command_bar/static/command-bar.js"
    ).read_text(encoding="utf-8")
    clear_locks = source[source.index("clearLocks() {"):source.index("clearDirectoryLocks() {")]

    assert "method: 'POST'" in clear_locks
    assert "credentials: 'same-origin'" in clear_locks
    assert "headers: csrfHeaders(" in clear_locks
    assert "method: 'GET'" not in clear_locks


@pytest.mark.parametrize(
    ("authenticated", "undisturbify", "skip_wepp_runs_output", "skip_omni"),
    [(True, *values) for values in itertools.product((False, True), repeat=3)]
    + [(False, False, True, True)],
)
def test_fork_console_renders_exact_auth_cap_and_option_contract(
    jinja_env: Environment,
    authenticated: bool,
    undisturbify: bool,
    skip_wepp_runs_output: bool,
    skip_omni: bool,
) -> None:
    current_user = SimpleNamespace(
        is_authenticated=authenticated,
        has_role=lambda role: False,
        roles=[],
    )
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "rq-fork-console.htm"
    ).render(
        current_user=current_user,
        user=current_user,
        runid='source"><img data-injected src=x>',
        config='cfg"><script>alert(1)</script>',
        undisturbify=undisturbify,
        can_undisturbify=True,
        can_skip_omni=True,
        skip_wepp_runs_output=skip_wepp_runs_output,
        skip_omni_scenarios_contrasts=skip_omni,
        rq_engine_token="<rq-token>" if authenticated else None,
        cap_base_url="/cap",
        cap_asset_base_url="/cap/assets",
        cap_site_key="<site-key>",
        static_url=lambda path: f"/static/{path}",
        url_for_run=lambda *args, **kwargs: "/runs/source/cfg",
    )

    assert '<img data-injected src=x>' not in rendered
    assert "<script>alert(1)</script>" not in rendered
    expected_undisturbify = "true" if undisturbify else "false"
    assert f'data-undisturbify="{expected_undisturbify}"' in rendered
    expected_skip = "true" if skip_wepp_runs_output else "false"
    assert f'data-skip-wepp-runs-output="{expected_skip}"' in rendered
    expected_skip_omni = "true" if skip_omni else "false"
    assert f'data-skip-omni-scenarios-contrasts="{expected_skip_omni}"' in rendered
    undisturbify_checked = re.search(
        r'<input\b[^>]*id="undisturbify_checkbox"[^>]*\bchecked\b',
        rendered,
    )
    skip_checked = re.search(
        r'<input\b[^>]*id="skip_wepp_runs_output_checkbox"[^>]*\bchecked\b',
        rendered,
    )
    skip_omni_checked = re.search(
        r'<input\b[^>]*id="skip_omni_scenarios_contrasts_checkbox"[^>]*\bchecked\b',
        rendered,
    )
    assert bool(undisturbify_checked) is undisturbify
    assert bool(skip_checked) is skip_wepp_runs_output
    assert bool(skip_omni_checked) is skip_omni
    if authenticated:
        assert 'data-rq-engine-token="&lt;rq-token&gt;"' in rendered
        assert 'data-cap-required="false"' in rendered
        assert 'name="cap_token"' not in rendered
        assert "/cap/assets/widget.js" not in rendered
    else:
        assert 'data-rq-engine-token=""' in rendered
        assert 'data-cap-required="true"' in rendered
        assert 'name="cap_token" value="" data-cap-token' in rendered
        assert 'id="submit_button"' in rendered
        assert "disabled" in rendered
        assert "/cap/assets/widget.js" in rendered
        assert "/cap/assets/floating.js" in rendered


@pytest.mark.parametrize("can_undisturbify,can_skip_omni", itertools.product((False, True), repeat=2))
def test_fork_console_disables_unavailable_options_with_explanations(
    jinja_env, can_undisturbify, can_skip_omni,
):
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "controls/fork_console_control.htm"
    ).render(
        current_user=SimpleNamespace(is_authenticated=True),
        runid="source", config="cfg", undisturbify=True,
        skip_omni_scenarios_contrasts=True, skip_wepp_runs_output=True,
        can_undisturbify=can_undisturbify, can_skip_omni=can_skip_omni,
    )
    for field, enabled, explanation in (
        ("undisturbify_checkbox", can_undisturbify, "No SBS map to remove."),
        ("skip_omni_scenarios_contrasts_checkbox", can_skip_omni, "No Omni scenarios or contrasts to skip."),
    ):
        tag = re.search(r'<input\b[^>]*id="' + field + r'"[^>]*>', rendered).group()
        assert bool(re.search(r"\bdisabled=", tag)) is not enabled
        assert bool(re.search(r"\bchecked\b", tag)) is enabled
        if not enabled:
            assert f'aria-describedby="{field}_help"' in tag
            assert explanation in rendered
    assert f'data-undisturbify="{str(can_undisturbify).lower()}"' in rendered
    assert f'data-skip-omni-scenarios-contrasts="{str(can_skip_omni).lower()}"' in rendered
    skip_tag = re.search(r'<input\b[^>]*id="skip_wepp_runs_output_checkbox"[^>]*>', rendered).group()
    assert "disabled" not in skip_tag
    assert "checked" in skip_tag


def test_archive_console_renders_exact_authorized_urls_and_escaped_identity(
    jinja_env: Environment,
) -> None:
    current_user = SimpleNamespace(
        is_authenticated=True,
        is_anonymous=False,
        has_role=lambda role: False,
        roles=[],
    )
    runid = 'source"><img data-injected src=x>'
    config = 'cfg"><script>alert(1)</script>'
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "rq-archive-dashboard.htm"
    ).render(
        current_user=current_user,
        user=current_user,
        runid=runid,
        config=config,
        static_url=lambda path: f"/static/{path}",
        url_for=lambda endpoint, **values: f"/static/{values.get('filename', '')}",
        url_for_run=lambda endpoint, **values: (
            f"/runs/{values['runid']}/{values['config']}/archives"
            if endpoint == "archive.rq_archive_list"
            else f"/runs/{values['runid']}/{values['config']}"
        ),
    )

    escaped_runid = runid.replace('"', "&#34;").replace("<", "&lt;").replace(">", "&gt;")
    assert '<img data-injected src=x>' not in rendered
    assert "<script>alert(1)</script>" not in rendered
    assert 'data-controller="archive-dashboard"' in rendered
    assert f'data-runid="{escaped_runid}"' in rendered
    assert 'data-user-anonymous="false"' in rendered
    assert "/rq-engine/api/runs/source&#34;&gt;&lt;img data-injected src=x&gt;/" in rendered
    assert "/archive" in rendered
    assert "/restore-archive" in rendered
    assert "/delete-archive" in rendered
    assert 'id="archive_comment"' in rendered
    assert 'maxlength="40"' in rendered
    assert 'id="archive_button"' in rendered
    assert 'id="refresh_button"' in rendered
    assert "/static/js/controllers-gl.js" in rendered
    assert "/static/js/controllers_gl_stale_check.js" in rendered
    assert "/static/js/console_utils.js" in rendered
    assert "/static/js/status_stream.js" in rendered
    assert "/static/js/archive_console.js" in rendered


def test_run_sync_console_renders_exact_admin_contract_and_escaped_config(
    jinja_env: Environment,
) -> None:
    token = 'token"><img data-token src=x>'
    target_root = '/wc1/runs"><script data-root>alert(1)</script>'
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "rq-run-sync-dashboard.htm"
    ).render(
        default_target_root=target_root,
        status_channel_suffix="run_sync",
        migrations_channel_suffix="migrations",
        rq_engine_token=token,
        static_url=lambda path: f"/static/{path}",
    )

    assert '<img data-token src=x>' not in rendered
    assert "<script data-root>alert(1)</script>" not in rendered
    assert 'data-controller="run-sync-dashboard"' in rendered
    assert 'data-api-url="/rq-engine/api/run-sync"' in rendered
    assert 'data-status-url="/rq-engine/api/run-sync/status"' in rendered
    assert 'data-default-host="wepp.cloud"' in rendered
    assert 'data-status-channel="run_sync"' in rendered
    assert 'data-migrations-channel="migrations"' in rendered
    assert "token&#34;&gt;&lt;img data-token src=x&gt;" in rendered
    assert 'id="source_host"' in rendered
    assert 'name="source_host"' in rendered
    assert 'value="wepp.cloud"' in rendered
    assert 'id="runid"' in rendered
    assert 'name="runid"' in rendered
    assert 'id="target_root"' in rendered
    assert 'name="target_root"' in rendered
    assert "/wc1/runs&#34;&gt;&lt;script data-root&gt;alert(1)&lt;/script&gt;" in rendered
    assert 'id="owner_email"' in rendered
    assert 'name="owner_email"' in rendered
    assert 'id="source_run_token"' in rendered
    assert 'name="source_run_token"' in rendered
    assert 'autocomplete="off"' in rendered
    assert 'id="run_migrations"' in rendered
    assert 'name="run_migrations"' in rendered
    assert 'id="archive_before"' in rendered
    assert 'name="archive_before"' in rendered
    assert 'id="run_sync_job_hint"' in rendered
    assert 'data-job-hint' in rendered
    assert 'id="run_sync_submit"' in rendered
    assert "/static/js/controllers-gl.js" in rendered
    assert "/static/js/controllers_gl_stale_check.js" in rendered


def test_bootstrap_control_renders_privileged_lifecycle_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/bootstrap_pure.htm")
    admin = SimpleNamespace(has_role=lambda role: role == "Admin")
    rendered = template.render(user=admin, swat=True)

    for marker in (
        'data-bootstrap-action="enable"', 'data-bootstrap-action="mint"',
        'data-bootstrap-action="checkout"', 'data-bootstrap-action="disable"',
        'data-wepp-action="run-noprep"', 'data-wepp-action="run-swat-noprep"',
        'id="bootstrap_clone_command"', 'id="bootstrap_commit_select"',
    ):
        assert marker in rendered


def test_dss_export_control_renders_mode_and_enqueue_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/dss_export_pure.htm")
    rendered = template.render(
        wepp=SimpleNamespace(dss_export_mode=2, dss_start_date="01/01/1", dss_end_date="", dss_export_channel_ids=[12], dss_excluded_channel_orders=[2, 4])
    )
    for marker in ('name="dss_export_mode"', 'name="dss_export_channel_ids"', 'name="dss_export_exclude_order_2"', 'data-action="dss-export-run"', 'id="hint_export_dss"'):
        assert marker in rendered


def test_features_export_template_exposes_required_dom_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/features_export_pure.htm")
    rendered = template.render(
        features_export_submit_url="/rq-engine/api/runs/test-run/test-config/export/features",
        features_export_profile_resolve_url="/rq-engine/api/runs/test-run/test-config/export/features/profile/resolve",
        features_export_download_url_template="/runs/test-run/test-config/download/__ARTIFACT_RELPATH__",
        features_export_catalog_payload={
            "metadata": {},
            "family_order": ["watershed"],
            "family_labels": {"watershed": "Watershed"},
            "layers": [],
            "load_error": None,
        },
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

    for token in (
        'form id="features_export_form"',
        'id="features_export_catalog_data"',
        'id="features_export_bootstrap_data"',
        'data-features-export-group="settings"',
        'data-features-export-group="catalog"',
        'data-features-export-group="scenario-catalog"',
        'data-features-export-group="scopes"',
        'data-features-export-group="temporal"',
        'data-features-export-group="omni"',
        'data-features-export-group="swat"',
        'data-features-export-group="summary"',
        'data-features-export-group="actions"',
        'data-features-export-action="load-profile-preset"',
        'data-features-export-action="load-profile-text"',
        'data-features-export-field="profile-text"',
        'data-features-export-field="tabular-concatenate-tables"',
        'data-features-export-field="tabular-temporal-layout"',
        'data-features-export-tabular-options',
        'data-features-export-geometry-options',
        'data-features-export-validation-alert',
        'id="features_export_results_panel"',
        'id="features_export_status_panel"',
        'id="features_export_status_log"',
        'class="wc-status-panel"',
        'class="wc-status-panel__log"',
        'id="features_export_stacktrace_panel"',
        'id="features_export_stacktrace"',
        'id="hint_run_features_export"',
    ):
        assert token in rendered

    crs_index = rendered.index('data-features-export-field="crs"')
    year_selection_index = rendered.index('for="features_export_temporal_year_selection"')
    temporal_group_index = rendered.index('data-features-export-group="temporal"')
    assert crs_index < year_selection_index < temporal_group_index
    assert "data-features-export-temporal-year-options hidden" not in rendered
    assert "Temporal mode is selected per dataset row." not in rendered

    summary_group_index = rendered.index('data-features-export-group="summary"')
    export_button_index = rendered.index('id="btn_run_features_export"')
    assert summary_group_index < export_button_index
    assert "Unitizer Selections" in rendered
    assert "Unitzer Selections" not in rendered


def test_rq_job_dashboard_renders_identity_actions_and_lifecycle_targets(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("dashboard_pure.htm").render(
        job_id="job-123",
        site_prefix="/weppcloud",
    )

    for token in (
        'data-controller="rq-job-dashboard"',
        'id="job-id"',
        'id="run-id"',
        'id="job-summary"',
        'id="query-count"',
        'id="query-interval"',
        'id="cancel-job"',
        'id="job-dashboard-qr"',
        'id="job-overall-progress"',
        'id="job-dashboard"',
    ):
        assert token in rendered

    assert '<dd class="wc-summary-pane__definition" id="job-id">job-123</dd>' in rendered
    assert 'const jobId = "job-123";' in rendered
    assert 'const sitePrefix = "/weppcloud";' in rendered


def test_run_migration_status_renders_inventory_permissions_and_safe_bootstrap(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("run_0/rq-migration-status.htm").render(
        runid="run-1",
        config="cfg",
        can_migrate=True,
        is_readonly=True,
    )

    for token in (
        'data-controller="migration-status"',
        'class="migration-item needs-migration"',
        'id="create-archive"',
        'id="run-migrations-btn"',
        'id="btn-text"',
        'id="btn-spinner"',
        'id="migration-result"',
        "Load Without Migrating",
        "preserves its read-only state",
    ):
        assert token in rendered

    assert 'id="create-archive" checked' not in rendered
    assert 'const runid = "run-1";' in rendered
    assert 'const config = "cfg";' in rendered

    hostile_rendered = jinja_env.get_template("run_0/rq-migration-status.htm").render(
        runid="</script><script>alert(1)</script>",
        config='cfg";alert(2);//',
        can_migrate=True,
        is_readonly=False,
    )
    assert (
        'const runid = "\\u003c/script\\u003e\\u003cscript\\u003e'
        'alert(1)\\u003c/script\\u003e";'
    ) in hostile_rendered
    assert 'const config = "cfg\\";alert(2);//";' in hostile_rendered
    inline_script = hostile_rendered[hostile_rendered.rfind("<script>") :]
    assert "</script><script>alert(1)</script>" not in inline_script

    readonly_rendered = jinja_env.get_template("run_0/rq-migration-status.htm").render(
        runid="run-1",
        config="cfg",
        can_migrate=False,
        is_readonly=True,
    )
    assert 'id="run-migrations-btn"' not in readonly_rendered
    assert "Load Without Migrating (Read-Only)" in readonly_rendered


def test_command_bar_template_renders_one_initialized_accessible_owner(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("command-bar.htm").render()
    source = (COMMAND_BAR_TEMPLATE_ROOT / "command-bar.htm").read_text(encoding="utf-8")

    assert rendered.count('data-command-bar') == 1
    assert rendered.count('data-command-input') == 2
    assert source.count("command-bar.js") == 1
    assert rendered.count("window.initializeCommandBar();") == 1
    assert 'aria-label="Command bar input"' in rendered
    assert 'aria-label="Wojak chat input"' in rendered


def test_agent_routes_retain_login_and_exact_run_authorization() -> None:
    source = (
        REPO_ROOT / "wepppy/weppcloud/routes/agent.py"
    ).read_text(encoding="utf-8")

    for route in (
        '@agent_bp.route("/runs/<runid>/<config>/agent/chat", methods=["POST"])',
        '@agent_bp.route("/runs/<runid>/<config>/agent/chat/<session_id>", methods=["POST"])',
        '@agent_bp.route("/runs/<runid>/<config>/agent/chat/<session_id>", methods=["DELETE"])',
    ):
        route_index = source.index(route)
        function_index = source.index("\ndef ", route_index)
        decorators = source[route_index:function_index]
        assert "@login_required" in decorators
        assert "@authorize_and_handle_with_exception_factory" in decorators


def test_edit_csv_template_honors_theme_system_assets() -> None:
    edit_csv_source = (TEMPLATE_ROOT / "controls/edit_csv.htm").read_text(encoding="utf-8")

    assert 'class="wc-container wc-container--fluid wc-edit-csv"' in edit_csv_source
    assert "wc-edit-csv__run-link" in edit_csv_source
    assert "meta=editor_meta_html" in edit_csv_source
    assert "url_for_run('run_0.runs0', runid=runid, config=config)" in edit_csv_source
    assert "computeSpreadsheetColumnTargetWidth" in edit_csv_source
    assert "stretchColumnsToTargetWidth" in edit_csv_source
    assert "wc-jexcel-theme" in edit_csv_source
    assert "table.jexcel > thead > tr > td.selected" in edit_csv_source
    assert "table.jexcel > tbody > tr > td.highlight-selected" in edit_csv_source
    assert "table.jexcel > tbody > tr > td.jexcel_row" in edit_csv_source
    assert "table.jexcel > tbody > tr > td {" in edit_csv_source
    assert "controls/_pure_macros.html" in edit_csv_source
    assert "shared/console_macros.htm" in edit_csv_source
    assert "css/ui-foundation.css" in edit_csv_source
    assert "css/themes/all-themes.css" in edit_csv_source
    assert "js/theme.js" in edit_csv_source
    assert 'localStorage.getItem("wc-theme")' in edit_csv_source
    assert "pure-button pure-button-primary" in edit_csv_source


def test_edit_csv_template_renders_run_scoped_shared_editor_contract(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.overlay(autoescape=True).get_template("controls/edit_csv.htm").render(
        runid='run-1"><script>alert(1)</script>',
        config="cfg&variant",
        csv_url="/runs/run-1/cfg/download/disturbed/lookup.csv?lookup=base&x=1",
        save_url="/runs/run-1/cfg/tasks/modify_disturbed?lookup=base&x=1",
        lookup_meta_url="/runs/run-1/cfg/api/disturbed/lookup_meta?lookup=base&x=1",
        lookup_snapshot_url="/runs/run-1/cfg/api/disturbed/lookup_snapshot?lookup=base&x=1",
        session_token_url="/rq-engine/api/runs/run-1/cfg/session-token?x=1&y=2",
        csrf_token=lambda: "csrf-token",
    )

    assert 'meta name="csrf-token" content="csrf-token"' in rendered
    assert 'data-runid="run-1&#34;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"' in rendered
    assert 'data-config="cfg&amp;variant"' in rendered
    assert (
        'data-save-url="/runs/run-1/cfg/tasks/modify_disturbed?lookup=base&amp;x=1"'
        in rendered
    )
    assert (
        'data-lookup-snapshot-url="/runs/run-1/cfg/api/disturbed/lookup_snapshot'
        "?lookup=base&amp;x=1\""
    ) in rendered
    assert 'data-session-token-url="/rq-engine/api/runs/run-1/cfg/session-token?x=1&amp;y=2"' in rendered
    assert 'id="status-banner"' in rendered
    assert 'role="status"' in rendered
    assert 'aria-live="polite"' in rendered
    assert 'id="save"' in rendered and "disabled" in rendered
    assert 'id="reload-current"' in rendered
    assert "https://bossanova.uk/jspreadsheet/v4/jexcel.js" in rendered
    assert "https://jsuites.net/v4/jsuites.js" in rendered
    assert '<script>alert(1)</script>' not in rendered
