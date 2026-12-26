from __future__ import annotations

import re
from types import SimpleNamespace

import pytest
from jinja2 import Environment


def test_observed_template_renders_model_fit_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/observed_pure.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods={"swat"}),
        observed=SimpleNamespace(model_source="swat"),
    )

    assert 'id="observed_form"' in rendered
    assert 'id="observed_text"' in rendered
    assert 'name="observed_text"' in rendered
    assert 'name="observed_model_source"' in rendered
    assert re.search(r'<input[^>]*name="observed_model_source"[^>]*value="swat"[^>]*checked', rendered)
    assert 'id="btn_run_observed"' in rendered
    assert 'data-action="observed-run"' in rendered
    assert 'id="hint_run_observed"' in rendered
    assert 'id="observed_status_panel"' in rendered
    assert 'id="observed_stacktrace_panel"' in rendered


def test_ash_template_submits_canonical_model_selector_names(jinja_env: Environment) -> None:
    def model_params(**overrides: float) -> SimpleNamespace:
        values: dict[str, float] = {
            "ini_bulk_den": 0.31,
            "fin_bulk_den": 0.62,
            "bulk_den_fac": 0.005,
            "par_den": 1.2,
            "decomp_fac": 0.00018,
            "ini_erod": 4.5,
            "fin_erod": 0.045,
            "roughness_limit": 1.0,
            "org_mat": 0.04,
            "initranscap": 2.0,
            "depletcoeff": 0.1,
        }
        values.update(overrides)
        return SimpleNamespace(**values, to_dict=lambda: dict(values))

    template = jinja_env.get_template("controls/ash_pure.htm")
    ash = SimpleNamespace(
            ash_depth_mode=1,
            fire_date="8/4",
            ini_black_ash_depth_mm=5.0,
            ini_white_ash_depth_mm=5.0,
            ini_black_ash_load=11_000.0,
            ini_white_ash_load=16_000.0,
            field_black_ash_bulkdensity=0.22,
            field_white_ash_bulkdensity=0.31,
            model="alex",
            available_models=[("multi", "Srivastava2023"), ("alex", "Watanabe2025")],
            transport_mode="static",
            run_wind_transport=False,
            anu_white_ash_model_pars=model_params(),
            anu_black_ash_model_pars=model_params(ini_bulk_den=0.22),
            alex_white_ash_model_pars=model_params(),
            alex_black_ash_model_pars=model_params(ini_bulk_den=0.22, org_mat=0.065),
    )
    rendered = template.render(ash=ash)

    assert re.search(
        r'<select[^>]*id="ash_model_select"[^>]*name="ash_model"',
        rendered,
        re.DOTALL,
    )
    assert re.search(
        r'<select[^>]*id="ash_transport_mode_select"[^>]*name="transport_mode"',
        rendered,
        re.DOTALL,
    )
    assert 'name="ash_model_select"' not in rendered
    assert 'name="ash_transport_mode_select"' not in rendered

    for field_name in (
        "fire_date",
        "ini_black_depth",
        "ini_white_depth",
        "ini_black_load",
        "ini_white_load",
        "input_upload_ash_load",
        "input_upload_ash_type_map",
        "field_black_bulkdensity",
        "field_white_bulkdensity",
        "checkbox_run_wind_transport",
        "white_ini_bulk_den",
        "black_ini_bulk_den",
        "white_fin_bulk_den",
        "black_fin_bulk_den",
        "white_initranscap",
        "black_initranscap",
        "white_depletcoeff",
        "black_depletcoeff",
    ):
        assert re.search(
            rf'<(?:input|select)[^>]*(?=id="{field_name}")'
            rf'(?=[^>]*name="{field_name}")[^>]*>',
            rendered,
            re.DOTALL,
        )

    assert re.search(r'<input[^>]*id="ash_depth_mode_depth"[^>]*checked', rendered)
    assert re.search(r'<option value="alex" selected>Watanabe2025</option>', rendered)
    assert re.search(r'<option value="static" selected>Static</option>', rendered)
    assert 'accept=".tif,.tiff,.img"' in rendered
    unchecked_wind = re.search(
        r'<input[^>]*id="checkbox_run_wind_transport"[^>]*>', rendered
    )
    assert unchecked_wind is not None
    assert "checked" not in unchecked_wind.group(0)

    ash.run_wind_transport = True
    rendered_with_wind = template.render(ash=ash)
    assert re.search(
        r'<input[^>]*id="checkbox_run_wind_transport"[^>]*checked',
        rendered_with_wind,
    )


