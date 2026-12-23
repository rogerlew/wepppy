"""Manual Forest benchmark. Invoke with wctl run-pytest on this file and -s.

Use -k 'not live' for the deterministic cases only. The live case sends
the public Mill Creek test centroid to metquery. Project DEM values are
synthetic, set to the measured USGS value to hold ranking inputs constant.
"""
import hashlib
import statistics
from time import perf_counter
from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from flask import Flask

from tests.nodb.lock_contention_utils import ensure_climate_stub
from wepppy.climates.cligen import cligen
from wepppy.nodb.core.climate import Climate, ClimateStationMode
from wepppy.weppcloud.routes.nodb_api import climate_bp

POINT = (-118.01588463980694, 45.99546393872519)
PPT = np.array([
    5.75975144, 5.05013025, 5.34902365, 4.46816579, 3.71854306, 2.52070069,
    0.57651208, 0.69668755, 1.26260514, 3.82248681, 5.76331458, 5.92933646,
])


@pytest.mark.parametrize("case", ["closest", "live", "live_project_1", "live_project_2", "live_project_3", "recorded", "fallback"])
def test_station_timings(case, tmp_path, monkeypatch):
    ensure_climate_stub(str(tmp_path))
    climate = Climate.getInstance(str(tmp_path))
    with climate.locked():
        climate._cligen_db = "2015_stations.db"
        climate._climatestation_mode = ClimateStationMode.Heuristic
        climate._climatestation = "wa452030"
        climate._closest_stations = None
        climate._heuristic_stations = None
    watershed = SimpleNamespace(require_centroid=lambda: POINT)
    dem = tmp_path / "dem.tif"
    if case not in ("closest", "fallback"):
        with rasterio.open(dem, "w", driver="GTiff", width=32, height=32, count=1,
                           crs="EPSG:4326", transform=from_origin(-118.03, 46.01, 0.001, 0.001),
                           dtype="float64") as ds:
            ds.write(np.full((32, 32), 977.493469238), 1)
    ron = SimpleNamespace(_locales=("us",), mods=[], dem_fn=str(dem))
    monkeypatch.setattr(Climate, "watershed_instance", property(lambda _: watershed))
    monkeypatch.setattr(Climate, "ron_instance", property(lambda _: ron))
    monkeypatch.setattr(climate_bp, "get_wd", lambda _: str(tmp_path))
    calls = []

    def timed(name, function):
        def sample(*args, **kwargs):
            start = perf_counter()
            try:
                result = function(*args, **kwargs)
            except RuntimeError:
                calls.append((name, "failed", round((perf_counter() - start) * 1000, 3)))
                raise
            calls.append((name, "ok", round((perf_counter() - start) * 1000, 3)))
            return result
        return sample

    def elevation(*_):
        pytest.fail("Unexpected USGS query with valid DEM")


    precipitation = cligen.get_prism_monthly_ppt
    if case in ("recorded", "fallback"):
        elevation = lambda *_: 977.493469238
        precipitation = lambda *a, **kw: PPT
    monkeypatch.setattr(cligen, "elevationquery", timed("elevation", elevation))
    monkeypatch.setattr(cligen, "get_prism_monthly_ppt", timed("prism", precipitation))
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(climate_bp.climate_bp)
    method = "closest" if case == "closest" else "heuristic"
    elapsed = []
    with app.test_client() as client:
        for index in range(13):
            calls.clear()
            start = perf_counter()
            response = client.get(f"/runs/test-run/main/view/{method}_stations/")
            ms = round((perf_counter() - start) * 1000, 3)
            digest = hashlib.sha256(response.data).hexdigest()[:12]
            print("SAMPLE", case, index, ms, digest, calls, flush=True)
            assert response.status_code == 200
            assert response.data.count(b"<option") == 10
            assert b'wa452030" selected' in response.data
            if not case.startswith("live"):
                assert digest == ("8546f08568cd" if case == "closest" else "06a9fc050378")
            elapsed.append(ms)
            if index:
                assert not calls
            elif case.startswith("live"):
                assert [entry[:2] for entry in calls] == [("prism", "ok")]
    print("RESULT", case, "first", elapsed[0], "repeat median", statistics.median(elapsed[1:]))
