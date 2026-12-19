"""Annual runoff, sediment and leaching fluxes retain modeled space/time support."""

from datetime import date, timedelta

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from wepppy.wepp.reports.agriculture_chemistry import chemistry_series


def _chemistry_rows(year, ofes=(1, 2)):
    day = date(year, 1, 1)
    while day.year == year:
        for ofe in ofes:
            for layer in range(1, ofe + 2):
                yield {
                    "wepp_id": 7,
                    "date": day,
                    "ofe_id": ofe,
                    "soil_layer": layer,
                    "ofe_length": 100.0 * ofe,
                    "ofe_width": 50.0,
                    "runoff_n": ofe if layer == 1 else None,
                    "sediment_n": 0.0 if layer == 1 else None,
                    "vertical_n": float(layer),
                    "runoff_p": 1.0 if layer == 1 else None,
                    "sediment_mineral_p": 1.0 if layer == 1 else None,
                    "sediment_organic_p": ofe if layer == 1 else None,
                    "vertical_p": 1.0,
                }
        day += timedelta(days=1)


def test_annual_chemistry_uses_each_ofes_surface_and_bottom(tmp_path):
    path = tmp_path / "chemistry.parquet"
    pq.write_table(pa.Table.from_pylist(list(_chemistry_rows(2020))), path)
    result = chemistry_series(path, {7})
    record = result[7][2020]
    assert record == pytest.approx({
        "area_ha": 1.5,
        "runoff_n": 366 * (1 + 2 * 2) / 3,
        "sediment_n": 0,
        "vertical_n": 366 * (2 + 3 * 2) / 3,
        "runoff_p": 366,
        "sediment_p": 366 * (2 + 3 * 2) / 3,
        "vertical_p": 366,
    })
    assert chemistry_series(path, {8}) == {}


def test_annual_chemistry_preserves_independent_valid_measures(tmp_path):
    path = tmp_path / "chemistry.parquet"
    rows = list(_chemistry_rows(2019))
    for row in rows:
        if row["ofe_id"] == 2 and row["date"] == date(2019, 1, 1):
            if row["soil_layer"] == 3:
                row["date"] += timedelta(days=1)  # Duplicate + missing date, same row count
            if row["soil_layer"] == 1:
                row["sediment_organic_p"] = None
    rows.extend(_chemistry_rows(2020, ofes=(1,)))  # Entire second OFE missing
    rows.extend(row for row in _chemistry_rows(2021) if row["soil_layer"] != 3)
    pq.write_table(pa.Table.from_pylist(rows), path)
    result = chemistry_series(path, {7})[7]
    assert 2020 not in result
    assert result[2019]["sediment_n"] == 0
    assert "sediment_p" not in result[2019]
    for year in (2019, 2021):
        assert "vertical_n" not in result[year]
        assert "vertical_p" not in result[year]
        assert result[year]["runoff_p"] == 365


def test_native_fluxes_do_not_double_count_detail_or_fill_unrequested_values(tmp_path):
    path = tmp_path / "H.wq.daily.parquet"
    rows = []
    for index in range(366):
        for level in ("hillslope", "ofe", "soil_layer"):
            rows.append(dict(date=date(2020, 1, 1) + timedelta(days=index), wepp_id=2, level=level,
                             area_ha=3.0, sediment_p=1.0, runoff_n=0.0, runoff_p=1.0 if index else None))
    table = pa.Table.from_pylist(rows).replace_schema_metadata(
        {"wq_schema": "wepp-forest-wq-daily-v2", "schema_version": "2"})
    pq.write_table(table, path)
    assert chemistry_series(path, {2}) == {2: {2020: {"area_ha": 3.0, "sediment_p": 366.0, "runoff_n": 0.0}}}
    pq.write_table(table.slice(1), path)
    assert chemistry_series(path, {2}) == {}
