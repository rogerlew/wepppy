from __future__ import annotations

import re
from html import unescape
from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from jinja2 import Environment

from .environment import TEMPLATE_ROOT, _run_request, _template_user


def test_deval_loading_renders_safe_identity_actions_and_lifecycle_targets(
    jinja_env: Environment,
) -> None:
    rendered = jinja_env.overlay(autoescape=True).get_template(
        "reports/deval_loading.htm"
    ).render(
        runid='run-</script><script id="run-injection">',
        config='cfg-" onmouseover="alert(1)',
        job_id='job-</script><script id="job-injection">',
        job_status="queued",
        job_dashboard_url='/rq/job/" onclick="alert(1)',
        refresh_url='/runs/run-1/cfg/report/deval_details?x="</script>',
        skip_cache=True,
    )

    for token in (
        'id="statusChip"',
        'data-state="queued"',
        'id="statusNote"',
        'id="statusSpinner"',
        'id="statusText"',
        'id="errorPanel"',
        'id="errorMessage"',
        "Fresh render requested.",
        'target="_blank" rel="noopener"',
        "const ACTIVE_STATES",
        "const FAILURE_STATES",
        "const MAX_POLL_ERRORS = 5",
    ):
        assert token in rendered
    assert "<script id=\"run-injection\">" not in rendered
    assert "<script id=\"job-injection\">" not in rendered
    assert '" onmouseover="' not in rendered
    assert '" onclick="' not in rendered
    assert "\\u003c/script\\u003e" in rendered


def test_wepp_reports_template_renders_ermit_export_link(jinja_env: Environment) -> None:
    template = jinja_env.get_template("controls/wepp_reports.htm")
    rendered = template.render(
        climate=SimpleNamespace(is_single_storm=False, ss_batch_storms=None, mods=set()),
        prep=SimpleNamespace(has_sbs=False),
        runid="test-run",
        config="test-config",
        run_results_title="Run Results",
        totalwatsed3_exists=False,
        totalwatsed2_exists=False,
        ermit_export_download_url="/runs/test-run/test-config/download/ermit",
        prep_details_export_download_url=None,
        post_wepp_geopackage_export_download_url=None,
        post_wepp_geodatabase_export_download_url=None,
    )

    assert "Hillslope Input CSV for ERMiT and Disturbed WEPP" in rendered
    assert 'href="/runs/test-run/test-config/download/ermit"' in rendered


def test_ermit_export_download_template_exposes_rq_engine_contract(jinja_env: Environment) -> None:
    template = jinja_env.get_template("reports/ermit_export_download.htm")
    rendered = template.render(
        runid="test-run",
        config="test-config",
        ermit_export_submit_url="/rq-engine/api/runs/test-run/test-config/export/ermit",
        ermit_export_session_token_url="/rq-engine/api/runs/test-run/test-config/session-token",
        ermit_export_return_url="/runs/test-run/test-config/report/wepp/results/",
    )

    assert "ERMiT and Disturbed WEPP Export" in rendered
    assert '"/rq-engine/api/runs/test-run/test-config/export/ermit"' in rendered
    assert '"/rq-engine/api/runs/test-run/test-config/session-token"' in rendered
    assert "Download ERMiT Export" in rendered
    assert "Run ID: <code>test-run</code>" in rendered
    assert "Configuration: <code>test-config</code>" in rendered
    assert 'id="ermitExportStatusChip"' in rendered
    assert 'data-state="queued">QUEUED</div>' in rendered
    assert 'id="ermitExportStatusNote"' in rendered
    assert 'data-state="active"' in rendered
    assert 'id="ermitExportSpinner"' in rendered
    assert 'aria-hidden="true"' in rendered
    assert 'id="ermitExportActions"' in rendered
    assert 'id="ermitExportDownloadLink"' in rendered
    assert 'href="#" download' in rendered
    assert 'href="/runs/test-run/test-config/report/wepp/results/"' in rendered
    assert 'id="ermitExportErrorPanel"' in rendered
    assert 'data-state="error" hidden' in rendered
    assert 'id="ermitExportErrorMessage"' in rendered
    assert 'id="ermitExportRetry"' in rendered
    assert 'type="button"' in rendered
    assert "JavaScript is required to run and download" in rendered
    assert "retryButton.addEventListener(\"click\", startExport)" in rendered


