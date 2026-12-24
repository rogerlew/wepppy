# Copyright (c) 2016-2023, University of Idaho
# All rights reserved.
#
"""Client utilities for retrieving Daymet time series for a single location."""

from __future__ import annotations

# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

import io
import logging
import time
from concurrent.futures import FIRST_COMPLETED, wait
from dataclasses import replace
from os.path import join as _join
from typing import Mapping, MutableMapping, TypedDict

import datetime
import numpy as np
import pandas as pd
import requests

from calendar import isleap

from wepppy.all_your_base import isint

import pyproj
from pyproj import Proj

from metpy.calc import dewpoint
from metpy.units import units

from wepppyo3.climate import interpolate_geospatial

from wepppy.climates.daymet_status import DaymetJobStatus, DaymetUnavailableError, active_daymet_job, daymet_job_status
from wepppy.climates.cligen import df_to_prn
from wepppy.climates.gridmet.admission import GridMetAdmissionConfig
from wepppy.nodb.base import createProcessPoolExecutor


class HillslopeLocation(TypedDict, total=False):
    """Describes a WEPP hillslope centroid and pre-computed projections."""

    latitude: float
    longitude: float
    easting: float
    northing: float


InterpolationSpec = Mapping[str, dict[str, float | str]]
RawDaymetCube = Mapping[str, np.ndarray]

_DAYMET_MAX_RETRIES = 3
_DAYMET_BASE_DELAY = 5  # seconds

_DAYMET_TIMEOUT_SECONDS = 90


def _download_daymet(url: str) -> str:
    target = active_daymet_job.get()
    for attempt in range(1, _DAYMET_MAX_RETRIES + 1):
        label = f"attempt {attempt} of {_DAYMET_MAX_RETRIES}"
        if target:
            target.publish(f"{label} starting ({_DAYMET_TIMEOUT_SECONDS}-second connection and read timeout).")
        try:
            response = requests.get(url, timeout=_DAYMET_TIMEOUT_SECONDS)
            if response.status_code != 200:
                raise requests.HTTPError(
                    f"Daymet returned HTTP {response.status_code}", response=response
                )
            payload = response.text
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else None
            if isinstance(exc, requests.Timeout):
                reason = "timed out"
            elif isinstance(exc, requests.ConnectionError):
                reason = "could not connect"
            elif status is not None:
                reason = f"returned HTTP {status}"
            else:
                reason = "failed to download data"
            if attempt == _DAYMET_MAX_RETRIES:
                if target:
                    target.publish(f"{label} {reason}. All attempts exhausted.")
                if (
                    isinstance(exc, (requests.Timeout, requests.ConnectionError))
                    or status in (408, 429)
                    or (status is not None and 500 <= status < 600)
                ):
                    raise DaymetUnavailableError(DaymetUnavailableError.user_message) from exc
                raise
            delay = _DAYMET_BASE_DELAY * 2 ** (attempt - 1)
            if target:
                target.publish(f"{label} {reason}. Retrying in {delay} seconds.")
            time.sleep(delay)
        else:
            if target:
                target.publish(f"{label} download succeeded.")
            return payload


