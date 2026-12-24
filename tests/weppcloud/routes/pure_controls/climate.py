from __future__ import annotations

import hashlib
import importlib
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from jinja2 import Environment

from wepppy.nodb.project_config_capabilities import resolve_run_capability_authority
from wepppy.nodb.project_config_reader import ProjectConfigStatus
from wepppy.nodb.project_config_snapshot import (
    materialize_preset_snapshot,
    resolve_preset_snapshot,
)
from wepppy.project_config_serialization import parse_config_text


def _eu_preset_authority(root: Path):
    candidate = resolve_preset_snapshot(
        "eu-disturbed",
        {},
        source_revision="test-revision",
    )
    materialize_preset_snapshot(root, candidate)
    values = parse_config_text(candidate.config_bytes.decode("utf-8"))
    config = SimpleNamespace(
        project_config_status=ProjectConfigStatus(
            "flattened",
            str(root),
            "eu-disturbed.cfg",
            True,
            True,
            config_sha256=hashlib.sha256(candidate.config_bytes).hexdigest(),
        ),
        config_get_raw=lambda section, option, default=None: values.get(
            section, {}
        ).get(option, default),
        config_get_list=lambda section, option, default=None: values.get(
            section, {}
        ).get(option, default),
    )
    return resolve_run_capability_authority(config)


@pytest.fixture
def climate() -> SimpleNamespace:
    return SimpleNamespace(
        catalog_id="prism_stochastic",
        climate_mode=SimpleNamespace(value=5),
        climatestation_mode=SimpleNamespace(value=-1),
        climate_spatialmode=SimpleNamespace(value=0),
        uses_tenerife_station_catalog=False,
        is_single_storm=False,
        datasetMap={},
        input_years=30,
        observed_start_year=1981,
        observed_end_year=2024,
        future_start_year=2030,
        future_end_year=2060,
        cli_fn=None,
        orig_cli_fn=None,
        climate_daily_temp_ds="null",
        use_gridmet_wind_when_applicable=True,
        adjust_mx_pt5=False,
        silent_pass_observed_quality_guard=False,
        precip_scaling_mode=SimpleNamespace(value=0),
        precip_scale_factor=None,
        precip_monthly_scale_factors=None,
        precip_scale_reference=None,
        precip_scale_factor_map=None,
    )


def test_climate_template_renders_catalog_station_and_build_contract(
    jinja_env: Environment,
    climate: SimpleNamespace,
) -> None:
    template = jinja_env.get_template("controls/climate_pure.htm")
    climate.cligen_seed = 24680
    catalog = [
        {
            "catalog_id": "prism_stochastic",
            "label": "PRISM stochastic",
            "description": "Test catalog",
            "help_text": "Test help",
            "group": "Stochastic",
            "group_hint": "",
            "climate_mode": 5,
            "ui_exposed": True,
        }
    ]
    rendered = template.render(climate=climate, climate_catalog=catalog)

    assert 'id="climate_catalog_data"' in rendered
    scaling_radios = re.findall(r'<input\b[^>]*name="precip_scaling_mode"[^>]*>', rendered)
    checked_scaling = [radio for radio in scaling_radios if re.search(r'\bchecked\b', radio)]
    assert len(checked_scaling) == 1
    assert 'id="climate_precipscaling_mode0"' in checked_scaling[0]
    assert 'id="climate_catalog_id"' in rendered
    assert 'name="climate_catalog_id"' in rendered
    assert 'id="climate_mode"' in rendered
    assert 'name="climate_mode"' in rendered
    assert 'id="climate_dataset_prism_stochastic"' in rendered
    assert 'data-climate-action="dataset"' in rendered
    assert 'id="climatestation_mode_auto"' in rendered
    assert 'name="climatestation_mode"' in rendered
    assert 'id="climate_station_selection"' in rendered
    assert 'name="climate_station_selection"' in rendered
    assert 'id="climate_spatialmode0"' in rendered
    assert 'name="climate_spatialmode"' in rendered
    assert 'id="input_years"' in rendered
    assert 'name="input_years"' in rendered
    assert 'id="btn_build_climate"' in rendered
    assert 'data-climate-action="build"' in rendered
    assert 'id="hint_build_climate"' in rendered
    assert 'id="climate_status_panel"' in rendered
    assert 'id="cligen_seed"' in rendered
    assert 'name="cligen_seed"' in rendered
    assert 'time to peak' in rendered
    assert 'name="cligen_binary"' not in rendered
    assert 'name="cligen_observed_input"' not in rendered
    assert 'value="24680"' in rendered

    assert 'name="edde_projection"' in rendered
    assert 'value="" selected' in rendered
    climate.edde_projection = "WRF-MPI/SSP3-7.0"
    selected_rendered = template.render(climate=climate, climate_catalog=catalog)
    assert 'value="WRF-MPI/SSP3-7.0" selected' in selected_rendered

    from wepppy.climates.maca_catalog import PROJECTION_OPTIONS
    climate.maca_projection_options = PROJECTION_OPTIONS
    for selected in ('GFDL-ESM2G/RCP8.5', 'CCSM4/RCP4.5', ''):
        climate.maca_projection_selected = selected
        maca_rendered = template.render(climate=climate, climate_catalog=catalog)
        select = re.search(r'<select[^>]*name="maca_projection".*?</select>', maca_rendered, re.S).group()
        assert select.count('<option') == 41
        assert f'value="{selected}" selected' in select
        assert maca_rendered.index('id="maca_projection_container"') < maca_rendered.index('id="future_years_container"')

    climate.uses_tenerife_station_catalog = True
    tenerife_rendered = template.render(climate=climate, climate_catalog=catalog)
    assert 'id="cligen_seed"' in tenerife_rendered
    assert 'id="checkbox_use_gridmet_wind_when_applicable"' not in tenerife_rendered


