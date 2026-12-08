"""Read a GridMET point from metadata-preserving public THREDDS grid subsets."""

from datetime import timedelta
from functools import partial
from struct import error as StructError
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import urlencode

import netCDF4
import numpy as np
from scipy.io import netcdf_file

from .acquisition import GridMetAcquisitionError, GridMetPayloadError, request_point_payload

# netCDF4 releases the GIL while calling the non-thread-safe native library.
_DECODE_LOCK = Lock()
_ROOT = "https://thredds.northwestknowledge.net/thredds/ncss/grid"
_CELL = 1 / 24  # GridMET native cell width and height in degrees.
# Existing point JSON field -> aggregate dataset, variable, physical unit.
_SERIES = {
    "pr(mm)": ("pr", "precipitation_amount", "mm"),
    "srad(Wm-2)": ("srad", "daily_mean_shortwave_radiation_at_surface", "W m-2"),
    "tmmx(K)": ("tmmx", "daily_maximum_temperature", "K"),
    "tmmn(K)": ("tmmn", "daily_minimum_temperature", "K"),
    "vs(m/s)": ("vs", "daily_mean_wind_speed", "m/s"),
    "th(DegreesClockwisefromnorth)": ("th", "daily_mean_wind_direction", "Degrees Clockwise from north"),
    "rmin(%)": ("rmin", "daily_minimum_relative_humidity", "%"),
    "rmax(%)": ("rmax", "daily_maximum_relative_humidity", "%"),
}


def _nearest(axis, point):
    if axis.dimensions != (axis.name,) or not 1 <= axis.size <= 5:
        raise GridMetPayloadError("invalid THREDDS spatial dimensions")
    values = axis[:]
    if np.ma.is_masked(values) or not np.isfinite(values).all():
        raise GridMetPayloadError("invalid THREDDS spatial axis")
    distance = np.abs(values - point)
    index = int(distance.argmin())
    if distance[index] > _CELL / 2 + 1e-7:
        raise GridMetPayloadError("requested point lies outside the THREDDS subset")
    return index


def _decode(content, variable, unit, lon, lat, dates):
    with NamedTemporaryFile(suffix=".nc") as subset:
        subset.write(content)
        subset.flush()
        return _read_subset(subset.name, variable, unit, lon, lat, dates)


def _read_subset(path, variable, unit, lon, lat, dates):
    try:
        # NCSS grid responses preserve packing metadata. The station and CSV
        # responses from the same server can omit scale_factor and add_offset.
        # Check completeness before netCDF4 can interpret truncated data as zeros.
        with netcdf_file(path, mmap=True):
            pass
        with _DECODE_LOCK, netCDF4.Dataset(path) as dataset:
            x = dataset.variables
            row = _nearest(x["lat"], lat)
            col = _nearest(x["lon"], lon)
            field = x[variable]
            if field.dimensions != ("day", "lat", "lon") or field.shape[0] != len(dates):
                raise GridMetPayloadError("unexpected THREDDS variable shape")
            if field.units != unit or not {"scale_factor", "add_offset"} <= set(field.ncattrs()):
                raise GridMetPayloadError("unexpected THREDDS units or missing packing metadata")
            day = x["day"]
            if day.dimensions != ("day",) or day.shape != (len(dates),):
                raise GridMetPayloadError("unexpected THREDDS day count")
            decoded = netCDF4.num2date(day[:], day.units,
                                       calendar=getattr(day, "calendar", "standard"))
            if [value.isoformat()[:10] for value in decoded] != dates:
                raise GridMetPayloadError("THREDDS dates differ from the requested daily range")
            values = np.ma.asarray(field[:, row, col], dtype=float)
            if np.ma.getmaskarray(values).any() or not np.isfinite(values).all():
                raise GridMetPayloadError("missing or non-finite THREDDS point value")
            return values.tolist()
    except GridMetPayloadError:
        raise
    except (AttributeError, IndexError, KeyError, OSError, OverflowError, TypeError, ValueError, StructError) as exc:
        raise GridMetPayloadError("unreadable THREDDS NetCDF3 subset") from exc


def request_thredds_point(lon, lat, *, required_series, start_date, end_date, admission=None):
    """Return complete daily series in the primary client's units and field names."""
    lon, lat = float(lon), float(lat)
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise GridMetAcquisitionError("invalid THREDDS point coordinates")
    if end_date < start_date:
        raise GridMetAcquisitionError("invalid THREDDS date range")
    dates = [(start_date + timedelta(days=i)).isoformat()
             for i in range((end_date - start_date).days + 1)]
    result = {"yyyy-mm-dd": dates}
    for key in required_series:
        code, variable, unit = _SERIES[key]
        params = urlencode(dict(var=variable, west=lon - _CELL, east=lon + _CELL,
                                south=lat - _CELL, north=lat + _CELL,
                                time_start=f"{start_date}T00:00:00Z",
                                time_end=f"{end_date}T00:00:00Z", accept="netcdf"))
        url = f"{_ROOT}/agg_met_{code}_1979_CurrentYear_CONUS.nc?{params}"
        result[key] = request_point_payload(
            url, operation=f"THREDDS {code} point request", accept="application/x-netcdf",
            decode=partial(_decode, variable=variable, unit=unit, lon=lon, lat=lat, dates=dates),
            admission=admission,
        )
    return result
