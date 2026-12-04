"""Area-weighted annual nutrient losses from a target's validated daily chemistry."""

from math import isfinite
from pathlib import Path

import duckdb


# Keep the field definitions aligned with ADR-0163 and GL Dashboard.
_MEASURES = {
    "runoff_n": ("runoff_n", "surface"),
    "sediment_n": ("sediment_n", "surface"),
    "vertical_n": ("vertical_n", "bottom"),
    "runoff_p": ("runoff_p", "surface"),
    "sediment_p": ("sediment_mineral_p + sediment_organic_p", "surface"),
    "vertical_p": ("vertical_p", "bottom"),
}


def _summary_query() -> str:
    layer_values = []
    ofe_values = []
    hill_values = []
    for name, (expression, boundary) in _MEASURES.items():
        layer_values.append(
            f"CASE WHEN count({expression}) = count(*) THEN sum({expression}) END AS {name}"
        )
        layer = "1" if boundary == "surface" else "deepest"
        ofe_values.append(
            f"max({name}) FILTER (WHERE soil_layer = {layer} AND area IS NOT NULL) AS {name}"
        )
        hill_values.append(
            f"CASE WHEN count({name}) = count(*) THEN sum({name} * area) / sum(area) END AS {name}"
        )

    # First reduce the projected daily data to layer-years. A fixed 366-bit set
    # detects missing and duplicate dates without retaining all daily keys.
    # Finding shape across all years keeps a missing bottom layer in one year
    # from promoting its shallower neighbor to the bottom.
    return f"""
        WITH layer_year AS (
            SELECT wepp_id, ofe_id, soil_layer, year(date) AS yr,
                   CASE WHEN count(*) = dayofyear(make_date(yr, 12, 31))
                            AND bit_count(bitstring_agg(dayofyear(date), 1, 366)) = count(*)
                            AND count(ofe_width) = count(*) AND count(ofe_length) = count(*)
                            AND min(ofe_length) = max(ofe_length) AND min(ofe_length) > 0
                            AND min(ofe_width) = max(ofe_width) AND min(ofe_width) > 0
                            AND isfinite(min(ofe_length) * min(ofe_width))
                        THEN min(ofe_length) * min(ofe_width) END AS area,
                   {', '.join(layer_values)}
            FROM read_parquet(?)
            WHERE wepp_id = ANY(?) AND date IS NOT NULL
            GROUP BY wepp_id, ofe_id, soil_layer, yr
        ), shape AS (
            SELECT *,
                   max(soil_layer) OVER (PARTITION BY wepp_id, ofe_id) AS deepest,
                   max(ofe_id) OVER (PARTITION BY wepp_id) AS expected_ofes
            FROM layer_year
        ), ofe_year AS (
            SELECT wepp_id, ofe_id, yr, expected_ofes,
                   CASE WHEN min(area) = max(area) THEN min(area) END AS area,
                   {', '.join(ofe_values)}
            FROM shape
            WHERE soil_layer IN (1, deepest)
            GROUP BY wepp_id, ofe_id, yr, expected_ofes
        )
        SELECT wepp_id, yr, sum(area) / 10000 AS area_ha, {', '.join(hill_values)}
        FROM ofe_year
        GROUP BY wepp_id, yr, expected_ofes
        HAVING min(ofe_id) = 1 AND count(*) = expected_ofes AND count(area) = count(*)
    """


def chemistry_series(path: Path, hills: set[int]) -> dict[int, dict[int, dict[str, float]]]:
    """Return complete fluxes (kg/ha) and modeled area (ha) per hillslope and year."""
    if not hills or not path.is_file():
        return {}
    result: dict[int, dict[int, dict[str, float]]] = {}
    with duckdb.connect(config={"threads": 4}) as con:
        rows = con.execute(_summary_query(), [str(path), sorted(hills)]).fetchall()
    for hill, year, area, *fluxes in rows:
        record = {"area_ha": area}
        record.update((name, value) for name, value in zip(_MEASURES, fluxes) if value is not None and isfinite(value))
        result.setdefault(hill, {})[year] = record
    return result
