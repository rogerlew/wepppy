from __future__ import annotations

import os
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from os.path import join as _join
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

import numpy as np
import pandas as pd

from wepppy.climates.cligen import ClimateFile, Cligen, CligenStationsManager
from wepppy.climates.cligen.rust_adapter import submit_generator
from wepppy.climates.gridmet.admission import GridMetAdmissionConfig
from wepppy.nodb.core.climate_build_helpers import _mapped_observed
from wepppy.nodb.core.climate_multiple_build import (
    ClimateMultipleBuildInputs,
    ClimateMultipleBuildResult,
)

if TYPE_CHECKING:
    from wepppy.nodb.core.climate import Climate


class ClimateGridmetMultipleBuildService:
    """Build observed GridMET climate files for watershed + hillslopes."""

    def build(
        self,
        climate: "Climate",
        *,
        build_observed_gridmet_interpolated_fn: Callable[..., tuple[str, bool]],
        ncpu: int,
        inputs: ClimateMultipleBuildInputs | None = None,
    ) -> ClimateMultipleBuildResult:
        (
            measure_enum,
            retrieve_nc,
            read_nc,
            interpolate_daily_timeseries_for_location,
            read_nc_longlat,
        ) = self._load_gridmet_client_functions()

        admission = GridMetAdmissionConfig.from_env()
        measures = self._build_measures(measure_enum)
        interpolation_spec = self._build_interpolation_spec()

        watershed = climate.watershed_instance
        ws_lng, ws_lat = watershed.centroid
        if inputs is None:
            start_year, end_year = climate._require_observed_year_bounds_for_build()
            cli_dir = climate.cli_dir
            cligen_db = climate.cligen_db
            climatestation = climate.climatestation
            adjust_mx_pt5 = getattr(climate, "adjust_mx_pt5", False)
            silent_pass_observed_quality_guard = getattr(
                climate,
                "silent_pass_observed_quality_guard",
                True,
            )
            randseed = climate.cligen_seed
        else:
            start_year = inputs.observed_start_year
            end_year = inputs.observed_end_year
            cli_dir = inputs.cli_dir
            cligen_db = inputs.cligen_db
            climatestation = inputs.climatestation
            adjust_mx_pt5 = inputs.adjust_mx_pt5
            silent_pass_observed_quality_guard = inputs.silent_pass_observed_quality_guard
            randseed = inputs.cligen_seed
        input_years = end_year - start_year + 1

        station_manager = CligenStationsManager(version=cligen_db)
        station_meta = station_manager.get_station_fromid(climatestation)
        par_fn = station_meta.par
        cligen = Cligen(station_meta, wd=cli_dir)

        hillslope_locations = self._build_hillslope_locations(watershed, ws_lng, ws_lat)
        dates, bbox = self._build_dates_and_bbox(climate, start_year, end_year)
        ndates = len(dates)

        self._retrieve_gridmet_netcdfs(
            retrieve_nc=retrieve_nc,
            measures=measures,
            bbox=bbox,
            start_year=start_year,
            end_year=end_year,
            cli_dir=cli_dir,
            climate=climate,
            ncpu=ncpu,
            admission=admission,
        )

        raw_data, longitudes, latitudes = self._load_raw_gridmet_data(
            read_nc=read_nc,
            read_nc_longlat=read_nc_longlat,
            measures=measures,
            start_year=start_year,
            end_year=end_year,
            cli_dir=cli_dir,
            ndates=ndates,
        )

        self._interpolate_hillslope_timeseries(
            interpolate_daily_timeseries_for_location=interpolate_daily_timeseries_for_location,
            hillslope_locations=hillslope_locations,
            dates=dates,
            longitudes=longitudes,
            latitudes=latitudes,
            raw_data=raw_data,
            interpolation_spec=interpolation_spec,
            climate=climate,
            start_year=start_year,
            end_year=end_year,
            ncpu=ncpu,
        )

        cligen.stage_station_parameter_file()
        sub_par_fns, sub_cli_fns, cli_fn, any_quality_guard_bypassed = self._build_interpolated_cli_files(
            climate=climate,
            watershed=watershed,
            cligen=cligen,
            ws_lng=ws_lng,
            ws_lat=ws_lat,
            start_year=start_year,
            end_year=end_year,
            cli_dir=cli_dir,
            build_observed_gridmet_interpolated_fn=build_observed_gridmet_interpolated_fn,
            ncpu=ncpu,
            adjust_mx_pt5=adjust_mx_pt5,
            silent_pass_observed_quality_guard=silent_pass_observed_quality_guard,
            randseed=randseed,
            clip_dewpoint_to_tmin=inputs.clip_dewpoint_to_tmin if inputs else True,
        )

        climate_file = ClimateFile(_join(cli_dir, cli_fn))
        return ClimateMultipleBuildResult(
            monthlies=climate_file.calc_monthlies(),
            cli_fn=cli_fn,
            par_fn=par_fn,
            sub_par_fns=sub_par_fns,
            sub_cli_fns=sub_cli_fns,
            input_years=input_years,
            quality_guard_bypassed=any_quality_guard_bypassed,
        )

    @staticmethod
    def _load_gridmet_client_functions() -> tuple[Any, Any, Any, Any, Any]:
        from wepppy.climates.gridmet.client import (
            GridMetVariable,
            retrieve_nc,
            read_nc,
            interpolate_daily_timeseries_for_location,
            read_nc_longlat,
        )

        # Keep import behavior consistent with historical implementation.
        import xarray as _unused_xarray  # noqa: F401

        return (
            GridMetVariable,
            retrieve_nc,
            read_nc,
            interpolate_daily_timeseries_for_location,
            read_nc_longlat,
        )

    @staticmethod
    def _build_measures(gridmet_variable: Any) -> list[Any]:
        return [
            gridmet_variable.Precipitation,
            gridmet_variable.MinimumTemperature,
            gridmet_variable.MaximumTemperature,
            gridmet_variable.SurfaceRadiation,
            gridmet_variable.WindDirection,
            gridmet_variable.WindSpeed,
            gridmet_variable.MinimumRelativeHumidity,
            gridmet_variable.MaximumRelativeHumidity,
        ]

    @staticmethod
    def _build_interpolation_spec() -> dict[str, dict[str, Any]]:
        return {
            "pr(mm)": {"method": "cubic", "a_min": 0.0},
            "tmmx(degc)": {"method": "cubic"},
            "tmmn(degc)": {"method": "cubic"},
            "rmin(%)": {"method": "linear"},
            "rmax(%)": {"method": "linear"},
            "srad(Wm-2)": {"method": "linear", "a_min": 0.0},
            "vs(m/s)": {"method": "linear", "a_min": 0.0},
            "th(DegreesClockwisefromnorth)": {"method": "nearest"},
        }

    @staticmethod
    def _build_hillslope_locations(watershed: Any, ws_lng: float, ws_lat: float) -> dict[Any, dict[str, float]]:
        hillslope_locations = {"ws": {"longitude": ws_lng, "latitude": ws_lat}}
        for topaz_id, (_lng, _lat) in watershed.centroid_hillslope_iter():
            _lng, _lat = watershed.hillslope_centroid_lnglat(topaz_id)
            hillslope_locations[topaz_id] = {"longitude": _lng, "latitude": _lat}
        return hillslope_locations

    @staticmethod
    def _build_dates_and_bbox(climate: "Climate", start_year: int, end_year: int) -> tuple[pd.DatetimeIndex, list[float]]:
        extent = climate.ron_instance.extent
        cellsize = 0.04166601298087771
        pad = cellsize * 3
        extent = [extent[0] - pad, extent[1] - pad, extent[2] + pad, extent[3] + pad]
        dates = pd.date_range(f"{start_year}-01-01", f"{end_year}-12-31")
        # bbox = west, north, east, south
        bbox = [extent[0], extent[3], extent[2], extent[1]]
        return dates, bbox

    @staticmethod
    def _worker_count(default_workers: int, ncpu: int) -> int:
        if os.getenv("WEPPPY_NCPU"):
            return min(default_workers, ncpu)
        return default_workers

    def _retrieve_gridmet_netcdfs(
        self,
        *,
        retrieve_nc: Callable[..., Any],
        measures: list[Any],
        bbox: list[float],
        start_year: int,
        end_year: int,
        cli_dir: str,
        climate: "Climate",
        ncpu: int,
        admission: GridMetAdmissionConfig | None = None,
    ) -> None:
        workers = self._worker_count(default_workers=4, ncpu=ncpu)
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = []
            for measure in measures:
                for year in range(start_year, end_year + 1):
                    futures.append(
                        executor.submit(
                            retrieve_nc,
                            measure,
                            bbox,
                            year,
                            cli_dir,
                            _id=f"{measure}_{year}",
                            admission=admission,
                        )
                    )
            self._wait_for_futures(
                futures=futures,
                climate=climate,
                timeout=60,
                waiting_message="  GridMET retrieval still running after 60 seconds; continuing to wait.",
                executor=executor,
            )

    def _load_raw_gridmet_data(
        self,
        *,
        read_nc: Callable[..., tuple[np.ndarray, str, str]],
        read_nc_longlat: Callable[[str], tuple[np.ndarray, np.ndarray]],
        measures: list[Any],
        start_year: int,
        end_year: int,
        cli_dir: str,
        ndates: int,
    ) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
        raw_data: dict[Any, np.ndarray] = {}
        columns: dict[Any, str] = {}
        sample_nc = ""
        mapped = _mapped_observed()
        coordinates = None

        for measure in measures:
            for year in range(start_year, end_year + 1):
                nc_path = _join(cli_dir, f"{measure}_{year}.nc")
                sample_nc = nc_path
                if mapped:
                    ts, abbrv, units = read_nc(nc_path, measure, expected_year=year)
                    grid = read_nc_longlat(nc_path)
                    if coordinates is None:
                        coordinates = grid
                    elif not all(np.array_equal(a, b) for a, b in zip(coordinates, grid, strict=True)):
                        raise ValueError(f"Mapped GridMET coordinates differ for {measure} in {year}")
                else:
                    ts, abbrv, units = read_nc(nc_path, measure)
                ts = ts.transpose(2, 1, 0)  # reorder to longs, lats, dates
                ts_len = ts.shape[2]
                year_start = pd.Timestamp(year=year, month=1, day=1)
                next_year_start = pd.Timestamp(year=year + 1, month=1, day=1)
                expected_year_days = int((next_year_start - year_start).days)
                date_offset = int(
                    (year_start - pd.Timestamp(year=start_year, month=1, day=1)).days
                )

                if ts_len > expected_year_days:
                    raise ValueError(
                        f"GridMET {measure!r} year {year} returned {ts_len} days; "
                        f"expected at most {expected_year_days}"
                    )
                if year < end_year and ts_len != expected_year_days:
                    raise ValueError(
                        f"GridMET {measure!r} year {year} returned {ts_len} days; "
                        f"only the final requested year may have a trailing "
                        f"unpublished suffix (expected {expected_year_days})"
                    )

                if year == start_year:
                    ncols = ts.shape[0]
                    nrows = ts.shape[1]
                    raw_data[measure] = np.full((ncols, nrows, ndates), np.nan)
                    columns[measure] = f"{abbrv}({units})"

                raw_data[measure][:, :, date_offset : date_offset + ts_len] = ts

        raw_data_with_columns = {columns[k]: v for k, v in raw_data.items()}

        longitudes, latitudes = coordinates if coordinates is not None else read_nc_longlat(sample_nc)
        latitudes = latitudes[::-1]
        raw_data_with_columns = {k: v[:, ::-1, :] for k, v in raw_data_with_columns.items()}
        return raw_data_with_columns, longitudes, latitudes

    def _interpolate_hillslope_timeseries(
        self,
        *,
        interpolate_daily_timeseries_for_location: Callable[..., Any],
        hillslope_locations: dict[Any, dict[str, float]],
        dates: pd.DatetimeIndex,
        longitudes: np.ndarray,
        latitudes: np.ndarray,
        raw_data: dict[str, np.ndarray],
        interpolation_spec: dict[str, dict[str, Any]],
        climate: "Climate",
        start_year: int,
        end_year: int,
        ncpu: int,
    ) -> None:
        workers = self._worker_count(default_workers=28, ncpu=ncpu)
        from .climate_generator import generation_directory

        options = {"output_type": "parquet"} if _mapped_observed() else {}
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = []
            for topaz_id, loc in hillslope_locations.items():
                climate.logger.info(f"  interpolating topaz_id {topaz_id}...")
                futures.append(
                    executor.submit(
                        interpolate_daily_timeseries_for_location,
                        topaz_id,
                        loc,
                        dates,
                        longitudes,
                        latitudes,
                        raw_data,
                        interpolation_spec,
                        generation_directory(climate),
                        start_year,
                        end_year,
                        **options,
                    )
                )

            def _on_done(topaz_id: Any) -> None:
                climate.logger.info(f"  interpolated {topaz_id} done.")

            self._wait_for_futures(
                futures=futures,
                climate=climate,
                timeout=60,
                waiting_message="  GridMET interpolation still running after 60 seconds; continuing to wait.",
                on_done=_on_done,
                executor=executor,
            )

    def _build_interpolated_cli_files(
        self,
        *,
        climate: "Climate",
        watershed: Any,
        cligen: Cligen,
        ws_lng: float,
        ws_lat: float,
        start_year: int,
        end_year: int,
        cli_dir: str,
        build_observed_gridmet_interpolated_fn: Callable[..., tuple[str, bool]],
        ncpu: int,
        adjust_mx_pt5: bool | None = None,
        silent_pass_observed_quality_guard: bool | None = None,
        randseed: int | None = None,
        clip_dewpoint_to_tmin: bool = True,
    ) -> tuple[dict[Any, str], dict[Any, str], str, bool]:
        if adjust_mx_pt5 is None:
            adjust_mx_pt5 = climate.adjust_mx_pt5
        if silent_pass_observed_quality_guard is None:
            silent_pass_observed_quality_guard = climate.silent_pass_observed_quality_guard

        sub_par_fns: dict[Any, str] = {}
        sub_cli_fns: dict[Any, str] = {}
        cli_fn = "wepp.cli"
        any_quality_guard_bypassed = False

        with ProcessPoolExecutor(max_workers=ncpu) as executor:
            futures = []
            for topaz_id, (_lng, _lat) in watershed.centroid_hillslope_iter():
                _lng, _lat = watershed.hillslope_centroid_lnglat(topaz_id)
                _prn_fn = f"gridmet_observed_{topaz_id}_{start_year}-{end_year}.prn"
                _cli_fn = f"gridmet_observed_{topaz_id}_{start_year}-{end_year}.cli"

                climate.logger.info(f"submitting climate build for {topaz_id} ...")
                futures.append(
                    submit_generator(
                        executor, build_observed_gridmet_interpolated_fn,
                        cligen,
                        topaz_id,
                        _lng,
                        _lat,
                        start_year,
                        end_year,
                        cli_dir,
                        _cli_fn,
                        _prn_fn,
                        adjust_mx_pt5=adjust_mx_pt5,
                        silent_pass_observed_quality_guard=silent_pass_observed_quality_guard,
                        randseed=randseed,
                        clip_dewpoint_to_tmin=clip_dewpoint_to_tmin,
                    )
                )

                key = str(topaz_id)
                sub_par_fns[key] = (
                    str(Path(_prn_fn).with_suffix(".parquet")) if _mapped_observed() else _prn_fn
                )
                sub_cli_fns[key] = _cli_fn

            ws_topaz_id = "ws"
            ws_prn_fn = f"gridmet_observed_{ws_topaz_id}_{start_year}-{end_year}.prn"
            futures.append(
                submit_generator(
                    executor, build_observed_gridmet_interpolated_fn,
                    cligen,
                    ws_topaz_id,
                    ws_lng,
                    ws_lat,
                    start_year,
                    end_year,
                    cli_dir,
                    cli_fn,
                    ws_prn_fn,
                    adjust_mx_pt5=adjust_mx_pt5,
                    silent_pass_observed_quality_guard=silent_pass_observed_quality_guard,
                    randseed=randseed,
                    clip_dewpoint_to_tmin=clip_dewpoint_to_tmin,
                )
            )

            def _on_done(result: Any) -> None:
                nonlocal any_quality_guard_bypassed
                completed_topaz, bypassed = self._normalize_interpolated_build_result(result)
                if bypassed:
                    any_quality_guard_bypassed = True
                climate.logger.info(f"  climate for {completed_topaz} done.")

            self._wait_for_futures(
                futures=futures,
                climate=climate,
                timeout=60,
                waiting_message="  GridMET climate build still running after 60 seconds; continuing to wait.",
                on_done=_on_done,
                executor=executor,
            )

        return sub_par_fns, sub_cli_fns, cli_fn, any_quality_guard_bypassed

    @staticmethod
    def _normalize_interpolated_build_result(result: Any) -> tuple[Any, bool]:
        if isinstance(result, tuple) and len(result) == 2:
            topaz_id, bypassed = result
            return topaz_id, bool(bypassed)
        return result, False

    @staticmethod
    def _wait_for_futures(
        *,
        futures: list[Any],
        climate: "Climate",
        timeout: int,
        waiting_message: str,
        on_done: Callable[[Any], None] | None = None,
        executor: ProcessPoolExecutor | None = None,
    ) -> None:
        pending = set(futures)
        try:
            while pending:
                done, pending = wait(pending, timeout=timeout, return_when=FIRST_COMPLETED)
                if not done:
                    climate.logger.warning(waiting_message)
                    continue

                for future in done:
                    result = future.result()
                    if on_done is not None:
                        on_done(result)
        except Exception:
            # Worker-pool boundary: fail fast, cancel pending work, and stop dispatching new tasks.
            for future in futures:
                if not future.done():
                    future.cancel()
            if executor is not None:
                executor.shutdown(wait=False, cancel_futures=True)
            raise