def retrieve_historical_timeseries(
    lon: float,
    lat: float,
    start_year: int,
    end_year: int,
    fill_leap_years: bool = True,
    gridmet_wind: bool = False,
    *,
    admission: GridMetAdmissionConfig | None = None,
    mapped: bool = False,
) -> pd.DataFrame:
    """Download Daymet data for a single coordinate from the ORNL API.

    Args:
        lon: Longitude in decimal degrees (WGS84).
        lat: Latitude in decimal degrees (WGS84).
        start_year: First year to request (inclusive).
        end_year: Final year to request (inclusive).
        fill_leap_years: Whether to copy day 365 to Dec 31 in leap years so WEPP
            receives 366 rows.
        mapped: Validate native dates before padding and aligning wind.
        gridmet_wind: When ``True`` augment the result with GridMET wind data.
        admission: Explicit GridMET admission configuration; None disables it.

    Returns:
        DataFrame indexed by timestamp with Daymet columns and derived
        ``tdew``/``srad`` features.

    Raises:
        DaymetUnavailableError: If Daymet remains unavailable after retries.
    """
    assert isint(start_year)
    assert isint(end_year)

    start_year = int(start_year)
    end_year = int(end_year)

    years = ','.join(str(v) for v in range(start_year, end_year+1))

    assert start_year <= end_year
    assert 1980 <= start_year <= int(time.strftime("%Y"))-1, start_year
    assert 1980 <= end_year <= int(time.strftime("%Y"))-1, end_year

    # request data
    url = 'https://daymet.ornl.gov/single-pixel/api/data'\
          '?lat={lat}&lon={lon}'\
          '&year={years}'\
          .format(lat=lat, lon=lon, years=years)

    payload = _download_daymet(url)
    lines = payload.split('\n')
    skip = next((i for i, line in enumerate(lines) if line.lower().startswith('year')), len(lines))
    txt = payload.replace('YEAR,', 'year,').replace('DAY,', 'yday,')

    # create a virtual file to create pandas dataframe
    fp = io.StringIO()
    fp.write(txt)
    fp.seek(0)

    # create dataframe
    df = pd.read_csv(fp, header=skip)
    if mapped:
        # Check before sorting or adding day 366. Missing or shifted pixels
        # cannot be assigned a new calendar by the interpolation worker.
        native = pd.MultiIndex.from_product([range(start_year, end_year + 1), range(1, 366)])
        if not pd.MultiIndex.from_frame(df[['year', 'yday']]).equals(native):
            raise ValueError('Mapped Daymet requires ordered days 1 through 365 for every requested year')

    if fill_leap_years:
        years = sorted(list(set(df.year)))
        leap_years = [yr for yr in years if isleap(yr)]

        new_rows = []
        for yr in leap_years:
            condition = (df['year'] == yr) & (df['yday'] == 365)
            if condition.any():
                index = df.loc[condition].index[0]
                new_row = df.loc[index].copy()
                new_row['yday'] = 366
                new_rows.append(new_row)

        if new_rows:
            df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)

        df = df.sort_values(by=['year', 'yday'], ascending=True).reset_index(drop=True)

    try:
        df.index = pd.to_datetime(df.year.astype(int).astype(str) + '-' +
                                  df.yday.astype(int).astype(str), format="%Y-%j")
    except ValueError:
        print(txt)
        raise

    if gridmet_wind:
        from wepppy.climates.gridmet import retrieve_historical_wind as gridmet_retrieve_historical_wind

        wind_df = gridmet_retrieve_historical_wind(lon, lat, start_year, end_year, admission=admission)
        if mapped and not wind_df.index.equals(df.index):
            raise ValueError('GridMET wind must cover every Daymet date in order')

        df['vs(m/s)'] = wind_df['vs(m/s)']
        df['th(DegreesClockwisefromnorth)'] = wind_df['th(DegreesClockwisefromnorth)']

    df.columns = [c.replace(' ', '') for c in df.columns]

    # swat uses W/m^2
    # daymet uses J/m^2
    # wepp uses langley/day
    df['srad(J/m^2)'] = df['srad(W/m^2)'] * df['dayl(s)']
    df['srad(l/day)'] = df['srad(J/m^2)'] / 41840.0

    vp = df['vp(Pa)'].values
    df['tdew(degc)'] = dewpoint(vp * units.Pa).magnitude
    df['tdew(degc)'] = np.clip(df['tdew(degc)'], df['tmin(degc)'], None)

    # return dataframe
    return df



def _retrieve_historical_timeseries_wrapper(
    lon: float,
    lat: float,
    start_year: int,
    end_year: int,
    fill_leap_years: bool = True,
    gridmet_wind: bool = False,
    attrs: tuple[int, int] | None = None,
    *,
    admission: GridMetAdmissionConfig | None = None,
    status_target: DaymetJobStatus | None = None,
    mapped: bool = False,
) -> tuple[tuple[int, int] | None, pd.DataFrame]:
    """Adapter that keeps track of pixel coordinates for executor futures."""

    with daymet_job_status(status_target):
        df = retrieve_historical_timeseries(
            lon,
            lat,
            start_year,
            end_year,
            fill_leap_years=fill_leap_years,
            gridmet_wind=gridmet_wind,
            admission=admission,
            mapped=mapped,
        )
    return attrs, df