def test_base_report_uses_modal_manager_hooks_for_disturbed_controls(jinja_env: Environment) -> None:
    template = jinja_env.get_template("reports/_base_report.htm")
    poweruser = _template_user("PowerUser", authenticated=True)
    rendered = template.render(
        user=poweruser, current_user=poweruser,
        ron=SimpleNamespace(mods={"disturbed"}, runid="test-run", config_stem="test-config", name="", scenario=""),
        request=_run_request(),
    )

    assert 'data-modal-open="puModal"' in rendered
    assert 'data-modal-open="disturbedModal"' in rendered
    assert 'data-modal-open="unitizerModal"' in rendered
    assert 'data-command="open-poweruser"' not in rendered
    assert 'data-command="open-disturbed"' not in rendered
    assert 'data-command="open-unitizer"' not in rendered
    assert "toggleLegacyModal(" not in rendered


def test_base_report_renders_run_readonly_navigation_and_runtime_contract(
    jinja_env: Environment,
) -> None:
    template = jinja_env.from_string(
        """
        {% extends "reports/_base_report.htm" %}
        {% block report_title %}Fixture report{% endblock %}
        {% block report_content %}<article id="fixture-report-content">Ready</article>{% endblock %}
        """
    )
    auth_user = SimpleNamespace(
        has_role=lambda role: role in {"PowerUser", "Admin"},
        roles=["PowerUser", "Admin"],
        is_authenticated=True,
    )
    ron = SimpleNamespace(
        mods={"disturbed"},
        runid="fixture-run",
        config_stem="fixture-config",
        nodb_version=4,
        name="Fixture project",
        scenario="Readonly scenario",
        readonly=True,
        public=True,
        srid=32611,
    )

    def _url_for_run(endpoint: str, **values) -> str:
        return f"/run/{endpoint}/{values.get('runid', '')}/{values.get('config', '')}"

    def _url_for(endpoint: str, **values) -> str:
        if endpoint == "static":
            return f"/static/{values['filename']}"
        return f"/mock/{endpoint}"

    rendered = template.render(
        ron=ron,
        current_ron=ron,
        user=auth_user,
        current_user=auth_user,
        request=SimpleNamespace(
            view_args={"runid": "fixture-run", "config": "fixture-config"},
        ),
        current_ttl=SimpleNamespace(user_disabled=True),
        pup_relpath=None,
        get_last_modified=lambda runid: SimpleNamespace(
            strftime=lambda fmt: "2026-07-28 12:34:56",
            timestamp=lambda: 1785267296,
        ),
        url_for_run=_url_for_run,
        url_for=_url_for,
        static_url=lambda path: f"/static/{path}",
        site_prefix="/weppcloud",
    )

    for token in (
        "<title>Fixture report - Fixture project</title>",
        "wc-container wc-container--fluid",
        'href="/run/run_0.runs0/fixture-run/fixture-config"',
        "fixture-run",
        "fixture-config",
        "NoDb v4",
        'data-project-projection="EPSG:32611"',
        'data-run-last-modified="1785267296"',
        'id="input_name"',
        'name="name"',
        'value="Fixture project"',
        'data-project-field="name"',
        'id="input_scenario"',
        'name="scenario"',
        'value="Readonly scenario"',
        'data-project-field="scenario"',
        "disable-readonly",
        'id="checkbox_readonly"',
        'id="checkbox_public"',
        'id="checkbox_ttl_disabled"',
        'data-modal-open="puModal"',
        'data-modal-open="disturbedModal"',
        'data-modal-open="unitizerModal"',
        'id="fixture-report-content"',
        'id="unitizerModal"',
        'id="disturbedModal"',
        "/static/js/controllers-gl.js",
        "/static/js/controllers_gl_stale_check.js",
        "/static/js/report_csv.js",
        "/static/js/link_target_pref.js",
        "/static/js/sorttable.js",
        "window.runid = runid",
        "window.runId = runid",
        "window.config = config",
    ):
        assert token in rendered

    assert re.search(r'id="checkbox_readonly"[^>]*checked', rendered)
    assert re.search(r'id="checkbox_public"[^>]*checked', rendered)
    assert re.search(r'id="checkbox_ttl_disabled"[^>]*checked', rendered)
    assert rendered.index("/static/js/controllers-gl.js") < rendered.index(
        'id="fixture-report-content"',
    )


