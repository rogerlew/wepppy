from __future__ import annotations

import calendar
import logging
import math
import tempfile
import time
import uuid
from enum import Enum
from typing import TYPE_CHECKING
import os
from os.path import join as _join
from os.path import exists, dirname

import numpy as np

import netCDF4

import datetime
import numpy as np
import pandas as pd
import requests

from calendar import isleap

from wepppy.all_your_base import isint
from wepppy.all_your_base.geo import RasterDatasetInterpolator

from scipy.interpolate import RegularGridInterpolator
from scipy.io import netcdf_file

import pyproj
from pyproj import Proj

from metpy.calc import  dewpoint_from_relative_humidity
from metpy.units import units

from wepppyo3.climate import interpolate_geospatial

from wepppy.climates.cligen import df_to_prn
from wepppy.climates.gridmet.temperature import ordered_forcing

from wepppy.nodb.status_messenger import StatusMessenger
from wepppy.climates.gridmet.acquisition import (
    BACKOFF_SECONDS,
    GRID_TIMEOUT,
    MAX_ATTEMPTS,
    MAX_GRID_BYTES,
    TRANSIENT_HTTP_STATUSES,
    GridMetAcquisitionError,
    GridMetPayloadError,
    _admitted_response,
    _checked_response_chunks,
    _prepare_admission,
)

if TYPE_CHECKING:
    from wepppy.climates.gridmet.admission import GridMetAdmissionConfig

SCRATCH_DIR = '/dev/shm'
_LOG = logging.getLogger(__name__)



class GridMetVariable(Enum):
    Precipitation = 1
    MinimumTemperature = 2
    MaximumTemperature = 3
    SurfaceRadiation = 4
    PalmarDroughtSeverityIndex = 5
    PotentialEvapotranspiration = 6
    BurningIndex = 7
    WindDirection = 8
    WindSpeed = 9
    MinimumRelativeHumidity = 10
    MaximumRelativeHumidity = 11

# http://www.climatologylab.org/gridmet.html
# The variable names can be obtained by downloading the dataset for a year and looking at the attributes using HDFView


interpolation_spec = {
    'pr': {
        'method': 'cubic',
        'a_min': 0.0, # clip to 0.0
    },
    'tmmn':{
        'method': 'cubic',
    },
    'tmmx(degc)':{
        'method': 'cubic',
    },
    'rmin':{
        'method': 'cubic',
    },
    'rmax':{
        'method': 'cubic',
    },
    'srad':{
        'method': 'linear',
        'a_min': 0.0, # clip to 0.0
    },
    'srad':{
        'method': 'linear',
        'a_min': 0.0, # clip to 0.0
    },
    'vs':{
        'method': 'linear',
        'a_min': 0.0, # clip to 0.0
    },
    'th':{
        'method': 'nearest'
    }
}


_var_meta = {
    GridMetVariable.Precipitation: ('pr', 'precipitation_amount'),
    GridMetVariable.MinimumTemperature: ('tmmn', 'air_temperature'),
    GridMetVariable.MaximumTemperature: ('tmmx', 'air_temperature'),
    GridMetVariable.MinimumRelativeHumidity: ('rmin', 'relative_humidity'),
    GridMetVariable.MaximumRelativeHumidity: ('rmax', 'relative_humidity'),
    GridMetVariable.SurfaceRadiation: ('srad', 'surface_downwelling_shortwave_flux_in_air'),
    GridMetVariable.PalmarDroughtSeverityIndex: ('pdsi', 'palmer_drought_severity_index'),
    GridMetVariable.PotentialEvapotranspiration: ('pet', 'potential_evapotranspiration'),
    GridMetVariable.BurningIndex: ('bi', 'burning_index_g'),
    GridMetVariable.WindDirection: ('th', 'wind_from_direction'),
    GridMetVariable.WindSpeed: ('vs', 'wind_speed'),
}


def nc_extract(fn, locations):
    rds = RasterDatasetInterpolator(fn, proj='EPSG:4326')

    d = {}
    for key in locations:
        lng, lat = locations[key]
        data = rds.get_location_info(lng, lat, 'nearest')

        d[key] = data

    return d


_GRIDMET_CELL_DEGREES = 1.0 / 24.0


