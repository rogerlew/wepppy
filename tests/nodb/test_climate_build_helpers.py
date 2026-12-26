from __future__ import annotations

import contextlib
import logging
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

import wepppy.climates.daymet.daymet_singlelocation_client as daymet_client
import wepppy.nodb.core.climate_build_helpers as helper_module

pytestmark = pytest.mark.unit


def test_daymet_interpolation_rejects_internal_primary_variable_hole(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dates = pd.date_range("2026-07-23", periods=3)
    columns = {
        "prcp(mm/day)": [1.0, float("nan"), 2.0],
        "tmax(degc)": [20.0, 21.0, 22.0],
        "tmin(degc)": [10.0, 11.0, 12.0],
    }
    raw_data = {
        name: pd.Series(values, dtype=float).to_numpy().reshape(1, 1, len(dates))
        for name, values in columns.items()
    }
    monkeypatch.setattr(
        daymet_client,
        "interpolate_geospatial",
        lambda _easting, _northing, _eastings, _northings, values, _method, a_min=None: values[0, 0, :],
    )

    with pytest.raises(ValueError, match="prcp\\(mm/day\\).*internal missing-data hole"):
        daymet_client.interpolate_daily_timeseries_for_location(
            "p1",
            {"easting": 1.0, "northing": 2.0},
            dates,
            pd.Series([1.0]).to_numpy(),
            pd.Series([2.0]).to_numpy(),
            raw_data,
            {name: {"method": "nearest"} for name in columns},
            str(tmp_path),
            2026,
            2026,
        )


class _WatershedStub:
    centroid = (-120.5, 45.5)

    def __init__(self) -> None:
        self._coords = {
            "1": (-120.4, 45.4),
            "2": (-120.3, 45.3),
        }

    def centroid_hillslope_iter(self):
        return iter((topaz_id, coord) for topaz_id, coord in self._coords.items())

    def hillslope_centroid_lnglat(self, topaz_id: str):
        return self._coords[topaz_id]


class _ClimateStub:
    def __init__(self, tmp_path: Path) -> None:
        self.wd = str(tmp_path)
        self.cli_dir = str(tmp_path)
        self.cli_path = str(tmp_path / "base.cli")
        self.logger = logging.getLogger(f"tests.nodb.climate_helpers.{tmp_path.name}")
        self.ron_instance = SimpleNamespace(map=SimpleNamespace(extent=(0, 0, 1, 1), cellsize=1.0))
        self.wmesque_version = "v1"
        self.wmesque_endpoint = "endpoint"
        self.watershed_instance = _WatershedStub()
        self.observed_start_year = 2001
        self.observed_end_year = 2002
        self._observed_start_year = 2001
        self._observed_end_year = 2002
        self.daymet_last_available_year = 2100
        self.climate_daily_temp_ds = "none"
        self.climatestation = "station-x"
        self.cligen_db = "legacy"
        self._input_years = 0
        self._cligen_seed = None
        self._cligen_seed_override = None
        self.adjust_mx_pt5 = False
        self.silent_pass_observed_quality_guard = False
        self.use_gridmet_wind_when_applicable = False
        self.monthlies = None
        self.par_fn = None
        self.cli_fn = None
        self.sub_par_fns = None
        self.sub_cli_fns = None
        self.climate_spatialmode = 0  # ClimateSpatialMode.Single
        self.attrs_seen: list[object] = []
        self.dump_called = False
        self.year_bounds_calls = 0
        self.quality_guard_bypass_published: list[bool] = []
        self.refresh_calls = 0

    @property
    def cligen_seed(self) -> int | None:
        return self._cligen_seed_override

    @contextlib.contextmanager
    def locked(self):
        yield

    @contextlib.contextmanager
    def timed(self, _label: str):
        yield

    def set_attrs(self, attrs):
        self.attrs_seen.append(attrs)

    def _require_observed_year_bounds_for_build(self) -> tuple[int, int]:
        self.year_bounds_calls += 1
        return int(self.observed_start_year), int(self.observed_end_year)

    def dump(self) -> None:
        self.dump_called = True

    def _publish_quality_guard_bypass_warning_if_needed(self, *args, **kwargs) -> None:
        if "quality_guard_bypassed" in kwargs:
            self.quality_guard_bypass_published.append(bool(kwargs["quality_guard_bypassed"]))
            return
        if args:
            self.quality_guard_bypass_published.append(bool(args[0]))
            return
        self.quality_guard_bypass_published.append(False)

    def _refresh_multiple_build_state(self):
        self.refresh_calls += 1
        return self


class _MonthliesClimateFile:
    def __init__(self, _path: str) -> None:
        self.input_years = 2
        self.cli_fn = "template.cli"
        self.breakpoint = False

    def calc_monthlies(self) -> list[float]:
        return [1.0] * 12


class _ObservedDaymetCligenStub:
    def __init__(self, cli_dir: Path) -> None:
        self.cli_dir = cli_dir

    def run_observed(
        self,
        _prn_fn: str,
        *,
        cli_fn: str,
        adjust_mx_pt5: bool,
        silently_pass_quality_guard: bool,
        randseed: int | None = None,
    ) -> bool:
        _ = (adjust_mx_pt5, silently_pass_quality_guard, randseed)
        (self.cli_dir / cli_fn).write_text(
            "\n".join(
                [
                    "5.32300",
                    "   1   0   0",
                    "  Station:  DRIGGS ID                                      CLIGEN VER. 5.32300 -r:    0 -I: 2",
                    " Latitude Longitude Elevation (m) Obs. Years   Beginning year  Years simulated Command Line:",
                    "    43.73  -111.12        1859          40        1990             1          -itest.par -Ows.prn -owepp.cli",
                    " Observed monthly ave max temperature (C)",
                    "  -1.8   0.7   5.1  11.1  16.4  21.8  26.8  25.9  21.0  13.4   4.6  -1.2",
                    " Observed monthly ave min temperature (C)",
                    " -13.5 -11.8  -7.1  -2.9   1.2   5.0   8.4   7.3   3.0  -2.1  -7.5 -12.5",
                    " Observed monthly ave solar radiation (Langleys/day)",
                    " 129.0 207.0 330.0 440.0 540.0 602.0 630.0 530.0 404.0 267.0 149.0 103.0",
                    " Observed monthly ave precipitation (mm)",
                    "  28.5  18.9  26.5  33.1  47.8  32.0  26.8  25.5  24.3  30.6  27.4  32.2",
                    " da mo year  prcp  dur   tp     ip  tmax  tmin  rad  w-vl w-dir  tdew",
                    "             (mm)  (h)               (C)   (C) (l/d) (m/s)(Deg)   (C)",
                    " 17  2 1990   0.0   0.0  0.0    0.0   0.0  -6.0  300  2.0   180  -7.0",
                    " 18  2 1990   0.0   0.0  0.0    0.0   1.0  -5.0  100  2.0   180  -6.0",
                    "",
                ]
            )
        )
        return False


class _FullYearObservedCligenStub:
    def __init__(self, cli_dir: Path, year: int) -> None:
        self.cli_dir = cli_dir
        self.year = year

    def run_observed(
        self,
        _prn_fn: str,
        *,
        cli_fn: str,
        adjust_mx_pt5: bool,
        silently_pass_quality_guard: bool,
        randseed: int | None = None,
    ) -> bool:
        _ = (adjust_mx_pt5, silently_pass_quality_guard, randseed)
        lines = [
            "5.32300",
            "   1   0   0",
            "  Station:  TEST ID                                        CLIGEN VER. 5.32300 -r:    0 -I: 2",
            " Latitude Longitude Elevation (m) Obs. Years   Beginning year  Years simulated Command Line:",
            f"    43.73  -111.12        1859          40        {self.year}             1          -itest.par -Ows.prn -owepp.cli",
            " Observed monthly ave max temperature (C)",
            "  -1.8   0.7   5.1  11.1  16.4  21.8  26.8  25.9  21.0  13.4   4.6  -1.2",
            " Observed monthly ave min temperature (C)",
            " -13.5 -11.8  -7.1  -2.9   1.2   5.0   8.4   7.3   3.0  -2.1  -7.5 -12.5",
            " Observed monthly ave solar radiation (Langleys/day)",
            " 129.0 207.0 330.0 440.0 540.0 602.0 630.0 530.0 404.0 267.0 149.0 103.0",
            " Observed monthly ave precipitation (mm)",
            "  28.5  18.9  26.5  33.1  47.8  32.0  26.8  25.5  24.3  30.6  27.4  32.2",
            " da mo year  prcp  dur   tp     ip  tmax  tmin  rad  w-vl w-dir  tdew",
            "             (mm)  (h)               (C)   (C) (l/d) (m/s)(Deg)   (C)",
        ]
        current = date(self.year, 1, 1)
        while current.year == self.year:
            lines.append(
                f"{current.day:3d}{current.month:3d}{current.year:5d}"
                "   0.0   0.0  0.0    0.0  10.0   0.0  200  3.0   180   1.0"
            )
            current += timedelta(days=1)
        lines.append("")
        (self.cli_dir / cli_fn).write_text("\n".join(lines), encoding="ascii")
        return False


class _RecordingOverlayClimate:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[object], list[object]]] = []

    def replace_var(self, colname, dates, values) -> None:
        self.calls.append((colname, list(dates), list(values)))


