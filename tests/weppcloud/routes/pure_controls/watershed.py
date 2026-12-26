from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

from .environment import TEMPLATE_ROOT, _template_user


def test_channel_template_submits_and_hydrates_channel_configuration(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/channel_delineation_pure.htm")
    rendered = template.render(
        watershed=SimpleNamespace(
            uploaded_dem_filename="uploaded-dem.tif",
            set_extent_mode=3,
            map_bounds_text="",
            delineation_backend_is_topaz=False,
            delineation_backend_is_wbt=True,
            mcl=61.0,
            csa=7.0,
            stream_pruning_method="remove_short_streams",
            wbt_fill_or_breach="topaz",
            wbt_blc_dist=777,
        )
    )

    for field_name in (
        "map_center",
        "map_zoom",
        "map_bounds",
        "map_distance",
        "map_bounds_text",
        "map_object",
        "input_upload_dem",
        "input_mcl",
        "input_csa",
        "stream_pruning_method",
        "input_wbt_fill_or_breach",
        "wbt_blc_dist",
    ):
        assert re.search(rf'<(?:input|select|textarea)[^>]*id="{field_name}"[^>]*>', rendered)

    for field_name in (
        "map_center",
        "map_zoom",
        "map_bounds",
        "map_distance",
        "map_bounds_text",
        "map_object",
        "input_upload_dem",
        "wbt_blc_dist",
    ):
        assert re.search(
            rf'<(?:input|textarea)[^>]*id="{field_name}"[^>]*name="{field_name}"',
            rendered,
        )

    assert re.search(r'<input[^>]*id="input_upload_dem"[^>]*name="input_upload_dem"', rendered)
    assert 'accept=".tif,.tiff,.img"' in rendered
    assert "uploaded-dem.tif" in rendered
    assert re.search(r'<input[^>]*id="set_extent_mode_upload_dem"[^>]*checked', rendered)
    assert re.search(r'<input[^>]*id="input_mcl"[^>]*name="input_mcl"[^>]*value="61"', rendered)
    assert re.search(r'<input[^>]*id="input_csa"[^>]*name="input_csa"[^>]*value="7"', rendered)
    assert re.search(
        r'<select[^>]*id="stream_pruning_method"[^>]*name="stream_pruning_method"',
        rendered,
    )
    assert re.search(r'<option value="remove_short_streams" selected>', rendered)
    assert re.search(
        r'<select[^>]*id="input_wbt_fill_or_breach"'
        r'[^>]*name="wbt_fill_or_breach"'
        r'[^>]*data-channel-role="wbt-fill"',
        rendered,
        re.DOTALL,
    )
    assert 'name="input_wbt_fill_or_breach"' not in rendered
    for value, label in (
        ("fill", "Fill"),
        ("breach", "Breach"),
        ("breach_least_cost", r"Breach \(Least Cost\)"),
    ):
        assert re.search(
            rf'<option value="{value}">{label}</option>',
            rendered,
        )
    assert re.search(
        r'<option value="topaz" selected>Topaz Conditioning Algorithm</option>',
        rendered,
    )
    assert re.search(r'<input[^>]*id="wbt_blc_dist"[^>]*name="wbt_blc_dist"[^>]*value="777"', rendered)
    assert 'class="wc-control__description"' in rendered
    assert "/usersum/view/weppcloud/wbt-channel-delineation.md" in rendered
    assert "WBT Channel Delineation guidance" in rendered

    rendered_topaz = template.render(
        watershed=SimpleNamespace(
            uploaded_dem_filename=None,
            set_extent_mode=0,
            map_bounds_text="",
            delineation_backend_is_topaz=True,
            delineation_backend_is_wbt=False,
            mcl=61.0,
            csa=7.0,
            pkcsa=7.0,
        )
    )
    assert 'class="wc-control__description"' not in rendered_topaz
    assert "wbt-channel-delineation.md" not in rendered_topaz


@pytest.mark.parametrize("populated", [False, True])
@pytest.mark.parametrize("lifecycle_state", ["absent", "busy", "invalid_receipt"])
def test_roads_form_renders_without_result_admission(
    jinja_env: Environment, tmp_path: Path, populated: bool, lifecycle_state: str,
) -> None:
    import fcntl

    from wepppy.nodb.mods.roads import Roads
    from wepppy.wepp.interchange import _roads_lifecycle as lifecycle

    roads = Roads(str(tmp_path), "disturbed9002-wbt-mofe.cfg")
    if populated:
        with roads.locked():
            roads._uploaded_geojson_relpath = "roads/roads.uploaded.geojson"
            roads._uploaded_attribute_catalog = {"field_names": ["ROADTYPE"]}
            roads._roads_params["attribute_field_map"] = {"design": "ROADTYPE"}
            roads._roads_params["surface_default"] = "paved"

    if lifecycle_state == "invalid_receipt":
        receipt = tmp_path / lifecycle.RECEIPT
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text("invalid receipt")

    def render_and_check():
        rendered = jinja_env.get_template("controls/roads_pure.htm").render(roads=roads)
        assert '<form id="roads_form"' in rendered
        assert 'id="run_roads_wepp"' in rendered
        if populated:
            assert "roads/roads.uploaded.geojson" in rendered
            assert re.search(r'<option\s+value="ROADTYPE"\s+selected', rendered)
            assert re.search(r'<option\s+value="paved"\s+selected', rendered)

    if lifecycle_state == "busy":
        with (tmp_path / lifecycle.LOCK).open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with pytest.raises(lifecycle.RoadsResultsUnavailable, match="Roads is busy"):
                roads.query_summary()
            render_and_check()
    else:
        render_and_check()


def test_roads_template_uses_standard_control_shell_layout(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/roads_pure.htm")
    rendered = template.render()

    assert '<form id="roads_form"' in rendered
    assert 'class="wc-control' in rendered
    assert 'id="roads_geojson_file"' in rendered
    assert 'data-roads-action="upload"' in rendered
    assert 'id="roads_geojson_file-progress"' in rendered
    assert 'class="wc-upload-progress"' in rendered
    assert 'id="roads_upload_message"' in rendered
    assert 'id="roads_prepare_segments"' in rendered
    assert 'id="run_roads_wepp"' in rendered
    assert "Upload roads vector file" in rendered
    assert "Prepare Segment Candidates" in rendered
    assert "lowpoint decisions" in rendered
    assert 'id="roads-results"' in rendered
    assert 'id="run_roads_lock"' in rendered
    assert 'id="roads_status"' in rendered
    assert 'id="roads_info"' in rendered
    assert 'id="roads_stacktrace"' in rendered
    assert "pure-u-md-1-2" not in rendered


def test_geneva_template_renders_parameterized_controls_and_standard_button_row(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("controls/geneva_pure.htm")
    rendered = template.render()

    assert '<form id="geneva_form"' in rendered
    assert "Configure Geneva runoff parameters" in rendered
    assert 'id="geneva_controller_data"' in rendered
    assert 'data-geneva-config' in rendered
    assert 'id="geneva_save_config"' not in rendered
    assert 'id="geneva_refresh_state"' not in rendered
    assert 'id="geneva_prepare_hrus"' not in rendered
    assert 'id="geneva_build_frequency_panel"' not in rendered
    assert 'id="geneva_run_batch"' in rendered
    assert 'id="hint_run_geneva_run_workflow"' in rendered
    assert 'id="hint_run_geneva"' in rendered
    assert 'id="geneva_results"' not in rendered
    assert 'id="geneva-results"' in rendered
    assert "Edit Geneva CN Table" in rendered
    assert "Query Geneva Summary" in rendered
    assert "View Geneva Report" in rendered
    assert "Geneva enabled" not in rendered
    assert "pure-button-primary" in rendered
    assert "wc-button-row--full" not in rendered

    source = (TEMPLATE_ROOT / "controls/geneva_pure.htm").read_text(encoding="utf-8")
    assert "button_row(full_width=True)" not in source
    assert '"state_url": rq_base ~ "/geneva/state"' in source
    assert '"run_workflow_url": rq_base ~ "/geneva/run-workflow"' in source
    assert '{% set rq_base = "/rq-engine/api/runs/" ~ (runid | urlencode) ~ "/" ~ (config | urlencode) %}' in source
    assert 'data-geneva-action="run-workflow"' in source


def test_geneva_summary_report_template_embeds_single_json_payload(jinja_env: Environment) -> None:
    template = jinja_env.get_template("reports/geneva/summary.htm")
    summary_payload = {
        "schema_version": 1,
        "filters": {
            "datasource_id": "all",
            "ari_years": [10],
            "measure": "peak_discharge",
        },
        "filter_options": {
            "datasource_ids": ["all", "cligen_freq", "noaa14_pds"],
            "datasource_availability": {"cligen_freq": True, "noaa14_pds": False},
            "ari_years": [10, 25],
            "measures": ["peak_discharge", "runoff_depth", "runoff_volume"],
            "duration_minutes": [30, 60],
        },
        "assumptions": {
            "arc_condition": "arc_ii",
            "storm_distribution_assumption": "neh4_type_b",
            "uniform_rainfall_assumed": True,
        },
        "chart": {
            "x_axis": "intensity_mm_per_hr",
            "y_axis": "selected_measure",
            "series_grouping": "ari_years",
            "marker_grouping": "duration_minutes",
            "series": [],
        },
        "selected_storm_id": None,
        "event_table": [],
        "warnings": [],
        "errors": [],
    }
    rendered = template.render(
        runid="run-1",
        config="cfg",
        summary_payload=summary_payload,
    )

    assert rendered.count('id="geneva-summary-payload"') == 1
    assert 'type="application/json"' in rendered
    assert '"storm_distribution_assumption": "neh4_type_b"' in rendered
    assert 'id="geneva-summary-datasource"' in rendered
    assert 'id="geneva-summary-ari"' in rendered
    assert 'id="geneva-summary-measure"' in rendered
    assert 'data-query-url="/runs/run-1/cfg/query/geneva/summary"' in rendered
    assert 'class="wc-panel wc-stack"' in rendered
    assert 'data-geneva-summary-chart' in rendered
    assert 'data-geneva-summary-event-body' in rendered
    assert 'class="wc-table wc-table--dense sortable"' in rendered
    assert '<th scope="col">Status</th>' not in rendered
    assert 'data-sort-type="numeric">Intensity (mm/hr)</th>' in rendered
    assert 'data-sort-type="numeric">Peak Discharge</th>' in rendered


def test_roads_summary_report_template_renders_with_base_layout(jinja_env: Environment) -> None:
    template = jinja_env.get_template("reports/roads/summary.htm")
    rendered = template.render(
        roads_status={},
        roads_summary={},
        roads_run_summary={},
        roads_report_resources={},
        roads_report_links=[],
        roads_resource_links=[],
    )

    assert "Roads Run Results" in rendered
    assert "<!doctype html>" in rendered


def test_roads_reports_control_template_renders_with_link_panel(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/roads_reports.htm")
    rendered = template.render(
        roads_status={},
        roads_summary={},
        roads_run_summary={},
        roads_report_resources={},
        roads_report_links=[],
        roads_resource_links=[],
        run_results_title="Run Results",
    )

    assert "Roads Results" in rendered
    assert "Run Results" in rendered


def test_subcatchments_template_preserves_wbt_and_mofe_build_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/subcatchments_pure.htm")
    rendered = template.render(
        watershed=SimpleNamespace(
            delineation_backend_is_topaz=False,
            delineation_backend_is_wbt=True,
            abstraction_backend_is_peridot=False,
            mofe_target_length=80,
            mofe_max_ofes=9,
            mofe_buffer=True,
            mofe_buffer_length=35,
        ),
        wepp=SimpleNamespace(multi_ofe=True),
    )

    assert 'id="build_subcatchments_form"' in rendered
    assert 'id="input_pkcsa" value="-1" name="pkcsa"' in rendered
    assert 'id="input_pkcsa_en" value="-1" name="pkcsa_en"' in rendered
    assert 'id="input_mofe_target_length"' in rendered
    assert 'name="mofe_target_length"' in rendered
    assert 'id="input_mofe_max_ofes"' in rendered
    assert 'name="mofe_max_ofes"' in rendered
    assert 'id="checkbox_mofe_buffer"' in rendered
    assert 'name="mofe_buffer"' in rendered
    assert 'id="input_mofe_buffer_length"' in rendered
    assert 'name="mofe_buffer_length"' in rendered
    assert 'id="btn_build_subcatchments"' in rendered
    assert 'data-subcatchment-action="build"' in rendered
    assert 'id="hint_build_subcatchments"' in rendered


def test_geneva_summary_report_renders_filters_and_map_targets(
    jinja_env: Environment,
) -> None:
    template = jinja_env.get_template("reports/geneva/summary.htm")
    auth_user = _template_user(authenticated=True)
    ron = SimpleNamespace(
        mods={"geneva"},
        runid="geneva-run",
        config_stem="geneva-cfg",
        nodb_version=4,
        name="Geneva project",
        scenario="Summary",
        readonly=False,
        public=False,
        srid=4326,
    )
    summary_payload = {
        "schema_version": 1,
        "filters": {
            "datasource_id": "cligen_freq",
            "ari_years": [25],
            "measure": "runoff_depth",
        },
        "filter_options": {
            "datasource_ids": ["all", "cligen_freq", "noaa14_pds"],
            "datasource_availability": {"cligen_freq": True, "noaa14_pds": False},
            "ari_years": [10, 25],
            "measures": ["peak_discharge", "runoff_depth", "runoff_volume"],
            "duration_minutes": [30],
        },
        "assumptions": {},
        "storm_parameters": {},
        "chart": {"series": []},
        "selected_storm_id": None,
        "event_table": [],
        "warnings": [],
        "errors": [],
    }
    rendered = template.render(
        runid="geneva-run",
        config="geneva-cfg",
        ron=ron,
        current_ron=ron,
        user=auth_user,
        current_user=auth_user,
        request=SimpleNamespace(view_args={"runid": "geneva-run", "config": "geneva-cfg"}),
        summary_payload=summary_payload,
        unitizer_nodb=SimpleNamespace(is_english=False, preferences={}),
        precisions={},
        site_prefix="/weppcloud",
        static_url=lambda path: f"/static/{path}",
    )

    for token in (
        "<title>Geneva Summary - Geneva project</title>",
        'data-geneva-summary-root',
        'data-query-url="/weppcloud/runs/geneva-run/geneva-cfg/query/geneva/summary"',
        'data-map-features-url="/weppcloud/runs/geneva-run/geneva-cfg/query/geneva/hru_map_features"',
        'data-map-rows-url="/weppcloud/runs/geneva-run/geneva-cfg/query/geneva/hru_map_rows"',
        'id="geneva-summary-payload"',
        'type="application/json"',
        'id="geneva-summary-datasource"',
        'id="geneva-summary-ari"',
        'id="geneva-summary-measure"',
        'value="cligen_freq" selected',
        'value="25" selected',
        'value="runoff_depth" selected',
        'data-geneva-summary-chart',
        'data-geneva-summary-chart-empty',
        'id="geneva-summary-map-measure"',
        'data-geneva-summary-map-refresh',
        'id="geneva-summary-map-canvas"',
        'aria-label="Geneva HRU choropleth map viewport"',
        'data-geneva-summary-map-empty',
        'data-geneva-summary-map-error',
        'id="geneva-summary-event-table"',
        'data-geneva-summary-events-empty',
    ):
        assert token in rendered

    embedded_payload = re.search(
        r'<script id="geneva-summary-payload" type="application/json">(.*?)</script>',
        rendered,
        re.DOTALL,
    )
    assert embedded_payload is not None
    assert json.loads(embedded_payload.group(1)) == summary_payload


def test_map_templates_do_not_use_application_role_for_canvas() -> None:
    map_template = (TEMPLATE_ROOT / "controls/map_pure_gl.htm").read_text(encoding="utf-8")
    runs_template = (TEMPLATE_ROOT / "user/runs2.html").read_text(encoding="utf-8")

    assert 'id="mapid" class="wc-map__canvas" role="application"' not in map_template
    assert 'id="runs-map-canvas" class="wc-map__canvas" role="application"' not in runs_template
    assert 'id="mapid" class="wc-map__canvas" aria-label="Watershed map viewport"' in map_template
    assert 'id="runs-map-canvas" class="wc-map__canvas" aria-label="Runs map viewport"' in runs_template


def test_map_template_renders_orchestration_actions_and_targets(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/map_pure_gl.htm").render()

    for token in (
        'form id="setloc_form"',
        'id="input_centerloc"',
        'name="input_centerloc"',
        'data-map-action="go"',
        'data-map-action="find-topaz"',
        'data-map-action="find-wepp"',
        'id="mapid" class="wc-map__canvas" aria-label="Watershed map viewport"',
        'id="drilldown"',
        'id="mapstatus-cursor"',
    ):
        assert token in rendered

    assert rendered.index('id="input_centerloc"') < rendered.index('data-map-action="go"')
    assert rendered.index('data-map-action="find-topaz"') < rendered.index('data-map-action="find-wepp"')


def test_map_template_renders_layer_defaults_and_legend_hosts(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/map_pure_gl.htm").render()

    assert '<input type="checkbox" id="sbs_color_shift_toggle">' in rendered
    assert 'id="sbs_color_shift_toggle" checked' not in rendered
    assert re.search(r'id="sub_cmap_radio_default"[^>]*checked', rendered)
    assert 'id="sub_legend" class="wc-map-legend" aria-live="polite"' in rendered
    assert 'id="sbs_legend" class="wc-map-legend" aria-live="polite"' in rendered


def test_outlet_template_renders_selection_modes_and_lifecycle_targets(jinja_env: Environment) -> None:
    rendered = jinja_env.get_template("controls/set_outlet_pure.htm").render()

    for token in (
        'form id="set_outlet_form"',
        'name="set_outlet_mode"',
        'id="set_outlet_mode_cursor"',
        'id="set_outlet_mode_entry"',
        'data-outlet-action="cursor-toggle"',
        'data-outlet-action="entry-submit"',
        'id="input_set_outlet_entry"',
        'data-outlet-entry-field=""',
        'id="hint_set_outlet_cursor"',
        'id="set_outlet_status_panel"',
        'id="set_outlet_stacktrace_panel"',
    ):
        assert token in rendered

    assert re.search(r'id="set_outlet_mode_cursor"[^>]*checked', rendered)
    assert 'id="set_outlet_mode_entry" checked' not in rendered
    assert re.search(r'id="set_outlet_mode1_controls"[^>]*hidden', rendered)


@pytest.mark.parametrize("ready", [False, True])
def test_roads_water_help_available_with_pending_or_ready_resources(jinja_env, ready):
    rendered = jinja_env.get_template("controls/roads_reports.htm").render(
        roads_status={}, roads_run_summary={"status": "completed" if ready else "pending"},
        roads_report_resources={"status": "ready" if ready else "pending", "missing_relpaths": []},
        roads_report_links=[{"href": "/roads-scoped-report?output_scope=roads", "label": "Scoped report"}],
    )
    assert "Understanding water balance and runoff" in rendered
    assert ('href="/roads-scoped-report?output_scope=roads"' in rendered) == ready