def _validate_gridmet_netcdf(path, variable_name, *, bbox, year):
    # NCSS `accept=netcdf` returns NetCDF3.  netCDF4 can open a NetCDF3 file
    # whose trailing record data is missing and supply zeros for that region,
    # so require the stricter SciPy parser to prove the complete record layout
    # is present before applying the semantic checks below.
    try:
        with netcdf_file(path, mode='r', mmap=True):
            pass
    except (OSError, TypeError, ValueError) as exc:
        raise GridMetPayloadError("response is not a complete NetCDF3 dataset") from exc

    try:
        with netCDF4.Dataset(path) as dataset:
            missing = [name for name in (variable_name, 'day', 'lon', 'lat') if name not in dataset.variables]
            if missing:
                raise GridMetPayloadError(
                    f"NetCDF is missing required variables: {', '.join(missing)}"
                )
            variable = dataset.variables[variable_name]
            if variable.size == 0:
                raise GridMetPayloadError(f"NetCDF variable {variable_name} is empty")
            if variable.dimensions != ('day', 'lat', 'lon'):
                raise GridMetPayloadError(
                    f"NetCDF variable {variable_name} dimensions must be day, lat, lon"
                )
            for attribute in ('description', 'units'):
                if not getattr(variable, attribute, None):
                    raise GridMetPayloadError(
                        f"NetCDF variable {variable_name} is missing {attribute}"
                    )
            for coordinate in ('lon', 'lat'):
                if dataset.variables[coordinate].size == 0:
                    raise GridMetPayloadError(f"NetCDF coordinate {coordinate} is empty")
            west, north, east, south = bbox
            max_lon = math.ceil((east - west) / _GRIDMET_CELL_DEGREES) + 4
            max_lat = math.ceil((north - south) / _GRIDMET_CELL_DEGREES) + 4
            day_count, lat_count, lon_count = variable.shape
            expected_days = 366 if calendar.isleap(year) else 365
            if year < datetime.date.today().year and day_count != expected_days:
                raise GridMetPayloadError(
                    f"NetCDF completed year has {day_count} days; expected {expected_days}"
                )
            if year >= datetime.date.today().year and not 1 <= day_count <= expected_days:
                raise GridMetPayloadError("NetCDF time dimension is outside the requested year")
            if dataset.variables['day'].size != day_count:
                raise GridMetPayloadError("NetCDF data and time-coordinate dimensions do not agree")
            if lat_count != dataset.variables['lat'].size or lon_count != dataset.variables['lon'].size:
                raise GridMetPayloadError("NetCDF data and coordinate dimensions do not agree")
            if lat_count > max_lat or lon_count > max_lon:
                raise GridMetPayloadError("NetCDF spatial dimensions exceed requested bounding box")
            # Force a bounded data read so truncated storage is detected before publication.
            variable[0, 0, 0]
            dataset.variables['day'][:]
            dataset.variables['lat'][:]
            dataset.variables['lon'][:]
    except OSError as exc:
        raise GridMetPayloadError("response is not a readable NetCDF dataset") from exc