class _FutureStub:
    def __init__(self, *, value=None, exc: Exception | None = None, done: bool = True) -> None:
        self._value = value
        self._exc = exc
        self._done = done
        self.cancel_called = False

    def result(self):
        if self._exc is not None:
            raise self._exc
        return self._value

    def done(self) -> bool:
        return self._done

    def cancel(self) -> None:
        self.cancel_called = True
        self._done = True


def test_baseline_sunmap_daily_potential_matches_wbval03_failure_bound() -> None:
    bound = helper_module._baseline_sunmap_horizontal_daily_potential_ly(49, 43.73)
    assert bound == pytest.approx(453.068716, rel=1.0e-6)


def test_replace_finite_observed_prefix_preserves_generated_future_suffix() -> None:
    climate = _RecordingOverlayClimate()
    dates = pd.to_datetime(["2026-07-23", "2026-07-24", "2026-07-25"])

    helper_module._replace_finite_observed_prefix(
        climate,
        "tdew",
        dates,
        [16.0, float("nan"), float("nan")],
    )

    assert climate.calls == [("tdew", [dates[0]], [16.0])]


def test_replace_finite_observed_prefix_rejects_internal_hole() -> None:
    climate = _RecordingOverlayClimate()
    dates = pd.to_datetime(["2026-07-23", "2026-07-24", "2026-07-25"])

    with pytest.raises(
        ValueError,
        match=r"tdew contains an internal missing-data hole.*2026-07-24",
    ):
        helper_module._replace_finite_observed_prefix(
            climate,
            "tdew",
            dates,
            [16.0, float("nan"), 17.0],
        )

    assert climate.calls == []


def test_replace_finite_observed_prefix_retains_all_generated_values_when_unavailable() -> None:
    climate = _RecordingOverlayClimate()
    dates = pd.to_datetime(["2026-07-24", "2026-07-25"])

    helper_module._replace_finite_observed_prefix(
        climate,
        "w-vl",
        dates,
        [float("nan"), float("nan")],
    )

    assert climate.calls == []


def test_replace_finite_observed_prefix_rejects_infinite_value() -> None:
    climate = _RecordingOverlayClimate()
    dates = pd.to_datetime(["2026-07-23"])

    with pytest.raises(ValueError, match=r"tdew contains a non-finite value.*2026-07-23"):
        helper_module._replace_finite_observed_prefix(
            climate,
            "tdew",
            dates,
            [float("inf")],
        )

    assert climate.calls == []