def interpolate_daily_timeseries(
    hillslope_locations: MutableMapping[str, HillslopeLocation],
    start_year: int = 2018,
    end_year: int = 2020,
    output_dir: str = 'test',
    output_type: str = 'prn parquet',
    logger: logging.Logger | None = None,
    max_workers: int = 12,
    *,
    admission: GridMetAdmissionConfig | None = None,
    mapped: bool = False,
) -> None:
    """Interpolate Daymet single-pixel downloads onto WEPP hillslopes.

    Args:
        hillslope_locations: Mapping of Topaz IDs to lon/lat coordinates.
        start_year: First year requested from Daymet.
        end_year: Final year requested from Daymet.
        output_dir: Destination for ``.prn`` and ``.parquet`` products.
        output_type: Space-delimited list containing ``prn`` and/or ``parquet``.
        logger: Optional logger used for progress reporting.
        max_workers: Maximum size of the executor pools used for downloads.
        admission: Explicit GridMET configuration forwarded to child clients.
        mapped: Verify the native calendar of each pixel before interpolation.
    """

    if max_workers < 1:
        max_workers = 1
    if max_workers > 20:
        max_workers = 20

    debug = True
    gridmet_wind = False

    interpolation_spec = {
        'prcp(mm/day)': {
            'method': 'cubic',
            'a_min': 0.0, # clip to 0.0
        },
        'tmax(degc)':{
            'method': 'cubic',
        },
        'tmin(degc)':{
            'method': 'cubic',
        },
        'tdew(degc)':{
            'method': 'cubic',
        },
        'srad(l/day)':{
            'method': 'linear',
            'a_min': 0.0, # clip to 0.0
        }
    }

    if gridmet_wind:
        interpolation_spec.update({
            'vs(m/s)':{
                'method': 'linear',
                'a_min': 0.0, # clip to 0.0
            },
            'th(DegreesClockwisefromnorth)':{
                'method': 'nearest'
            }
        })

    # Convert all hillslope locations to easting and northing
    proj4 = '+proj=lcc +lat_1=25 +lat_2=60 +lat_0=42.5 +lon_0=-100 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs'
    raster_proj = Proj(proj4)
    wgs84_proj = Proj(proj='latlong', datum='WGS84')

    for topaz_id, loc in hillslope_locations.items():
        hill_easting, hill_northing = pyproj.transform(wgs84_proj, raster_proj, loc['longitude'], loc['latitude'])
        hillslope_locations[topaz_id]['easting'] = hill_easting
        hillslope_locations[topaz_id]['northing'] = hill_northing

    # Calculate projected extent from easting and northing
    eastings_hills = [loc['easting'] for loc in hillslope_locations.values()]
    northings_hills = [loc['northing'] for loc in hillslope_locations.values()]
    min_easting = np.min(eastings_hills)
    max_easting = np.max(eastings_hills)
    min_northing = np.min(northings_hills)
    max_northing = np.max(northings_hills)

    if logger is not None:
        logger.info(f'  identified extent in lcc [{min_easting}, {min_northing}, {max_easting}, {max_northing}]\n')

    ur_e = max_easting
    ur_n = max_northing
    ll_e = min_easting
    ll_n = min_northing

    # Define projection parameters
    a, b, d, f = -4560750.0, 1000.0, 4984500.0, -1000.0

    # Calculate pixel indices for the projected extent
    ur_px = round((ur_e - a) / b)
    ur_py = round((ur_n - d) / f)
    ll_px = round((ll_e - a) / b)
    ll_py = round((ll_n - d) / f)

    # Apply padding
    pad = 3
    cols = range(ll_px - pad, ur_px + pad + 1)
    rows = range(ur_py - pad, ll_py + pad + 1)

    # Generate grid eastings and northings
    eastings = np.array([a + col * b for col in cols])
    northings = np.array([d + row * f for row in rows][::-1])

    if debug:
        # Validate all hillslope locations are within the grid
        for topaz_id, loc in hillslope_locations.items():
            assert (loc['easting'] >= eastings[0] and loc['easting'] <= eastings[-1]), \
                f"Easting {loc['easting']} out of grid range [{eastings[0]}, {eastings[-1]}]"
            assert (loc['northing'] <= northings[-1] and loc['northing'] >= northings[0]), \
                f"Northing {loc['northing']} out of grid range [{northings[-1]}, {northings[0]}]"

    pixel_locations = {}
    for i, col in enumerate(cols):
        for j, row in enumerate(rows):
            lng, lat = pyproj.transform(raster_proj, wgs84_proj, eastings[i], northings[j])
            pixel_locations[col, row] = lng, lat

    px0 = ll_px - 2
    py0 = ur_py - 2
    nrows = len(northings)
    ncols = len(eastings)
    ndays = (datetime.date(end_year, 12, 31) - datetime.date(start_year, 1, 1)).days + 1

    if logger is not None:
        logger.info(f'  acquiring daymet for grid with shape ({ncols}, {nrows}, {ndays}) and pixel origin ({px0}, {py0})\n')

    # think this should be a dictionary of np.array with shape, ncols, nrows, ndates
    # need to determine dates using start_year and end_year parameter
    raw_data = {measure: np.zeros((ncols, nrows, ndays))
                for measure in interpolation_spec.keys()}
    
    with createProcessPoolExecutor(max_workers=max_workers, logger=logger) as executor:
        futures = []

        target = active_daymet_job.get()
        for pixel, ((col, row), (lng, lat)) in enumerate(pixel_locations.items(), 1):
            if logger is not None:
                logger.info(f'  fetching daymet timeseries for pixel coordinate ({col}, {row})...\n')
            futures.append(
                executor.submit(
                    _retrieve_historical_timeseries_wrapper, 
                    lng, lat, start_year, end_year, gridmet_wind=gridmet_wind,
                    attrs=(col, row), admission=admission,
                    mapped=mapped,
                    status_target=replace(target, pixel=pixel) if target else None))

        futures_n = len(futures)
        count = 0
        pending = set(futures)
        while pending:
            done, pending = wait(pending, timeout=60, return_when=FIRST_COMPLETED)

            if not done:
                if logger is not None:
                    logger.info('  waiting on daymet pixel downloads...')
                continue

            for future in done:
                try:
                    (col, row), df = future.result()
                    count += 1
                    if logger is not None:
                        logger.info(f'  ({count}/{futures_n}) fetched daymet timeseries for pixel coordinate ({col}, {row})')
                except Exception:
                    for remaining in pending:
                        remaining.cancel()
                    raise

                if debug:
                    df.to_parquet(_join(output_dir, f'daymet_observed_{col},{row}_{start_year}-{end_year}.parquet'))

                for measure in raw_data.keys():
                    raw_data[measure][col - px0, row - py0, :] = df[measure].values

                if logger is not None:
                    logger.info(f'  obtained data for pixel coordinate ({col}, {row}).\n')


    dates = pd.date_range(start=f'{start_year}-01-01', end=f'{end_year}-12-31')


    with createProcessPoolExecutor(max_workers=28, logger=logger) as executor:
        futures = []

        for topaz_id, loc in hillslope_locations.items():
            if logger is not None:
                logger.info(f'  interpolating topaz_id {topaz_id}...\n')

            # this interpolates the 3d grid using rust pyo3 and builds prn to be used by cligen
            futures.append(
                executor.submit(interpolate_daily_timeseries_for_location, 
                                topaz_id, loc, dates, 
                                eastings, northings, raw_data, interpolation_spec, 
                                output_dir, start_year, end_year, output_type))
        futures_n = len(futures)
        count = 0
        pending = set(futures)
        while pending:
            done, pending = wait(pending, timeout=60, return_when=FIRST_COMPLETED)

            if not done:
                if logger is not None:
                    logger.warning('Daymet interpolation still running after 60 seconds; continuing to wait.')
                continue

            for future in done:
                try:
                    topaz_id = future.result()
                    count += 1
                    if logger is not None:
                        logger.info(f'  ({count}/{futures_n}) interpolated topaz_id {topaz_id}')
                except Exception:
                    for remaining in pending:
                        remaining.cancel()
                    raise

                if logger is not None:
                    logger.info(f'  interpolating topaz_id {topaz_id}... done.\n')


