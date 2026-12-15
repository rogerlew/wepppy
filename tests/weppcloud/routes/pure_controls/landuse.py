from __future__ import annotations

import re
from types import SimpleNamespace

import pytest
from jinja2 import Environment


def test_soil_pure_template_renders_ssurgo_cache_checkbox(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/soil_pure.htm")
    rendered = template.render(
        soils=SimpleNamespace(
            mode=SimpleNamespace(value=0),
            initial_sat=0.75,
            single_selection=0,
            single_dbselection=None,
            ksflag=True,
            clear_ssurgo_cache_on_rebuild=True,
            uses_esdac=lambda _mode: False,
        ),
        soildboptions=["DB1"],
        disturbed=None,
    )

    assert 'id="clear_ssurgo_cache_on_rebuild"' in rendered
    assert 'name="clear_ssurgo_cache_on_rebuild"' in rendered
    assert "Clear SSURGO cache on rebuild" in rendered
    assert re.search(r'id="clear_ssurgo_cache_on_rebuild"[^>]*checked', rendered)
    for mode in ("0", "1", "2"):
        assert re.search(
            rf'<input[^>]*id="soil_mode{mode}"[^>]*name="soil_mode"'
            rf'[^>]*value="{mode}"',
            rendered,
        )
    assert re.search(
        r'<input[^>]*id="soil_initial_sat"[^>]*name="initial_sat"'
        r'[^>]*value="0.75"',
        rendered,
    )
    assert re.search(
        r'<input[^>]*id="soil_single_selection"[^>]*'
        r'name="soil_single_selection"[^>]*value="0"',
        rendered,
    )
    assert re.search(
        r'<select[^>]*id="soil_single_dbselection"[^>]*'
        r'name="soil_single_dbselection"',
        rendered,
    )
    assert re.search(
        r'<input[^>]*id="checkbox_ksflag"[^>]*name="checkbox_ksflag"'
        r'[^>]*checked',
        rendered,
    )
    assert 'id="btn_build_soil"' in rendered
    assert 'id="hint_build_soil"' in rendered
    assert 'id="soil_status_panel"' in rendered
    assert 'id="soil_stacktrace_panel"' in rendered


@pytest.mark.parametrize(
    ("template_name", "title_text", "run_link_class"),
    [
        ("controls/landuse_user_defined.htm", "User-Defined Landuse Catalog", "lu-catalog__run-link"),
        ("controls/landuse_map.htm", "Landuse Map Editor", "lu-map__run-link"),
    ],
)
def test_landuse_editor_templates_render_run_link_in_title_meta(
    template_name: str,
    title_text: str,
    run_link_class: str,
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template(template_name)
    rendered = template.render(
        runid="demo-run",
        config="demo-config",
        url_for_run=lambda endpoint, **kwargs: f"/runs/{kwargs['runid']}/{kwargs['config']}",
        list_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/catalog",
        upload_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/upload",
        delete_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/delete",
        update_description_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/update-description",
        snapshot_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/snapshot",
        save_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/save",
        clear_override_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/clear-override",
        session_token_url="/rq-engine/api/runs/demo-run/demo-config/session-token",
        catalog_items=[],
        snapshot={"rows": [], "management_options": [], "lookup_sha256": None},
    )

    assert title_text in rendered
    assert f'class="{run_link_class}"' in rendered
    assert ">demo-run</a>" in rendered
    assert 'href="/runs/demo-run/demo-config"' in rendered


def test_landuse_catalog_template_renders_transport_and_upload_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/landuse_user_defined.htm")
    rendered = template.render(
        runid="demo-run",
        config="demo-config",
        list_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/catalog",
        upload_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/upload",
        delete_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/delete",
        update_description_url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/update-description",
        session_token_url="/rq-engine/api/runs/demo-run/demo-config/session-token",
        catalog_items=[{"filename": "forest.man", "description": "Forest"}],
    )

    assert 'id="landuse-user-defined-config"' in rendered
    assert 'data-list-url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/catalog"' in rendered
    assert 'data-upload-url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/upload"' in rendered
    assert 'data-delete-url="/rq-engine/api/runs/demo-run/demo-config/landuse-user-defined/delete"' in rendered
    assert (
        'data-update-description-url="/rq-engine/api/runs/demo-run/demo-config/'
        'landuse-user-defined/update-description"' in rendered
    )
    assert 'data-session-token-url="/rq-engine/api/runs/demo-run/demo-config/session-token"' in rendered
    assert '"filename": "forest.man"' in rendered
    assert re.search(
        r'<input[^>]*id="catalog-upload-input"[^>]*name="management_upload"'
        r'[^>]*type="file"[^>]*accept="\.man,\.zip"',
        rendered,
    )
    assert re.search(
        r'<input[^>]*id="catalog-upload-replace"[^>]*name="replace"'
        r'[^>]*type="checkbox"[^>]*value="true"',
        rendered,
    )
    assert 'id="catalog-refresh"' in rendered
    assert 'id="catalog-rows"' in rendered


def test_landuse_map_template_renders_snapshot_and_mutation_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/landuse_map.htm")
    rendered = template.render(
        runid="demo-run",
        config="demo-config",
        snapshot_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/snapshot",
        save_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/save",
        clear_override_url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/clear-override",
        session_token_url="/rq-engine/api/runs/demo-run/demo-config/session-token",
        snapshot={
            "rows": [{"key": "21", "management_file": "forest.man"}],
            "management_options": [{"management_file": "forest.man"}],
            "lookup_sha256": "sha-before-save",
        },
    )

    assert 'id="landuse-map-config"' in rendered
    assert 'data-snapshot-url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/snapshot"' in rendered
    assert 'data-save-url="/rq-engine/api/runs/demo-run/demo-config/landuse-map/save"' in rendered
    assert (
        'data-clear-override-url="/rq-engine/api/runs/demo-run/demo-config/'
        'landuse-map/clear-override"' in rendered
    )
    assert 'data-session-token-url="/rq-engine/api/runs/demo-run/demo-config/session-token"' in rendered
    assert '"lookup_sha256": "sha-before-save"' in rendered
    assert 'id="landuse-map-save"' in rendered
    assert 'id="landuse-map-refresh"' in rendered
    assert 'id="landuse-map-clear"' in rendered
    assert 'id="landuse-map-rows"' in rendered


def test_landuse_modifier_template_renders_selection_and_submit_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/modify_landuse.htm")
    rendered = template.render(
        landuseoptions=[
            {"Key": "42", "Description": "Forest"},
            {"Key": "202", "Description": "Developed"},
        ]
    )

    assert re.search(
        r'<input[^>]*id="checkbox_modify_landuse"[^>]*'
        r'name="checkbox_modify_landuse"[^>]*'
        r'data-landuse-modify-action="toggle-selection"',
        rendered,
    )
    assert re.search(
        r'<textarea[^>]*id="textarea_modify_landuse"[^>]*'
        r'name="textarea_modify_landuse"[^>]*'
        r'data-landuse-modify-field="topaz-ids"',
        rendered,
    )
    assert re.search(
        r'<select[^>]*id="selection_modify_landuse"[^>]*'
        r'name="selection_modify_landuse"[^>]*'
        r'data-landuse-modify-field="landuse-code"',
        rendered,
    )
    assert '<option value="202">202 — Developed</option>' in rendered
    assert 'id="btn_modify_landuse"' in rendered
    assert 'data-landuse-modify-action="submit"' in rendered
    assert 'id="modify_landuse_status_panel"' in rendered
    assert 'id="modify_landuse_stacktrace_panel"' in rendered


def test_landuse_template_disables_single_mode_for_mofe(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/landuse_pure.htm")
    rendered = template.render(
        landuse=SimpleNamespace(
            mode=SimpleNamespace(value=1),
            nlcd_db="nlcd/2024",
            single_selection="42",
            mofe_buffer_selection="42",
            user_defined_landcover_fn=None,
            mapping="disturbed",
        ),
        landuseoptions=[{"Key": "42", "Description": "Forest"}],
        landuse_management_mapping_options=[{"Key": "disturbed", "Description": "Disturbed"}],
        wepp=SimpleNamespace(multi_ofe=True),
        ron=SimpleNamespace(mods=set()),
    )

    assert 'class="wc-control__description"' in rendered
    assert "Single landuse for watershed is unavailable for MOFE; use a gridded map or, when enabled, Single User-Defined." in rendered
    assert "Use a gridded map or, when enabled, Single User-Defined for MOFE." in rendered

    single_radio = re.search(r'id="landuse_mode1"[^>]*>', rendered)
    assert single_radio is not None
    assert "checked" in single_radio.group(0)
    assert "disabled" in single_radio.group(0)
    assert 'aria-disabled="true"' in single_radio.group(0)

    single_select = re.search(r'id="landuse_single_selection"[^>]*>', rendered)
    assert single_select is not None
    assert "disabled" in single_select.group(0)


def test_landuse_template_renders_upload_build_fields_and_lifecycle(jinja_env: Environment) -> None:
    from wepppy.wepp.management.managements import landuse_management_mapping_options

    template = jinja_env.get_template("controls/landuse_pure.htm")
    rendered = template.render(
        landuse=SimpleNamespace(
            mode=SimpleNamespace(value=4),
            nlcd_db="nlcd/2024",
            single_selection="42",
            mofe_buffer_selection="42",
            user_defined_landcover_fn="landcover.tif",
            mapping="disturbed",
        ),
        landuseoptions=[{"Key": "42", "Description": "Forest"}],
        landuse_management_mapping_options=landuse_management_mapping_options,
        landcover_datasets=[SimpleNamespace(key="nlcd/2024", label="NLCD", description=None, management_file=None)],
        wepp=SimpleNamespace(multi_ofe=False),
        ron=SimpleNamespace(mods={"disturbed"}),
        disturbed=SimpleNamespace(burn_shrubs=True, burn_grass=False),
    )

    upload_mode = re.search(r'id="landuse_mode4"[^>]*>', rendered)
    assert upload_mode is not None
    assert 'name="landuse_mode"' in upload_mode.group(0)
    assert 'value="4"' in upload_mode.group(0)
    assert "checked" in upload_mode.group(0)
    assert 'id="input_upload_landuse"' in rendered
    assert 'name="input_upload_landuse"' in rendered
    assert 'accept=".img,.tif"' in rendered
    assert 'id="landuse_management_mapping_selection"' in rendered
    assert 'name="landuse_management_mapping_selection"' in rendered
    assert 'value="eu-esdac-disturbed"' in rendered
    assert 'id="checkbox_burn_shrubs"' in rendered
    assert 'name="checkbox_burn_shrubs"' in rendered
    assert 'id="checkbox_burn_grass"' in rendered
    assert 'name="checkbox_burn_grass"' in rendered
    assert 'id="btn_build_landuse"' in rendered
    assert 'data-landuse-action="build"' in rendered
    assert 'id="hint_build_landuse"' in rendered


@pytest.mark.parametrize("single_uploads", [False, True])
def test_clip_soils_advanced_template_renders_dual_depth_controls(
    jinja_env: Environment, single_uploads: bool,
) -> None:
    template = jinja_env.get_template("controls/wepp_pure_advanced_options/clip_soils_depth.htm")
    rendered = template.render(
        soils=SimpleNamespace(
            single_user_defined_uploads=single_uploads,
            clip_soils=True,
            clip_soils_depth=300,
            clip_soils_minimum=True,
            clip_soils_minimum_depth=150,
            rosetta_wc_fc_from_disturbed_bd_override=True,
            initial_sat=0.75,
        )
    )

    assert "Clip Soils Maximum Depth" in rendered
    assert "Soils Maximum Depth" in rendered
    assert "Clip Soils Minimum Depth" in rendered
    assert "Soils Minimum Depth" in rendered
    assert ("Estimate wc and fc using Rosetta when soils have bd override" in rendered) is not single_uploads
    assert 'id="clip_soils"' in rendered
    assert 'id="clip_soils_depth"' in rendered
    assert 'id="clip_soils_minimum"' in rendered
    assert 'id="clip_soils_minimum_depth"' in rendered
    assert ('id="rosetta_wc_fc_from_disturbed_bd_override"' in rendered) is not single_uploads


def test_ag_fields_control_renders_required_dom_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/ag_fields_pure.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods={"ag_fields"}),
        feature_maturity_labels={"ag_fields": "Experimental"},
        wepp_bin_options=[("wepp_dcc52a6", "wepp_dcc52a6"), ("wepp_260606", "wepp_260606")],
    )

    for stage_id in (
        "agfields_stage_boundaries",
        "agfields_stage_subfields",
        "agfields_stage_managements",
        "agfields_stage_run",
        "agfields_stage_watershed",
    ):
        assert f'id="{stage_id}"' in rendered

    for role in (
        "geojson-input",
        "upload-button",
        "upload-status",
        "boundary-file-display",
        "boundary-filename",
        "boundary-summary",
        "duplicate-warning",
        "field-id-select",
        "accessor-display",
        "accessor-input",
        "accessor-resolution-body",
        "confirm-schema-button",
        "schema-status",
        "build-subfields-button",
        "subfields-status",
        "subfields-summary",
        "min-area-input",
        "mapping-chip",
        "open-mapping-button",
        "plantdb-input",
        "plantdb-upload-button",
        "plantdb-status",
        "plantfile-table-body",
        "mapping-table-body",
        "mapping-status",
        "mapping-save-button",
        "unused-mappings",
        "run-button",
        "run-status",
        "wepp-bin-select",
        "clear-runs-button",
        "results-links",
        "integration-scheme-select",
        "integration-run-button",
        "integration-status",
        "integration-clear-button",
        "integration-status-concept_1",
        "integration-results-concept_1",
        "integration-limitation-concept_1",
        "integration-status-concept_2",
        "integration-results-concept_2",
        "integration-limitation-concept_2",
        "integration-status-hybrid",
        "integration-results-hybrid",
        "integration-limitation-hybrid",
    ):
        assert f'data-role="{role}"' in rendered

    for value, label in (
        ("concept_1", "Field-aware hillslope routing (routes fields through downstream OFEs)"),
        (
            "concept_2",
            "Direct sub-field outlet injection (preserves independent sub-field results; no buffer routing)",
        ),
        (
            "hybrid",
            "Connectivity-aware mixed routing (injects channel-connected fields; routes other fields through OFEs)",
        ),
        ("all", "Run all routing schemes (writes three separate results for comparison)"),
    ):
        assert f'<option value="{value}"' in rendered
        assert label in rendered

    assert "Experimental" in rendered
    assert 'role="dialog"' in rendered
    assert 'aria-modal="true"' in rendered
    assert "rasterize" not in rendered.lower()
    assert "polygonize" not in rendered.lower()
    assert "Maximum workers" not in rendered
    assert "Show on Map" not in rendered
    assert "wepp_dcc52a6" in rendered
    assert 'class="pure-button button-error agfields-clear-button"' in rendered
    assert "Use the project UTM EPSG shown in the header for best precision" in rendered


def test_ag_fields_control_renders_boundary_schema_and_subfield_contract(
    jinja_env: Environment,
) -> None:
    """Keep the upload/schema/build browser vocabulary aligned with its route API."""
    template = jinja_env.get_template("controls/ag_fields_pure.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods={"ag_fields"}),
        feature_maturity_labels={"ag_fields": "Experimental"},
        wepp_bin_options=[],
    )

    assert 'id="agfields_geojson"' in rendered
    assert 'name="field_boundaries"' in rendered
    assert 'accept=".geojson,.json"' in rendered
    binary_rendered = template.render(
        ron=SimpleNamespace(mods={"ag_fields"}),
        feature_maturity_labels={"ag_fields": "Experimental"},
        wepp_bin_options=[],
        config={"VECTOR_UPLOAD_BINARY_ENABLED": True},
    )
    assert 'accept=".geojson,.json,.zip,.parquet,.geoparquet"' in binary_rendered
    assert 'data-action="upload-boundaries"' in rendered
    assert 'id="agfields_field_id_key"' in rendered
    assert 'name="field_id_key"' in rendered
    assert 'id="agfields_rotation_accessor"' in rendered
    assert 'name="rotation_accessor"' in rendered
    assert 'data-action="confirm-schema"' in rendered
    assert 'id="agfields_min_area"' in rendered
    assert 'name="agfields_min_area"' in rendered
    assert 'data-action="build-subfields"' in rendered
    assert 'data-role="boundary-summary"' in rendered
    assert 'data-role="schema-status"' in rendered
    assert 'data-role="subfields-summary"' in rendered


def test_ag_fields_control_renders_plant_database_and_mapping_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/ag_fields_pure.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods={"ag_fields"}),
        feature_maturity_labels={"ag_fields": "Experimental"},
        wepp_bin_options=[],
    )

    assert 'id="agfields_plantdb"' in rendered
    assert 'name="plant_database"' in rendered
    assert 'accept=".zip"' in rendered
    assert 'data-action="upload-plantdb"' in rendered
    assert 'data-action="open-mapping"' in rendered
    assert 'id="agfields_rotation_modal"' in rendered
    assert 'data-role="mapping-table-body"' in rendered
    assert 'data-action="save-mapping"' in rendered
    assert 'data-role="unused-mappings"' in rendered