@pytest.mark.parametrize("initial_dataset", ["vanilla_cligen", "prism_stochastic"])
@pytest.mark.parametrize("observed_dataset", ["observed_daymet", "observed_gridmet"])
@pytest.mark.parametrize("availability", ["available", "restricted", "hidden", "disabled"])
def test_climate_template_keeps_spatial_options_for_dataset_switching(
    jinja_env: Environment,
    climate: SimpleNamespace,
    initial_dataset: str,
    observed_dataset: str,
    availability: str,
) -> None:
    from wepppy.nodb.locales import get_climate_dataset

    climate.catalog_id = initial_dataset
    initial = get_climate_dataset(initial_dataset).to_mapping()
    observed = get_climate_dataset(observed_dataset).to_mapping()
    climate.climate_mode = SimpleNamespace(value=initial["climate_mode"])
    if availability == "restricted":
        observed["spatial_modes"] = [0, 1]
    elif availability == "hidden":
        observed["ui_exposed"] = False
    elif availability == "disabled":
        observed["current_selection_disabled"] = True
    catalog = [initial, observed]
    template = jinja_env.get_template("controls/climate_pure.htm")
    rendered = template.render(climate=climate, climate_catalog=catalog)
    interpolated = re.search(r'id="climate_spatialmode2"[^>]*>', rendered)
    if availability != "available":
        assert interpolated is None
        return
    assert interpolated is not None
    assert 'aria-describedby="climate_spatialmode_availability climate_spatialmode_help"' in rendered
    assert rendered.index('id="climate_spatialmode2"') < rendered.index(
        'id="climate_spatialmode_availability"'
    ) < rendered.index('id="climate_spatialmode_help"')
    assert "disabled" in interpolated.group(0)
    assert "checked" not in interpolated.group(0)

    # Reloading the observed selection must retain an enabled checked radio.
    climate.catalog_id = observed_dataset
    climate.climate_mode = SimpleNamespace(value=observed["climate_mode"])
    climate.climate_spatialmode = SimpleNamespace(value=2)
    rendered = template.render(climate=climate, climate_catalog=catalog)
    interpolated = re.search(r'id="climate_spatialmode2"[^>]*>', rendered)
    assert interpolated is not None
    assert "disabled" not in interpolated.group(0)
    assert "checked" in interpolated.group(0)


