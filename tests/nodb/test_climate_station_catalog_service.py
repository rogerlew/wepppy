from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import numpy as np
import pytest

from wepppy.nodb.core.climate import ClimateMode, ClimateStationMode
from wepppy.nodb.core.climate_station_catalog_service import ClimateStationCatalogService
from wepppy.nodb.config_builder.resolver import resolve_builder_capability_graph

pytestmark = pytest.mark.unit


class _Station:
    def __init__(self, station_id: str) -> None:
        self.id = station_id

    def as_dict(self):
        return {"id": self.id}


class _DummyClimate:
    uses_tenerife_station_catalog = False

    def __init__(self) -> None:
        self._locked = False
        self._closest_stations = None
        self._heuristic_stations = None
        self._climatestation_mode = ClimateStationMode.FindClosestAtRuntime
        self._climatestation = None
        self._climate_mode = ClimateMode.Vanilla
        self._user_station_meta = None
        self._catalog_id = None
        self.locales = ["us"]
        self.ron_instance = SimpleNamespace(mods=[], dem_fn="dem.tif")
        self.watershed_instance = SimpleNamespace(
            centroid=(-116.2, 43.6),
            require_centroid=lambda: (-116.2, 43.6),
            hillslope_centroid_lnglat=lambda _topaz_id: (-115.9, 43.8),
        )
        self.cligen_db = "ghcn"
        self.logger = SimpleNamespace(warning=lambda *_args, **_kwargs: None)

    @property
    def catalog_id(self):
        return self._catalog_id

    @property
    def climatestation(self):
        return self._climatestation

    @property
    def closest_stations(self):
        if self._closest_stations is None:
            return None
        return [station.as_dict() for station in self._closest_stations]

    @property
    def heuristic_stations(self):
        if self._heuristic_stations is None:
            return None
        return [station.as_dict() for station in self._heuristic_stations]

    def islocked(self):
        return self._locked

    def config_get_raw(self, section, option, default=None):
        if (section, option) == ("config", "flattened"):
            return False
        if (section, option) == ("general", "locales"):
            return list(self.locales)
        return default

    def config_get_list(self, section, option, default=None):
        return self.config_get_raw(section, option, default)

    @contextmanager
    def locked(self):
        self._locked = True
        yield
        self._locked = False


def test_find_closest_stations_sets_mode_and_selected_station(monkeypatch: pytest.MonkeyPatch) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()

    class _Manager:
        def __init__(self, version: str, *, nearest) -> None:
            assert nearest == ((-116.2, 43.6), 3)
            assert version == "ghcn"

        def get_closest_stations(self, location, num_stations):
            assert location == (-116.2, 43.6)
            assert num_stations == 3
            return [_Station("STA-1"), _Station("STA-2")]

    monkeypatch.setattr("wepppy.nodb.core.climate_station_catalog_service.CligenStationsManager", _Manager)

    stations = service.find_closest_stations(climate, num_stations=3)

    assert stations == [{"id": "STA-1"}, {"id": "STA-2"}]
    assert climate._climatestation_mode == ClimateStationMode.Closest
    assert climate._climatestation == "STA-1"


def test_find_heuristic_stations_uses_locale_specific_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()

    climate.locales = ["eu"]
    monkeypatch.setattr(
        service,
        "find_eu_heuristic_stations",
        lambda _climate, num_stations=10: [{"id": "EU-1"}],
    )
    assert service.find_heuristic_stations(climate, num_stations=4) == [{"id": "EU-1"}]

    climate.locales = ["au"]
    monkeypatch.setattr(
        service,
        "find_au_heuristic_stations",
        lambda _climate, num_stations=None: [{"id": "AU-1"}],
    )
    assert service.find_heuristic_stations(climate, num_stations=4) == [{"id": "AU-1"}]