@pytest.mark.parametrize('kind,extension', [('landuse', 'man'), ('soil', 'sol')])
def test_single_source_controls_use_sbs_feedback_and_escape_names(jinja_env, kind, extension):
    common = dict(ron=SimpleNamespace(mods=set(), single_user_defined_uploads=True),
                  wepp=SimpleNamespace(multi_ofe=True), disturbed=None,
                  landuseoptions=[], landuse_management_mapping_options=[], soildboptions=[])
    controller = SimpleNamespace(mode=SimpleNamespace(value=5), nlcd_db='nlcd/2019',
                                 single_selection=0, single_dbselection=None, initial_sat=0.75,
                                 ksflag=False, clear_ssurgo_cache_on_rebuild=False,
                                 uses_esdac=lambda _mode: False,
                                 single_user_defined_filename='<unsafe>.MAN' if kind == 'landuse' else '<unsafe>.SOL')
    common['landuse' if kind == 'landuse' else 'soils'] = controller
    html = jinja_env.get_template(f'controls/{kind}_pure.htm').render(**common)
    assert f'accept=".{extension},.{extension.upper()}"' in html
    assert 'Single User-Defined' in html
    assert f'<span class="wc-field__label">Current {kind} file</span>' in html
    assert '<div class="wc-text-display">' in html
    assert '&lt;unsafe&gt;' in html
    assert '<unsafe>' not in html
    assert 'all hillslopes and all OFEs' in html
    assert 'No disturbed parameterization will be applied' in html
    assert 'id="mofe_buffer_selection"' not in html
    common['ron'].single_user_defined_uploads = False
    html = jinja_env.get_template(f'controls/{kind}_pure.htm').render(**common)
    assert f'id="{kind}_mode5"' not in html