def test_daymet_radiation_normalization_clamps_over_toa_rows_and_writes_provenance(
    tmp_path: Path,
) -> None:
    df = pd.DataFrame(
        {
            "srad(l/day)": [300.0, 486.0],
        },
        index=pd.to_datetime(["1990-02-17", "1990-02-18"]),
    )

    result = helper_module._normalize_daymet_radiation_to_toa_bound(
        df,
        latitude_deg=43.73,
        cli_dir=str(tmp_path),
        artifact_label="wepp.cli",
    )

    assert result.affected_count == 1
    assert result.artifact_path == str(tmp_path / "daymet_radiation_toa_normalization_wepp_cli.csv")
    assert result.normalized_values.iloc[0] == pytest.approx(300.0)
    assert result.normalized_values.iloc[1] == pytest.approx(453.0)
    assert df["srad(l/day)"].iloc[1] == pytest.approx(453.0)
    assert df["srad_source(l/day)"].iloc[1] == pytest.approx(486.0)
    assert df["srad_toa_bound(l/day)"].iloc[1] == pytest.approx(453.068716, rel=1.0e-6)
    assert df["srad_toa_publication_bound(l/day)"].iloc[1] == pytest.approx(453.0)
    assert bool(df["srad_toa_normalized"].iloc[1]) is True
    assert df["srad_toa_normalization_reason"].iloc[1] == "daymet_over_toa"

    provenance = pd.read_csv(result.artifact_path)
    assert list(provenance["date"]) == ["1990-02-18"]
    assert provenance["original_srad_l_day"].iloc[0] == pytest.approx(486.0)
    assert provenance["toa_bound_l_day"].iloc[0] == pytest.approx(453.068716, rel=1.0e-6)
    assert provenance["toa_publication_bound_l_day"].iloc[0] == pytest.approx(453.0)
    assert provenance["normalized_srad_l_day"].iloc[0] == pytest.approx(453.0)


def test_daymet_radiation_normalization_accounts_for_cli_integer_publication(
    tmp_path: Path,
) -> None:
    df = pd.DataFrame(
        {
            "srad(l/day)": [458.7],
        },
        index=pd.to_datetime(["1990-02-19"]),
    )

    result = helper_module._normalize_daymet_radiation_to_toa_bound(
        df,
        latitude_deg=43.73,
        cli_dir=str(tmp_path),
        artifact_label="wepp.cli",
    )

    assert result.affected_count == 1
    assert df["srad_source(l/day)"].iloc[0] == pytest.approx(458.7)
    assert df["srad_toa_bound(l/day)"].iloc[0] == pytest.approx(458.706289, rel=1.0e-6)
    assert df["srad_toa_publication_bound(l/day)"].iloc[0] == pytest.approx(458.0)
    assert df["srad(l/day)"].iloc[0] == pytest.approx(458.0)
    assert df["srad_toa_normalization_reason"].iloc[0] == "daymet_toa_publication_rounding"


def test_daymet_radiation_normalization_is_idempotent_with_preserved_source(
    tmp_path: Path,
) -> None:
    df = pd.DataFrame(
        {
            "srad(l/day)": [453.068716],
            "srad_source(l/day)": [486.0],
        },
        index=pd.to_datetime(["1990-02-18"]),
    )

    result = helper_module._normalize_daymet_radiation_to_toa_bound(
        df,
        latitude_deg=43.73,
        cli_dir=str(tmp_path),
        artifact_label="wepp.cli",
    )

    assert result.affected_count == 1
    assert df["srad_source(l/day)"].iloc[0] == pytest.approx(486.0)
    assert df["srad(l/day)"].iloc[0] == pytest.approx(453.0)
    assert df["srad_toa_normalization_reason"].iloc[0] == "daymet_over_toa"

    provenance = pd.read_csv(result.artifact_path)
    assert provenance["source_column"].iloc[0] == "srad_source(l/day)"
    assert provenance["original_srad_l_day"].iloc[0] == pytest.approx(486.0)


