from datetime import date, datetime, timedelta, timezone

import pyarrow as pa
import pytest

from wepppy.climates.observed_reconstruction import prepare_daily, prepare_hourly

pytestmark = pytest.mark.unit


def daily(**fields):
    return pa.Table.from_pylist(
        [
            dict(
                date=date(2020, 2, 29),
                source_observed=False,
                tmin_c=-1.0,
                tmax_c=4.0,
                precip_mm=5.0,
                **fields,
            )
        ]
    )


def test_humidity_and_exception():
    table = daily(vpdmin=2.0, vpdmax=1.0, tdew_c=-2.0)
    d, m, log = prepare_daily(table, "PRISM", deficit_unit="hPa")
    assert log[0]["reason"] == "reversed" and log[0]["vpd_pa"] == [200.0, 100.0]
    assert m == "melodist_h4_v1" and d.select(table.column_names).equals(table)
    assert 0 < d["rhmin_pct"][0].as_py() <= d["rhmax_pct"][0].as_py() <= 100
    assert prepare_daily(daily(vp_pa=700.0), "Daymet")[1] == "daily_vp_v1"
    assert prepare_daily(daily(rhmin_pct=32.0, rhmax_pct=83.0), "gridMET")[2] == []
    with pytest.raises(ValueError):
        prepare_daily(daily(rhmin_pct=None, rhmax_pct=83.0), "gridMET")
    with pytest.raises(ValueError):
        prepare_daily(daily(vpdmin=2.0, vpdmax=1.0), "PRISM", deficit_unit="Pa")


def test_utc_padding():
    times = [
        datetime(2020, 2, 29, tzinfo=timezone.utc) + timedelta(hours=i)
        for i in range(32)
    ]
    air = pa.table({"timestamp_utc": times, "t2m_k": [275.0] * 32})
    d = prepare_hourly(daily(), air, -480)
    assert len(d) == 24 and d["timestamp_utc"][0].as_py() == times[8]
    with pytest.raises(ValueError):
        prepare_hourly(daily(), air.slice(0, 31), -480)
    with pytest.raises(ValueError):
        prepare_hourly(
            daily(), pa.concat_tables([air.slice(0, 12), air.slice(13)]), -480
        )
