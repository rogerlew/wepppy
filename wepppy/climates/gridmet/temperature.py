"""Prepare gridMET temperature forcing without modifying acquisition (ADR-0193)."""

import logging

import numpy as np
import pandas as pd


def ordered_forcing(frame: pd.DataFrame, output: str) -> pd.DataFrame:
    """Preserve the midpoint of crossed extrema. Leave missing data to the writer."""
    high = frame["tmmx(degc)"].to_numpy()
    low = frame["tmmn(degc)"].to_numpy()
    crossed = (high < low) & np.isfinite(high) & np.isfinite(low)
    if not crossed.any():
        return frame

    midpoint = high[crossed] / 2 + low[crossed] / 2
    # Replace just the two columns. Text dew point still uses the original Tmin.
    forcing = frame.copy(deep=False)
    for column in ("tmmx(degc)", "tmmn(degc)"):
        values = frame[column].to_numpy(dtype=float, copy=True)
        values[crossed] = midpoint
        forcing[column] = values
    logging.getLogger(__name__).warning(
        "gridMET output=%s method=midpoint_if_inverted corrected_days=%d",
        output, crossed.sum(),
    )
    return forcing