def test_build_observed_daymet_normalizes_over_toa_source_before_cli_publication(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    df = pd.DataFrame(
        {
            "prcp(mm/day)": [15.24, 2.54],
            "tmax(degc)": [0.0, 1.0],
            "tmin(degc)": [-6.0, -5.0],
            "srad(l/day)": [300.0, 486.0],
            "tdew(degc)": [-7.0, -6.0],
        },
        index=pd.to_datetime(["1990-02-17", "1990-02-18"]),
    )

    import wepppy.climates.daymet as daymet_module

    monkeypatch.setattr(
        daymet_module,
        "retrieve_historical_timeseries",
        lambda *_args, **_kwargs: df,
    )

    original = df.copy(deep=True)
    helper_module.build_observed_daymet(
        _ObservedDaymetCligenStub(tmp_path),
        -111.12,
        43.73,
        1990,
        1990,
        str(tmp_path),
        "ws.prn",
        "wepp.cli",
        gridmet_wind=False,
    )

    cli = helper_module.ClimateFile(str(tmp_path / "wepp.cli")).as_dataframe()
    assert cli.loc[cli["da"] == 17, "rad"].iloc[0] == pytest.approx(300.0)
    assert cli.loc[cli["da"] == 18, "rad"].iloc[0] == pytest.approx(453.0)

    exported = pd.read_parquet(tmp_path / "daymet_1990-1990.parquet")
    pd.testing.assert_frame_equal(exported, original)
    pd.testing.assert_frame_equal(df[original.columns[:3]], original[original.columns[:3]])
    prn = pd.read_csv(tmp_path / "ws.prn", sep=r"\s+", header=None)
    assert prn.iloc[:2, 3].tolist() == [60, 10]
    assert prn.iloc[:2, 4].tolist() == [32, 34]
    provenance = pd.read_csv(tmp_path / "daymet_radiation_toa_normalization_wepp.csv")
    assert len(provenance) == 1
    assert (tmp_path / "daymet_radiation_toa_normalization_wepp.csv").exists()


@pytest.mark.parametrize("legacy", [False, True])
def test_build_observed_daymet_interpolated_preserves_source_and_normalizes_cli(
    tmp_path: Path, legacy: bool,
) -> None:
    df = pd.DataFrame(
        {
            "srad(l/day)": [300.0, 486.0],
            "tdew(degc)": [-7.0, -6.0],
        },
        index=pd.to_datetime(["1990-02-17", "1990-02-18"]),
    )
    if legacy:
        df["srad_source(l/day)"] = df["srad(l/day)"]
        df["srad(l/day)"] = [300.0, 453.0]
    source_path = tmp_path / "daymet_observed_p1_1990-1990.parquet"
    df.to_parquet(source_path)
    source_bytes = source_path.read_bytes()

    topaz_id, bypassed = helper_module.build_observed_daymet_interpolated(
        _ObservedDaymetCligenStub(tmp_path),
        "p1",
        -111.12,
        43.73,
        1990,
        1990,
        str(tmp_path),
        "wepp.cli",
        "ws.prn",
    )

    assert topaz_id == "p1"
    assert bypassed is False
    cli = helper_module.ClimateFile(str(tmp_path / "wepp.cli")).as_dataframe()
    assert cli.loc[cli["da"] == 17, "rad"].iloc[0] == pytest.approx(300.0)
    assert cli.loc[cli["da"] == 18, "rad"].iloc[0] == pytest.approx(453.0)

    exported = pd.read_parquet(source_path)
    pd.testing.assert_frame_equal(exported, df)
    assert source_path.read_bytes() == source_bytes
    assert (tmp_path / "daymet_radiation_toa_normalization_p1.csv").exists()


def test_daymet_interpolated_failed_cli_write_preserves_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "daymet_observed_p1_1990-1990.parquet"
    pd.DataFrame(
        {"srad(l/day)": [300.0, 486.0], "tdew(degc)": [-7.0, -6.0]},
        index=pd.to_datetime(["1990-02-17", "1990-02-18"]),
    ).to_parquet(source)
    before = source.read_bytes()

    def fail_write(*_args, **_kwargs):
        raise OSError("injected CLI publication failure")

    monkeypatch.setattr(helper_module.ClimateFile, "write", fail_write)
    with pytest.raises(OSError, match="injected CLI publication failure"):
        helper_module.build_observed_daymet_interpolated(
            _ObservedDaymetCligenStub(tmp_path), "p1", -111.12, 43.73,
            1990, 1990, str(tmp_path), "wepp.cli", "ws.prn",
        )
    assert source.read_bytes() == before
    assert (tmp_path / "daymet_radiation_toa_normalization_p1.csv").exists()


@pytest.mark.parametrize(("year", "expected_days"), [(1990, 365), (1992, 366)])
def test_build_observed_gridmet_interpolated_retains_full_generated_suffix(
    tmp_path: Path,
    year: int,
    expected_days: int,
) -> None:
    dates = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    observed_prefix = [10.0, 11.0]
    missing_suffix = [float("nan")] * (len(dates) - len(observed_prefix))
    tdew_suffix = [float("nan")] * (len(dates) - 3)
    wind_speed_suffix = [float("nan")] * (len(dates) - 4)
    wind_direction_suffix = [float("nan")] * (len(dates) - 5)
    df = pd.DataFrame(
        {
            "srad(l/day)": [300.0, 301.0, *missing_suffix],
            "tmmn(degc)": [5.0, 4.0, 3.0, *tdew_suffix],
            "tdew(degc)": [-2.0, 6.0, 7.0, *tdew_suffix],
            "vs(m/s)": [1.0, 2.0, 2.5, 2.75, *wind_speed_suffix],
            "th(DegreesClockwisefromnorth)": [
                90.0,
                91.0,
                92.0,
                93.0,
                94.0,
                *wind_direction_suffix,
            ],
        },
        index=dates,
    )
    source_path = tmp_path / f"gridmet_observed_p1_{year}-{year}.parquet"
    df.to_parquet(source_path)

    topaz_id, bypassed = helper_module.build_observed_gridmet_interpolated(
        _FullYearObservedCligenStub(tmp_path, year),
        "p1",
        -111.12,
        43.73,
        year,
        year,
        str(tmp_path),
        "wepp.cli",
        "ws.prn",
    )

    assert topaz_id == "p1"
    assert bypassed is False
    cli = helper_module.ClimateFile(str(tmp_path / "wepp.cli")).as_dataframe()
    assert len(cli) == expected_days
    assert cli.iloc[0]["tdew"] == pytest.approx(5.0)
    assert cli.iloc[1]["tdew"] == pytest.approx(6.0)
    assert cli.iloc[1]["rad"] == pytest.approx(301.0)
    assert cli.iloc[2]["tdew"] == pytest.approx(7.0)
    assert cli.iloc[2]["rad"] == pytest.approx(200.0)
    assert cli.iloc[3]["w-vl"] == pytest.approx(2.8)
    assert cli.iloc[4]["w-vl"] == pytest.approx(3.0)
    assert cli.iloc[4]["w-dir"] == pytest.approx(94.0)
    assert cli.iloc[5]["w-dir"] == pytest.approx(180.0)
    assert cli.iloc[-1]["tdew"] == pytest.approx(1.0)
    assert cli.iloc[-1]["rad"] == pytest.approx(200.0)
    assert cli.iloc[-1]["w-vl"] == pytest.approx(3.0)
    assert cli.iloc[-1]["w-dir"] == pytest.approx(180.0)


def test_build_observed_daymet_interpolated_uses_independent_variable_prefixes(
    tmp_path: Path,
) -> None:
    dates = pd.date_range("1990-01-01", "1990-12-31")

    def _prefix(values):
        return [*values, *([float("nan")] * (len(dates) - len(values)))]

    df = pd.DataFrame(
        {
            "srad(l/day)": _prefix([100.0, 101.0]),
            "tdew(degc)": _prefix([5.0, 6.0, 7.0]),
        },
        index=dates,
    )
    source_path = tmp_path / "daymet_observed_p1_1990-1990.parquet"
    df.to_parquet(source_path)

    helper_module.build_observed_daymet_interpolated(
        _FullYearObservedCligenStub(tmp_path, 1990),
        "p1",
        -111.12,
        43.73,
        1990,
        1990,
        str(tmp_path),
        "wepp.cli",
        "ws.prn",
        wind_vs=_prefix([1.0, 2.0, 2.5, 2.75]),
        wind_dir=_prefix([90.0, 91.0, 92.0, 93.0, 94.0]),
    )

    cli = helper_module.ClimateFile(str(tmp_path / "wepp.cli")).as_dataframe()
    assert len(cli) == 365
    assert cli.iloc[1]["rad"] == pytest.approx(101.0)
    assert cli.iloc[2]["rad"] == pytest.approx(200.0)
    assert cli.iloc[2]["tdew"] == pytest.approx(7.0)
    assert cli.iloc[3]["tdew"] == pytest.approx(1.0)
    assert cli.iloc[3]["w-vl"] == pytest.approx(2.8)
    assert cli.iloc[4]["w-vl"] == pytest.approx(3.0)
    assert cli.iloc[4]["w-dir"] == pytest.approx(94.0)
    assert cli.iloc[5]["w-dir"] == pytest.approx(180.0)


class _ExecutorStub:
    def __init__(self) -> None:
        self.shutdown_args = None

    def shutdown(self, *, wait: bool, cancel_futures: bool) -> None:
        self.shutdown_args = (wait, cancel_futures)


class _ObservedRunCligenStub:
    def __init__(self, *, raises: Exception | None = None, bypassed: bool = False) -> None:
        self.raises = raises
        self.bypassed = bypassed
        self.calls: list[tuple[str, str, bool, bool, int | None]] = []

    def run_observed(
        self,
        prn_fn: str,
        *,
        cli_fn: str,
        adjust_mx_pt5: bool,
        silently_pass_quality_guard: bool,
        randseed: int | None = None,
    ) -> bool:
        self.calls.append(
            (prn_fn, cli_fn, adjust_mx_pt5, silently_pass_quality_guard, randseed)
        )
        if self.raises is not None:
            raise self.raises
        return self.bypassed


def test_run_observed_with_quality_guard_handling_translates_failure_message() -> None:
    cligen = _ObservedRunCligenStub(
        raises=RuntimeError(
            "cligen run_observed quality guard tripped; markers=['failed sn sd test']"
        )
    )

    with pytest.raises(RuntimeError, match="CLIGEN failed to converge"):
        helper_module._run_observed_with_quality_guard_handling(
            cligen,
            "ws.prn",
            "wepp.cli",
            adjust_mx_pt5=False,
            silent_pass_observed_quality_guard=False,
        )


def test_run_observed_with_quality_guard_handling_passes_silent_flag_and_records_bypass() -> None:
    cligen = _ObservedRunCligenStub(bypassed=True)

    bypassed = helper_module._run_observed_with_quality_guard_handling(
        cligen,
        "ws.prn",
        "wepp.cli",
        adjust_mx_pt5=True,
        silent_pass_observed_quality_guard=True,
        randseed=24680,
    )

    assert bypassed is True
    assert cligen.calls == [("ws.prn", "wepp.cli", True, True, 24680)]
    assert getattr(cligen, "_last_observed_quality_guard_bypassed") is True


def test_cap_ncpu_limits_to_24() -> None:
    assert helper_module._cap_ncpu(8) == 8
    assert helper_module._cap_ncpu(24) == 24
    assert helper_module._cap_ncpu(32) == 24
    assert helper_module.NCPU <= 24


def test_run_depnexrad_build_sets_expected_single_mode_state(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    downloaded: list[tuple[str, str]] = []

    monkeypatch.setattr(helper_module, "download_file", lambda url, dst: downloaded.append((url, dst)))
    monkeypatch.setattr(helper_module, "_clip_cli_to_observed_years", lambda *_args, **_kwargs: _MonthliesClimateFile("x"))

    helper_module.run_depnexrad_build(climate, attrs={"k": "v"})

    assert climate.attrs_seen == [{"k": "v"}]
    assert climate.par_fn == ".par"
    assert climate.cli_fn is not None and climate.cli_fn.endswith(".cli")
    assert climate._input_years == 2
    assert climate.monthlies == [1.0] * 12
    assert climate.year_bounds_calls == 1
    assert len(downloaded) == 1


def test_run_depnexrad_build_assigns_multiple_mode_maps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    climate.climate_spatialmode = 1  # ClimateSpatialMode.Multiple

    monkeypatch.setattr(helper_module, "download_file", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(helper_module, "_clip_cli_to_observed_years", lambda *_args, **_kwargs: _MonthliesClimateFile("x"))
    monkeypatch.setattr(
        helper_module,
        "_build_depnexrad_hillslope_files",
        lambda *_args, **_kwargs: ({"1": ".par"}, {"1": "a.cli"}),
    )

    helper_module.run_depnexrad_build(climate)

    assert climate.year_bounds_calls == 1
    assert climate.sub_par_fns == {"1": ".par"}
    assert climate.sub_cli_fns == {"1": "a.cli"}


def test_run_depnexrad_build_rejects_invalid_observed_year_bounds_before_download(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    climate.observed_start_year = ""
    downloads: list[tuple[str, str]] = []

    monkeypatch.setattr(helper_module, "download_file", lambda url, dst: downloads.append((url, dst)))

    with pytest.raises(ValueError):
        helper_module.run_depnexrad_build(climate)

    assert climate.year_bounds_calls == 1
    assert downloads == []


def test_run_prism_revision_updates_catalog_and_sub_maps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    from wepppy.nodb.core.climate import ClimateMode
    climate.climate_mode = ClimateMode.PRISM
    catalog_updates: list[tuple[str, str]] = []

    monkeypatch.setattr(helper_module, "_retrieve_prism_revision_tiles", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(helper_module, "_collect_prism_revision_monthlies", lambda *_args, **_kwargs: ([1.0] * 12, [2.0] * 12, [3.0] * 12))
    monkeypatch.setattr(helper_module, "ClimateFile", _MonthliesClimateFile)
    monkeypatch.setattr(
        helper_module,
        "_submit_prism_revision_futures",
        lambda *_args, **_kwargs: ({}, {"1": ".par"}, {"1": "a.cli"}),
    )
    monkeypatch.setattr(helper_module, "_wait_for_prism_revision_futures", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(helper_module, "request_catalog_refresh", lambda wd, area: catalog_updates.append((wd, area)))

    helper_module.run_prism_revision(climate)

    assert climate.sub_par_fns == {"1": ".par"}
    assert climate.sub_cli_fns == {"1": "a.cli"}
    assert catalog_updates == [(climate.wd, "climate")]


def test_run_mod_build_sets_seed_and_single_outputs(tmp_path: Path) -> None:
    climate = _ClimateStub(tmp_path)
    calls: list[dict[str, object]] = []

    def _mod_function(**kwargs):
        calls.append(kwargs)
        return {"ppts": [1.0, 2.0, 3.0]}

    helper_module.run_mod_build(climate, _mod_function, attrs={"mode": "mod"})

    assert climate.attrs_seen == [{"mode": "mod"}]
    assert climate.dump_called is True
    assert climate._cligen_seed is not None
    assert climate.par_fn == "station-x.par"
    assert climate.cli_fn == "station-x.cli"
    assert climate.monthlies == {"ppts": [1.0, 2.0, 3.0]}
    assert calls[0]["randseed"] is None


def test_run_mod_build_forwards_explicit_seed_instead_of_runtime_seed(
    tmp_path: Path,
) -> None:
    climate = _ClimateStub(tmp_path)
    climate._cligen_seed = 13579
    climate._cligen_seed_override = 24680
    calls: list[dict[str, object]] = []

    def _mod_function(**kwargs):
        calls.append(kwargs)
        return {"ppts": [1.0]}

    helper_module.run_mod_build(climate, _mod_function)

    assert calls[0]["randseed"] == 24680
    assert climate._cligen_seed == 13579


def test_run_mod_build_assigns_multiple_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    climate._cligen_seed = 99
    climate._cligen_seed_override = 24680
    climate.climate_spatialmode = 1  # ClimateSpatialMode.Multiple
    captured_seeds: list[int | None] = []

    def _mod_function(**_kwargs):
        return {"ppts": [1.0]}

    def _fake_multiple(*args, **_kwargs):
        captured_seeds.append(args[-1])
        return {"1": "x.par"}, {"1": "x.cli"}

    monkeypatch.setattr(helper_module, "_build_mod_multiple_climates", _fake_multiple)

    helper_module.run_mod_build(climate, _mod_function)

    assert climate.sub_par_fns == {"1": "x.par"}
    assert climate.sub_cli_fns == {"1": "x.cli"}
    assert captured_seeds == [24680]


def test_wait_for_prism_revision_futures_cancels_all_on_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    bad = _FutureStub(exc=RuntimeError("boom"))
    pending = _FutureStub(value="ok")
    future_map = {bad: "1", pending: "2"}

    monkeypatch.setattr(helper_module, "wait", lambda *_args, **_kwargs: ({bad}, {pending}))

    with pytest.raises(RuntimeError, match="boom"):
        helper_module._wait_for_prism_revision_futures(climate, future_map)

    assert bad.cancel_called is True
    assert pending.cancel_called is True


def test_wait_for_mod_build_futures_cancels_pending_on_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    bad = _FutureStub(exc=RuntimeError("worker fail"))
    pending = _FutureStub(value={"ppts": [1.0]})
    futures = {bad: "1", pending: "2"}

    monkeypatch.setattr(helper_module, "wait", lambda *_args, **_kwargs: ({bad}, {pending}))

    with pytest.raises(RuntimeError, match="worker fail"):
        helper_module._wait_for_mod_build_futures(climate, futures)

    assert pending.cancel_called is True


def test_wait_for_daymet_futures_cancels_and_shutdowns_on_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    bad = _FutureStub(exc=RuntimeError("daymet fail"), done=True)
    pending = _FutureStub(value="ok", done=False)
    executor = _ExecutorStub()

    monkeypatch.setattr(helper_module, "wait", lambda *_args, **_kwargs: ({bad}, {pending}))

    with pytest.raises(RuntimeError, match="daymet fail"):
        helper_module._wait_for_daymet_futures(climate, [bad, pending], executor)

    assert pending.cancel_called is True
    assert executor.shutdown_args == (False, True)


def test_wait_for_daymet_futures_tracks_quality_guard_bypass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)
    done1 = _FutureStub(value=("1", False), done=True)
    done2 = _FutureStub(value=("ws", True), done=True)

    def _fake_wait(pending, *_args, **_kwargs):
        return set(pending), set()

    monkeypatch.setattr(helper_module, "wait", _fake_wait)

    bypassed = helper_module._wait_for_daymet_futures(climate, [done1, done2], _ExecutorStub())
    assert bypassed is True


@pytest.mark.parametrize("gridmet_wind", [False, True])
def test_run_observed_daymet_multiple_build_sets_final_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    gridmet_wind: bool,
) -> None:
    climate = _ClimateStub(tmp_path)
    climate.use_gridmet_wind_when_applicable = gridmet_wind
    monkeypatch.setenv("GRIDMET_REDIS_ADMISSION_ENABLED", "malformed")

    captured_executor_workers: list[int] = []
    events: list[str] = []

    class _ProcessPoolExecutorStub:
        def __init__(self, max_workers: int):
            captured_executor_workers.append(max_workers)
            events.append("executor")

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class _StagedCligen:
        def stage_station_parameter_file(self) -> None:
            events.append("stage")

    monkeypatch.setattr(
        helper_module,
        "_prepare_daymet_multiple_context",
        lambda *_args, **_kwargs: (
            climate.watershed_instance,
            -120.5,
            45.5,
            climate.cli_dir,
            2001,
            2002,
            "ws.par",
            _StagedCligen(),
        ),
    )
    monkeypatch.setattr(helper_module, "_build_daymet_hillslope_locations", lambda *_args, **_kwargs: {"ws": {}})
    admission_config = helper_module.GridMetAdmissionConfig() if gridmet_wind else None
    resolutions = []
    forwarded = []

    def _resolve_admission():
        resolutions.append(True)
        return admission_config

    def _interpolate(*_args, admission=None):
        forwarded.append(admission)

    def _wind(*_args, admission=None):
        forwarded.append(admission)
        return "wind_vs", "wind_dir"

    if gridmet_wind:
        monkeypatch.setattr(helper_module.GridMetAdmissionConfig, "from_env", staticmethod(_resolve_admission))
    monkeypatch.setattr(helper_module, "_interpolate_daymet_hillslope_series", _interpolate)
    monkeypatch.setattr(helper_module, "_resolve_daymet_wind", _wind)
    monkeypatch.setattr(helper_module, "_resolve_daymet_worker_count", lambda: 7)
    monkeypatch.setattr(helper_module, "ProcessPoolExecutor", _ProcessPoolExecutorStub)
    monkeypatch.setattr(
        helper_module,
        "_submit_daymet_futures",
        lambda *_args, **_kwargs: ([], {"1": "a.prn"}, {"1": "a.cli"}, "wepp.cli"),
    )
    monkeypatch.setattr(helper_module, "_wait_for_daymet_futures", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(helper_module, "ClimateFile", _MonthliesClimateFile)

    bypassed = helper_module.run_observed_daymet_multiple_build(climate, attrs={"mode": "daymet"})

    assert resolutions == ([True] if gridmet_wind else [])
    assert forwarded == [admission_config, admission_config]
    assert captured_executor_workers == [7]
    assert events == ["stage", "executor"]
    assert bypassed is True
    assert climate.attrs_seen == [{"mode": "daymet"}]
    assert climate.monthlies == [1.0] * 12
    assert climate.cli_fn == "wepp.cli"
    assert climate.par_fn == "ws.par"
    assert climate.sub_par_fns == {"1": "a.prn"}
    assert climate.sub_cli_fns == {"1": "a.cli"}
    assert climate.quality_guard_bypass_published == [True]
    assert climate.refresh_calls == 1


def test_run_observed_daymet_multiple_build_collection_failure_does_not_finalize(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    climate = _ClimateStub(tmp_path)

    monkeypatch.setattr(
        helper_module,
        "_prepare_daymet_multiple_context",
        lambda *_args, **_kwargs: (
            climate.watershed_instance,
            -120.5,
            45.5,
            climate.cli_dir,
            2001,
            2002,
            "ws.par",
            object(),
        ),
    )
    monkeypatch.setattr(helper_module, "_build_daymet_hillslope_locations", lambda *_args: {"ws": {}})

    def _fail_collection(*_args, **_kwargs):
        raise RuntimeError("collection failed")

    monkeypatch.setattr(helper_module, "_interpolate_daymet_hillslope_series", _fail_collection)

    with pytest.raises(RuntimeError, match="collection failed"):
        helper_module.run_observed_daymet_multiple_build(climate)

    assert climate.monthlies is None
    assert climate.cli_fn is None
    assert climate.par_fn is None
    assert climate.sub_par_fns is None
    assert climate.sub_cli_fns is None
    assert climate.quality_guard_bypass_published == []


@pytest.mark.parametrize("source", ["gridmet", "prism", "daymet", "monthlies", "depnexrad", "snotel"])
def test_gridmet_orchestration_resolves_and_forwards_admission_once(
    source: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each NoDb acquisition boundary supplies its resolved policy explicitly."""
    import wepppy.climates.daymet as daymet_module

    config = helper_module.GridMetAdmissionConfig()
    resolutions = []
    forwarded = []

    def resolve():
        resolutions.append(True)
        return config

    class ReachedClient(Exception):
        pass

    def client(*_args, admission=None, **_kwargs):
        forwarded.append(admission)
        raise ReachedClient

    monkeypatch.setattr(helper_module.GridMetAdmissionConfig, "from_env", staticmethod(resolve))
    monkeypatch.setattr(helper_module, "gridmet_retrieve_historical_timeseries", client)
    monkeypatch.setattr(helper_module, "gridmet_retrieve_historical_precip", client)
    monkeypatch.setattr(helper_module, "prism_retrieve_historical_timeseries", client)
    monkeypatch.setattr(daymet_module, "retrieve_historical_timeseries", client)
    args = (None, -116.0, 46.0, 2001, 2001, str(tmp_path), "p.prn", "p.cli")

    with pytest.raises(ReachedClient):
        if source == "monthlies":
            helper_module.get_gridmet_p_annual_monthlies(-116.0, 46.0, 2001, 2001)
        elif source == "depnexrad":
            helper_module._apply_depnexrad_daily_temp_overrides(
                SimpleNamespace(climate_daily_temp_ds="gridmet"), None,
                str(tmp_path), "p.cli", -116.0, 46.0, 2001, 2001,
            )
        elif source == "snotel":
            data = pd.DataFrame({
                "Date": pd.to_datetime(["2001-01-01"]),
                "Precipitation Increment (in)": [1.0],
                "Air Temperature Maximum (degF)": [40.0],
                "Air Temperature Minimum (degF)": [30.0],
            })
            monkeypatch.setattr(helper_module.pd, "read_csv", lambda *_args, **_kwargs: data)
            monkeypatch.setattr(helper_module, "df_to_prn", lambda *_args, **_kwargs: None)
            monkeypatch.setattr(helper_module, "_run_observed_with_quality_guard_handling", lambda *_args, **_kwargs: None)
            monkeypatch.setattr(helper_module, "ClimateFile", lambda *_args: None)
            helper_module.build_observed_snotel(
                None, -116.0, 46.0, "station", 2001, 2001, str(tmp_path), "p.prn", "p.cli"
            )
        else:
            getattr(helper_module, f"build_observed_{source}")(*args)

    assert resolutions == [True]
    assert forwarded == [config]


def test_daymet_wind_forwards_operation_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = helper_module.GridMetAdmissionConfig()
    climate = _ClimateStub(tmp_path)
    received = []

    def wind(*_args, admission=None):
        received.append(admission)
        return {"vs(m/s)": "velocity", "th(DegreesClockwisefromnorth)": "direction"}

    monkeypatch.setattr(helper_module, "gridmet_retrieve_historical_wind", wind)
    assert helper_module._resolve_daymet_wind(
        climate, -116.0, 46.0, 2001, 2001, True, admission=config
    ) == ("velocity", "direction")
    assert received == [config]


def test_gridmet_supplements_keep_original_celsius_floor(tmp_path, monkeypatch):
    dates = pd.date_range("1990-01-01", periods=3)
    frame = pd.DataFrame({
        "tmmn(degc)": 3.7, "tmmx(degc)": 12., "tdew(degc)": [-1., 3.7, 5.],
        "srad(l/day)": 200., "vs(m/s)": 3., "th(DegreesClockwisefromnorth)": 180.,
    }, index=dates)
    monkeypatch.setattr(helper_module, "gridmet_retrieve_historical_timeseries", lambda *a, **k: frame)
    station = pd.DataFrame({"Date": dates, "Precipitation Increment (in)": 0.,
                            "Air Temperature Maximum (degF)": 55., "Air Temperature Minimum (degF)": 32.})
    supplied = []
    replace = helper_module.ClimateFile.replace_var

    def record(self, name, dates, values):
        if name == "tdew":
            supplied.extend(values)
        return replace(self, name, dates, values)

    with monkeypatch.context() as patch:
        patch.setattr(helper_module.ClimateFile, "replace_var", record)
        patch.setattr(pd, "read_csv", lambda *a, **k: station)
        helper_module.build_observed_snotel(_FullYearObservedCligenStub(tmp_path, 1990),
                                            0, 0, "test", 1990, 1990, str(tmp_path), "ws.prn", "wepp.cli")
    cli = helper_module.ClimateFile(str(tmp_path / "wepp.cli"))
    assert supplied == [3.7, 3.7, 5.]
    # SNOTEL passes a CSV RangeIndex. Preserve the existing unmatched dates.
    assert cli.as_dataframe().tdew.iloc[:3].tolist() == [1., 1., 1.]
    frame["tmmn(degc)"] = 4.0
    frame.loc[dates[0], "tmmx(degc)"] = 2.0
    cli, _ = helper_module._apply_depnexrad_daily_temp_overrides(
        SimpleNamespace(climate_daily_temp_ds="gridmet"), cli, str(tmp_path), "wepp.cli", 0, 0, 1990, 1990
    )
    assert cli.as_dataframe().tdew.iloc[:3].tolist() == [4., 4., 5.]
    assert cli.as_dataframe().tmax.iloc[:3].tolist() == [3., 12., 12.]
    assert cli.as_dataframe().tmin.iloc[:3].tolist() == [3., 4., 4.]
    assert frame.loc[dates[0], "tmmn(degc)"] == 4.


def test_multiple_climate_file_maps_use_persisted_ids_before_reload(tmp_path, monkeypatch):
    """Keep integer IDs for worker calls, but publish file maps keyed like Climate.sub_summary."""
    from concurrent.futures import ThreadPoolExecutor

    from wepppy.nodb.core import climate_gridmet_multiple_build_service as gridmet

    climate = _ClimateStub(tmp_path)
    watershed = climate.watershed_instance
    watershed._coords = {143: (-115.59, 44.78)}
    directory = str(tmp_path)
    (tmp_path / "-115.59x44.78.cli").touch()
    dep = helper_module._build_depnexrad_hillslope_files(climate, watershed, directory, 2001, 2002)

    def generate(*args, **kwargs):
        return args[1] if args else None

    with ThreadPoolExecutor(max_workers=1) as executor:
        _, mod_par, mod_cli = helper_module._submit_mod_build_futures(
            climate, executor, generate, watershed, "station", 2, directory, None,
        )
        monkeypatch.setattr(helper_module, "build_observed_daymet_interpolated", generate)
        futures, day_par, day_cli, _ = helper_module._submit_daymet_futures(
            climate, executor, watershed, None, *watershed.centroid, 2001, 2002, directory, None, None,
        )
        assert [future.result() for future in futures] == [143, "ws"]

    monkeypatch.setattr(gridmet, "ProcessPoolExecutor", ThreadPoolExecutor)
    grid_par, grid_cli, _, _ = gridmet.ClimateGridmetMultipleBuildService()._build_interpolated_cli_files(
        climate=climate, watershed=watershed, cligen=None, ws_lng=-120.5, ws_lat=45.5,
        start_year=2001, end_year=2002, cli_dir=directory,
        build_observed_gridmet_interpolated_fn=generate, ncpu=1,
    )
    for parameters, files in (dep, (mod_par, mod_cli), (day_par, day_cli), (grid_par, grid_cli)):
        assert parameters.keys() == files.keys() == {"143"}
