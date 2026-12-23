from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from bs4 import BeautifulSoup
from jinja2 import Environment

from wepppy.nodb.core.ron import Ron, RonViewModel
from wepppy.nodb.project_config_snapshot import (
    materialize_preset_snapshot,
    resolve_preset_snapshot,
)

from .environment import _run_request, _template_user


def _render_signed_in_run_header(
    jinja_env: Environment, *roles: str, **context: object
) -> str:
    user = _template_user(*roles, authenticated=True)
    return jinja_env.get_template("header/_run_header_fixed.htm").render(
        user=user, current_user=user, request=_run_request(), **context
    )


@pytest.mark.parametrize("template_name", [
    "header/_run_header_fixed.htm", "reports/_base_report.htm", "reports/_page_container.htm",
])
@pytest.mark.parametrize("authenticated", [False, True])
def test_more_menu_starts_disabled_until_project_is_ready(jinja_env, template_name, authenticated):
    user = _template_user(authenticated=authenticated)
    rendered = jinja_env.get_template(template_name).render(
        user=user, current_user=user, request=_run_request(),
    )
    header = BeautifulSoup(rendered, "html.parser").select_one(".wc-run-header")
    pending = header.select_one("button[data-project-more-loading][disabled]")
    assert pending is not None and pending.get_text(" ", strip=True) == "More Loading…"
    assert pending.select_one('svg[aria-hidden="true"]') is not None
    menu = header.select_one("details[data-project-more][hidden]")
    assert menu is not None and not menu.has_attr("open")
    assert menu.summary.get_text(strip=True) == "More"
    assert "GL Dashboard" in menu.get_text()
    assert (menu.select_one("#checkbox_ttl_disabled") is not None) is authenticated
    assert not header.select(".wc-run-header__mods[hidden]")


def test_run_header_hides_team_public_readonly_for_anonymous(jinja_env: Environment) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    anon_user = _template_user(authenticated=False)
    request = _run_request()

    rendered = template.render(
        user=anon_user,
        current_user=anon_user,
        request=request,
    )

    assert 'data-modal-open="teamModal"' not in rendered
    assert 'id="checkbox_readonly"' not in rendered
    assert 'id="checkbox_public"' not in rendered


@pytest.fixture
def header_ron_view_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "true")

    def build(mode: str, manifest_state: str = "valid"):
        if mode == "flattened":
            candidate = resolve_preset_snapshot("eu-disturbed", {}, source_revision="test-revision")
            materialize_preset_snapshot(tmp_path, candidate)
            manifest = tmp_path / "config-manifest.json"
            if manifest_state == "missing":
                manifest.unlink()
            elif manifest_state == "malformed":
                manifest.write_text("{", encoding="utf-8")
            elif manifest_state == "empty":
                manifest.write_text("", encoding="utf-8")
        # A cold Ron exercises the real reader without initializing model components.
        ron = Ron.__new__(Ron)
        ron.wd = str(tmp_path)
        ron._config = "eu-disturbed.cfg"
        ron._name = ""
        ron._mods = []
        ron._map = None
        assert ron.project_config_status.mode == "legacy"
        view_model = RonViewModel(ron)
        assert view_model.project_config_status.mode == mode
        return view_model

    return build


