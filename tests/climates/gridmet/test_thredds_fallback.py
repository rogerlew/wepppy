"""Exercise the point acquisition boundary with real packed NetCDF3 bytes."""

from datetime import date
from urllib.parse import parse_qs, urlsplit

import netCDF4
import pytest

from wepppy.climates.gridmet import acquisition, gridmet_singlelocation_client as point, thredds
from wepppy.climates.gridmet.admission import GridMetAdmissionUnavailable


@pytest.fixture
def subset(tmp_path):
    def build(*, units="m/s", days=(0, 1), fill=False, packing=True):
        path = tmp_path / "point.nc"
        with netCDF4.Dataset(path, "w", format="NETCDF3_CLASSIC") as dataset:
            for name, coords in (("day", days), ("lat", [46.775, 46.733333]), ("lon", [-117.016667])):
                dataset.createDimension(name, len(coords))
                axis = dataset.createVariable(name, "f8", (name,))
                axis[:] = coords
            dataset["day"].units = "days since 2020-02-28"
            field = dataset.createVariable("daily_mean_wind_speed", "i2", ("day", "lat", "lon"),
                                           fill_value=32767)
            field.units = units
            field[:, :, 0] = [[80, 73], [50, 32767 if fill else 46]]
            if packing:
                field.scale_factor = 0.1
                field.add_offset = 1.0
        return path.read_bytes()
    return build


_PARAMS = dict(required_series=("vs(m/s)",), start_date=date(2020, 2, 28),
               end_date=date(2020, 2, 29), admission=None)


def test_retry_exhaustion_switches_to_thredds_and_decodes_nearest_cell(subset, monkeypatch):
    payload = subset()
    calls = []

    class Reply:
        headers = {}

        def __init__(self, status):
            self.status_code = status
            self.closed = False

        def iter_content(self, chunk_size):
            yield payload

        def close(self):
            self.closed = True

    def get(url, **kwargs):
        parts = urlsplit(url)
        status = 500 if parts.hostname == "primary.invalid" else 200
        if status == 200:
            assert parts.hostname == "thredds.northwestknowledge.net"
            params = parse_qs(parts.query)
            assert params["var"] == ["daily_mean_wind_speed"]
            assert params["time_end"] == ["2020-02-29T00:00:00Z"]
            assert kwargs["allow_redirects"] is False
        reply = Reply(status)
        calls.append(reply)
        return reply

    monkeypatch.setattr(acquisition.requests, "get", get)
    monkeypatch.setattr(acquisition.time, "sleep", lambda _: None)
    data = point._request_point("https://primary.invalid", -117, 46.73, **_PARAMS)
    assert data["yyyy-mm-dd"] == ["2020-02-28", "2020-02-29"]
    assert data["vs(m/s)"] == pytest.approx([8.3, 5.6])
    assert [r.status_code for r in calls] == [500, 500, 500, 200]
    assert all(r.closed for r in calls)


@pytest.mark.parametrize("kwargs", [{"units": "knots"}, {"days": (1, 1)}, {"fill": True}, {"packing": False}])
def test_rejects_invalid_subsets(subset, kwargs):
    with pytest.raises(acquisition.GridMetPayloadError):
        thredds._decode(subset(**kwargs), "daily_mean_wind_speed", "m/s", -117, 46.73,
                        ["2020-02-28", "2020-02-29"])


def test_rejects_wrong_cell_and_truncated_file(subset):
    payload = subset()
    for content, lon in [(payload, -110), (payload[:-10], -117)]:
        with pytest.raises(acquisition.GridMetPayloadError):
            thredds._decode(content, "daily_mean_wind_speed", "m/s", lon, 46.73,
                            ["2020-02-28", "2020-02-29"])


@pytest.mark.parametrize("error", [GridMetAdmissionUnavailable, acquisition.GridMetAcquisitionError])
def test_terminal_primary_errors_propagate_without_fallback(monkeypatch, error):
    def fail(*args, **kwargs):
        raise error("terminal failure")

    monkeypatch.setattr(point, "request_single_location_json", fail)
    monkeypatch.setattr(point, "request_thredds_point", lambda *a, **kw: pytest.fail("unexpected fallback"))
    with pytest.raises(error, match="terminal failure"):
        point.retrieve_historical_wind(-117, 46.73, 2020, 2020)


@pytest.mark.parametrize("lon,lat,end", [(float("nan"), 46, date(2020, 2, 29)),
                                        (-117, 91, date(2020, 2, 29)),
                                        (-117, 46, date(2020, 2, 27))])
def test_invalid_fallback_coordinates_and_range_fail_before_http(monkeypatch, lon, lat, end):
    monkeypatch.setattr(thredds, "request_point_payload", lambda *a, **kw: pytest.fail("unexpected HTTP"))
    with pytest.raises(acquisition.GridMetAcquisitionError, match="invalid THREDDS"):
        thredds.request_thredds_point(lon, lat, **{**_PARAMS, "end_date": end})