def retrieve_nc(
    gridvariable: GridMetVariable, bbox, year, met_dir=None, _id=None,
    *, admission: GridMetAdmissionConfig | None = None,
):
    global _var_meta

    abbrv, variable_name = _var_meta[gridvariable]

    assert len(bbox) == 4
    west, north, east, south = [float(v) for v in bbox]
    assert east > west
    assert south < north

    url = 'https://thredds.northwestknowledge.net/thredds/ncss/MET/{abbrv}/{abbrv}_{year}.nc?' \
          'var={variable_name}&' \
          'north={north}&west={west}&east={east}&south={south}&' \
          'disableProjSubset=on&horizStride=1&' \
          'time_start={year}-01-01T00%3A00%3A00Z&' \
          'time_end={year}-12-31T00%3A00%3A00Z&' \
          'timeStride=1&accept=netcdf'\
          .format(abbrv=abbrv, year=year, variable_name=variable_name, north=north, west=west, east=east, south=south)

    if _id is None:
        _id = str(uuid.uuid4())+abbrv+str(year)
    if not _id or os.path.basename(_id) != _id:
        raise ValueError('GridMET download id must be a non-empty filename component')
    if met_dir is None:
        met_dir = SCRATCH_DIR
    os.makedirs(met_dir, exist_ok=True)
    destination = _join(met_dir, f'{_id}.nc')

    controller = _prepare_admission(admission, GRID_TIMEOUT)
    for attempt in range(MAX_ATTEMPTS):
        stage_path = None
        try:
            with _admitted_response(
                requests.get,
                url,
                controller=controller,
                request_kind="grid",
                headers={'referer': 'https://wepp.cloud'},
                stream=True,
                timeout=GRID_TIMEOUT,
                allow_redirects=False,
            ) as (response, permit):
                content_encoded = bool(response.headers.get('Content-Encoding'))
                status = int(response.status_code)
                if status != 200:
                    if status not in TRANSIENT_HTTP_STATUSES:
                        raise GridMetAcquisitionError(
                            f'GridMET grid request for {gridvariable.name} {year} '
                            f'returned non-retryable HTTP {status}'
                        )
                    raise GridMetPayloadError(f'transient HTTP {status}')

                declared_length = response.headers.get('Content-Length')
                expected_length = None
                if declared_length is not None:
                    try:
                        expected_length = int(declared_length)
                        if expected_length < 0:
                            raise GridMetPayloadError('invalid Content-Length header')
                        if expected_length > MAX_GRID_BYTES:
                            raise GridMetPayloadError(
                                f'NetCDF response exceeds {MAX_GRID_BYTES} byte limit'
                            )
                    except ValueError as exc:
                        raise GridMetPayloadError('invalid Content-Length header') from exc

                with tempfile.NamedTemporaryFile(
                    mode='wb',
                    prefix=f'.{_id}.',
                    suffix='.nc.part',
                    dir=met_dir,
                    delete=False,
                ) as stage:
                    stage_path = stage.name
                    downloaded = 0
                    for chunk in _checked_response_chunks(
                        response, permit, chunk_size=1024 * 1024
                    ):
                        if chunk:
                            downloaded += len(chunk)
                            if downloaded > MAX_GRID_BYTES:
                                raise GridMetPayloadError(
                                    f'NetCDF response exceeds {MAX_GRID_BYTES} byte limit'
                                )
                            stage.write(chunk)
                    stage.flush()
                    os.fsync(stage.fileno())
            if (
                expected_length is not None
                and not content_encoded
                and downloaded != expected_length
            ):
                raise GridMetPayloadError(
                    f'NetCDF response length {downloaded} does not match declared '
                    f'Content-Length {expected_length}'
                )
            _validate_gridmet_netcdf(stage_path, variable_name, bbox=bbox, year=year)
            os.chmod(stage_path, 0o644)
            os.replace(stage_path, destination)
            stage_path = None
            return _id
        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ChunkedEncodingError,
            requests.exceptions.ContentDecodingError,
            GridMetPayloadError,
        ) as exc:
            reason = (
                type(exc).__name__
                if isinstance(exc, requests.exceptions.RequestException)
                else str(exc)
            )
            if stage_path is not None:
                try:
                    os.unlink(stage_path)
                except FileNotFoundError:
                    pass
                stage_path = None
            if attempt + 1 >= MAX_ATTEMPTS:
                error = GridMetAcquisitionError(
                    f'GridMET grid request for {gridvariable.name} {year} failed '
                    f'after {MAX_ATTEMPTS} attempts: {reason}'
                )
                if isinstance(exc, requests.exceptions.RequestException):
                    # Requests exceptions may expose the complete query URL.
                    raise error from None
                raise error from exc
            delay = BACKOFF_SECONDS[attempt]
            _LOG.warning(
                "GridMET grid request for %s %s retry %d/%d after %s; waiting %.1fs",
                gridvariable.name,
                year,
                attempt + 2,
                MAX_ATTEMPTS,
                reason,
                delay,
            )
            time.sleep(delay)
        finally:
            if stage_path is not None:
                try:
                    os.unlink(stage_path)
                except FileNotFoundError:
                    pass

    raise AssertionError('bounded GridMET retry loop exited unexpectedly')


def read_nc_longlat(fn):
    ds = netCDF4.Dataset(fn)
    longitudes = ds.variables['lon'][:]
    latitudes = ds.variables['lat'][:]
    return longitudes, latitudes


def read_nc(fn, gridvariable, *, expected_year=None):
    abbrv, variable_name = _var_meta[gridvariable]
    ds = netCDF4.Dataset(fn)
    if expected_year is not None:
        # The cube loses its time coordinate during interpolation. Validate
        # every variable against project dates before taking positional slices.
        day = ds.variables['day']
        if not getattr(day, 'units', None):
            raise ValueError('Mapped GridMET requires dated NetCDF coordinates')
        decoded = netCDF4.num2date(day[:], day.units, calendar=getattr(day, 'calendar', 'standard'))
        expected = pd.date_range(f'{expected_year}-01-01', f'{expected_year}-12-31')
        if [v.isoformat()[:10] for v in decoded] != expected.strftime('%Y-%m-%d').tolist():
            raise ValueError(f'Mapped GridMET requires complete ordered daily dates for {expected_year}')
    variable = ds.variables[variable_name]
    desc = variable.description
    units = variable.units
    scale_factor = getattr(variable, 'scale_factor', 1.0)
    add_offset = getattr(variable, 'add_offset', 0.0)

    ts = variable[:]
    if np.ma.isMaskedArray(ts):
        ts = np.ma.asarray(ts, dtype=np.float64).filled(np.nan)
    else:
        ts = np.asarray(ts, dtype=np.float64)

#    ts *= scale_factor
#    ts += add_offset
    if 'K' == units:
        ts -= 273.15
        units = 'degc'

    # ts is dates, lats, longs
    return ts, abbrv, units.replace(' ', '')


def dump(abbrv, year, key, ts, desc, units, met_dir):
    fn = _join(met_dir, key, '%s_%s.npy' % (abbrv, str(year)))
    os.makedirs(dirname(fn), exist_ok=True)

    with open(fn, 'wb') as fp:
        np.save(fp, ts)