def test_uploaded_landuse_report_selects_accepted_source(jinja_env):
    row = SimpleNamespace(key='single-user-defined', pct_coverage=100, cancov=0.5,
                          cancov_override=None, inrcov=0.5, inrcov_override=None,
                          rilcov=0.5, rilcov_override=None)
    html = jinja_env.get_template('reports/landuse.htm').render(
        report=[row], landuse=SimpleNamespace(mods=[], single_user_defined_filename='<source>.MAN'),
        landuseoptions=[{'Key': 'first', 'Description': 'Catalog', 'ManagementFile': 'first.man'}])
    assert '<option value="single-user-defined" selected>' in html
    assert '&lt;source&gt;.MAN' in html
    assert '<option value="first" ' in html


@pytest.mark.parametrize('multi_ofe,hourly,enabled', [(False, False, False), (False, True, False), (True, False, False), (True, True, True)])
def test_soil_anisotropy_template_eligibility(jinja_env, multi_ofe, hourly, enabled):
    rendered = jinja_env.get_template('controls/wepp_pure_advanced_options/soil_anisotropy.htm').render(
        wepp=SimpleNamespace(multi_ofe=multi_ofe, run_wepp_ui=hourly,
                             soil_anisotropy_upper=25.0, soil_anisotropy_lower=None))
    inputs = re.findall(r'<input\b[^>]*>', rendered)
    upper = next(tag for tag in inputs if 'id="soil_anisotropy_upper"' in tag)
    lower = next(tag for tag in inputs if 'id="soil_anisotropy_lower"' in tag)
    assert 'value="25.0"' in upper
    assert 'value=""' in lower
    assert ('disabled="disabled"' in upper) is not enabled
    assert ('disabled="disabled"' in lower) is not enabled
    assert 'min="1"' in upper and 'min="1"' in lower
    assert 'max="100"' in upper and 'max="10"' in lower
    assert 'disable-readonly' in upper
    assert 'Values above 10 can cause numerical instabilities.' in rendered


