"""Convert raw PRISM cells to observed CLIGEN inputs without modifying sources.

Scientific contract: docs/schemas/prism-historic-climate-contract.md / ADR-0082.
"""
from pathlib import Path
from datetime import date

import numpy as np
import pandas as pd

from wepppy.climates.cligen import ClimateFile, df_to_prn

__all__ = ['validate_years', 'build_cell', 'read_cli', 'validate_cli']
MJ_TO_LANGLEYS = 1_000_000.0 / 41840.0


def validate_years(start, end):
    if not 1981 <= start <= end < date.today().year:
        raise ValueError(f"PRISM requires complete years from 1981 through {date.today().year - 1}")


def _dated_weather(cli):
    frame = cli.as_dataframe()
    frame.index = pd.to_datetime(dict(year=frame.year, month=frame.mo, day=frame.da))
    return frame


def read_cli(path):
    return _dated_weather(ClimateFile(str(path)))


def validate_cli(path, dates):
    frame = read_cli(path)
    if not frame.index.equals(pd.DatetimeIndex(dates)):
        raise ValueError(f'PRISM CLI calendar mismatch: {path}')
    columns = ['prcp', 'tmax', 'tmin', 'rad', 'w-vl', 'w-dir', 'tdew']
    if (not np.isfinite(frame[columns].to_numpy()).all()
            or (frame[['prcp', 'rad', 'w-vl']] < 0).any().any()
            or (frame.tmin > frame.tmax).any()
            or (frame.tdew < frame.tmin).any()):
        raise ValueError(f'Invalid PRISM-derived CLI weather: {path}')
    return frame


def _finish_mapped_cell(path, frame, wind, conversion):
    """Floor only the active text dew point. Keep the raw pair and storm precision."""
    cli = ClimateFile(str(path))
    weather = _dated_weather(cli)
    if not weather.index.equals(frame.index):
        raise ValueError('PRISM dewpoint calendar mismatch')
    adjusted = np.maximum(frame.tdmean.to_numpy(), weather.tmin.to_numpy())
    # Frozen CLIGEN format 2000 ends in 1x,f5.1. ClimateFile.replace_var
    # would also round duration, time to peak and intensity to one decimal.
    lines = path.read_text().splitlines(keepends=True)
    for i, td in enumerate(adjusted, start=cli.data0line):
        lines[i] = lines[i][:-6] + f'{td:5.1f}\n'
    path.write_text(''.join(lines))
    actual = validate_cli(path, frame.index)
    expected = {'prcp': frame.ppt, 'tmax': frame.tmax, 'tmin': frame.tmin,
                'rad': frame.soltotal.astype(float) * MJ_TO_LANGLEYS,
                'w-vl': wind['vs(m/s)'], 'w-dir': wind['th(DegreesClockwisefromnorth)']}
    for column, values in expected.items():
        # Native forcing is projected to f32 before CLIGEN formats the text.
        # Compare each rounded value exactly, including trace wet/dry days.
        decimals = 0 if column in ('rad', 'w-dir') else 1
        rounded = [round(float(v), decimals) for v in values.to_numpy(dtype=np.float32)]
        if not np.array_equal(actual[column], rounded):
            raise ValueError(f'PRISM CLI {column} differs from expected mapped forcing: {path}')
    if not np.allclose(actual.tdew, adjusted, atol=0.050001, rtol=0):
        raise ValueError(f'PRISM CLI dewpoint differs from floored mapped forcing: {path}')
    pd.DataFrame({'raw_ppt_mm': frame.ppt, 'cli_ppt_mm': actual.prcp,
                  'trace_rain_rounded_to_zero': (frame.ppt > 0) & (actual.prcp == 0),
                  'raw_soltotal_MJ_m2_day': frame.soltotal, 'cli_rad_langley_day': actual.rad},
                 index=frame.index).to_csv(conversion, index_label='date')