def interpolate_daily_timeseries_for_location(
    topaz_id: str,
    loc: HillslopeLocation,
    dates: pd.DatetimeIndex,
    eastings: np.ndarray,
    northings: np.ndarray,
    raw_data: RawDaymetCube,
    interpolation_spec: InterpolationSpec,
    output_dir: str,
    start_year: int,
    end_year: int,
    output_type: str = 'prn parquet',
) -> str:
    """Interpolate the Daymet cube for a single hillslope centroid.

    Returns:
        The Topaz ID once parquet/PRN artifacts have been written.
    """

    df = pd.DataFrame(index=dates)
    hillslope_easting = loc['easting']
    hillslope_northing = loc['northing']

    for measure, spec in interpolation_spec.items():
        
        a_min = spec.get('a_min', None)

        values = interpolate_geospatial(
            hillslope_easting, hillslope_northing, eastings, northings, raw_data[measure], spec['method'], a_min=a_min)

        df[measure] = values

    if 'parquet' in output_type:
        df.to_parquet(_join(output_dir, f'daymet_observed_{topaz_id}_{start_year}-{end_year}.parquet'))

    if 'prn' in output_type:
        df_to_prn(
            df,
            _join(output_dir, f'daymet_observed_{topaz_id}_{start_year}-{end_year}.prn'),
            'prcp(mm/day)',
            'tmax(degc)',
            'tmin(degc)',
            reject_internal_missing=True,
        )
    
    return topaz_id


if __name__ == "__main__":

    hillslope_locations = {
        "22": {"longitude": -116.323476283, "latitude": 46.534344},
        "23":  {"longitude": -116.623476283, "latitude": 46.634344},
    }

    interpolate_daily_timeseries(hillslope_locations)

    import sys
    sys.exit()

    from wepppy.climates.cligen import df_to_prn
    
    df = retrieve_historical_timeseries(-121.829585, 36.272184, 2022, 2023)
    print(len(df.index))
    print(df.keys())