def test_base_report_pup_context_hides_parent_actions_and_scopes_requests(
    jinja_env: Environment,
) -> None:
    template = jinja_env.from_string(
        """
        {% extends "reports/_base_report.htm" %}
        {% block report_title %}Child report{% endblock %}
        {% block report_content %}<p id="child-report">Child</p>{% endblock %}
        """
    )
    anon_user = _template_user(authenticated=False)
    ron = SimpleNamespace(
        mods=set(),
        runid="batch;;child",
        config_stem="cfg",
        nodb_version=4,
        name="",
        scenario="",
        readonly=False,
        public=False,
        srid=None,
    )
    rendered = template.render(
        ron=ron,
        current_ron=ron,
        user=anon_user,
        current_user=anon_user,
        request=SimpleNamespace(view_args={"runid": "batch;;child", "config": "cfg"}),
        pup_relpath="children/child",
        site_prefix="/weppcloud",
    )

    assert ">FORK</a>" not in rendered
    assert ">ARCHIVE</a>" not in rendered
    assert 'id="child-report"' in rendered
    assert 'const pupRelPath = "children/child"' in rendered
    assert "url.includes(';;')" in rendered
    assert "url.toLowerCase().includes('%3b%3b')" in rendered
    assert "url.includes('elevationquery')" in rendered
    assert "window.fetch = function(input, init)" in rendered
    assert "XMLHttpRequest.prototype.open = function" in rendered


def test_report_shell_falls_back_to_global_header_without_run_view(
    jinja_env: Environment,
) -> None:
    template = jinja_env.from_string(
        """
        {% extends "reports/_base_report.htm" %}
        {% block report_title %}Global report{% endblock %}
        {% block report_content %}<p id="global-report">Global</p>{% endblock %}
        """
    )
    anon_user = _template_user(authenticated=False)
    ron = SimpleNamespace(
        mods=set(),
        runid="fixture-run",
        config_stem="cfg",
        name="",
        scenario="",
    )
    rendered = template.render(
        ron=ron,
        current_ron=None,
        user=anon_user,
        current_user=anon_user,
        pup_relpath=None,
    )

    assert 'id="global-report"' in rendered
    assert '<header class="wc-header wc-run-header"' not in rendered
    assert '<header class="wc-header">' in rendered


def test_page_container_includes_disturbed_modal(jinja_env: Environment) -> None:
    template = jinja_env.get_template("reports/_page_container.htm")
    rendered = template.render(
        ron=SimpleNamespace(mods={"disturbed"}, runid="test-run", config_stem="test-config", name="", scenario=""),
        current_ron=SimpleNamespace(
            mods={"disturbed"},
            runid="test-run",
            config_stem="test-config",
            nodb_version=None,
            name="",
            scenario="",
            readonly=False,
            public=False,
            pup_relpath=None,
        ),
    )

    assert 'id="disturbedModal"' in rendered


def test_legacy_report_shell_renders_content_state_and_shared_runtime(
    jinja_env: Environment,
) -> None:
    template = jinja_env.from_string(
        """
        {% extends "reports/_page_container.htm" %}
        {% block report_title %}Legacy fixture{% endblock %}
        {% block report_content %}<article id="legacy-report-content">Legacy</article>{% endblock %}
        """
    )
    auth_user = _template_user(authenticated=True)
    ron = SimpleNamespace(
        mods={"disturbed"},
        runid="fixture-run",
        config_stem="cfg",
        nodb_version=3,
        name="Legacy project",
        scenario="Legacy scenario",
        readonly=True,
        public=True,
        srid=None,
        pup_relpath=None,
    )
    rendered = template.render(
        ron=ron,
        current_ron=ron,
        user=auth_user,
        current_user=auth_user,
        request=SimpleNamespace(view_args={"runid": "fixture-run", "config": "cfg"}),
        controllers_gl_expected_build_id="legacy-build",
        static_url=lambda path: f"/static/{path}",
    )

    for token in (
        '<html lang="en">',
        "<title>Legacy fixture - Legacy project</title>",
        'data-controllers-gl-expected-build-id="legacy-build"',
        "/static/js/controllers-gl.js",
        "/static/js/controllers_gl_stale_check.js",
        'id="input_name"',
        'data-project-field="name"',
        'id="checkbox_readonly"',
        'id="checkbox_public"',
        'id="legacy-report-content"',
        'id="unitizerModal"',
        'id="disturbedModal"',
        "/weppcloud/static/js/sorttable.js",
        "Project.getInstance()",
    ):
        assert token in rendered
    assert re.search(r'id="checkbox_readonly"[^>]*checked', rendered)
    assert re.search(r'id="checkbox_public"[^>]*checked', rendered)