def test_omni_contrasts_template_shows_user_defined_limit_hint(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/omni_contrasts_pure.htm")
    rendered = template.render(omni_user_defined_contrast_limit=200)

    assert "capped at 200 total contrast runs (contrast pairs x groups)." in rendered
    for marker in (
        'form id="omni_contrasts_form"',
        'data-omni-contrast-role="selection-mode"',
        'data-omni-contrast-role="control-scenario"',
        'data-omni-contrast-role="contrast-scenario"',
        'name="omni_contrast_pairs"',
        'data-omni-contrast-action="add-pair"',
        'data-omni-contrast-role="geojson-path"',
        'data-omni-contrast-action="run-contrasts"',
        'data-omni-contrast-action="dry-run"',
        'data-omni-contrast-action="delete-contrasts"',
        'data-omni-contrast-action="confirm-delete-contrasts"',
    ):
        assert marker in rendered


def test_omni_scenarios_control_renders_actions_lifecycle_and_delete_modal(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("controls/omni_scenarios_pure.htm").render()

    for marker in (
        'form id="omni_form"',
        'id="scenario-container"',
        'data-omni-action="add-scenario"',
        'data-omni-action="delete-selected"',
        'data-omni-action="run-scenarios"',
        'id="hint_run_omni"',
        'id="omni-delete-modal"',
        'data-omni-role="delete-list"',
        'data-omni-action="confirm-delete"',
    ):
        assert marker in rendered


def test_omni_agriculture_report_uses_results_card(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/omni_scenarios_pure.htm")
    context = dict(agriculture_treatments={"82": "Wheat"}, url_for_run=lambda *a, **kw: "/report")
    rendered = template.render(**context)
    card = rendered.split("Omni Scenario Results", 1)[1].split("</details>", 1)[0]
    assert 'class="wc-link wc-link--file" href="/report"' in card
    assert "Agriculture scenario comparison</a>" in card
    assert "Omni Scenario Results" not in template.render(**context, is_omni_child=True)


def test_rhem_control_renders_run_and_lifecycle_targets(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/rhem_pure.htm").render()

    for marker in (
        'form id="rhem_form"',
        'id="rhem_status_panel"',
        'id="rhem_stacktrace_panel"',
        'id="btn_run_rhem"',
        'data-rhem-action="run"',
        'id="hint_run_rhem"',
    ):
        assert marker in rendered


def test_path_ce_control_renders_thresholds_treatments_and_lifecycle(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.get_template("controls/path_cost_effective_pure.htm").render()

    for marker in (
        'form id="path_ce_form"',
        'name="sddc_threshold"',
        'name="sdyd_threshold"',
        'name="slope_min"',
        'name="slope_max"',
        'name="severity_filter"',
        '<option value="High">High</option>',
        'id="path_ce_treatments_table"',
        'data-pathce-action="add-treatment"',
        'id="path_ce_run"',
        'id="path_ce_results_panel"',
        'id="path_ce_stacktrace_panel"',
    ):
        assert marker in rendered


def test_rusle_control_renders_modes_defaults_and_build(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/rusle_pure.htm").render(
        rusle=None,
        rusle_rap_year_options=[2021, 2022],
    )

    for marker in (
        'form id="rusle_form"',
        'name="r_mode"',
        'value="cligen_static"',
        'value="momm2025_county_region"',
        'value="canonical_rusle2"',
        'name="c_mode"',
        'value="observed_rap"',
        'value="scenario_sbs"',
        'name="rap_year"',
        'name="rock_fraction_of_rap_bare"',
        'name="rock_fraction_of_sbs_bare"',
        'name="k_modes"',
        'value="polaris_nomograph"',
        'value="polaris_epic"',
        'data-rusle-input="max-slope-length"',
        'data-rusle-input="p-value"',
        'data-rusle-action="run"',
        'id="rusle-results"',
    ):
        assert marker in rendered


def test_frost_advanced_template_renders_wepp_variable_labels(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/frost.htm")
    wepp = SimpleNamespace(
        run_frost=True,
        frost_opts=SimpleNamespace(
            wintRed=1,
            fineTop=10,
            fineBot=10,
            ksnowf=1.0,
            kresf=1.0,
            ksoilf=1.0,
            kfactor1=0.00001,
            kfactor2=0.00001,
            kfactor3=0.5,
        ),
    )
    rendered = template.render(wepp=wepp)

    for label in (
        "wintRed",
        "fineTop",
        "fineBot",
        "ksnowf",
        "kresf",
        "ksoilf",
        "kfactor(1)",
        "kfactor(2)",
        "kfactor(3)",
    ):
        assert label in rendered

    for field_id in ("frost_opts_kfactor1", "frost_opts_kfactor2", "frost_opts_kfactor3"):
        match = re.search(rf'id="{field_id}"[^>]*>', rendered)
        assert match is not None
        assert "min=" not in match.group(0)


def test_interchange_advanced_template_renders_delete_after_interchange_checkbox(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/interchange.htm")
    rendered = template.render(wepp=SimpleNamespace(delete_after_interchange=True))

    assert "Delete raw WEPP outputs after successful interchange conversion" in rendered
    assert 'id="delete_after_interchange"' in rendered
    assert "checked" in rendered


def test_rap_ts_control_renders_acquisition_and_schedule_contract(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/rap_ts_pure.htm").render(
        rap_schedule=[{"year": 2020}],
    )
    assert 'id="rap_ts_form"' in rendered
    assert 'data-rap-action="run"' in rendered
    assert 'id="hint_build_rap_ts"' in rendered
    assert 'id="rap_ts_schedule_data"' in rendered
    assert '&#34;year&#34;: 2020' in rendered or '"year": 2020' in rendered


def test_openet_ts_control_renders_acquisition_contract(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/openet_ts_pure.htm").render(
        openet_ts=SimpleNamespace(first_year_available=2000, last_year_available=2025),
    )
    assert 'id="openet_ts_form"' in rendered
    assert 'data-openet-action="run"' in rendered
    assert 'id="hint_build_openet_ts"' in rendered
    assert "2000 - 2025" in rendered


@pytest.mark.parametrize("filename", [None, "sbs.tif"])
def test_disturbed_baer_sbs_control_renders_joint_owner_contract(jinja_env: Environment, filename) -> None:
    rendered = jinja_env.get_template("controls/disturbed_sbs_pure.htm").render(
        disturbed=SimpleNamespace(sbs_mode=1, uniform_severity=2, disturbed_fn=filename, fire_date="05 01 24"),
        baer=None,
        ron=SimpleNamespace(mods={"disturbed"}),
        climate=SimpleNamespace(mods={"rap_ts"}),
    )
    assert "Current SBS map" in rendered
    assert (filename or "No map uploaded.") in rendered
    for marker in ('name="sbs_mode"', 'name="input_upload_sbs"', 'data-sbs-action="remove"', 'data-sbs-uniform="2"', 'name="firedate"', 'data-sbs-action="set-firedate"'):
        assert marker in rendered


def test_rangeland_cover_control_renders_modes_defaults_and_build(jinja_env: Environment) -> None:
    cover = SimpleNamespace(mode=2, mods={"rap"}, rap_year=2022, bunchgrass_cover_default=1, forbs_cover_default=2, sodgrass_cover_default=3, shrub_cover_default=4, basal_cover_default=5, rock_cover_default=6, litter_cover_default=7, cryptogams_cover_default=8)
    rendered = jinja_env.get_template("controls/rangeland_cover_pure.htm").render(rangeland_cover=cover)
    for marker in ('name="rangeland_cover_mode"', 'name="rap_year"', 'name="input_bunchgrass_cover"', 'name="input_cryptogams_cover"', 'data-rangeland-action="build"'):
        assert marker in rendered


def test_wepp_control_renders_core_run_and_lifecycle_contract(mutable_jinja_env: Environment) -> None:
    class TemplateValue:
        def __getattr__(self, _name: str) -> "TemplateValue":
            return self

        def __bool__(self) -> bool:
            return False

        def __iter__(self):
            return iter(())

        def __round__(self, _ndigits=None) -> int:
            return 0

        def __int__(self) -> int:
            return 0

        def __float__(self) -> float:
            return 0.0

        def __str__(self) -> str:
            return ""

    mutable_jinja_env.globals["isfloat"] = lambda _value: False
    mutable_jinja_env.globals["hasattr"] = lambda _value, _name: False
    template = mutable_jinja_env.get_template("controls/wepp_pure.htm")
    rendered = template.render(
        wepp=TemplateValue(),
        soils=TemplateValue(),
        watershed=SimpleNamespace(
            clip_hillslopes=False,
            clip_hillslopes_configured=False,
            clip_hillslope_length=0,
        ),
        wepp_bin_options=[("wepp_260514", "WEPP 260514")],
        swat=False,
        reveg=False,
    )

    assert 'id="wepp_form"' in rendered
    assert "wepp_sediment_tracing" not in rendered
    assert 'id="btn_run_wepp"' in rendered
    assert 'data-wepp-action="run"' in rendered
    assert 'id="wepp_bin"' in rendered
    assert 'name="wepp_bin"' in rendered
    assert 'data-wepp-routine="wepp_watershed"' in rendered
    assert 'data-wepp-action="prep-watershed"' in rendered
    assert 'data-wepp-action="run-watershed"' in rendered
    assert 'id="hint_run_wepp"' in rendered
    assert 'id="wepp_status_panel"' in rendered
    assert 'id="wepp_stacktrace_panel"' in rendered
    assert 'id="wepp_phosphorus_options"' in rendered

    from wepppy.nodb.core.pollutants import editor_context
    from wepp_runner.forest_release import RELEASE
    wepp = TemplateValue()
    from wepppy.nodb.core.forest import tracing_supported
    assert tracing_supported(RELEASE)
    assert not tracing_supported("wepp_261210")
    wepp.wepp_bin = RELEASE
    wepp.trace_hillslope_sediment = True
    wepp.hillslope_event_threshold_kg = 2.5
    wepp.pollutants = {"enabled": False, "constituents": [{"id": "x", "name": "<example>"}]}
    editor = editor_context(wepp, [RELEASE, "wepp_261210", "missing"])
    assert editor["modes"] == {RELEASE: "v1", "wepp_261210": "legacy", "missing": "unavailable"}
    rendered = template.render(
        wepp=wepp, soils=TemplateValue(), ron=SimpleNamespace(mods=set()), pollutant_editor=editor, tracing_binary=RELEASE,
        watershed=SimpleNamespace(clip_hillslopes=False, clip_hillslopes_configured=False, clip_hillslope_length=0),
        wepp_bin_options=[(RELEASE, RELEASE), ("wepp_261210", "WEPP 261210")],
        swat=False, reveg=False,
    )
    assert f'data-tracing-binary="{RELEASE}"' in rendered
    assert re.search(r'id="trace_hillslope_sediment"[^>]*checked[^>]*disable-readonly', rendered)
    assert re.search(r'disable-readonly[^>]*id="hillslope_event_threshold_kg"[^>]*value="2.5"', rendered)
    assert re.search(r'id="wepp_phosphorus_options"[^>]*hidden', rendered)
    assert not re.search(r'id="wepp_pollutants_options"[^>]*hidden', rendered)
    assert re.search(r'id="checkbox_run_pollutants"[^>]*class="disable-readonly"', rendered)
    assert "data-pollutant-remove" in rendered and "data-pollutant-delete" not in rendered
    assert "Select constituent for deletion" not in rendered
    assert "Select constituent" in rendered and "Custom" in rendered and "pollutants.toml" not in rendered
    assert "<example>" not in rendered
    wepp.wepp_bin = "wepp_261210"
    for cutoff in ({"invalid": "<bad>"}, float("nan"), float("inf"), -1, True):
        wepp.hillslope_event_threshold_kg = cutoff
        malformed = template.render(
            wepp=wepp, soils=TemplateValue(), ron=SimpleNamespace(mods=set()), tracing_binary=RELEASE,
            watershed=SimpleNamespace(clip_hillslopes=False, clip_hillslopes_configured=False, clip_hillslope_length=0),
            wepp_bin_options=[(RELEASE, RELEASE), ("wepp_261210", "WEPP 261210")], swat=False, reveg=False,
        )
        assert re.search(r'id="wepp_sediment_tracing"[^>]*hidden', malformed)
        assert "Check the saved tracing settings" in malformed and "<bad>" not in malformed
        assert 'id="btn_run_wepp"' in malformed
    wepp.wepp_bin = RELEASE
    wepp.pollutants = {"enabled": True, "constituents": "hostile"}
    invalid = editor_context(wepp, [RELEASE])
    assert invalid["invalid"] and invalid["panel"] == {"enabled": False, "constituents": []}


@pytest.mark.routes
@pytest.mark.parametrize("saved_version", ["latest", "wepp_dcc52a6", None])
def test_wepp_exec_latest_only_renders_as_a_saved_value(
    jinja_env: Environment, saved_version: str | None
) -> None:
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/wepp_bin.htm")
    rendered = template.render(
        wepp=SimpleNamespace(wepp_bin=saved_version, multi_ofe=False, run_wepp_watershed=True),
        forest_release="forest",
        wepp_bin_options=[("latest", "latest"), ("wepp_dcc52a6", "wepp_dcc52a6"), ("forest", "forest")],
    )

    assert '<option value="wepp_dcc52a6"' in rendered
    assert (rendered.index('value="forest"') < rendered.index('value="wepp_dcc52a6"')) == bool(saved_version)
    if saved_version == "latest":
        assert '<option value="latest" selected disabled aria-disabled="true" hidden>' in rendered
        assert 'id="wepp_bin_latest_hint"' in rendered
        assert '‘latest’ is deprecated.' in rendered
    else:
        assert '<option value="latest"' not in rendered
        assert 'id="wepp_bin_latest_hint"' not in rendered


def test_pmet_advanced_template_renders_payload_and_routine_contract(
    mutable_jinja_env: Environment,
) -> None:
    mutable_jinja_env.globals["isfloat"] = lambda value: isinstance(value, (int, float))
    template = mutable_jinja_env.get_template("controls/wepp_pure_advanced_options/pmet.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods=set()),
        wepp=SimpleNamespace(pmet_kcb=0.95, pmet_rawp=0.8, run_pmet=True),
    )

    assert 'id="pmet_kcb"' in rendered
    assert 'name="pmet_kcb"' in rendered
    assert 'id="pmet_rawp"' in rendered
    assert 'name="pmet_rawp"' in rendered
    assert 'id="checkbox_wepp_pmet"' in rendered
    assert 'data-wepp-routine="pmet"' in rendered


def test_revegetation_advanced_template_renders_cover_transform_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/revegetation.htm")
    rendered = template.render(
        reveg=SimpleNamespace(
            cover_transform_fn="",
            user_defined_cover_transform=True,
            cover_transform_options=[("forest", "Forest")],
        )
    )

    assert 'id="reveg_scenario"' in rendered
    assert 'name="reveg_scenario"' in rendered
    assert 'id="user_defined_cover_transform_container"' in rendered
    assert 'data-wepp-action="upload-cover-transform"' in rendered


def test_treatments_control_renders_selection_upload_and_build_contract(jinja_env: Environment) -> None:
    from wepppy.wepp.management.managements import landuse_management_mapping_options

    template = jinja_env.get_template("controls/treatments_pure.htm")
    rendered = template.render(
        treatments=SimpleNamespace(mode=SimpleNamespace(value=4), treatments_lookup={"Thin": 1}),
        treatmentoptions=[{"Key": "thin", "Description": "Thin"}],
        landuse_management_mapping_options=landuse_management_mapping_options,
        landuse=SimpleNamespace(mapping="disturbed"),
    )
    for marker in ('name="treatments_mode"', 'name="input_upload_landuse"', 'accept=".tif,.img"', 'name="landuse_management_mapping_selection"', 'data-treatments-action="build"'):
        assert marker in rendered
    assert 'value="disturbed"' in rendered
    assert 'value="eu-esdac-disturbed"' not in rendered


def test_debris_flow_control_renders_override_and_run_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/debris_flow_pure.htm")
    rendered = template.render(
        debris_flow=SimpleNamespace(volume=None, datasources=["NOAA"], datasource="NOAA"),
        soils=SimpleNamespace(clay_pct=12.5, liquid_limit=28.0),
    )
    for marker in ('name="clay_pct"', 'name="liquid_limit"', 'name="datasource"', 'data-debris-action="run"', 'id="hint_run_debris_flow"'):
        assert marker in rendered


def test_postfire_model_header_and_conditional_upload_group(jinja_env: Environment):
    rendered = jinja_env.get_template('controls/postfire_debris_flow_pure.htm').render()
    header = rendered.split('<header class="wc-control__header">', 1)[1].split('</header>', 1)[0]
    assert '<table class="wc-table">' in header
    assert 'Staley et al. (2017) recommend M1' in header
    assert header.index('About this model') < header.index('<table')
    assert 'data-pfdf-result-panel hidden' in rendered
    assert rendered.count('View likelihood report') == 1
    assert rendered.index('id="postfire_status_panel"') < rendered.index('id="postfire_summary_panel"') < rendered.index('id="postfire_stacktrace_panel"')
    summary = rendered.split('id="postfire_summary_panel"', 1)[1].split('</section>', 1)[0]
    assert 'wc-control__panel-summary' in summary
    assert 'View likelihood report' in summary
    assert 'class="wc-summary-pane" data-pfdf-result-summary' in summary
    assert summary.index('data-pfdf-result-summary') < summary.index('View likelihood report')
    assert 'wc-link wc-link--file' in summary
    assert 'data-pfdf-files' not in rendered

    assert re.search(r'name="model"[^>]*value="M1"[^>]*checked', rendered)
    assert re.search(r'name="model"[^>]*value="M3"', rendered)
    assert 'wc-choice-group--horizontal' in rendered
    assert '<div class="wc-summary-pane" data-pfdf-required aria-live="polite">' in rendered
    assert 'data-pfdf-dnbr-fields' in rendered
    assert rendered.index('data-pfdf-dnbr-fields') < rendered.index('data-pfdf-summary') < rendered.index('Design storm rainfall')


@pytest.mark.routes
@pytest.mark.parametrize("retired", ["wepp_forest_rs_261220", "wepp_forest_rs_261221"])
def test_forest_available_source_preserves_retired_choice(jinja_env: Environment, retired):
    from wepp_runner.forest_release import MODEL, RELEASE
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/wepp_bin.htm")
    args = dict(wepp=SimpleNamespace(wepp_bin=retired, multi_ofe=False, run_wepp_watershed=True),
                forest_release=RELEASE, disabled_wepp_bin_options=[retired],
                wepp_bin_options=[(retired, retired), (RELEASE, RELEASE)])
    body = template.render(**args, available_forest_model=MODEL)
    assert f'value="{retired}" selected disabled' in body
    assert "Available model" in body and "Recorded model" not in body
    assert MODEL["source_url"] in body and MODEL["source_doi"] in body
    assert "Available model" not in template.render(**args, available_forest_model=None)


def test_snow_albedo_field(jinja_env: Environment) -> None:
    from wepppy.nodb.core.wepp import SnowOpts

    template = jinja_env.get_template("controls/wepp_pure_advanced_options/snow.htm")
    snow = SnowOpts()
    def field():
        html = template.render(wepp=SimpleNamespace(run_snow=True, snow_opts=snow))
        assert 'name="snow_opts_rst"' in html
        assert re.search(r'<input[^>]*disable-readonly[^>]*name="snow_opts_albedo"', html)
        return html.split('name="snow_opts_albedo"', 1)[1].split(">", 1)[0]

    assert 'value="0.5"' in field()
    snow.albedo = 0.0
    assert 'value="0.0"' in field() and 'min="0"' in field() and 'max="1"' in field()
    snow.albedo = "<bad>"
    assert 'aria-invalid="true"' in field() and 'value=""' in field()