def test_soil_armored_bare_control_and_report(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/soil_pure.htm")
    soils = SimpleNamespace(
        mode=SimpleNamespace(value=0), initial_sat=0.75, single_selection=0, single_dbselection=None,
        ksflag=True, clear_ssurgo_cache_on_rebuild=False, uses_esdac=lambda mode: False,
        armored_bare_enabled=True, armored_bare_attempt="completed", armored_bare_unavailable=None,
        armored_bare_result=dict(detected=2, applied=1, area_ha=0.04, inactive_reason=None,
                                 release="20261001", reasons={"applied": 1, "selected_land_use": 1}),
    )
    disturbed = SimpleNamespace(sol_ver=9002, show_armored_bare=False)

    def render():
        return template.render(soils=soils, soildboptions=[], disturbed=disturbed)

    field = 'id="armored_bare_enabled"'
    assert field not in render() and "applied Armored Bare to 1 (0.04 ha)" in render()
    disturbed.show_armored_bare = True
    assert re.search(field + r"[^>]*checked", render())
    soils.armored_bare_unavailable = "Build land use first."
    assert re.search(field + r"[^>]*disabled", render())
    assert "Build land use first." in render()
    report = jinja_env.get_template("reports/soils.htm").render(
        report=[], soils=soils, disturbed=disturbed, esdac_fallback=None,
    )
    assert "data-soil-armored-bare" in report and field in report