def test_wepp_loss_summary_formats_only_slope_cells_to_three_decimals(
    jinja_env: Environment,
) -> None:
    class ReportRows(list):
        def __init__(self, rows: list[list[tuple[object, str]]]) -> None:
            super().__init__(rows)
            self.units = ["ratio", "ratio"]

        @property
        def hdr(self):
            return (header for header in ("Slope", "Other Ratio"))

    hill_report = ReportRows(
        [
            [(1.23456, "ratio"), (0.333333, "ratio")],
            [(0.0, "ratio"), (0.25, "ratio")],
            [(None, "ratio"), (0.5, "ratio")],
        ]
    )
    channel_report = ReportRows(
        [
            [(2.71828, "ratio"), (0.666667, "ratio")],
            [(0.0, "ratio"), (0.75, "ratio")],
            [(None, "ratio"), (1.0, "ratio")],
        ]
    )

    rendered = jinja_env.get_template("reports/wepp/summary.htm").render(
        out_rpt=None,
        hill_rpt=hill_report,
        chn_rpt=channel_report,
        extraneous=False,
        is_singlestorm=False,
        output_scope="baseline",
        unitizer=lambda value, units: f"unitized:{value}:{units}",
        unitizer_units=lambda units: units,
        url_for_run=lambda endpoint, **kwargs: (
            f"/{endpoint}?format={kwargs.get('format', 'html')}"
        ),
    )

    hill_table = rendered.split('id="hill_summary_tbl"', 1)[1].split("</table>", 1)[0]
    channel_table = rendered.split('id="channel_summary_tbl"', 1)[1].split("</table>", 1)[0]

    assert "1.235" in hill_table
    assert "0.000" in hill_table
    assert "2.718" in channel_table
    assert "0.000" in channel_table
    assert hill_table.count("&mdash;") == 1
    assert channel_table.count("&mdash;") == 1
    assert "unitized:0.333333:ratio" in hill_table
    assert "unitized:0.666667:ratio" in channel_table
    assert 'sorttable_customkey="1.23456"' in hill_table
    assert 'sorttable_customkey="2.71828"' in channel_table
    assert 'data-report-table="hillslopes"' in rendered
    assert 'data-report-table="channels"' in rendered
    assert rendered.count(
        'data-report-url="/wepp.report_wepp_loss?format=csv"'
    ) == 2


@pytest.mark.parametrize("scope", ["baseline", "roads"])
@pytest.mark.parametrize("excluded", [[], [0, 1]])
def test_yearly_water_balance_all_years_and_csv_links(jinja_env, scope, excluded):
    def report_url(_endpoint, **values):
        values.pop("runid", None)
        values.pop("config", None)
        return "/yearly_watbal?" + urlencode(values)

    class EmptyReport:
        hdr = units = means = stdevs = pratios = ()

        def __iter__(self):
            return iter(())

    rendered = jinja_env.get_template("reports/wepp/yearly_watbal.htm").render(
        rpt=EmptyReport(), exclude_yr_indxs=excluded, output_scope=scope,
        url_for_run=report_url,
    )
    option = re.search(r'<option value="([^"]+)"[^>]*>Include all years</option>', rendered)
    download = re.search(r'data-report-url="([^"]+)"', rendered)
    assert option and download
    all_query = parse_qs(urlsplit(unescape(option.group(1))).query, keep_blank_values=True)
    csv_query = parse_qs(urlsplit(unescape(download.group(1))).query, keep_blank_values=True)
    assert all_query["exclude_yr_indxs"] == [""]
    assert all_query["output_scope"] == [scope]
    assert csv_query["exclude_yr_indxs"] == [",".join(map(str, excluded))]
    assert csv_query["output_scope"] == [scope]
    assert csv_query["format"] == ["csv"]


