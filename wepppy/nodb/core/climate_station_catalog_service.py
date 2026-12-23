from __future__ import annotations

import logging
import math
import time
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional

import numpy as np
import rasterio
# warp.transform can propagate GDAL projection-domain errors outside RasterioError.
from rasterio._err import CPLE_BaseError
from rasterio.errors import RasterioError
from rasterio.warp import transform
from rasterio.windows import Window

from wepppy.all_your_base.geo import RasterDatasetInterpolator
from wepppy.climates.cligen import CligenStationsManager
from wepppy.nodb.locales.climate_catalog import (
    CLIMATE_SPATIAL_METHOD_RUNTIME,
    CLIMATE_STATION_METHOD_RUNTIME,
)

if TYPE_CHECKING:
    from wepppy.nodb.core.climate import Climate


def _project_elevation_m(dem_fn: str, point: tuple[float, float]) -> float | None:
    """Sample the current project terrain at the centroid (ADR-0188)."""
    try:
        with rasterio.open(dem_fn) as dem:
            if (dem.count != 1 or not dem.crs or dem.transform.is_degenerate
                    or dem.scales[0] != 1 or dem.offsets[0] != 0
                    or (dem.units[0] or "").strip().lower() not in
                    {"", "m", "meter", "meters", "metre", "metres"}):
                return None
            xs, ys = transform("EPSG:4326", dem.crs, [point[0]], [point[1]])
            row, col = dem.index(xs[0], ys[0])
            if not (0 <= row < dem.height and 0 <= col < dem.width):
                return None
            cell = dem.read(1, window=Window(col, row, 1, 1), masked=True)[0, 0]
            if np.ma.is_masked(cell) or cell == dem.nodata or np.iscomplexobj(cell):
                return None
            return float(cell) if math.isfinite(cell) else None
    except (OSError, RasterioError, CPLE_BaseError, ValueError, OverflowError) as exc:
        logging.getLogger(__name__).warning("Station DEM unavailable, using USGS: %s", type(exc).__name__)
        return None


def _station_observation(record, location, now, dem_elevation):
    """Read only the complete, fresh observation written by this service."""
    source = "dem" if dem_elevation is not None else "usgs"
    if not isinstance(record, dict) or not isinstance(record.get("source"), str) or record["source"] != source:
        return None
    point = record.get("point")
    if (not isinstance(point, list) or len(point) != 2
            or not all(type(v) is float and math.isfinite(v) for v in point)
            or point != list(location)):
        return None
    acquired = record.get("acquired_at")
    elevation = record.get("elevation_m")
    precipitation = record.get("monthly_inches")
    if not (type(acquired) is float and 0 <= now - acquired < 3600
            and type(elevation) is float and math.isfinite(elevation)
            and (dem_elevation is None or elevation == dem_elevation)
            and isinstance(precipitation, list) and len(precipitation) == 12
            and all(type(v) is float and math.isfinite(v) and v >= 0 for v in precipitation)):
        return None
    return elevation, np.asarray(precipitation)


def _unchanged_ranking(climate, previous, results):
    """A missing choice still requires initialization, even on a list hit."""
    return (getattr(climate, "_climatestation", None) not in (None, "")
            and isinstance(previous, list) and len(previous) == len(results)
            and all(type(old) is type(new) and vars(old) == vars(new)
                    for old, new in zip(previous, results)))


