from __future__ import annotations

import contextlib
import logging
import types
from pathlib import Path

import pytest

import wepppy.nodb.core.climate as climate_module
from wepppy.nodb.core.climate import Climate
from wepppy.nodb.core.climate_multiple_build import ClimateMultipleBuildResult

pytestmark = pytest.mark.unit


@contextlib.contextmanager
def _detached_locked(_self):
    yield


def _new_detached_climate(tmp_path: Path, logger_name: str) -> Climate:
    climate = Climate.__new__(Climate)
    climate.wd = str(tmp_path)
    climate.logger = logging.getLogger(logger_name)
    climate._logger = climate.logger
    climate._observed_start_year = 2001
    climate._observed_end_year = 2002
    climate._climatestation = "station-x"
    climate._cligen_db = "legacy"
    climate._cligen_seed_override = None
    climate._adjust_mx_pt5 = False
    climate._silent_pass_observed_quality_guard = True
    climate._use_gridmet_wind_when_applicable = False
    climate._climate_mode = 9
    climate._climate_spatialmode = 2
    climate.refresh_calls = 0

    def _refresh_multiple_build_state():
        climate.refresh_calls += 1
        return climate

    climate._refresh_multiple_build_state = _refresh_multiple_build_state
    return climate


def test_parse_inputs_delegates_to_input_parser(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.parse")
    captured: dict[str, object] = {}

    def _fake_parse(instance: Climate, kwds: dict[str, object]) -> None:
        captured["instance"] = instance
        captured["kwds"] = kwds

    monkeypatch.setattr(climate_module._CLIMATE_INPUT_PARSER, "parse_inputs", _fake_parse)

    payload = {"climate_mode": "0"}
    climate.parse_inputs(payload)

    assert captured == {"instance": climate, "kwds": payload}


def test_build_delegates_to_build_router(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.build")
    captured: dict[str, object] = {}

    def _fake_build(instance: Climate, *, verbose: bool = False, attrs=None) -> None:
        captured["instance"] = instance
        captured["verbose"] = verbose
        captured["attrs"] = attrs

    monkeypatch.setattr(climate_module._CLIMATE_BUILD_ROUTER, "build", _fake_build)

    climate.build(verbose=True, attrs={"k": "v"})

    assert captured == {
        "instance": climate,
        "verbose": True,
        "attrs": {"k": "v"},
    }


def test_catalog_station_facade_methods_delegate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.station")

    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "available_catalog_datasets",
        lambda instance, include_hidden=False: [
            type("_D", (), {"to_mapping": lambda self: {"catalog_id": "a"}})(),
        ],
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "resolve_catalog_dataset",
        lambda instance, catalog_id, include_hidden=False: {"catalog_id": catalog_id},
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "find_closest_stations",
        lambda instance, num_stations=10, *, set_mode=True: [{"id": "A"}],
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "find_heuristic_stations",
        lambda instance, num_stations=10: [{"id": "B"}],
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "find_eu_heuristic_stations",
        lambda instance, num_stations=10: [{"id": "EU"}],
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "find_au_heuristic_stations",
        lambda instance, num_stations=None: [{"id": "AU"}],
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_STATION_CATALOG_SERVICE,
        "climatestation_meta",
        lambda instance: {"name": "meta"},
    )

    assert climate.available_catalog_datasets() and climate.catalog_datasets_payload() == [{"catalog_id": "a"}]
    assert climate._resolve_catalog_dataset("dataset-x") == {"catalog_id": "dataset-x"}
    assert climate.find_closest_stations() == [{"id": "A"}]
    assert climate.find_heuristic_stations() == [{"id": "B"}]
    assert climate.find_eu_heuristic_stations() == [{"id": "EU"}]
    assert climate.find_au_heuristic_stations() == [{"id": "AU"}]
    assert climate.climatestation_meta == {"name": "meta"}


def test_scaling_and_artifact_wrappers_delegate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.scaling")
    captured: list[tuple[str, object]] = []

    monkeypatch.setattr(
        climate_module._CLIMATE_SCALING_SERVICE,
        "scale_precip",
        lambda instance, scale_factor: captured.append(("scale_precip", scale_factor)),
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_SCALING_SERVICE,
        "scale_precip_monthlies",
        lambda instance, factors, scale_func: captured.append(("scale_monthlies", tuple(factors))),
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_SCALING_SERVICE,
        "spatial_scale_precip",
        lambda instance, fn: captured.append(("scale_spatial", fn)),
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_ARTIFACT_EXPORT_SERVICE,
        "export_cli_parquet",
        lambda instance: "parquet-path",
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_ARTIFACT_EXPORT_SERVICE,
        "export_cli_precip_frequency_csv",
        lambda instance, parquet_path: captured.append(("export_freq", parquet_path)) or "freq-path",
    )
    monkeypatch.setattr(
        climate_module._CLIMATE_ARTIFACT_EXPORT_SERVICE,
        "download_noaa_atlas14_intensity",
        lambda instance: captured.append(("atlas14", None)) or "atlas-path",
    )

    climate._scale_precip(1.5)
    climate._scale_precip_monthlies([1.0] * 12, lambda *_args, **_kwargs: None)
    climate._spatial_scale_precip("scale-map.tif")

    assert climate._export_cli_parquet() == "parquet-path"
    assert climate._export_cli_precip_frequency_csv(Path("p.parquet")) == "freq-path"
    assert climate._download_noaa_atlas14_intensity() == "atlas-path"

    assert ("scale_precip", 1.5) in captured
    assert ("scale_monthlies", tuple([1.0] * 12)) in captured
    assert ("scale_spatial", "scale-map.tif") in captured
    assert ("export_freq", Path("p.parquet")) in captured
    assert ("atlas14", None) in captured


def test_gridmet_multiple_build_delegates_to_service(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.gridmet_multiple")
    captured: dict[str, object] = {}

    @contextlib.contextmanager
    def _noop_locked(_self):
        yield

    def _set_attrs(attrs):
        captured["attrs"] = attrs

    def _fake_build(
        instance: Climate,
        *,
        build_observed_gridmet_interpolated_fn,
        ncpu: int,
        inputs,
    ) -> ClimateMultipleBuildResult:
        captured["instance"] = instance
        captured["build_fn"] = build_observed_gridmet_interpolated_fn
        captured["ncpu"] = ncpu
        captured["inputs"] = inputs
        return ClimateMultipleBuildResult(
            monthlies=[1.0] * 12,
            cli_fn="wepp.cli",
            par_fn="station.par",
            sub_par_fns={},
            sub_cli_fns={},
            input_years=2,
            quality_guard_bypassed=False,
        )

    climate.locked = types.MethodType(_detached_locked, climate)
    climate.set_attrs = _set_attrs
    monkeypatch.setattr(
        climate_module, "_CLIMATE_GRIDMET_MULTIPLE_BUILD_SERVICE", types.SimpleNamespace(build=_fake_build)
    )

    climate._build_climate_observed_gridmet_multiple(attrs={"mode": "gridmet"})

    assert captured["instance"] is climate
    assert captured["attrs"] == {"mode": "gridmet"}
    assert captured["build_fn"] is climate_module.build_observed_gridmet_interpolated
    assert captured["ncpu"] == climate_module.NCPU
    assert climate.refresh_calls == 1


def test_future_build_does_not_apply_observed_silent_pass_flag(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.future_build")
    captured: dict[str, object] = {}

    @contextlib.contextmanager
    def _noop_locked(_self):
        yield

    def _set_attrs(attrs):
        captured["attrs"] = attrs

    class _StationManager:
        def __init__(self, version: str):
            captured["station_db"] = version

        def get_station_fromid(self, station_id: str):
            captured["station_id"] = station_id
            return types.SimpleNamespace(
                par="station.par",
                desc="Station",
                longitude=-116.2,
                latitude=43.6,
            )

    class _Cligen:
        def __init__(self, _station_meta, wd: str):
            captured["cligen_wd"] = wd

    class _ClimateFile:
        def __init__(self, path: str):
            captured["climate_file_path"] = path

        def calc_monthlies(self):
            return [3.0] * 12

    def _fake_build_future(
        _cligen,
        ws_lng: float,
        ws_lat: float,
        start_year: int,
        end_year: int,
        cli_dir: str,
        prn_fn: str,
        cli_fn: str,
        *,
        adjust_mx_pt5: bool,
        randseed: int | None,
        model: str,
        scenario: str,
    ) -> None:
        captured["projection"] = (model, scenario)
        captured["build_args"] = (
            ws_lng,
            ws_lat,
            start_year,
            end_year,
            cli_dir,
            prn_fn,
            cli_fn,
            adjust_mx_pt5,
            randseed,
        )

    climate.locked = types.MethodType(_detached_locked, climate)
    climate.set_attrs = _set_attrs
    monkeypatch.setattr(
        climate_module.Climate,
        "watershed_instance",
        property(
            lambda _self: types.SimpleNamespace(
                centroid=(-116.2, 43.6),
                require_centroid=lambda: (-116.2, 43.6),
            )
        ),
    )
    monkeypatch.setattr(climate_module.Climate, "cli_dir", property(lambda _self: str(tmp_path)))
    monkeypatch.setattr(climate_module.Climate, "cligen_db", property(lambda _self: "2015_stations.db"))
    climate._climatestation = "STA-1"
    climate._adjust_mx_pt5 = True
    climate._silent_pass_observed_quality_guard = True
    climate._maca_projection = "CCSM4/RCP4.5"
    climate._future_start_year = 2030
    climate._future_end_year = 2031
    climate._cligen_seed_override = 24680

    monkeypatch.setattr(climate_module, "CligenStationsManager", _StationManager)
    monkeypatch.setattr(climate_module, "Cligen", _Cligen)
    monkeypatch.setattr(climate_module, "ClimateFile", _ClimateFile)
    monkeypatch.setattr(climate_module, "build_future", _fake_build_future)

    climate._build_climate_future(attrs={"mode": "future"})

    assert captured["projection"] == ("CCSM4", "rcp45_2006_2099")
    assert captured["attrs"] == {"mode": "future"}
    assert captured["build_args"] == (
        -116.2,
        43.6,
        2030,
        2031,
        str(tmp_path),
        "ws.prn",
        "wepp.cli",
        True,
        24680,
    )
    assert climate.par_fn == "station.par"
    assert climate.cli_fn == "wepp.cli"
    assert climate.monthlies == [3.0] * 12


def test_vanilla_build_forwards_explicit_cligen_seed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.vanilla")
    captured: dict[str, object] = {}

    class _StationManager:
        def __init__(self, *, version):
            captured["version"] = version

        def get_station_fromid(self, station):
            captured["station"] = station
            return types.SimpleNamespace(par="station.par")

    class _Cligen:
        def __init__(self, station, *, wd):
            captured["wd"] = wd

        def run_multiple_year(self, years, *, randseed=None):
            captured["run"] = (years, randseed)
            return "wepp.cli"

    class _ClimateFile:
        def __init__(self, path):
            captured["path"] = path

        def calc_monthlies(self):
            return [1.0] * 12

    climate.locked = types.MethodType(_detached_locked, climate)
    climate.set_attrs = lambda attrs: None
    climate._input_years = 30
    climate._climatestation = "STA-1"
    climate._cligen_seed_override = 24680
    monkeypatch.setattr(climate_module.Climate, "cli_dir", property(lambda _self: str(tmp_path)))
    monkeypatch.setattr(climate_module.Climate, "cligen_db", property(lambda _self: "legacy"))
    monkeypatch.setattr(climate_module, "CligenStationsManager", _StationManager)
    monkeypatch.setattr(climate_module, "Cligen", _Cligen)
    monkeypatch.setattr(climate_module, "ClimateFile", _ClimateFile)

    climate._build_climate_vanilla()

    assert captured["run"] == (30, 24680)


def test_prism_build_uses_override_and_not_generated_runtime_seed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.prism")
    captured: dict[str, object] = {}
    climate.locked = types.MethodType(_detached_locked, climate)
    climate.set_attrs = lambda attrs: None
    climate.dump = lambda: None
    climate._input_years = 30
    climate._climatestation = "STA-1"
    climate._cligen_seed = None
    climate._cligen_seed_override = 24680
    monkeypatch.setattr(climate_module.Climate, "cli_dir", property(lambda _self: str(tmp_path)))
    monkeypatch.setattr(
        climate_module.Climate,
        "watershed_instance",
        property(lambda _self: types.SimpleNamespace(require_centroid=lambda: (-116.2, 43.6))),
    )

    def _prism_mod(**kwargs):
        captured.update(kwargs)
        return {"ppts": [1.0]}

    monkeypatch.setattr(climate_module, "prism_mod", _prism_mod)

    climate._build_climate_prism()

    assert captured["randseed"] == 24680
    assert climate._cligen_seed is not None


def test_dormant_single_storm_helper_forwards_explicit_seed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.single_storm")
    captured: dict[str, object] = {}
    climate.locked = types.MethodType(_detached_locked, climate)
    climate.set_attrs = lambda attrs: None
    climate._climatestation = "STA-1"
    climate._cligen_seed_override = 24680
    climate._ss_storm_date = "4 15 01"
    climate._ss_design_storm_amount_inches = 6.3
    climate._ss_duration_of_storm_in_hours = 6.0
    climate._ss_time_to_peak_intensity_pct = 40
    climate._ss_max_intensity_inches_per_hour = 3.0
    monkeypatch.setattr(climate_module.Climate, "cli_dir", property(lambda _self: str(tmp_path)))
    monkeypatch.setattr(climate_module.Climate, "cligen_db", property(lambda _self: "legacy"))

    def _build_single(*args, **kwargs):
        captured.update(kwargs)
        return types.SimpleNamespace(monthlies={}, par_fn="storm.par", cli_fn="storm.cli")

    monkeypatch.setattr(climate_module, "build_single_storm_cli", _build_single)

    climate._build_climate_single_storm()

    assert captured["randseed"] == 24680


def test_depnexrad_build_delegates_to_helper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.depnexrad")
    captured: dict[str, object] = {}

    def _fake_run(instance: Climate, *, verbose: bool = False, attrs=None) -> None:
        captured["instance"] = instance
        captured["verbose"] = verbose
        captured["attrs"] = attrs

    monkeypatch.setattr(climate_module, "run_depnexrad_build", _fake_run)

    climate._build_climate_depnexrad(verbose=True, attrs={"mode": "depnexrad"})

    assert captured == {
        "instance": climate,
        "verbose": True,
        "attrs": {"mode": "depnexrad"},
    }


def test_prism_revision_delegates_to_helper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.prism_revision")
    captured: dict[str, object] = {}

    def _fake_run(instance: Climate, *, verbose: bool = False) -> None:
        captured["instance"] = instance
        captured["verbose"] = verbose

    monkeypatch.setattr(climate_module, "run_prism_revision", _fake_run)

    climate._prism_revision(verbose=True)

    assert captured == {
        "instance": climate,
        "verbose": True,
    }


def test_mod_build_delegates_to_helper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.mod_build")
    captured: dict[str, object] = {}

    def _fake_mod_function(**_kwargs):
        return {"ppts": [1.0]}

    def _fake_run(instance: Climate, mod_function, *, verbose: bool = False, attrs=None) -> None:
        captured["instance"] = instance
        captured["mod_function"] = mod_function
        captured["verbose"] = verbose
        captured["attrs"] = attrs

    monkeypatch.setattr(climate_module, "run_mod_build", _fake_run)

    climate._build_climate_mod(_fake_mod_function, verbose=True, attrs={"mode": "mod"})

    assert captured == {
        "instance": climate,
        "mod_function": _fake_mod_function,
        "verbose": True,
        "attrs": {"mode": "mod"},
    }


def test_daymet_multiple_build_delegates_to_helper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.daymet_multiple")
    captured: dict[str, object] = {}

    def _fake_run(instance: Climate, *, verbose: bool = False, attrs=None) -> bool:
        captured["instance"] = instance
        captured["verbose"] = verbose
        captured["attrs"] = attrs
        return False

    monkeypatch.setattr(climate_module, "run_observed_daymet_multiple_build", _fake_run)

    climate._build_climate_observed_daymet_multiple(verbose=True, attrs={"mode": "daymet"})

    assert captured == {
        "instance": climate,
        "verbose": True,
        "attrs": {"mode": "daymet"},
    }


def test_daymet_multiple_build_does_not_publish_warning_state_directly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.daymet_multiple.warning")
    published: list[bool] = []

    monkeypatch.setattr(
        climate_module,
        "run_observed_daymet_multiple_build",
        lambda *_args, **_kwargs: True,
    )
    climate._publish_quality_guard_bypass_warning_if_needed = lambda *_args, **kwargs: published.append(  # type: ignore[method-assign]
        bool(kwargs.get("quality_guard_bypassed"))
    )

    climate._build_climate_observed_daymet_multiple(verbose=True, attrs={"mode": "daymet"})
    assert published == []


def test_gridmet_multiple_build_publishes_warning_state_from_service(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.gridmet_multiple.warning")
    captured: dict[str, object] = {}
    published: list[bool] = []

    @contextlib.contextmanager
    def _noop_locked(_self):
        yield

    def _set_attrs(attrs):
        captured["attrs"] = attrs

    def _fake_build(*_args, **_kwargs):
        return ClimateMultipleBuildResult(
            monthlies=[1.0] * 12,
            cli_fn="wepp.cli",
            par_fn="station.par",
            sub_par_fns={},
            sub_cli_fns={},
            input_years=2,
            quality_guard_bypassed=True,
        )

    climate.locked = types.MethodType(_noop_locked, climate)
    climate.set_attrs = _set_attrs
    climate._publish_quality_guard_bypass_warning_if_needed = lambda *_args, **kwargs: published.append(  # type: ignore[method-assign]
        bool(kwargs.get("quality_guard_bypassed"))
    )
    monkeypatch.setattr(
        climate_module, "_CLIMATE_GRIDMET_MULTIPLE_BUILD_SERVICE", types.SimpleNamespace(build=_fake_build)
    )

    climate._build_climate_observed_gridmet_multiple(attrs={"mode": "gridmet"})
    assert captured["attrs"] == {"mode": "gridmet"}
    assert published == [True]


def test_publish_quality_guard_bypass_warning_when_silent_pass_enabled(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _new_detached_climate(tmp_path, "tests.nodb.climate.facade.quality_guard_warning")
    climate._silent_pass_observed_quality_guard = True
    expected_channel = f"{climate.runid}:climate"

    logged_messages: list[str] = []
    published: list[tuple[str, str]] = []

    climate.logger.warning = lambda message: logged_messages.append(str(message))  # type: ignore[assignment]
    monkeypatch.setattr(
        climate_module.StatusMessenger,
        "publish",
        lambda channel, message: published.append((channel, message)),
    )

    cligen = types.SimpleNamespace(_last_observed_quality_guard_bypassed=True)
    climate._publish_quality_guard_bypass_warning_if_needed(cligen)  # type: ignore[arg-type]

    assert logged_messages
    assert "CLIGEN failed to converge" in logged_messages[0]
    assert published == [(expected_channel, logged_messages[0])]
    assert climate.observed_quality_guard_summary_warning == logged_messages[0]