@pytest.mark.parametrize("manifest_state", ["valid", "missing", "malformed", "empty"])
def test_run_header_project_config_update_modal_is_accessible_and_dormant(
    jinja_env: Environment, manifest_state: str, header_ron_view_model,
) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    auth_user = _template_user(authenticated=True)
    request = SimpleNamespace(view_args={"runid": "parent;;omni;;child", "config": "config"})

    rendered = template.render(
        user=auth_user, current_user=auth_user, request=request,
        current_ron=header_ron_view_model("flattened", manifest_state),
    )

    for token in (
        "data-project-config-update",
        "data-project-config-update-open",
        'id="projectConfigUpdateModal"',
        'role="dialog"',
        'aria-modal="true"',
        'aria-labelledby="projectConfigUpdateTitle"',
        'aria-describedby="projectConfigUpdateDescription"',
        "Review every configuration addition and capability-authority change",
        'data-project-config-update-status role="status" aria-live="polite"',
        'data-project-config-update-error',
        '<th scope="col">Section</th>',
        '<th scope="col">Source revision</th>',
        "Capability-authority changes",
        'type="checkbox" data-project-config-update-acknowledgment-checkbox',
        'data-project-config-update-reload hidden>Reload run to continue',
        "I understand that refreshing capability authority changes this project's modeling envelope, diminishes strict provenance continuity with its original configuration, and may expose Preview or otherwise unstable features.",
    ):
        assert token in rendered
    assert 'data-project-config-update\n' in rendered
    assert 'data-modal hidden' in rendered
    assert rendered.index("ARCHIVE") < rendered.index("data-project-config-update")


def test_legacy_run_header_omits_project_config_update_workflow(
    jinja_env: Environment, header_ron_view_model,
) -> None:
    rendered = jinja_env.get_template("header/_run_header_fixed.htm").render(
        current_ron=header_ron_view_model("legacy"),
    )

    assert "data-project-config-update" not in rendered
    assert 'id="projectConfigUpdateModal"' not in rendered
    assert "project-config/update-availability" not in rendered