def build_cell(cligen, frame, wind, directory, stem, *, seed=None,
               adjust_mx_pt5=False, silent_pass_observed_quality_guard=False):
    """Generate one shared cell climate with the project forcing policy and seed."""
    from wepppy.nodb.core.climate_build_helpers import (
        _MappedForcing, _WIND_COLUMNS, _mapped_observed, _run_observed_with_quality_guard_handling,
    )

    directory = Path(directory)
    if (not frame.index.equals(wind.index)
            or not np.isfinite(wind[['vs(m/s)', 'th(DegreesClockwisefromnorth)']].to_numpy()).all()
            or (wind['vs(m/s)'] < 0).any()):
        raise ValueError('GridMET wind must cover every PRISM date with finite values')
    prn, cli_name = stem + '.prn', stem + '.cli'
    if _mapped_observed():
        aligned = frame.join(wind[list(_WIND_COLUMNS.values())], validate='one_to_one')
        forcing = _MappedForcing(aligned, 'prism800m', {
            'precip_mm': 'ppt', 'tmax_c': 'tmax', 'tmin_c': 'tmin', 'tdew_c': 'tdmean',
            'solar_langley_day': {'column': 'soltotal', 'unit': 'MJ/m2/day'}, **_WIND_COLUMNS,
        }, 'daily_tdew_v1')
        _run_observed_with_quality_guard_handling(
            cligen, forcing, cli_name, adjust_mx_pt5=adjust_mx_pt5,
            silent_pass_observed_quality_guard=silent_pass_observed_quality_guard, randseed=seed,
        )
        _finish_mapped_cell(directory / cli_name, frame, wind, directory / (stem + '-conversion.csv'))
        # run_prism800m_build owns the published acquisition files for each native cell.
        return stem.removeprefix('prism800m-') + '-source.parquet', cli_name
    # df_to_prn mutates units; raw/cache/project source data remain unchanged.
    working = frame.rename(columns={'ppt': 'ppt(mm)'}).copy(deep=True)
    df_to_prn(working, str(directory / prn), 'ppt(mm)', 'tmax', 'tmin',
              pad_to_end_of_year=False, reject_internal_missing=True)
    _run_observed_with_quality_guard_handling(
        cligen, prn, cli_name, adjust_mx_pt5=adjust_mx_pt5,
        silent_pass_observed_quality_guard=silent_pass_observed_quality_guard, randseed=seed,
    )
    path = directory / cli_name
    cli = ClimateFile(str(path))
    cli.replace_var('rad', frame.index, frame.soltotal * MJ_TO_LANGLEYS)
    cli.replace_var('w-vl', frame.index, wind['vs(m/s)'])
    cli.replace_var('w-dir', frame.index, wind['th(DegreesClockwisefromnorth)'])
    weather = _dated_weather(cli)
    if not weather.index.equals(frame.index):
        raise ValueError('PRISM dewpoint calendar mismatch')
    adjusted = np.maximum(frame.tdmean.to_numpy(), weather.tmin.to_numpy())
    cli.replace_var('tdew', weather.index, adjusted)
    cli.write(str(path))
    actual = validate_cli(path, frame.index)
    expected_ppt = np.round(frame.ppt / 25.4 * 100) * 0.254
    expected = {'prcp': expected_ppt,
                'tmax': (np.round(frame.tmax * 1.8 + 32) - 32) / 1.8,
                'tmin': (np.round(frame.tmin * 1.8 + 32) - 32) / 1.8,
                'rad': frame.soltotal * MJ_TO_LANGLEYS,
                'w-vl': wind['vs(m/s)'], 'w-dir': wind['th(DegreesClockwisefromnorth)']}
    for column, values in expected.items():
        tolerance = 0.501 if column in ('rad', 'w-dir') else 0.101
        if not np.allclose(actual[column], values, atol=tolerance, rtol=0):
            raise ValueError(f'PRISM CLI {column} differs from expected quantized forcing: {path}')
    pd.DataFrame({'raw_ppt_mm': frame.ppt, 'prn_ppt_mm': expected_ppt,
                  'trace_rain_rounded_to_zero': (frame.ppt > 0) & (expected_ppt == 0),
                  'raw_soltotal_MJ_m2_day': frame.soltotal, 'cli_rad_langley_day': actual.rad},
                 index=frame.index).to_csv(directory / (stem + '-conversion.csv'), index_label='date')
    return prn, cli_name