class ClimateStationCatalogService:
    """Resolve climate catalog selections and station metadata/search results."""

    @staticmethod
    def _apply_runtime_constraints(climate: "Climate", dataset: Any) -> Optional[Any]:
        """Apply run-specific dataset constraints before exposing catalog options."""
        if not climate.uses_tenerife_station_catalog:
            return dataset

        # Tenerife is intentionally limited to:
        # - Vanilla station-catalog mode (Single + Auto/Closest)
        # - User-defined CLI uploads (Single only)
        if dataset.catalog_id == "vanilla_cligen":
            return replace(
                dataset,
                spatial_modes=(0,),
                default_spatial_mode=0,
                station_modes=(-1, 0),
            )

        if dataset.catalog_id == "user_defined_cli":
            return replace(
                dataset,
                spatial_modes=(0,),
                default_spatial_mode=0,
                station_modes=(4,),
            )

        return None

    def available_catalog_datasets(self, climate: "Climate", include_hidden: bool = False) -> List[Any]:
        from wepppy.nodb.locales import available_climate_datasets, iter_climate_datasets
        from wepppy.nodb.project_config_capabilities import (
            resolve_run_capability_authority,
        )

        run_authority = resolve_run_capability_authority(climate)
        authority = run_authority.graph
        if authority is None:
            locales = run_authority.runtime_tokens or tuple(climate.locales or ())
            mods = climate.ron_instance.mods or []
            datasets = available_climate_datasets(locales, mods, include_hidden=include_hidden)
            from wepppy.nodb.project_config_capabilities import capability_ids

            allowed = capability_ids(climate, "climate_datasets")
            if allowed is not None:
                datasets = [dataset for dataset in datasets if dataset.catalog_id in allowed]
        else:
            by_id = {dataset.catalog_id: dataset for dataset in iter_climate_datasets()}
            datasets = [
                by_id[catalog_id]
                for catalog_id in authority.climate_datasets
                if catalog_id in by_id
                and (include_hidden or by_id[catalog_id].ui_exposed)
            ]
            datasets = [
                replace(
                    dataset,
                    station_modes=tuple(
                        CLIMATE_STATION_METHOD_RUNTIME[item]
                        for item in authority.climate_station_methods_by_dataset[dataset.catalog_id]
                    ),
                    default_station_mode=CLIMATE_STATION_METHOD_RUNTIME[
                        authority.climate_station_defaults[dataset.catalog_id]
                    ],
                    spatial_modes=tuple(
                        CLIMATE_SPATIAL_METHOD_RUNTIME[item]
                        for item in authority.climate_spatial_methods_by_dataset[dataset.catalog_id]
                    ),
                    default_spatial_mode=CLIMATE_SPATIAL_METHOD_RUNTIME[
                        authority.climate_spatial_defaults[dataset.catalog_id]
                    ],
                )
                for dataset in datasets
            ]

        constrained: List[Any] = []
        for dataset in datasets:
            constrained_dataset = self._apply_runtime_constraints(climate, dataset)
            if constrained_dataset is not None:
                constrained.append(constrained_dataset)
        return constrained

    def resolve_catalog_dataset(
        self,
        climate: "Climate",
        catalog_id: str,
        include_hidden: bool = False,
    ) -> Optional[Any]:
        from wepppy.nodb.locales import get_climate_dataset
        from wepppy.nodb.project_config_capabilities import (
            resolve_run_capability_authority,
        )

        if catalog_id is None:
            return None

        dataset = get_climate_dataset(catalog_id)
        if dataset is None:
            return None

        run_authority = resolve_run_capability_authority(climate)
        authority = run_authority.graph
        if authority is not None:
            if dataset.catalog_id not in authority.climate_datasets:
                # Compatibility carveout: an ordinary build may consume the
                # exact persisted selection even after authority stops
                # advertising it. Presentation still uses
                # available_catalog_datasets(), so this does not make the
                # omitted dataset selectable again.
                if dataset.catalog_id != climate.catalog_id:
                    return None
                return self._apply_runtime_constraints(climate, dataset)
            return next(
                (
                    item
                    for item in self.available_catalog_datasets(
                        climate, include_hidden=True
                    )
                    if item.catalog_id == dataset.catalog_id
                ),
                None,
            )

        locales = run_authority.runtime_tokens or tuple(climate.locales or ())
        mods = climate.ron_instance.mods or []
        if not dataset.is_allowed_for(locales, mods, include_hidden=include_hidden):
            return None
        from wepppy.nodb.project_config_capabilities import capability_ids

        allowed = capability_ids(climate, "climate_datasets")
        if allowed is not None and dataset.catalog_id not in allowed:
            return None

        return self._apply_runtime_constraints(climate, dataset)

    def climatestation_meta(self, climate: "Climate") -> Any:
        from wepppy.nodb.core.climate import ClimateMode

        user_station_meta = getattr(climate, "_user_station_meta", None)
        if user_station_meta is not None and (
            climate.catalog_id == "user_defined_cli"
            or climate._climate_mode in (ClimateMode.UserDefined, ClimateMode.UserDefinedSingleStorm)
        ):
            return user_station_meta

        climatestation = climate.climatestation
        if climatestation is None:
            return None

        station_manager = CligenStationsManager(version=climate.cligen_db)
        station_meta = station_manager.get_station_fromid(climatestation)
        assert station_meta is not None
        return station_meta

    @staticmethod
    def _initialize_station(climate: "Climate", results: list[Any]) -> bool:
        """Rankings may supply an initial choice, never supersede a saved one."""
        if results and getattr(climate, "_climatestation", None) in (None, ""):
            climate._climatestation = results[0].id
            return True
        return False

    def find_closest_stations(
        self,
        climate: "Climate",
        num_stations: int = 10,
        *,
        set_mode: bool = True,
    ) -> Optional[List[Dict[str, Any]]]:
        from wepppy.nodb.core.climate import ClimateStationMode

        previous = getattr(climate, "_closest_stations", None)
        if climate.islocked() and previous is not None:
            return climate.closest_stations

        point = climate.watershed_instance.require_centroid()
        manager = CligenStationsManager(version=climate.cligen_db, nearest=(point, num_stations))
        results = manager.get_closest_stations(point, num_stations)
        if _unchanged_ranking(climate, previous, results):
            return climate.closest_stations

        with climate.locked():
            climate._closest_stations = results
            initialized = self._initialize_station(climate, results)
            if initialized and set_mode and climate._climatestation_mode == ClimateStationMode.FindClosestAtRuntime:
                climate._climatestation_mode = ClimateStationMode.Closest
            return climate.closest_stations

    def find_heuristic_stations(
        self,
        climate: "Climate",
        num_stations: int = 10,
    ) -> Optional[List[Dict[str, Any]]]:
        previous = getattr(climate, "_heuristic_stations", None)
        if climate.islocked() and previous is not None:
            return climate.heuristic_stations

        from wepppy.nodb.project_config_capabilities import (
            resolve_run_capability_authority,
        )

        run_authority = resolve_run_capability_authority(climate)
        effective_locales = run_authority.runtime_tokens or tuple(climate.locales or ())
        if "eu" in effective_locales:
            return self.find_eu_heuristic_stations(climate, num_stations=num_stations)
        if "au" in effective_locales:
            return self.find_au_heuristic_stations(climate, num_stations=num_stations)

        point = climate.watershed_instance.require_centroid()
        manager = CligenStationsManager(version=climate.cligen_db, nearest=(point, num_stations))
        dem_elevation = _project_elevation_m(climate.ron_instance.dem_fn, point)
        now = time.time()
        observation = _station_observation(
            getattr(climate, "_station_search_observation", None), point, now, dem_elevation
        )
        if observation is not None:
            results = manager.get_stations_heuristic_search(point, num_stations, observation=observation)
            if _unchanged_ranking(climate, previous, results):
                return climate.heuristic_stations

        with climate.locked():
            if observation is None:
                elevation, precipitation = manager.query_station_climate(point, elevation_m=dem_elevation)
                results = manager.get_stations_heuristic_search(
                    point, num_stations, observation=(elevation, precipitation)
                )
                record = {
                    "point": list(point),
                    "source": "dem" if dem_elevation is not None else "usgs",
                    "acquired_at": now,
                    "elevation_m": float(elevation),
                    "monthly_inches": precipitation.tolist(),
                }
                if _station_observation(record, point, now, dem_elevation) is not None:
                    climate._station_search_observation = record
            climate._heuristic_stations = results
            self._initialize_station(climate, results)
            return climate.heuristic_stations

    def find_eu_heuristic_stations(
        self,
        climate: "Climate",
        num_stations: int = 10,
    ) -> Optional[List[Dict[str, Any]]]:
        with climate.locked():
            watershed = climate.watershed_instance
            lng, lat = watershed.require_centroid()
            ron = climate.ron_instance

            rdi = RasterDatasetInterpolator(ron.dem_fn)
            elev = rdi.get_location_info(lng, lat, method="near")

            station_manager = CligenStationsManager(version=climate.cligen_db)
            results = station_manager.get_stations_eu_heuristic_search((lng, lat), elev, num_stations)
            climate._heuristic_stations = results
            self._initialize_station(climate, results)
            return climate.heuristic_stations

    def find_au_heuristic_stations(
        self,
        climate: "Climate",
        num_stations: Optional[int] = None,
    ) -> Optional[List[Dict[str, Any]]]:
        with climate.locked():
            watershed = climate.watershed_instance
            lng, lat = watershed.require_centroid()
            ron = climate.ron_instance

            rdi = RasterDatasetInterpolator(ron.dem_fn)
            elev = rdi.get_location_info(lng, lat, method="near")

            station_manager = CligenStationsManager(version=climate.cligen_db)
            results = station_manager.get_stations_au_heuristic_search((lng, lat), elev, num_stations)
            climate._heuristic_stations = results
            self._initialize_station(climate, results)
            return climate.heuristic_stations