def test_run_header_shows_team_public_readonly_for_authenticated_user(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(jinja_env)

    assert 'data-modal-open="teamModal"' in rendered
    assert 'id="checkbox_readonly"' in rendered
    assert 'id="checkbox_public"' in rendered


def test_run_header_hides_poweruser_launcher_for_ordinary_user(jinja_env: Environment) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    ordinary_user = SimpleNamespace(has_role=lambda role: False, roles=["User"], is_authenticated=True)
    request = _run_request()

    rendered = template.render(user=ordinary_user, current_user=ordinary_user, request=request)

    assert 'data-modal-open="puModal"' not in rendered


def test_run_header_renders_project_mutation_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    user = _template_user("PowerUser", authenticated=True)
    request = _run_request()
    ron = SimpleNamespace(
        mods=["disturbed"], runid="test-run", config_stem="test-config",
        nodb_version=3, name="Project A", scenario="Baseline", readonly=True,
        public=True, srid=None,
    )
    rendered = template.render(
        user=user, current_user=user, request=request, current_ron=ron, ron=ron,
        current_ttl=SimpleNamespace(user_disabled=True),
        header_mod_options=[{"id": "disturbed", "label": "Disturbed"}],
    )

    assert 'id="input_name"' in rendered
    assert 'name="input_name"' in rendered
    assert 'data-project-field="name"' in rendered
    assert 'id="input_scenario"' in rendered
    assert 'name="input_scenario"' in rendered
    assert 'data-project-field="scenario"' in rendered
    assert 'data-project-mod="disturbed"' in rendered
    assert re.search(r'id="checkbox_readonly"[^>]*checked', rendered)
    assert re.search(r'id="checkbox_public"[^>]*checked', rendered)
    assert re.search(r'id="checkbox_ttl_disabled"[^>]*checked', rendered)


def test_run_header_omits_standalone_runner_toggles(jinja_env: Environment) -> None:
    from wepppy.weppcloud.feature_registry.runtime import build_header_mod_options

    user = _template_user("Root", authenticated=True)
    mods = {"culvert_runner", "batch_runner", "omni"}
    ron = SimpleNamespace(
        mods=mods, runid="test-run", config_stem="test-config", nodb_version=3,
        name="Project A", scenario="Baseline", readonly=False, public=True, srid=None,
    )
    rendered = jinja_env.get_template("header/_run_header_fixed.htm").render(
        user=user, current_user=user, current_ron=ron, ron=ron,
        request=_run_request(),
        current_ttl=SimpleNamespace(user_disabled=True),
        header_mod_options=build_header_mod_options(
            active_mods=mods, user=user, is_wbt=True, include_all=True,
        ),
    )
    assert 'data-project-mod="culvert_runner"' not in rendered
    assert 'data-project-mod="batch_runner"' not in rendered
    assert 'data-project-mod="omni"' in rendered


def test_run_header_renders_interface_maturity_badge_without_mod_dropdown_badges(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        "Admin",
        current_ron_mods=["openet_ts", "disturbed"],
        run_config_maturity_label="Stable",
        run_config_maturity_href="/mock/usersum.view_markdown#feature-maturity-labels",
        header_mod_options=[
            {"id": "openet_ts", "label": "OpenET Time Series", "maturity_badge": "Preview"},
            {"id": "rusle", "label": "RUSLE", "maturity_badge": "Preview"},
        ],
    )

    assert "OpenET Time Series" in rendered
    assert "RUSLE" in rendered
    assert "Feature maturity: Preview" not in rendered
    assert "Stable" in rendered
    assert rendered.count('href="/mock/usersum.view_markdown#feature-maturity-labels"') == 1


@pytest.mark.parametrize(
    "template_name",
    ("header/_run_header_fixed.htm", "reports/_base_report.htm"),
)
def test_run_header_shows_projection_pill_only_after_map_assignment(
    jinja_env: Environment,
    template_name: str,
) -> None:
    template = jinja_env.get_template(template_name)
    anon_user = _template_user(authenticated=False)
    request = _run_request()
    base_ron = {
        "mods": [],
        "runid": "test-run",
        "config_stem": "test-config",
        "nodb_version": 3,
        "name": "",
        "scenario": "",
        "readonly": False,
        "public": False,
    }

    unassigned_ron = SimpleNamespace(**base_ron, srid=None)
    assigned_ron = SimpleNamespace(**base_ron, srid=32611)
    unassigned = template.render(
        user=anon_user,
        current_user=anon_user,
        request=request,
        current_ron=unassigned_ron,
        ron=unassigned_ron,
    )
    assigned = template.render(
        user=anon_user,
        current_user=anon_user,
        request=request,
        current_ron=assigned_ron,
        ron=assigned_ron,
    )

    assert "data-project-projection" not in unassigned
    assert 'data-project-projection="EPSG:32611"' in assigned
    assert ">EPSG:32611</span>" in assigned


def test_run_header_renders_accessible_config_summary_after_projection(
    jinja_env: Environment,
) -> None:
    template = jinja_env.overlay(autoescape=True).get_template("header/_run_header_fixed.htm")
    auth_user = _template_user(authenticated=True)
    ron = SimpleNamespace(
        mods=[],
        runid="parent;;omni;;child",
        config_stem="config",
        nodb_version=3,
        name="",
        scenario="",
        readonly=False,
        public=False,
        srid=32611,
    )
    summary = {
        "locale_id": "continental-us",
        "rows": (
            ("Locale", "continental-us"),
            ("Delineation Backend", "wbt"),
            ("Representation", "Multiple OFE"),
            ("DEM Data Source", "usgs-ned1-2024"),
            ("Cell Size (m)", "10"),
            ("CLIGEN Database", "unsafe<script>"),
        ),
    }

    rendered = template.render(
        user=auth_user,
        current_user=auth_user,
        current_ron=ron,
        request=SimpleNamespace(
            view_args={"runid": "parent;;omni;;child", "config": "config"}
        ),
        run_config_summary=summary,
    )

    assert rendered.index("data-project-projection") < rendered.index("data-project-locale")
    assert 'data-project-locale="continental-us"' in rendered
    assert "locale: continental-us" in rendered
    assert 'data-modal-open="configSummaryModal"' in rendered
    assert 'id="configSummaryModal" data-modal hidden' in rendered
    assert 'aria-labelledby="configSummaryTitle"' in rendered
    assert 'aria-describedby="configSummaryDescription"' in rendered
    assert '<div class="wc-summary-pane">' in rendered
    assert '<dl class="wc-summary-pane__list">' in rendered
    assert "unsafe&lt;script&gt;" in rendered
    assert "unsafe<script>" not in rendered

    terms = re.findall(r'<dt class="wc-summary-pane__term">([^<]+)</dt>', rendered)
    assert terms == [
        "Locale",
        "Delineation Backend",
        "Representation",
        "DEM Data Source",
        "Cell Size (m)",
        "CLIGEN Database",
    ]
    assert rendered.count('class="wc-summary-pane__definition"') == 6


def test_run_header_omits_config_summary_without_target_context(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    anon_user = _template_user(authenticated=False)
    ron = SimpleNamespace(
        mods=[],
        runid="test-run",
        config_stem="disturbed9002",
        nodb_version=3,
        name="",
        scenario="",
        readonly=False,
        public=False,
        srid=32611,
    )

    rendered = template.render(
        user=anon_user,
        current_user=anon_user,
        current_ron=ron,
        request=SimpleNamespace(
            view_args={"runid": "test-run", "config": "disturbed9002"}
        ),
        run_config_summary=None,
        playwright_load_all=True,
    )

    assert "data-project-locale" not in rendered
    assert "configSummaryModal" not in rendered
    assert "Config Summary" not in rendered


def test_run_header_keeps_config_summary_when_locale_is_unavailable(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("header/_run_header_fixed.htm")
    anon_user = _template_user(authenticated=False)
    ron = SimpleNamespace(
        mods=[],
        runid="test-run",
        config_stem="config",
        nodb_version=3,
        name="",
        scenario="",
        readonly=False,
        public=False,
        srid=None,
    )
    summary = {
        "locale_id": None,
        "rows": (
            ("Locale", "Not available"),
            ("Delineation Backend", "Not available"),
            ("Representation", "Not available"),
            ("DEM Data Source", "Not available"),
            ("Cell Size (m)", "Not available"),
            ("CLIGEN Database", "Not available"),
        ),
    }

    rendered = template.render(
        user=anon_user,
        current_user=anon_user,
        current_ron=ron,
        request=SimpleNamespace(view_args={"runid": "test-run", "config": "config"}),
        run_config_summary=summary,
    )

    assert "data-project-locale" not in rendered
    assert 'data-modal-open="configSummaryModal"' in rendered
    assert rendered.count("Not available") == 6


def test_run_header_hides_rusle_mod_when_disturbed_not_enabled(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=[],
        header_mod_options=[{"id": "features_export", "label": "Features Export"}],
    )

    assert 'data-project-mod="rusle"' not in rendered
    assert 'data-modal-open="disturbedModal"' not in rendered


def test_run_header_shows_rusle_mod_when_disturbed_enabled(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=["disturbed", "rusle"],
        watershed=SimpleNamespace(delineation_backend_is_wbt=True),
        header_mod_options=[
            {"id": "rusle", "label": "RUSLE", "maturity_badge": "Preview"},
        ],
    )

    assert 'data-project-mod="rusle"' in rendered
    assert 'data-modal-open="disturbedModal"' in rendered


def test_run_header_hides_rusle_mod_for_topaz_backend(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=["disturbed", "rusle"],
        watershed=SimpleNamespace(delineation_backend_is_wbt=False),
    )

    assert 'data-project-mod="rusle"' not in rendered


def test_run_header_includes_features_export_mod_toggle(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=[],
        header_mod_options=[{"id": "features_export", "label": "Features Export"}],
    )

    assert 'data-project-mod="features_export"' in rendered


def test_run_header_renders_unauthorized_omni_contrasts_reason_below_label(
    jinja_env: Environment,
) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=[],
        header_mod_options=[
            {
                "id": "omni_contrasts",
                "label": "Omni Contrasts",
                "authorized": False,
                "requires_features": ["omni"],
                "toggle_enabled": False,
                "disabled_reason": "Not Authorized",
            }
        ],
    )

    assert 'data-project-mod="omni_contrasts"' in rendered
    assert 'data-project-mod-authorized="false"' in rendered
    assert 'data-project-mod-requires="omni"' in rendered
    assert 'data-project-mod-reason="omni_contrasts"' in rendered
    assert 'class="wc-run-header__toggle wc-run-header__mod-toggle"' in rendered
    assert 'class="wc-run-header__mod-copy"' in rendered
    assert 'class="wc-run-header__mod-reason"' in rendered
    assert "disabled" in rendered
    assert rendered.index("Omni Contrasts") < rendered.index("Not Authorized")


def test_run_header_includes_geneva_mod_toggle(jinja_env: Environment) -> None:
    rendered = _render_signed_in_run_header(
        jinja_env,
        current_ron_mods=[],
        header_mod_options=[{"id": "geneva", "label": "Geneva"}],
    )

    assert 'data-project-mod="geneva"' in rendered


@pytest.mark.parametrize('template_name', ['header/_run_header_fixed.htm', 'reports/_base_report.htm'])
@pytest.mark.parametrize('roles', [[], ['User'], ['Dev'], ['PowerUser'], ['Admin'], ['Root']])
@pytest.mark.parametrize('authenticated', [True, False])
def test_ttl_header_control_available_to_all_signed_in_users(jinja_env, template_name, roles, authenticated):
    user = SimpleNamespace(has_role=lambda role: role in roles, roles=roles, is_authenticated=authenticated)
    rendered = jinja_env.get_template(template_name).render(
        user=user, current_user=user,
        request=_run_request())
    assert ('id="checkbox_ttl_disabled"' in rendered) is authenticated


@pytest.mark.parametrize('template_name', ['header/_run_header_fixed.htm', 'reports/_base_report.htm'])
@pytest.mark.parametrize('ttl,message', [
    (None, 'Automatic deletion status is unavailable'),
    ({'policy': 'disabled', 'user_disabled': True}, 'Automatic deletion is disabled'),
    ({'policy': 'excluded', 'user_disabled': False}, 'Automatic deletion is disabled'),
    ({'policy': 'rolling_90d', 'expires_at': '2027-01-02T00:00:00Z'}, 'Automatic deletion is enabled for'),
])
def test_automatic_deletion_header_status_and_contextual_help(jinja_env, template_name, ttl, message):
    user = _template_user(authenticated=True)
    rendered = jinja_env.get_template(template_name).render(user=user, current_user=user, current_ttl=ttl)
    assert message in rendered
    assert 'Disable automatic deletion' in rendered
    assert 'How to keep your project' in rendered
    assert 'aria-describedby="automatic-deletion-help"' in rendered
    assert 'data-project-ttl-status' in rendered


@pytest.mark.parametrize("developer_mode", [None, False, True])
def test_run_header_developer_indicator_uses_current_view_model(
    mutable_jinja_env: Environment, developer_mode: bool | None,
) -> None:
    # The component gallery supplies only current_ron, unlike run pages.
    del mutable_jinja_env.globals["ron"]
    view = mutable_jinja_env.globals["current_ron"]
    if developer_mode is not None:
        view.developer_mode = developer_mode
    rendered = mutable_jinja_env.get_template("header/_run_header_fixed.htm").render()
    indicator = re.search(r"<span data-project-developer-indicator ([^>]*)>", rendered)
    assert indicator is not None
    assert ("hidden" in indicator.group(1)) is (developer_mode is not True)


@pytest.mark.parametrize("protected", [False, True])
@pytest.mark.parametrize("name", ["header/_run_header_fixed.htm", "controls/wepp_reports.htm"])
def test_live_gl_dashboard_entries_show_fork_availability(jinja_env, protected, name):
    def project_url(endpoint, **_kwargs):
        return "/project-dashboard" if endpoint == "gl_dashboard.gl_dashboard" else "/project"

    html = jinja_env.get_template(name).render(
        fork_status=protected,
        fork_query_blocked=protected,
        runid="ab-fork",
        config="cfg",
        url_for_run=project_url,
        climate=SimpleNamespace(is_single_storm=False, ss_batch_storms=None, mods=set()),
        prep=SimpleNamespace(has_sbs=False),
        run_results_title="Run Results",
    )
    assert ('href="/project-dashboard"' in html) is not protected
    assert ("GL Dashboard is unavailable while this fork is incomplete." in html) is protected