def test_schema_v1_europe_preset_renders_exact_climate_radios(
    jinja_env: Environment,
    climate: SimpleNamespace,
    tmp_path: Path,
) -> None:
    from wepppy.nodb.locales import get_climate_dataset

    authority = _eu_preset_authority(tmp_path)
    assert authority.graph is not None
    climate.catalog_id = "vanilla_cligen"
    climate.climate_mode = SimpleNamespace(value=0)
    climate.use_gridmet_wind_when_applicable = False
    catalog = [
        get_climate_dataset(catalog_id).to_mapping()
        for catalog_id in authority.graph.climate_datasets
    ]

    rendered = jinja_env.get_template("controls/climate_pure.htm").render(
        climate=climate,
        climate_catalog=catalog,
    )

    rendered_ids = set(
        re.findall(r'id="climate_dataset_(?!section)([^"]+)"', rendered)
    )
    assert rendered_ids == {
        "vanilla_cligen",
        "eobs_modified",
        "user_defined_cli",
    }
    for excluded in (
        "prism_stochastic",
        "observed_daymet",
        "observed_gridmet",
        "dep_nexrad",
        "future_cmip5",
        "agdc",
    ):
        assert f'id="climate_dataset_{excluded}"' not in rendered


def _nlcd_authority() -> SimpleNamespace:
    return SimpleNamespace(
        defaults={"landuse_dataset": "nlcd-2019"},
        landuse_datasets=("nlcd-2019",),
        climate_datasets=("vanilla-cligen",),
    )


def _landcover(key: str, catalog_id: str, label: str) -> SimpleNamespace:
    return SimpleNamespace(
        kind="landcover",
        key=key,
        catalog_id=catalog_id,
        label=label,
        description=None,
        management_file=None,
    )