def retrieve_timeseries(
    variables, locations, start_year, end_year, met_dir,
    *, admission: GridMetAdmissionConfig | None = None,
):
    global _var_meta

    lons = [loc[0] for loc in locations.values()]
    lats = [loc[1] for loc in locations.values()]

    ll_x, ll_y = min(lons), min(lats)
    ur_x, ur_y = max(lons), max(lats)

    if len(locations) == 1:
        ll_x -= 0.04
        ll_y -= 0.04
        ur_x += 0.04
        ur_y += 0.04

    bbox = [ll_x, ur_y, ur_x, ll_y]

    start_year = int(start_year)
    end_year = int(end_year)

    assert start_year <= end_year

    for gridvariable in variables:
        for year in range(start_year, end_year + 1):
            id = retrieve_nc(gridvariable, bbox, year, admission=admission)
            fn = _join(SCRATCH_DIR, '%s.nc' % id)

            try:
                _d = nc_extract(fn, locations)

                abbrv, variable_name = _var_meta[gridvariable]
                ds = netCDF4.Dataset(fn)
                variable = ds.variables[variable_name]
                desc = variable.description
                units = variable.units
                scale_factor = getattr(variable, 'scale_factor', 1.0)
                add_offset = getattr(variable, 'add_offset', 0.0)

                if _d is not None:
                    for key, ts in _d.items():
                        ts = np.array(ts, dtype=np.float64)
#                        ts *= scale_factor
#                        ts += add_offset
                        if 'K' == units:
                            ts -= 273.15
                            units = 'degc'

                        # print(desc, ts)

                        dump(abbrv, year, key, ts, desc, units, met_dir)
                        #ts = [int(x) for x in ts]
                        #d['{}-{}-{}'.format(abbrv, year, key)] = (ts, desc, units)

            finally:
                if exists(fn):
                    os.remove(fn)
    #return d


def interpolate_daily_timeseries_for_location(topaz_id, loc, dates, 
                                              longitudes, latitudes, raw_data, interpolation_spec, output_dir, 
                                              start_year, end_year, output_type='prn parquet'):

    df = pd.DataFrame(index=dates)
    hillslope_lng = loc['longitude']
    hillslope_lat = loc['latitude']
    npts = len(dates)

    for measure, spec in interpolation_spec.items():
        
        a_min = spec.get('a_min', None)

        values = interpolate_geospatial(
            hillslope_lng, hillslope_lat, longitudes, latitudes, raw_data[measure], spec['method'], a_min=a_min)

        df[measure] = values

 
    df['srad(l/day)'] = df['srad(Wm-2)'] * 2.06362996638
    
    df['tavg(degc)'] = (df['tmmx(degc)'] + df['tmmn(degc)']) / 2
    df['vs(m/s)'] = pd.Series(df['vs(m/s)']).astype(float)
    df['th(DegreesClockwisefromnorth)'] = pd.Series(df['th(DegreesClockwisefromnorth)']).astype(float)
    df['rmax(%)'] = pd.Series(df['rmax(%)']).astype(float)
    df['rmin(%)'] = pd.Series(df['rmin(%)']).astype(float)
    df['ravg(%)'] = (df['rmax(%)'] + df['rmin(%)']) / 2
    df['tdew(degc)'] = dewpoint_from_relative_humidity(df['tavg(degc)'].values * units.degC,
                                                       df['ravg(%)'].values * units.percent).magnitude

    if 'parquet' in output_type:
        df.to_parquet(_join(output_dir, f'gridmet_observed_{topaz_id}_{start_year}-{end_year}.parquet'))

    if 'prn' in output_type:
        columns = ['pr(mm)', 'tmmx(degc)', 'tmmn(degc)']
        prn = _join(output_dir, f'gridmet_observed_{topaz_id}_{start_year}-{end_year}.prn')
        forcing = ordered_forcing(df[columns].copy(), prn)
        df_to_prn(forcing, prn, *columns, reject_internal_missing=True)

    return topaz_id



if __name__ == "__main__":
    locations = {'666': [-116.92849537373276, 46.80427719462155]}
    variables = [GridMetVariable.Precipitation, GridMetVariable.MinimumTemperature, GridMetVariable.MaximumTemperature, GridMetVariable.WindSpeed, GridMetVariable.WindDirection]
    gridmet_dir = '/home/roger/Downloads'
    year = 1981
    retrieve_timeseries(variables, locations, year, year, gridmet_dir)

    for var in ['pr', 'tmmn', 'tmmx', 'th', 'vs']:
        fn = _join(gridmet_dir, '666', '%s_%s.npy' % (var, str(year)))
        assert exists(fn)
        print(var, [float(x) for x in list(np.load(fn))])