def test_report_shell_consumer_inventory_has_explicit_content_blocks() -> None:
    consumers = {
        "reports/_base_report.htm": (
            "reports/ash/ash_contaminant.htm",
            "reports/ash/ash_hillslope.htm",
            "reports/ash/ash_watershed.htm",
            "reports/debris_flow.htm",
            "reports/geneva/summary.htm",
            "reports/storm_event_analyzer.htm",
            "reports/wepp/avg_annual_watbal.htm",
            "reports/wepp/avg_annuals_by_landuse.htm",
            "reports/wepp/daily_streamflow_graph.htm",
            "reports/wepp/observed.htm",
            "reports/wepp/return_periods.htm",
            "reports/wepp/sediment_characteristics.htm",
            "reports/wepp/summary.htm",
            "reports/wepp/yearly_watbal.htm",
        ),
        "reports/_page_container.htm": (
            "reports/rhem/avg_annual_summary.htm",
            "reports/rhem/return_periods.htm",
            "reports/wepp/frq_flood.htm",
            "reports/wepp/log.htm",
            "reports/wepp/prep_details.htm",
        ),
    }

    for parent, template_names in consumers.items():
        for template_name in template_names:
            source = (TEMPLATE_ROOT / template_name).read_text(encoding="utf-8")
            assert f'{{% extends "{parent}" %}}' in source
            assert "{% block report_content %}" in source


def test_report_templates_use_semantic_copy_buttons() -> None:
    template_paths = [
        TEMPLATE_ROOT / "reports/wepp/prep_details.htm",
        TEMPLATE_ROOT / "reports/wepp/frq_flood.htm",
        TEMPLATE_ROOT / "reports/wepp/_return_period_simple_table.htm",
        TEMPLATE_ROOT / "reports/wepp/_return_period_extraneous_table.htm",
        TEMPLATE_ROOT / "reports/rhem/return_periods.htm",
        TEMPLATE_ROOT / "reports/rhem/avg_annual_summary.htm",
    ]

    for template_path in template_paths:
        source = template_path.read_text(encoding="utf-8")
        assert '<a onclick="javascript:copytable(' not in source
        assert 'onclick="copytable(' in source
        assert "aria-label=\"Copy " in source


@pytest.fixture
def return_period_env(mutable_jinja_env: Environment) -> Environment:
    mutable_jinja_env.filters["sort_numeric"] = lambda values, reverse=False: sorted(
        values, key=float, reverse=reverse
    )
    mutable_jinja_env.globals["unitizer"] = lambda value, _units: value
    mutable_jinja_env.globals["unitizer_units"] = lambda units: units
    return mutable_jinja_env


def test_wepp_return_period_template_reports_empty_core_measures(
    return_period_env: Environment,
) -> None:
    template = return_period_env.get_template("reports/wepp/return_periods.htm")
    report = SimpleNamespace(
        return_periods={
            "Precipitation Depth": {
                2: {"mo": 6, "da": 15, "year": 1, "Precipitation Depth": 32.0},
            },
            "Sediment Yield": {
                2: {"mo": 6, "da": 15, "year": 1, "Sediment Yield": 0.4},
            },
        },
        units_d={
            "Precipitation Depth": "mm",
            "Runoff": "mm",
            "Peak Discharge": "m^3/s",
            "Sediment Yield": "tonne",
        },
        intervals=[2],
        exclude_yr_indxs=None,
        years=4,
        num_events=12,
        y0=2020,
    )

    rendered = template.render(
        report=report,
        measure_order=["Precipitation Depth", "Runoff", "Peak Discharge", "Sediment Yield"],
        extraneous=False,
        gringorten_correction=False,
        method="cta",
        exclude_yr_indxs=None,
        exclude_months=[6],
        output_scope="baseline",
        chn_topaz_id_options=[],
        chn_topaz_id_of_interest=None,
    )

    assert '<h2 class="wc-heading__subtitle">Runoff</h2>' in rendered
    assert "For CTA, month exclusions define a seasonal analysis window." in rendered
    assert "recalculates the effective days per year from the remaining event counts" in rendered
    assert "Interpret CTA return periods as recurrence within the included season" in rendered
    assert "No runoff events are available for the current year and month selection." in rendered
    assert '<h2 class="wc-heading__subtitle">Peak Discharge</h2>' in rendered
    assert "No peak discharge events are available for the current year and month selection." in rendered
    assert 'data-report-table="runoff"' not in rendered
    assert 'data-report-table="peak-discharge"' not in rendered