def _landuse_for_dataset(current: str, available: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(
        mode=SimpleNamespace(value=0),
        nlcd_db=current,
        available_datasets=[available],
        single_selection="42",
        mofe_buffer_selection="42",
        user_defined_landcover_fn=None,
        mapping="disturbed",
    )


def _retired_climate_dataset() -> dict:
    return {
        "catalog_id": "retired-climate",
        "label": "Retired climate",
        "description": "Persisted current selection",
        "help_text": "",
        "group": "Stochastic",
        "group_hint": "",
        "climate_mode": 5,
        "station_modes": [-1, 0, 1],
        "default_station_mode": 0,
        "spatial_modes": [0, 1, 2],
        "default_spatial_mode": 1,
        "ui_exposed": False,
    }


def _render_landuse_selection(
    jinja_env: Environment,
    landuse: SimpleNamespace,
    landcover_datasets,
    *,
    landuse_modes,
    disabled_landcover,
    selected_landcover,
) -> str:
    return jinja_env.get_template("controls/landuse_pure.htm").render(
        landuse=landuse,
        landuseoptions=[{"Key": "42", "Description": "Forest"}],
        landuse_management_mapping_options=[{
            "Key": "disturbed", "Description": "Disturbed",
        }],
        landcover_datasets=landcover_datasets,
        disabled_landcover_datasets=disabled_landcover,
        landuse_method_modes=landuse_modes,
        selected_landcover_dataset=selected_landcover,
        wepp=SimpleNamespace(multi_ofe=False),
        ron=SimpleNamespace(mods=set()),
    )


def test_run_context_renders_outside_axis_climate_with_ordinary_landcover(
    jinja_env: Environment,
    climate: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run0_module = importlib.import_module(
        "wepppy.weppcloud.routes.run_0.run_0_bp"
    )
    authority = _nlcd_authority()
    landcover = _landcover("nlcd/2024", "nlcd-2019", "NLCD")
    landuse = _landuse_for_dataset("nlcd/2024", landcover)
    climate.catalog_id = "retired-climate"
    climate.climatestation_mode = SimpleNamespace(value=5)
    retired_payload = _retired_climate_dataset()
    monkeypatch.setattr(
        run0_module,
        "get_climate_dataset",
        lambda _catalog_id: SimpleNamespace(
            to_mapping=lambda: dict(retired_payload)
        ),
    )
    monkeypatch.setattr(
        run0_module,
        "landuse_capability_modes",
        lambda *_args: frozenset({0}),
    )
    climate_catalog = [{
        "catalog_id": "vanilla-cligen",
        "label": "Vanilla CLIGEN",
        "description": "",
        "help_text": "",
        "group": "Stochastic",
        "group_hint": "",
        "climate_mode": 0,
        "ui_exposed": True,
    }]
    landcover_datasets = [landcover]

    landuse_modes, disabled_landcover, selected_landcover = (
        run0_module._apply_current_dataset_compatibility(
            authority,
            landuse,
            climate,
            climate_catalog,
            landcover_datasets,
            "single-ofe",
        )
    )

    climate_html = jinja_env.get_template("controls/climate_pure.htm").render(
        climate=climate,
        climate_catalog=climate_catalog,
    )
    landuse_html = _render_landuse_selection(
        jinja_env, landuse, landcover_datasets,
        landuse_modes=landuse_modes,
        disabled_landcover=disabled_landcover,
        selected_landcover=selected_landcover,
    )

    retired_option = re.search(
        r'id="climate_dataset_retired-climate"[^>]*>', climate_html
    )
    assert retired_option is not None
    assert "checked" in retired_option.group(0)
    assert "disabled" in retired_option.group(0)
    mesonet_option = re.search(r'id="climatestation_mode5"[^>]*>', climate_html)
    assert mesonet_option is not None
    assert "checked" in mesonet_option.group(0)
    assert "disabled" in mesonet_option.group(0)
    assert 'id="climatestation_mode_auto"' not in climate_html
    assert 'id="climatestation_mode0"' not in climate_html
    assert 'id="climatestation_mode1"' not in climate_html
    assert 'id="climate_spatialmode0"' in climate_html
    assert 'id="climate_spatialmode1"' not in climate_html
    assert 'id="climate_spatialmode2"' not in climate_html
    build_button = re.search(r'id="btn_build_climate"[^>]*>', climate_html)
    assert build_button is not None
    assert "disabled" not in build_button.group(0)
    assert landcover_datasets == [landcover]
    assert disabled_landcover == []
    assert 'option value="nlcd/2024" selected' in landuse_html

    climate.catalog_id = "vanilla-cligen"
    climate.climatestation_mode = SimpleNamespace(value=1)
    climate.climate_spatialmode = SimpleNamespace(value=2)
    authorized_catalog = [{
        **retired_payload,
        "catalog_id": "vanilla-cligen",
        "label": "Vanilla CLIGEN",
        "station_modes": [-1, 0],
        "spatial_modes": [0, 1],
        "ui_exposed": True,
    }]
    run0_module._apply_current_dataset_compatibility(
        authority,
        landuse,
        climate,
        authorized_catalog,
        landcover_datasets,
        "single-ofe",
    )
    relationship_html = jinja_env.get_template(
        "controls/climate_pure.htm"
    ).render(climate=climate, climate_catalog=authorized_catalog)

    assert authorized_catalog[0]["station_modes"] == [-1, 0, 1]
    assert authorized_catalog[0]["disabled_station_modes"] == [1]
    relationship_station = re.search(
        r'id="climatestation_mode1"[^>]*>', relationship_html
    )
    assert relationship_station is not None
    assert "checked" in relationship_station.group(0)
    assert "disabled" in relationship_station.group(0)
    relationship_spatial = re.search(
        r'id="climate_spatialmode2"[^>]*>', relationship_html
    )
    assert relationship_spatial is not None
    assert "checked" in relationship_spatial.group(0)
    assert "disabled" in relationship_spatial.group(0)


def test_run_context_renders_outside_locale_current_landcover_disabled(
    jinja_env: Environment,
) -> None:
    run0_module = importlib.import_module(
        "wepppy.weppcloud.routes.run_0.run_0_bp"
    )
    authority = _nlcd_authority()
    allowed_landcover = _landcover("nlcd/2024", "nlcd-2024", "NLCD")
    current_runtime = "eu/CORINE_LandCover/2018"
    landuse = _landuse_for_dataset(current_runtime, allowed_landcover)
    landcover_datasets = [allowed_landcover]

    landuse_modes, disabled_landcover, selected_landcover = (
        run0_module._apply_current_dataset_compatibility(
            authority,
            landuse,
            SimpleNamespace(catalog_id="vanilla-cligen"),
            [],
            landcover_datasets,
            "single-ofe",
        )
    )
    rendered = _render_landuse_selection(
        jinja_env, landuse, landcover_datasets,
        landuse_modes=landuse_modes,
        disabled_landcover=disabled_landcover,
        selected_landcover=selected_landcover,
    )

    current_option = re.search(
        r'<option value="eu/CORINE_LandCover/2018"[^>]*>', rendered
    )
    assert current_option is not None
    assert "selected" in current_option.group(0)
    assert "disabled" in current_option.group(0)
    assert disabled_landcover == [current_runtime]
    assert [item.key for item in landcover_datasets].count(current_runtime) == 1


def test_australia_run_control_selects_stored_builder_landcover_default(
    jinja_env: Environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run0_module = importlib.import_module(
        "wepppy.weppcloud.routes.run_0.run_0_bp"
    )
    authority = SimpleNamespace(
        locale_profiles=("australia",),
        defaults={"landuse_dataset": "australia-landuse-2010-2011"},
        landuse_datasets=("australia-landuse-2010-2011",),
        climate_datasets=("vanilla-cligen",),
    )
    australia_landcover = _landcover(
        "au/landuse_201011/lu10v5ua", "australia-landuse-2010-2011", "Australia Land Use 2010–2011"
    )
    landuse = _landuse_for_dataset("nlcd/2019", australia_landcover)
    landcover_datasets = [australia_landcover]
    monkeypatch.setattr(
        run0_module,
        "landuse_capability_modes",
        lambda *_args: frozenset({0, 1, 4}),
    )

    landuse_modes, disabled_landcover, selected_landcover = (
        run0_module._apply_current_dataset_compatibility(
            authority,
            landuse,
            SimpleNamespace(catalog_id="vanilla-cligen"),
            [],
            landcover_datasets,
            "single-ofe",
        )
    )
    rendered = _render_landuse_selection(
        jinja_env, landuse, landcover_datasets,
        landuse_modes=landuse_modes,
        disabled_landcover=disabled_landcover,
        selected_landcover=selected_landcover,
    )

    assert selected_landcover == "au/landuse_201011/lu10v5ua"
    assert disabled_landcover == []
    assert 'option value="au/landuse_201011/lu10v5ua" selected' in rendered
    assert 'option value="nlcd/2019"' not in rendered


def test_climate_template_renders_upload_and_scaling_contract(
    jinja_env: Environment,
    climate: SimpleNamespace,
) -> None:
    template = jinja_env.get_template("controls/climate_pure.htm")
    climate.catalog_id = "user_defined_cli"
    climate.climate_mode = SimpleNamespace(value=12)
    climate.climatestation_mode = SimpleNamespace(value=4)
    climate.cli_fn = "cli/custom.cli"
    climate.multiple_scaling_reference_location = "climate_file_location"
    climate.climate_daily_temp_ds = "gridmet"
    climate.adjust_mx_pt5 = True
    climate.silent_pass_observed_quality_guard = True
    climate.precip_scaling_mode = SimpleNamespace(value=2)
    climate.precip_scale_factor = 1.1
    climate.precip_monthly_scale_factors = [1.0] * 12
    climate.precip_scale_reference = "prism"
    climate.precip_scale_factor_map = "/configured/daymet_scale.tif"
    catalog = [{
        "catalog_id": "user_defined_cli", "label": "User CLI", "description": "",
        "help_text": "", "group": "User-Defined", "group_hint": "",
        "climate_mode": 12, "ui_exposed": True,
    }]
    rendered = template.render(climate=climate, climate_catalog=catalog)

    assert 'name="multiple_scaling_reference_location"' in rendered
    assert 'value="climate_file_location" selected' in rendered
    assert 'How scaling works and when to use the climate file location' in rendered
    assert 'id="input_upload_cli"' in rendered
    assert 'name="input_upload_cli"' in rendered
    assert 'id="btn_upload_cli"' in rendered
    assert 'data-climate-action="upload-cli"' in rendered
    assert 'id="hint_upload_cli"' in rendered
    assert 'id="checkbox_use_gridmet_wind_when_applicable"' in rendered
    assert 'id="checkbox_adjust_mx_pt5"' in rendered
    assert 'id="checkbox_silent_pass_observed_quality_guard"' in rendered
    assert 'id="climate_precipscaling_mode2"' in rendered
    assert 'name="precip_scaling_mode"' in rendered
    assert 'id="climate_precipscaling_mode2_controls"' in rendered
    assert 'id="precip_monthly_scale_factors_0"' in rendered
    assert 'name="precip_monthly_scale_factors_11"' in rendered

    field = re.search(r'<input[^>]*id="precip_scale_factor_map"[^>]*>', rendered).group(0)
    assert 'value="/configured/daymet_scale.tif"' in field
    assert re.search(r"\bdisabled(?:\s|=|>)", field)
    assert re.search(r"\breadonly(?:\s|=|>)", field)
    assert "disable-readonly" not in field


@pytest.mark.parametrize(('stored', 'effective', 'warning'), [(15, 12, False), (12, 15, True)])
def test_climate_summary_warning_follows_the_active_upload(jinja_env, stored, effective, warning):
    climate = SimpleNamespace(
        climate_mode=SimpleNamespace(value=stored), is_single_storm=stored == 15,
        active_uploaded_cli_mode=effective, cli_fn='user.cli', par_fn=None, monthlies=None,
    )
    html = jinja_env.get_template('reports/climate.htm').render(climate=climate, station_meta=None)
    assert ('Single-storm climates are deprecated.' in html) is warning


def test_climate_dewpoint_control(jinja_env, climate_factory):
    from wepppy.nodb.core.climate import Climate, ClimateMode

    project = climate_factory(cligen_db="2015")
    template = jinja_env.get_template("controls/climate_pure.htm")
    catalog = [dict(catalog_id="observed_gridmet", climate_mode=11, label="Observed gridMET",
                    description="", help_text="", group="Observed", group_hint="", ui_exposed=True)]
    with project.locked():
        project._catalog_id = "observed_gridmet"
        project._climate_mode = ClimateMode.GridMetPRISM

    def render():
        return template.render(climate=Climate.load_detached(project.wd), climate_catalog=catalog)

    def checkbox(html):
        return re.search(r'<input[^>]*id="checkbox_clip_dewpoint_to_tmin"[^>]*>', html).group(0)

    html = render()
    assert 'id="climate_dewpoint_section">' in html
    assert "Clip dew point to Tmin" in html
    assert 'aria-describedby="checkbox_clip_dewpoint_to_tmin_help"' in checkbox(html)
    assert 'id="checkbox_clip_dewpoint_to_tmin_help"' in html
    assert ("Clipping dew point to the daily minimum temperature generally improves seasonal "
            "evapotranspiration (ET). Clear this option to keep lower gridMET dew points.") in html
    assert "checked" in checkbox(html)
    with project.locked():
        project._clip_dewpoint_to_tmin = "invalid"
    html = render()
    assert 'aria-invalid="true"' in checkbox(html) and "checkbox_adjust_mx_pt5" in html
    project.clip_dewpoint_to_tmin = False
    assert "checked" not in checkbox(render())
    project.readonly = True
    assert "disabled" in checkbox(render())


@pytest.mark.parametrize("policy", ["prn", "parquet"])
def test_climate_dewpoint_hidden_for_rust(jinja_env, climate_factory, monkeypatch, policy):
    from tests.nodb.test_cligen_project import _project
    from wepppy.nodb.core.climate import ClimateMode

    project = _project(climate_factory, monkeypatch, policy, ClimateMode.GridMetPRISM)
    html = jinja_env.get_template("controls/climate_pure.htm").render(climate=project)
    assert "checkbox_clip_dewpoint_to_tmin" not in html
    assert "checkbox_adjust_mx_pt5" in html
