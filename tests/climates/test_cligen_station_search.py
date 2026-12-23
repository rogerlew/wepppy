from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from wepppy.climates.cligen import CligenStationsManager
from wepppy.climates.cligen import cligen as _cligen_module

pytestmark = pytest.mark.unit


class _FakeStation:
    def __init__(
        self,
        station_id: str,
        *,
        latitude: float,
        longitude: float,
        elevation: float,
        monthly_ppts: np.ndarray,
    ) -> None:
        self.id = station_id
        self.latitude = latitude
        self.longitude = longitude
        self.elevation = elevation
        self._monthly_ppts = monthly_ppts
        self.distance = None
        self.lat_distance = None
        self.rank = None

    def get_station(self) -> SimpleNamespace:
        return SimpleNamespace(monthly_ppts=self._monthly_ppts, tmaxs=np.ones(12), tmins=np.ones(12))

    def calculate_distance(self, location: tuple[float, float]) -> None:
        self.distance = abs(self.longitude - location[0]) + abs(self.latitude - location[1])

    def calculate_lat_distance(self, latitude: float) -> None:
        self.lat_distance = abs(self.latitude - latitude)


def test_get_stations_heuristic_search_survives_query_elevation_failures(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = CligenStationsManager.__new__(CligenStationsManager)
    stations = [
        _FakeStation(
            "STA-1",
            latitude=43.60,
            longitude=-116.20,
            elevation=1200.0,
            monthly_ppts=np.ones(12, dtype=float),
        ),
        _FakeStation(
            "STA-2",
            latitude=43.62,
            longitude=-116.18,
            elevation=1300.0,
            monthly_ppts=np.full(12, 2.0, dtype=float),
        ),
    ]

    monkeypatch.setattr(manager, "get_closest_stations", lambda _location, pool: stations[:pool])

    def _raise_elevation_timeout(*_args, **_kwargs):
        raise RuntimeError('Elevation service returned HTTP 504: {"message":"timeout"}')

    monkeypatch.setattr(_cligen_module, "elevationquery", _raise_elevation_timeout)
    monkeypatch.setattr(
        _cligen_module,
        "get_prism_monthly_ppt",
        lambda *_args, **_kwargs: np.zeros(12, dtype=float),
    )

    ranked = manager.get_stations_heuristic_search((-116.2, 43.6), pool=2)

    assert [station.id for station in ranked] == ["STA-1", "STA-2"]
    assert ranked[0].rank is not None
    assert ranked[1].rank is not None
    assert ranked[0].distance is not None
    assert ranked[1].distance is not None


@pytest.mark.parametrize("missing", [None, np.nan])
def test_station_elevation_fallback_is_already_metric(monkeypatch, missing):
    station = SimpleNamespace(elevation=missing, longitude=-118.28, latitude=46.1)
    monkeypatch.setattr(_cligen_module, "elevationquery", lambda *_: 362.7)
    assert CligenStationsManager._resolve_station_elevation(station) == pytest.approx(362.7)


def test_mill_creek_ranking_and_generated_station_header(monkeypatch, tmp_path):
    # Fixed wepp1 observations for the watershed centroid, 2026-12-18.
    centroid = (-118.01588463980694, 45.99546393872519)
    monthly_inches = np.array([
        5.75975144, 5.05013025, 5.34902365, 4.46816579, 3.71854306, 2.52070069,
        0.57651208, 0.69668755, 1.26260514, 3.82248681, 5.76331458, 5.92933646,
    ])

    def query(*location):
        assert location == centroid
        return 977.493469238

    monkeypatch.setattr(_cligen_module, "elevationquery", query)
    monkeypatch.setattr(_cligen_module, "get_prism_monthly_ppt", lambda *a, **kw: monthly_inches)
    manager = CligenStationsManager(version="2015")
    assert manager.get_closest_station(centroid).id == "wa458928"
    ranked = manager.get_stations_heuristic_search(centroid)
    assert [(s.id, s.rank) for s in ranked[:2]] == [("wa452030", 7), ("wa458928", 11)]
    dayton = ranked[0]
    assert dayton.as_dict()["elevation"] == 1750
    assert manager._resolve_station_elevation(dayton) == pytest.approx(533.4)
    _cligen_module.Cligen(dayton, wd=str(tmp_path)).run_multiple_year(1, randseed=42)
    header = (tmp_path / "wepp.cli").read_text().splitlines()
    assert "DAYTON 2 SE WA" in header[2]
    assert header[4].split()[2] == "533"
    assert "-iwa452030.par" in header[4]


@pytest.mark.parametrize(("region", "provider"), [("eu", "eobs"), ("au", "agdc")])
def test_regional_station_rank_uses_metric_dem(monkeypatch, region, provider):
    manager = CligenStationsManager.__new__(CligenStationsManager)
    manager.stations = [
        _FakeStation("LOW", latitude=45, longitude=0, elevation=1000, monthly_ppts=np.ones(12)),
        _FakeStation("HIGH", latitude=46, longitude=1, elevation=3000, monthly_ppts=np.ones(12)),
    ]
    for field in ("ppt", "tmax", "tmin"):
        monkeypatch.setattr(_cligen_module, f"get_{provider}_monthly_{field}",
                            lambda *args, **kwargs: np.ones(12))
    monkeypatch.setattr(manager, "get_closest_stations_by_lat", lambda *_: manager.stations)
    search = getattr(manager, f"get_stations_{region}_heuristic_search")
    # All other factors favor LOW. Its one penalty is elevation (305 vs 914 m).
    ranked = search((0, 45), elev=900, pool=2)
    assert ranked[0].id == "LOW"
    assert ranked[0].rank == 1


@pytest.mark.parametrize("version,point", [
    ("2015", (-118.01588463980694, 45.99546393872519)),
    ("legacy", (-116.2, 43.6)),
    ("ghcn", (179.97, -32.0)),
    ("au", (148.0, -37.0)),
    ("tenerife", (-16.55, 28.2)),
    ("chile", (-72.1, -36.4)),
])
def test_nearest_catalog_subset_preserves_full_sort_and_mutation_isolation(version, point):
    expected = CligenStationsManager(version).get_closest_stations(point, 10)
    first = CligenStationsManager(version, nearest=(point, 10))
    assert len(first.stations) == len(expected)
    first.stations[0].rank = 999
    second = CligenStationsManager(version, nearest=(point, 10))
    actual = second.get_closest_stations(point, 10)
    assert [vars(row) for row in actual] == [vars(row) for row in expected]


def test_nearest_rows_preserve_catalog_ties_and_detect_replacement(tmp_path, monkeypatch):
    import sqlite3
    source, root = _cligen_module._resolve_station_catalog("2015")
    target = tmp_path / "test.db"
    point = (0.0, 0.0)
    monkeypatch.setattr(_cligen_module, "_resolve_station_catalog", lambda _: (str(target), root))
    for direction in ["ASC", "DESC"]:
        with sqlite3.connect(tmp_path / "next.db") as db:
            db.execute("ATTACH DATABASE ? AS source", (source,))
            db.execute(f"CREATE TABLE stations AS SELECT * FROM source.stations ORDER BY rowid {direction} LIMIT 4")
            db.execute("UPDATE stations SET longitude=1,latitude=1")
            db.execute("CREATE TABLE states AS SELECT * FROM source.states")
        (tmp_path / "next.db").replace(target)
        expected = CligenStationsManager().get_closest_stations(point, 2)
        selected = CligenStationsManager(nearest=(point, 2)).get_closest_stations(point, 2)
        assert [station.id for station in selected] == [station.id for station in expected]


def test_missing_nearest_catalog_keeps_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(_cligen_module, "_resolve_station_catalog",
                        lambda _: (str(tmp_path / "missing.db"), str(tmp_path)))
    manager = CligenStationsManager(nearest=((-116.2, 43.6), 10))
    assert [station.id for station in manager.stations] == ["neverland_"]