def test_stored_runtime_token_overrides_incongruent_climate_locales(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()
    climate.locales = ["us"]
    monkeypatch.setattr(
        "wepppy.nodb.project_config_capabilities.resolve_run_capability_authority",
        lambda _climate: SimpleNamespace(graph=object(), runtime_tokens=("eu",)),
    )
    monkeypatch.setattr(
        service,
        "find_eu_heuristic_stations",
        lambda _climate, num_stations=10: [{"id": "EU-STORED"}],
    )
    monkeypatch.setattr(
        service,
        "find_au_heuristic_stations",
        lambda *_args, **_kwargs: pytest.fail("used incongruent locale dispatch"),
    )

    assert service.find_heuristic_stations(climate) == [{"id": "EU-STORED"}]


def test_climatestation_meta_prefers_user_defined_metadata() -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()
    climate._catalog_id = "user_defined_cli"
    climate._climate_mode = ClimateMode.UserDefined
    climate._user_station_meta = {"id": "USER"}

    assert service.climatestation_meta(climate) == {"id": "USER"}


def test_resolve_catalog_dataset_respects_locale_access(monkeypatch: pytest.MonkeyPatch) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()
    monkeypatch.setattr(
        "wepppy.nodb.project_config_capabilities.resolve_run_capability_authority",
        lambda _climate: SimpleNamespace(graph=None, runtime_tokens=("us",)),
    )

    dataset = SimpleNamespace(
        catalog_id="prism_stochastic",
        is_allowed_for=lambda locales, mods, include_hidden=False: False,
    )

    monkeypatch.setattr("wepppy.nodb.locales.get_climate_dataset", lambda catalog_id: dataset)

    assert service.resolve_catalog_dataset(climate, "prism_stochastic") is None


def test_resolve_catalog_dataset_allows_exact_persisted_v2_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()
    climate._catalog_id = "vanilla_cligen"
    monkeypatch.setattr(
        "wepppy.nodb.project_config_capabilities.resolve_run_capability_authority",
        lambda _climate: SimpleNamespace(
            graph=SimpleNamespace(climate_datasets=("prism_stochastic",)),
            runtime_tokens=("us",),
        ),
    )

    dataset = service.resolve_catalog_dataset(climate, "vanilla_cligen")

    assert dataset is not None
    assert dataset.catalog_id == "vanilla_cligen"
    assert service.resolve_catalog_dataset(climate, "observed_gridmet") is None


def test_europe_graph_catalog_is_ordered_and_exact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = ClimateStationCatalogService()
    climate = _DummyClimate()
    graph = resolve_builder_capability_graph("europe")
    monkeypatch.setattr(
        "wepppy.nodb.project_config_capabilities.resolve_run_capability_authority",
        lambda _climate: SimpleNamespace(graph=graph, runtime_tokens=("eu",)),
    )

    assert [
        dataset.catalog_id
        for dataset in service.available_catalog_datasets(climate)
    ] == ["vanilla_cligen", "eobs_modified", "user_defined_cli"]


@pytest.mark.parametrize("method", ["closest", "heuristic", "eu_heuristic", "au_heuristic"])
@pytest.mark.parametrize("saved", [None, "", "STA-2"])
def test_ranked_search_defaults_only_an_unset_station(monkeypatch, method, saved):
    from wepppy.nodb.core import climate_station_catalog_service as module

    climate = _DummyClimate()
    climate._climatestation = saved
    climate._climatestation_mode = ClimateStationMode.Heuristic
    candidates = [_Station("STA-1"), _Station("STA-2")]
    manager = SimpleNamespace(
        get_closest_stations=lambda *_: candidates,
        query_station_climate=lambda _, **kw: (float("nan"), np.ones(12)),
        get_stations_heuristic_search=lambda *_, **kw: candidates,
        get_stations_eu_heuristic_search=lambda *_: candidates,
        get_stations_au_heuristic_search=lambda *_: candidates,
    )
    monkeypatch.setattr(module, "CligenStationsManager", lambda **_: manager)
    monkeypatch.setattr(module, "RasterDatasetInterpolator",
                        lambda _: SimpleNamespace(get_location_info=lambda *a, **kw: 500))
    search = getattr(ClimateStationCatalogService(), f"find_{method}_stations")
    assert search(climate) == [{"id": "STA-1"}, {"id": "STA-2"}]
    assert climate.climatestation == (saved or "STA-1")
    assert climate._climatestation_mode == ClimateStationMode.Heuristic


@pytest.mark.parametrize("change", [
    {"source": None}, {"source": "dem"}, {"source": "other"}, {"source": np.array(["dem", "usgs"])}, {"acquired_at": 0.0}, {"acquired_at": 4001.0}, {"acquired_at": True},
    {"point": [True, 2.0]}, {"point": np.array([1.0, 2.0])},
    {"point": [1.0, 3.0]}, {"elevation_m": float("nan")}, {"elevation_m": True},
    {"monthly_inches": [1.0] * 11}, {"monthly_inches": [False] * 12},
    {"monthly_inches": [float("inf")] * 12}, {"monthly_inches": [-1.0] * 12},
])
def test_station_observation_invalid_data_is_a_miss(change):
    from wepppy.nodb.core.climate_station_catalog_service import _station_observation

    record = {"source": "usgs", "point": [1.0, 2.0], "acquired_at": 3999.0, "elevation_m": 20.0, "monthly_inches": [1.0] * 12}
    assert _station_observation({**record, **change}, (1.0, 2.0), 4000.0, None) is None


@pytest.mark.parametrize("method", ["closest", "heuristic"])
def test_search_repairs_absent_or_malformed_previous_rows(method, monkeypatch):
    from wepppy.climates.cligen import cligen
    climate = _DummyClimate()
    climate.cligen_db = "2015"
    del climate._climatestation
    key = f"_{method}_stations"
    delattr(climate, key)
    monkeypatch.setattr(cligen, "elevationquery", lambda *args: 920.0)
    monkeypatch.setattr(cligen, "get_prism_monthly_ppt", lambda *args, **kw: np.ones(12))
    search = getattr(ClimateStationCatalogService(), f"find_{method}_stations")
    expected = search(climate)
    assert climate.climatestation == expected[0]["id"]
    setattr(climate, key, [None] * len(expected))
    assert search(climate) == expected


@pytest.mark.parametrize("case", [
    "projected", "symlink", "vrt", "zero", "negative", "edge", "outside", "unreadable",
    "nodata", "masked", "nan", "infinite", "offset", "scale", "feet", "missing_crs", "multiband", "unprojectable",
])
def test_project_dem_sampling(tmp_path, case):
    import rasterio
    from rasterio.shutil import copy
    from rasterio.transform import from_origin
    from rasterio.warp import transform
    from wepppy.nodb.core.climate_station_catalog_service import _project_elevation_m

    point = (-118.0, 46.0)
    x, y = transform("EPSG:4326", "EPSG:32611", [-118.0], [46.0])
    path = tmp_path / "dem.tif"
    # Column 0 at fractional pixel 0.8. Rounding would select the wrong cell.
    height = {"zero": 0, "negative": -30, "nan": np.nan,
              "infinite": np.inf, "nodata": -9999}.get(case, 812.5)
    shift = {"edge": 0, "outside": 20}.get(case, 8)
    crs = {
        "missing_crs": None,
        "unprojectable": "+proj=ortho +lat_0=0 +lon_0=0 +datum=WGS84 +units=m +no_defs",
    }.get(case, "EPSG:32611")
    with rasterio.open(path, "w", driver="GTiff", width=2, height=1, dtype="float32",
                       crs=crs,
                       count=2 if case == "multiband" else 1, nodata=-9999,
                       transform=from_origin(x[0] - shift, y[0] + 5, 10, 10)) as ds:
        ds.write(np.array([[height, 999]], dtype="float32"), 1)
        if case == "masked":
            ds.write_mask(np.array([[0, 255]], dtype="uint8"))
        elif case == "feet":
            ds.set_band_unit(1, "ft")
        elif case == "offset":
            ds.offsets = (10,)
        elif case == "scale":
            ds.scales = (0.1,)
    if case == "unreadable":
        path.write_bytes(b"invalid")
    elif case == "symlink":
        path = tmp_path / "link.tif"
        path.symlink_to("dem.tif")
    elif case == "vrt":
        copy(path, tmp_path / "dem.vrt", driver="VRT")
        path = tmp_path / "dem.vrt"
    valid = case in ("projected", "symlink", "vrt", "zero", "negative", "edge")
    assert _project_elevation_m(str(path), point) == (height if valid else None)