def test_return_period_comparison_renders_independent_dates_and_empty_parent(
    return_period_env: Environment,
) -> None:
    parent = SimpleNamespace(return_periods={}, units_d={}, intervals=[5, 2],
                             exclude_yr_indxs=[0], years=20, num_events=0, y0=2000)
    child = SimpleNamespace(return_periods={"Runoff": {2: {"mo": 3, "da": 4, "year": 2, "Runoff": 17}}},
                            units_d={"Runoff": "mm"}, intervals=[5], y0=2010)
    rendered = return_period_env.get_template("reports/wepp/return_periods.htm").render(
        report=parent, scenario_reports=[{"name": "Burned", "report": parent},
                                         {"name": "undisturbed", "report": child}],
        compare_scenarios=True, selected_omni_scenarios=["undisturbed"],
        omni_scenarios=[{"name": "undisturbed", "reason": None},
                        {"name": "uniform_low", "reason": "Required inputs unavailable."}],
        measure_order=["Runoff"], extraneous=False, gringorten_correction=False,
        method="cta", exclude_yr_indxs=[0], exclude_months=None, output_scope="baseline",
        chn_topaz_id_options=[], chn_topaz_id_of_interest=None,
    )
    assert '<th scope="col">Scenario</th>' in rendered
    assert "03/04/2011" in rendered
    assert 'data-report-table="runoff"' in rendered
    assert "Burned: No runoff events" in rendered
    assert re.search(r'name="omni_scenario" value="undisturbed"[^>]*checked', rendered)
    assert re.search(r'name="omni_scenario" value="uniform_low"[^>]*disabled', rendered)
    assert "OMNI Scenarios Selection" in rendered
    assert re.search(r'<option[^>]+exclude_yr_indxs=0&[^>]+selected>\s*Exclude first year', rendered)


@pytest.mark.parametrize("single_storm", [False, True])
@pytest.mark.parametrize("has_readme", [False, True])
def test_water_interpretation_help_does_not_require_run_readme(jinja_env, single_storm, has_readme):
    rendered = jinja_env.get_template("controls/wepp_reports.htm").render(
        climate=SimpleNamespace(is_single_storm=single_storm, ss_batch_storms=None, mods=set()),
        prep=SimpleNamespace(has_sbs=False), runid="test-run", config="test-config",
        interchange_readme_exists=has_readme, totalwatsed3_exists=False, totalwatsed2_exists=False,
    )
    assert "Understanding water balance and runoff" in rendered
    assert ("Output files, columns, and sample data" in rendered) == has_readme
    assert "Interchange README (schema + preview)" not in rendered


@pytest.mark.parametrize(('mode', 'event_description'), [
    (15, 'These results describe an individual event.'),
    (14, 'Running a new batch requires per-event processing.'),
])
def test_single_storm_results_explain_the_available_event_outputs(jinja_env, mode, event_description):
    rendered = jinja_env.get_template('controls/wepp_reports.htm').render(
        climate=SimpleNamespace(is_single_storm=True, climate_mode=mode,
                                ss_batch_storms=[{'ss_batch_key': 'storm'}] if mode == 14 else None, mods=set()),
        prep=SimpleNamespace(has_sbs=False), runid='test-run', config='test-config',
        totalwatsed3_exists=False, totalwatsed2_exists=False,
    )
    assert 'Single-storm runs are deprecated.' in rendered
    assert event_description in rendered
    assert ('Watershed Event-by-Event Output' in rendered) == (mode == 15)
