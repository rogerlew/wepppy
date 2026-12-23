from __future__ import annotations

import json
import re
from html import unescape
from types import SimpleNamespace

import pytest
from jinja2 import Environment, select_autoescape

from .environment import RUN_0_TEMPLATE_ROOT, TEMPLATE_ROOT, _template_user


def test_team_template_renders_collaboration_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/team_pure.htm")
    rendered = template.render()

    assert 'id="team_form"' in rendered
    assert 'id="adduser-email"' in rendered
    assert 'name="adduser-email"' in rendered
    assert 'data-team-field="email"' in rendered
    assert 'id="btn_adduser"' in rendered
    assert 'data-team-action="invite"' in rendered
    assert 'id="hint_run_team"' in rendered
    assert 'id="team_status_panel"' in rendered
    assert 'id="team_stacktrace_panel"' in rendered


def test_poweruser_panel_parquet_table_links_do_not_append_trailing_slash(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    poweruser = _template_user("PowerUser", authenticated=True)

    def _url_for_run(endpoint: str, **values) -> str:
        if endpoint != "browse.browse_tree":
            return f"/mock/{endpoint}"
        subpath = (values.get("subpath") or "").lstrip("/")
        base = f"/weppcloud/runs/{values['runid']}/{values['config']}/browse/"
        return f"{base}{subpath}" if subpath else base

    rendered = template.render(
        url_for_run=_url_for_run,
        runid="test-run",
        config="test-config",
        browse_watershed_hillslopes_parquet="watershed/hillslopes.parquet",
        browse_watershed_channels_parquet="watershed/channels.parquet",
        browse_landuse_parquet="landuse/landuse.parquet",
        browse_soils_parquet="soils/soils.parquet",
        current_user=poweruser,
        user=poweruser,
    )

    assert 'href="/weppcloud/runs/test-run/test-config/browse/watershed/hillslopes.parquet"' in rendered
    assert 'href="/weppcloud/runs/test-run/test-config/browse/watershed/channels.parquet"' in rendered
    assert 'href="/weppcloud/runs/test-run/test-config/browse/landuse/landuse.parquet"' in rendered
    assert 'href="/weppcloud/runs/test-run/test-config/browse/soils/soils.parquet"' in rendered


def test_poweruser_panel_no_longer_renders_disturbed_lookup_actions(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    rendered = template.render(
        ron=SimpleNamespace(
            mods={"disturbed"},
            runid="test-run",
            config_stem="test-config",
            name="",
            scenario="",
            profile_recorder_assembler_enabled=False,
        ),
    )

    assert "Modify Disturbed Parameters" not in rendered
    assert "Reset Disturbed Parameters" not in rendered
    assert "Load Extended Disturbed Parameters" not in rendered
    assert "Disturbed Parameters Doc" not in rendered
    assert 'data-disturbed-action="reset-lookup"' not in rendered
    assert 'data-disturbed-action="load-extended-lookup"' not in rendered


def test_poweruser_panel_hides_run_token_controls_for_non_admin(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    non_admin = SimpleNamespace(has_role=lambda role: False, roles=["User"], is_authenticated=True)
    rendered = template.render(current_user=non_admin, user=non_admin)

    assert "Mint Run Token" not in rendered
    assert 'data-run-token-root' not in rendered
    assert 'data-run-token-action="mint"' not in rendered


def test_poweruser_panel_is_not_rendered_for_ordinary_user(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    ordinary_user = SimpleNamespace(
        has_role=lambda role: False,
        roles=["User"],
        is_authenticated=True,
    )

    rendered = template.render(current_user=ordinary_user, user=ordinary_user)

    assert 'id="puModal"' not in rendered
    assert 'data-project-action="clear-locks"' not in rendered
    assert "navigator.serviceWorker.register" not in rendered


def test_poweruser_panel_renders_for_poweruser_without_admin_only_token(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    poweruser = _template_user("PowerUser", authenticated=True)
    rendered = template.render(current_user=poweruser, user=poweruser)

    assert 'id="puModal"' in rendered
    assert 'data-project-action="clear-locks"' in rendered
    assert "Mint Run Token" not in rendered


def test_poweruser_panel_renders_landuse_catalog_and_map_links(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    poweruser = _template_user("PowerUser", authenticated=True)

    def _url_for_run(endpoint: str, **values) -> str:
        return f"/runs/{values.get('runid', 'test-run')}/{values.get('config', 'test-config')}/{endpoint}"

    rendered = template.render(
        runid="test-run",
        config="test-config",
        url_for_run=_url_for_run,
        current_user=poweruser,
        user=poweruser,
    )

    assert "Landuse User-Defined" in rendered
    assert "Landuse Map" in rendered
    assert "/runs/test-run/test-config/landuse.view_landuse_user_defined" in rendered
    assert "/runs/test-run/test-config/landuse.view_landuse_map" in rendered


def test_poweruser_panel_shows_run_token_controls_for_admin(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/poweruser_panel.htm")
    admin_user = SimpleNamespace(
        has_role=lambda role: role in {"Admin", "Root"},
        roles=["Admin"],
        is_authenticated=True,
    )

    def _url_for_run(endpoint: str, **values) -> str:
        if endpoint == "user.mint_run_token":
            return f"/runs/{values['runid']}/{values['config']}/mint-run-token"
        return f"/mock/{endpoint}"

    rendered = template.render(
        current_user=admin_user,
        user=admin_user,
        runid="test-run",
        config="test-config",
        url_for_run=_url_for_run,
    )

    assert "Mint Run Token" in rendered
    assert 'data-run-token-root' in rendered
    assert 'data-mint-endpoint="/runs/test-run/test-config/mint-run-token"' in rendered
    assert 'data-run-token-action="mint"' in rendered
    assert 'data-run-token-action="copy-token"' in rendered


def test_poweruser_panel_inline_clients_are_guarded_and_idempotent() -> None:
    source = (TEMPLATE_ROOT / "controls/poweruser_panel.htm").read_text(encoding="utf-8")
    toggle_lookup = source.index('const toggle = document.getElementById("notificationToggle");')
    absent_toggle_guard = source.index("if (!toggle || !toggleLabel)", toggle_lookup)
    push_initialization = source.index("await initPush()", absent_toggle_guard)

    assert toggle_lookup < absent_toggle_guard < push_initialization
    assert "root.dataset.runTokenInitialized === 'true'" in source
    assert "root.dataset.runTokenInitialized = 'true'" in source


def test_disturbed_modal_renders_requested_controls(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/disturbed_modal.htm")
    rendered = template.render(
        runid="test-run",
        config="test-config",
        ron=SimpleNamespace(mods={"disturbed"}, developer_mode=True, runid="test-run", config_stem="test-config"),
    )

    assert 'id="disturbedModal"' in rendered
    assert "Landsoil Lookup Parameter Table" in rendered
    assert "Reset Base Landsoil Lookup Table" in rendered
    assert "Load Extended Landsoil Lookup Table" in rendered
    assert "Delete Extended Landsoil Lookup Table" in rendered
    assert 'data-disturbed-action="sync-base-to-extended-lookup"' in rendered
    assert 'data-disturbed-lookup-variant' in rendered
    assert rendered.count('data-disturbed-requires-extended="true"') >= 4
    assert "Extended" in rendered
    assert "Base uses the canonical lookup table." in rendered
    assert "Restore the base lookup CSV to default values." in rendered
    assert "Regenerate the extended table from the current base table values." in rendered
    assert "Modify Base Table" in rendered
    assert "Modify Extended Table" in rendered
    assert ".disturbed-panel__modify-link {" in rendered
    assert "width: 100%;" in rendered
    assert 'href="/usersum/view/weppcloud/disturbed-land-soil-lookup.md"' in rendered
    assert "📄 Disturbed Land Soil Lookup Table Guidance" in rendered


def test_unitizer_modal_renders_persisted_global_and_category_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/unitizer_modal.htm")
    unitizer = SimpleNamespace(
        is_english=None,
        preferences={
            "temperature": "degf",
            "area": "ha",
        },
    )
    precisions = {
        "temperature": {"degc": 2, "degf": 2},
        "area": {"ha": 2, "acre": 2},
    }
    rendered = template.render(
        unitizer_nodb=unitizer,
        precisions=precisions,
        cls_units=lambda value: str(value).replace("/", "_"),
        str_units=lambda value: str(value),
    )

    assert 'id="unitizerModal"' in rendered
    assert 'role="dialog"' in rendered
    assert 'aria-labelledby="unitizerModalTitle"' in rendered
    assert rendered.count('data-modal-dismiss') == 3
    assert rendered.count('name="unit_main_selector"') == 2
    assert 'data-project-unitizer="global"' in rendered
    assert re.search(r'name="unit_main_selector"\s+data-project-unitizer="global"\s+value="0"', rendered)
    assert re.search(r'name="unit_main_selector"\s+data-project-unitizer="global"\s+value="1"', rendered)
    assert not re.search(r'name="unit_main_selector"[^>]*checked', rendered)

    for category in precisions:
        assert f'data-unitizer-category="{category}"' in rendered
        assert rendered.count(f'name="unitizer_{category}_radio"') == len(precisions[category])
        assert f'aria-labelledby="unitizer_{category}_label"' in rendered

    assert re.search(r'name="unitizer_temperature_radio"[^>]*value="degf"[^>]*checked', rendered)
    assert re.search(r'name="unitizer_area_radio"[^>]*value="ha"[^>]*checked', rendered)
    assert not re.search(r'name="unitizer_temperature_radio"[^>]*value="degc"[^>]*checked', rendered)
    assert not re.search(r'name="unitizer_area_radio"[^>]*value="acre"[^>]*checked', rendered)

    unitizer_consumers = (
        TEMPLATE_ROOT / "reports/_base_report.htm",
        TEMPLATE_ROOT / "reports/_page_container.htm",
        RUN_0_TEMPLATE_ROOT / "run_page_bootstrap.js.j2",
    )
    for consumer in unitizer_consumers:
        source = consumer.read_text(encoding="utf-8")
        assert "uni_main_selector" not in source
    for shell in unitizer_consumers[:2]:
        source = shell.read_text(encoding="utf-8")
        assert "querySelectorAll('[name^=\"unitizer_\"]')" not in source
        assert "querySelectorAll('[name=\"unit_main_selector\"]')" not in source
    assert "unit_main_selector" in unitizer_consumers[2].read_text(encoding="utf-8")


def _runs0_source() -> str:
    return (RUN_0_TEMPLATE_ROOT / "runs0_pure.htm").read_text(encoding="utf-8")


def test_runs0_template_places_rusle_after_wepp_sections() -> None:
    source = _runs0_source()

    wepp_nav_index = source.index('<a href="#wepp" class="nav-link">WEPP</a>')
    rusle_nav_index = source.index('<a href="#rusle" class="nav-link">Gridded RUSLE</a>')
    assert wepp_nav_index < rusle_nav_index

    wepp_section_index = source.index('<section id="wepp" class="wc-stack">')
    rusle_section_index = source.index('<div data-mod-section="rusle"')
    assert wepp_section_index < rusle_section_index
    pfdf_nav_index = source.index('<li data-mod-nav="postfire_debris_flow"')
    pfdf_section_index = source.index('<div data-mod-section="postfire_debris_flow"')
    assert rusle_nav_index < pfdf_nav_index
    assert rusle_section_index < pfdf_section_index
    assert '<div data-mod-section="postfire_debris_flow" {% if not show_postfire_debris_flow %}hidden{% endif %}>' in source
    assert '<li data-mod-nav="postfire_debris_flow" {% if not show_postfire_debris_flow %}hidden{% endif %}>' in source


def _render_runs0_title(
    jinja_env: Environment,
    *,
    runid: str,
    configname: str | None,
    name: str | None,
    current_runid: str,
) -> str:
    escaped_env = jinja_env.overlay(
        autoescape=select_autoescape(
            enabled_extensions=("htm", "html"),
            default_for_string=True,
        )
    )
    template = escaped_env.get_template("runs0_pure.htm")
    context = template.new_context(
        {
            "runid": runid,
            "ron": SimpleNamespace(configname=configname, name=name),
            "current_ron": SimpleNamespace(runid=current_runid),
        }
    )
    return "".join(template.blocks["title"](context))


@pytest.mark.parametrize(
    ("configname", "name", "current_runid"),
    [
        (None, None, "route-run"),
        ("legacy-config", "Project Display Name", "nested-pup-run"),
    ],
)
def test_runs0_title_is_exact_route_runid_for_all_metadata_states(
    jinja_env: Environment,
    configname: str | None,
    name: str | None,
    current_runid: str,
) -> None:
    title = _render_runs0_title(
        jinja_env,
        runid="route-run",
        configname=configname,
        name=name,
        current_runid=current_runid,
    )

    assert title == "route-run"
    assert "None" not in title
    assert "legacy-config" not in title
    assert "Project Display Name" not in title


def test_runs0_title_autoescapes_html_significant_runid(
    jinja_env: Environment,
) -> None:
    title = _render_runs0_title(
        jinja_env,
        runid='<route&"run">',
        configname="legacy-config",
        name="Project Display Name",
        current_runid="nested-pup-run",
    )

    assert title == "&lt;route&amp;&#34;run&#34;&gt;"
    assert unescape(title) == '<route&"run">'
    assert "<route" not in title


def test_runs0_template_places_roads_after_debris_flow() -> None:
    source = _runs0_source()

    debris_nav_index = source.index('<a href="#debris-flow" class="nav-link">Debris Flow</a>')
    roads_nav_index = source.index('<a href="#roads" class="nav-link">Roads</a>')
    dss_nav_index = source.index('<a href="#dss-export" class="nav-link">DSS Export</a>')
    assert debris_nav_index < roads_nav_index < dss_nav_index

    debris_section_index = source.index('<section id="debris-flow" class="wc-stack">')
    roads_section_index = source.index('<div data-mod-section="roads"')
    dss_section_index = source.index('<div data-mod-section="dss_export"')
    assert debris_section_index < roads_section_index < dss_section_index


def test_runs0_template_places_features_export_between_roads_and_dss() -> None:
    source = _runs0_source()

    roads_nav_index = source.index('<a href="#roads" class="nav-link">Roads</a>')
    features_nav_index = source.index('<a href="#features-export" class="nav-link">Features Export</a>')
    dss_nav_index = source.index('<a href="#dss-export" class="nav-link">DSS Export</a>')
    assert roads_nav_index < features_nav_index < dss_nav_index

    roads_section_index = source.index('<div data-mod-section="roads"')
    features_section_index = source.index('<div data-mod-section="features_export"')
    dss_section_index = source.index('<div data-mod-section="dss_export"')
    assert roads_section_index < features_section_index < dss_section_index


def test_runs0_template_places_geneva_between_roads_and_features_export() -> None:
    source = _runs0_source()

    roads_nav_index = source.index('<a href="#roads" class="nav-link">Roads</a>')
    geneva_nav_index = source.index('<a href="#geneva" class="nav-link">Geneva</a>')
    features_nav_index = source.index('<a href="#features-export" class="nav-link">Features Export</a>')
    assert roads_nav_index < geneva_nav_index < features_nav_index

    roads_section_index = source.index('<div data-mod-section="roads"')
    geneva_section_index = source.index('<div data-mod-section="geneva"')
    features_section_index = source.index('<div data-mod-section="features_export"')
    assert roads_section_index < geneva_section_index < features_section_index


def test_runs0_template_places_ag_fields_between_observed_and_roads() -> None:
    source = _runs0_source()

    observed_nav_index = source.index('<a href="#observed" class="nav-link">Observed Data</a>')
    ag_fields_nav_index = source.index('<a href="#ag-fields" class="nav-link">Agricultural Fields</a>')
    roads_nav_index = source.index('<a href="#roads" class="nav-link">Roads</a>')
    assert observed_nav_index < ag_fields_nav_index < roads_nav_index

    observed_section_index = source.index('<div data-mod-section="observed"')
    ag_fields_section_index = source.index('<div data-mod-section="ag_fields"')
    roads_section_index = source.index('<div data-mod-section="roads"')
    assert observed_section_index < ag_fields_section_index < roads_section_index


def test_runs0_contrasts_fallback_fails_closed_without_explicit_visibility() -> None:
    source = _runs0_source()
    assignment = next(
        line for line in source.splitlines()
        if line.startswith("{% set show_omni_contrasts =")
    )

    assert "else false" in assignment


@pytest.mark.parametrize("preset, boundary_path, initial_layer_name, icrews", [
    ("i-crews", "static/mods/i-crews/idaho-boundary.geojson", "Idaho boundary", True),
    ("i-crews-mofe", "static/mods/i-crews/idaho-boundary.geojson", "Idaho boundary", True),
    ("palouse-agriculture", "static/mods/palouse/palouse-hills.geojson", "Palouse Agriculture boundary", False),
    ("lt-fire-snow", "static/mods/lt/lt_basin.json", None, False),
])
def test_run_bootstrap_uses_saved_preset_for_boundary_and_credit(
    jinja_env, preset, boundary_path, initial_layer_name, icrews,
):
    from jinja2 import ChoiceLoader, DictLoader

    base = DictLoader({
        "base_pure.htm": "{% block head_extras %}{% endblock %}{% block footer %}{% endblock %}"
    })
    env = jinja_env.overlay(loader=ChoiceLoader([base, jinja_env.loader]))
    ron = SimpleNamespace(
        mods=[], enable_landuse_change=False, config_stem=preset, runid="test-run",
        readonly=False, cellsize=30, has_sbs=False, has_dem=False,
        center0=[45.6, -114.15], zoom0=5, boundary=boundary_path,
        boundary_name="boundary", boundary_color="#FF0000",
    )
    rendered = env.get_template("runs0_pure.htm").render(
        ron=ron, config="route-alias", site_prefix="/weppcloud",
        static_url=lambda filename: f"/weppcloud/static/{filename}?v=test-release",
        playwright_load_all=False, rq_job_ids={}, toc_task_emojis={},
        bootstrap_admin_disabled=False, bootstrap_is_anonymous=False,
        disturbed=None, baer=None,
        watershed=SimpleNamespace(has_channels=False, has_subcatchments=False, has_outlet=False),
        landuse=SimpleNamespace(has_landuse=False, mode=0, single_selection=None),
        soils=SimpleNamespace(soil_summary_ready=False, mode=0, single_dbselection=None),
        climate=SimpleNamespace(has_station=False, has_climate=False, has_observed=False),
        wepp=SimpleNamespace(
            has_run=False, dss_export_mode=None, has_dss_zip=False,
            bootstrap_enabled=False, job_id=None, job_key=None,
        ),
    )

    assert ("OIA-2242769" in rendered) is icrews
    context = json.loads(rendered.split("var runContext = ", 1)[1].split(";", 1)[0])
    assert context["run"]["config"] == preset
    assert context["map"]["boundary"]["showOnLoad"] is (initial_layer_name is not None)
    version = "?v=test-release" if preset == "palouse-agriculture" else ""
    assert context["map"]["boundary"]["url"] == f"/weppcloud/{boundary_path}{version}"
    assert context["map"]["boundary"]["layerName"] == (initial_layer_name or ron.boundary_name)


@pytest.mark.parametrize('roles', [{'Dev'}, {'Dev', 'PowerUser'}])
def test_developer_panel_preserves_other_action_gates(jinja_env, roles):
    user = SimpleNamespace(has_role=lambda role: role in roles, is_authenticated=True, roles=list(roles))
    rendered = jinja_env.get_template('controls/poweruser_panel.htm').render(
        current_user=user, user=user, ron=SimpleNamespace(developer_mode=False, readonly=False, mods=[], profile_recorder_assembler_enabled=False))
    assert 'data-project-action="enable-developer-mode"' in rendered
    assert ('data-project-action="clear-locks"' in rendered) == ('PowerUser' in roles)
    assert 'Mint Run Token' not in rendered
    assert 'no off toggle' in rendered.lower()


def test_developer_soil_inputs_remove_only_maxima(jinja_env):
    rendered = jinja_env.get_template('controls/wepp_pure_advanced_options/soil_anisotropy.htm').render(
        ron=SimpleNamespace(developer_mode=True),
        wepp=SimpleNamespace(multi_ofe=True, run_wepp_ui=True, soil_anisotropy_upper=101, soil_anisotropy_lower=11))
    inputs = re.findall(r'<input\b[^>]*>', rendered)
    for field in ('soil_anisotropy_upper', 'soil_anisotropy_lower'):
        tag = next(tag for tag in inputs if f'id="{field}"' in tag)
        assert 'max=' not in tag
        assert 'min="1"' in tag
        assert 'disable-readonly' in tag
    assert rendered.count('Values above 10 can cause numerical instabilities.') == 2


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("preview", [False, True])
@pytest.mark.parametrize("results", ["absent", None, {}, {"Streamflow (mm)": {"NSE": 0.8}}])
@pytest.mark.parametrize("explicit_context", [False, True])
def test_runs0_observed_shell_requires_own_state(
    jinja_env, enabled, preview, results, explicit_context,
):
    from jinja2 import ChoiceLoader, DictLoader

    from wepppy.weppcloud.routes.run_0.run_0_bp import _observed_visible

    # Keep the actual page decisions, nav, Observed control and shared macros;
    # replace unrelated controls and the outer site chrome only.
    source = _runs0_source()
    unrelated = {
        name: "" for name in re.findall(r"{% include ['\"]([^'\"]+)", source)
        if name != "controls/observed_pure.htm"
    }
    unrelated["base_pure.htm"] = "{% block body_container %}{% endblock %}"
    env = jinja_env.overlay(loader=ChoiceLoader([DictLoader(unrelated), jinja_env.loader]))
    mods = ["observed"] if enabled else ["disturbed", "roads"]
    observed = None if results == "absent" else SimpleNamespace(results=results)
    visible = enabled or preview or (observed is not None and results is not None)
    context = {
        "ron": SimpleNamespace(mods=mods, enable_landuse_change=False),
        "observed": observed,
        "playwright_load_all": preview,
        "toc_task_emojis": {},
        "roads": None,
        "debris_flow": None,
    }
    if explicit_context:
        context["show_observed"] = _observed_visible(mods, observed, playwright_load_all=preview)
    html = env.get_template("runs0_pure.htm").render(**context)
    assert ('id="observed_form"' in html) is visible
    assert ('Observed Data Model Fit' in html) is visible
    for attribute in ["data-mod-section", "data-mod-nav"]:
        tag = re.search(r'<[^>]+ ' + attribute + r'="observed"[^>]*>', html)
        assert tag is not None
        assert ('hidden' in tag.group(0)) is (not visible)


@pytest.mark.parametrize("automatic, flag, disabled", [
    (True, False, False), (False, True, False), (False, False, True),
    (False, None, True), (False, "true", True), (False, "", True),
])
def test_recorder_config_precedes_controllers(jinja_env, automatic, flag, disabled):
    page = jinja_env.from_string(
        '{% extends "base_pure.htm" %}{% block head_extras %}'
        '<script src="controllers-gl.js"></script>{% endblock %}'
    )
    ron = SimpleNamespace()
    if flag is not None:
        ron.profile_recorder_assembler_enabled = flag
    html = page.render(ron=ron, profile_recorder_enabled=automatic, static_url=lambda path: f"/static/{path}")
    before, _, after = html.partition('src="controllers-gl.js"')
    assert 'js/session_heartbeat.js' in after
    assert ('window.__WEPP_RECORDER_CONFIG = {enabled: false}' in before) is disabled
