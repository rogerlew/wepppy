# CLIGEN Climate Builders
> CLIGEN wrappers, station catalogs, and service clients that turn PRISM/Daymet (and global analogs) into runnable WEPP climate inputs.
> **See also:** `docs/prompt_templates/module_documentation_workflow.prompt.md` for the documentation + typing workflow that governs this module.

## Overview
- `wepppy/climates/cligen` bundles everything WEPPcloud needs to select an appropriate CLIGEN station, rewrite its `.par` file with localized statistics, and run the legacy CLIGEN executables to emit `.cli`, `.prn`, and storm files.
- The package ships the 2015 CONUS catalog plus optional Australian (`au_*`), Chilean, Tenerife, and GHCN-backed station sets. Heavy assets (SQLite DBs, `.par` bundles, CLIGEN binaries) live next to the Python entry points so Git LFS keeps them versioned.
- Higher-level controllers call into this package to (a) pick the “best” station for a lat/lon, (b) align precipitation/temperature distributions with PRISM, EOBS, AGDC, or Daymet, (c) generate multi-year or observed runs, and (d) provide APIs for downstream services (gridMET/MACA, wildfire support, outreach tooling).

## US 2015 station locations

The December 2026 US 2015 location review uses NOAA GHCN-Daily
station metadata (3.35-upd-2026122318). The catalog and parameter files
store elevation in whole feet and coordinates in hundredths of a degree.
The [79-station audit](https://github.com/rogerlew/cligen-rs/blob/54bb239/docs/work-packages/20261225-us-2015-elevations/artifacts/offset-review.csv)
changed 68 elevations and 65 coordinate pairs. The inventory point can
differ from earlier gauge locations. Search rankings and generated
solar radiation can change even though monthly parameters are unchanged.

## Layout At A Glance
| Path | Role |
| --- | --- |
| `wepppy/climates/cligen/__init__.py` | Re-exports the public API from `cligen.py`, plus helpers (`_stations_dir`, `_bin_dir`, `par_row_formatter`, `make_clinp`). |
| `wepppy/climates/cligen/cligen.py` | Core implementation: station metadata readers, localization math, CLIGEN runner, `.cli/.par/.prn` helpers, heuristics for station search, and `par_mod`. |
| `wepppy/climates/cligen/_scripts/stations_sqlitedb_builder.py` | Offline utility that scans `.par` files and rebuilds the generic SQLite catalogs (`stations.db`, `2015_stations.db`, `au_stations.db`, etc.). |
| `wepppy/climates/cligen/_scripts/build_tenerife_station_db.py` | Offline utility that rebuilds the dedicated Tenerife SQLite catalog from `tenerife_stations.csv` plus `tenerife_par_files/`. |
| `wepppy/climates/cligen/stations/__init__.py` | Empty marker so packaged `stations/` data can be imported and located with `pkg_resources`. |
| `wepppy/climates/cligen/tests/conftest.py` | Forces the special `collection_error` helper in `geojson_export_test.py` to be collected even though it is not prefixed with `test_`. |
| `wepppy/climates/cligen/tests/geojson_export_test.py` | Exercises `CligenStationsManager.export_to_geojson`, guarding against missing LFS assets. |
| `wepppy/climates/cligen/tests/future_climate_builder.py` | Script-like regression for building future climates from downscaled NMME RCP8.5 time series. |
| `wepppy/climates/cligen/tests/gridmet_maca_climate_builder.py` | MACA/gridMET ingestion workflow (netCDF retrieval, DataFrame → `.prn`, CLIGEN invocation) with optional runtime dependency on the standalone `cligen` package. |
| `wepppy/climates/cligen/tests/prism_point_builder.py` | Convenience utility that localizes a station to a 3×3 PRISM grid around an input point. |
| `wepppy/climates/cligen/single_storm.py` | Direct CLI builder for the single-storm workflow (used by `Climate` NoDb controller). |

## Core APIs (cligen.py)
- **Station / StationMeta**
  - `Station` parses a `.par` file into numpy arrays (`ppts`, `pwws`, `pwds`, `tmaxs`, `tmins`) and exposes `localize()` to rewrite monthly means using PRISM/Daymet/EOBS/AGDC surfaces.
  - `StationMeta` holds catalog metadata (state, description, `tp5/tp6` thunderstorm params, annual precip) and can emit dictionaries (optionally embedding monthlies) or build ad‑hoc GHCN-based observed climates via `build_ghcn_daily_climate`.
- **CligenStationsManager**
  - Pass `nearest=(point, count)` for a distance-based shortlist. The manager caches immutable rows by catalog revision and exact query, then creates fresh station objects. Omit this keyword for catalog-wide and regional queries. Direct US searches use PRISM and treat height as unavailable unless given an observation with a local elevation in meters. The [Climate service](../../../docs/ui-docs/contracts/climate-station-ranking-contract.md#server-side-search) owns project DEM sampling, reuse and selection.
  - Loads the requested SQLite catalog (`2015`, `legacy`, `au`, `ghcn`, `chile`, `tenerife`) and exposes distance-first searches (`get_closest_station(s)`), heuristic searches that combine distance, elevation, and climatology, plus specialized heuristics for Europe (`get_stations_eu_heuristic_search`) and Australia (`get_stations_au_heuristic_search`).
  - `StationMeta.elevation` and the SQLite catalogs retain PAR feet. US, EU and Australian rankings convert to meters once before comparing with the centroid. Terrain rasters and generated CLI headers are already metric. [ADR-0189](../../../docs/adrs/ADR-0189-local-station-terrain.md) covers missing heights. See [ADR-0182](../../../docs/adrs/ADR-0182-cligen-station-elevation.md).
  - Resolves the SQLite file and matching PAR root per manager instance. Concurrent managers for Legacy, 2015, and GHCN therefore cannot mix metadata rows with another catalog's files.
  - `export_to_geojson`/`to_geojson` serialize the currently loaded stations, falling back to a temp dir when the requested destination is unwritable; the geojson test covers this path.
  - When an LFS asset is unavailable the manager falls back to `tests/neverland_.par` so developers still have something to interact with.
- **ClimateFile & Prn helpers**
  - `ClimateFile` opens a CLIGEN `.cli`, standardizes headers, reports metadata (`lat`, `lng`, `elevation`), and offers utilities such as `clip`, `transform_precip`, `replace_var`, `make_storm_file`, `as_dataframe`, and `calc_monthlies`.
  - `ClimateFile.replace_var` is a strict mutation path: if any replacement value is `NaN`/missing (`np.nan`, `pd.NA`, or `"nan"`-like strings), it now raises `ValueError` before touching any rows. This prevents writing literal `nan` tokens into `.cli` files and guarantees all-or-nothing updates.
  - `Prn` wraps the fixed-width `.prn` format, replaces IQR outliers, and re-emits sanitized precipitation/temperature series. `df_to_prn()` converts a pandas DataFrame into a `.prn`, padding to the end of the year when needed.
  - `wepp_peak_intensities_from_hyetograph()` builds WEPP's 5-minute double-exponential hyetograph and applies sliding windows for peak intensities (10/15/30/60-min). `cli2pat()` remains as a legacy alias; `_make_clinp()` emits the CLIGEN input files consumed by the binaries.
- **Cligen runner**
  - `Cligen` ties everything together. Given a `StationMeta` and working directory it copies or localizes the `.par`, feeds CLIGEN 4.3/5.2/5.3/5.3.2 binaries (bundled under `bin/`), enforces timeouts (`_run_cligen_posix`), and produces `.cli` files for multi-year or observed runs.
  - `Cligen.stage_station_parameter_file()` atomically finalizes the shared run-local `.par`. Multiple-interpolated orchestrators call it before starting CLIGEN workers so slow shared storage cannot expose a partial copy.
  - `Cligen.run_observed()` can optionally rescale `MX .5 P` using monthly means inferred from the `.prn` (see the `adjust_mx_pt5` section below). When enabled, it writes a dedicated adjusted `.par` and uses that file for the CLIGEN run.
  - `Cligen.run_observed()` also supports `silently_pass_quality_guard=True` for callers that need to keep generated `.cli` output even when the CLIGEN log contains known quality-failure markers.
  - `Cligen.run_multiple_year()` and `Cligen.run_observed()` accept an optional `randseed` from `0` through `99999`. When omitted, the runner does not add a `-r` argument and preserves CLIGEN's existing default behavior. The executed command is recorded in the CLIGEN log for reproducibility.
  - `par_mod()` is the high-level localization workflow: pull monthly means from PRISM/EOBS/AGDC, recompute wet-day probabilities (optionally Daymet-driven), optionally scale `MX .5 P` by the monthly precipitation ratio, rewrite the `.par`, and run CLIGEN in-place. It returns the simulated monthlies for quick QA.
- **NullStation utility**
  - Provides a sentinel `StationMeta` when no catalog entry exists so calling code can still render UI elements without null checks.

## Storm Generation Internals: wi(12) / MX .5 P
CLIGEN uses the `MX .5 P` line (aka `wi(12)` in `cligen.f`) to drive storm durations and peak intensities.

- **Read + conversion (sta_parms)**: `wi(i)` is read from the `.par` as max 0.5‑hr intensity (in/hr). It is halved (`wi(i) = 0.5 * wi(i)`) to convert to a 30‑minute depth (in).
- **Monthly processing (r5monb)**: run once per simulation. `wi(mo)` is smoothed by month and converted to a dimensionless ratio:  
  `wi(mo) = mean_max_30min_depth / mean_rain_per_wet_day`  
  The normalized `wi(mo)` replaces the original values and is used as the alpha input.
- **Per wet day (alphb)**: computes `r1` (alpha_0.5), the fraction of daily depth in the max 30‑min interval, using the monthly `wi(mo)` plus a gamma deviate. The upper bound depends on depth:  
  - If depth < 1 in, upper bound = 1.0  
  - If depth >= 1 in, upper bound = `1 - exp(-tmax/ei)` with `tmax = 125/25.4` in and `ei = r(ida)`
- **Continuous/stochastic runs (iopt 5/6)**: each wet day uses the single random variable `r1` from `alphb` to derive duration + peak intensity.
- **Storm duration + peak intensity (day_gen, iopt >= 4)**:
  - `dur = 3.99 / (-2 * ln(1 - r1))` (capped at 24 h)
  - `r5p = -2 * xr * ln(1 - r1)` where `xr = r(ida) * 25.4` mm
  - `r5p` is capped by `tymax(itype)`
  - `xmav = r5p / (xr / dur)` and forced >= 1.01 (WEPP output uses `xmav`)
  - `tpr` (time-to-peak) is drawn from the station CDF (`timepk`)
- **Observed mode (iopt = 6)**: daily precip is read from the observed file; if missing (`9999`), it is generated. Either way, if `r(ida) > 0`, `alphb` is still called and uses `wi(mo)` to derive duration/peak intensity. Observed data does **not** bypass `wi`; it only supplies (or triggers generation of) the daily depth.
- **Key routines**: `sta_parms`, `r5monb`, `alphb`, `day_gen` in `cligen.f`.

## Adjust MX .5 P (adjust_mx_pt5)
This optional adjustment rescales `MX .5 P` to better match localized/observed monthly precipitation without changing the daily precipitation totals.

**User-facing behavior**
- Advanced Climate option: **Adjust MX .5 P Values** (`climate.adjust_mx_pt5`).
- Enabled: `MX .5 P` is scaled by monthly precipitation ratios, clamped to [0.5, 2.0]. Months with negligible precip (< 0.05 in) are left unchanged.
- Disabled (default): original station `MX .5 P` is used.

**Developer guidance**
- `par_mod()` (`wepppy/climates/cligen/cligen.py`) applies the scaling when building localized PRISM/EOBS/AGDC climates. It uses the ratio of localized monthly totals to station monthly totals and rewrites the `.par` in-place.
- `Cligen.run_observed()` computes monthly means from the `.prn` and writes a **new** adjusted `.par` named `{station}_mxpt5_{cli_stem}.par` in the working directory. The original `.par` is left untouched; the adjusted copy is passed to CLIGEN.
- When `silently_pass_quality_guard=False` (default), `run_observed()` deletes the generated `.cli` and raises `RuntimeError` if known convergence-quality markers are detected in `cligen_*.log`. Setting `silently_pass_quality_guard=True` keeps the `.cli` and logs a warning instead.
- The adjustment only affects the `MX .5 P` line. It does **not** recompute `MEAN P` because observed runs derive daily precipitation directly from the `.prn`; keeping the original means avoids unintended metadata churn. If you want `MEAN P` aligned for reporting, update line 3 in the `.par` as a follow-on step.

## Single-Storm Builder (`single_storm.py`)
- Replaces the legacy REST hop by invoking the bundled CLIGEN binaries directly.
- `build_single_storm_cli()` writes `.par/.cli` files into a caller-provided directory, returning a `SingleStormResult` (paths + computed monthlies).
- `build_single_storm_cli()` accepts the same optional `randseed` range and records the executed command in its CLIGEN log.
- Input validation mirrors the legacy REST helper: storm dates accept `MM-DD-YYYY`, `MM/DD/YYYY`, or space-delimited tokens; peak intensity must be between 0–100%.

```python
from pathlib import Path
from wepppy.climates.cligen.single_storm import build_single_storm_cli

result = build_single_storm_cli(
    par=106152,
    storm_date="6-10-2014",
    design_storm_amount_inches=6.3,
    duration_of_storm_in_hours=4.0,
    time_to_peak_intensity_pct=40.0,
    max_intensity_inches_per_hour=3.0,
    output_dir=str(Path("/tmp/wepp_runs") / "cli"),
    filename_prefix="design_storm",
    version="2015",
)
print(result.cli_path)  # /tmp/wepp_runs/cli/design_storm.cli
print(result.monthlies)  # Calculated from the generated CLI (may be None on failure)
```

## Persistent Assets & Builder Script
- `2015_stations.db` + `2015_par_files/` (default), `au_*`, `ghcn_*`, `chile*`, `tenerife_*`, and `stations/` (legacy) ship with the repo. Pull them via Git LFS before running tests (`git lfs pull wepppy/climates/cligen/*`).
- CLIGEN binaries (`bin/cligen43`, `bin/cligen52`, `bin/cligen53`, `bin/cligen532`) are Linux ELF executables; ensure they remain executable (`chmod +x`) after cloning.
- `_scripts/stations_sqlitedb_builder.py` rebuilds the generic SQLite metadata when `.par` inventories change:
  1. Place all `.par` files in a directory (nested folders acceptable).
  2. Prepare the wildcard → state name mapping (examples: `chile_state_code_wildcards`, `ghcn_state_code_wildcards` in the script).
  3. Run `python wepppy/climates/cligen/_scripts/stations_sqlitedb_builder.py` from the repo root after editing `build_db(...)` at the bottom with your config. The script parses each `.par` using `Station`, computes annual precipitation, and writes both `stations` and `states` tables before chmodding the DB to `0755`.
- `_scripts/build_tenerife_station_db.py` is the Tenerife-specific refresh path. Run `python wepppy/climates/cligen/_scripts/build_tenerife_station_db.py` from the repo root to rebuild `tenerife_stations.db` and repopulate `tenerife_par_files/` from `/workdir/tenerife-2026/climate/`.
- `stations/__init__.py` is intentionally empty; its presence lets packaging tools treat `stations/` as a module so callers can locate the bundled assets via `importlib.resources`.

## Example Workflows
1. **Generate a localized multi-year CLI**
   ```python
   from pathlib import Path
   from wepppy.climates.cligen import CligenStationsManager, Cligen

   wd = Path("/tmp/wepp_run")
   wd.mkdir(exist_ok=True)

   manager = CligenStationsManager(version=2015)
   station = manager.get_closest_station((-117.0, 46.4))

   runner = Cligen(station=station, wd=str(wd), cliver="5.3.2")
   runner.run_multiple_year(
       years=30,
       cli_fname="wepp.cli",
       localization=(-117.0, 46.4),
       randseed=24680,
   )
   ```

2. **Convert daily observations into a `.prn` and run an observed simulation**
   ```python
   import pandas as pd
   from wepppy.climates.cligen import df_to_prn, Cligen

   df = pd.read_csv("daymet_extract.csv")  # must contain precipitation, Tmax, Tmin columns
   df_to_prn(df, prn_fn="observed.prn", p_key="PRCP (mm)", tmax_key="TMAX (C)", tmin_key="TMIN (C)")

   runner = Cligen(station=station, wd=str(wd))
   runner.run_observed(
       prn_fn="observed.prn",
       cli_fn="observed.cli",
       randseed=24680,
   )
   ```

3. **Export the station catalog to GeoJSON (used by tests/geojson_export_test.py)**
   ```python
   from wepppy.climates.cligen import CligenStationsManager

   manager = CligenStationsManager(bbox=[-124, 49, -110, 40])
   manager.export_to_geojson("stations.geojson")
   ```

4. **Build a PRISM-surrounding parameter set (tests/prism_point_builder.py)**
   ```python
   from wepppy.climates.cligen.tests.prism_point_builder import prism_surrounding
   prism_surrounding("1_Steuben-Co-NY", lng=-77.33, lat=42.33)
   ```

## Tests & Developer Utilities
- `tests/geojson_export_test.py` is the only pytest-native test today. Run it via `wctl run-pytest tests/climates/cligen/test_geojson_export.py` (Git LFS assets must be present).
- `tests/conftest.py` hooks `_pytest` so the helper named `collection_error` executes even though it is not `test_*`. Do not rename unless you update the hook.
- `tests/future_climate_builder.py`, `tests/gridmet_maca_climate_builder.py`, and `tests/prism_point_builder.py` behave like integration notebooks. They demonstrate end-to-end flows (MACA downloads, RCP 8.5 projections, PRISM perturbations) but are too expensive for CI. Run them manually when adjusting the workflows they describe.
- `gridmet_maca_climate_builder` guards its imports: if the optional `cligen` PyPI package or `pandas` is not installed it raises a `ModuleNotFoundError` with a user-friendly message. Respect this pattern when adding new dependencies.
- For stub validation, target `wepppy.climates.cligen` when running `wctl run-stubtest` because `__init__.py` re-exports `cligen.py`.

## Troubleshooting & Tips
- **Git LFS assets missing?** `_db` reads fail fast, but the geojson test and station manager will fall back to `tests/neverland_.par`. Fetch the real data (`git lfs pull wepppy/climates/cligen`) when you need accurate station metadata.
- **Binaries on macOS/Windows?** The shipped CLIGEN executables are Linux-only. Use Docker (`wctl run ...`) or copy the appropriate binaries into `bin/` before running `Cligen`.
- **Timeout diagnostics.** `_run_cligen_posix` records stdout/stderr tails when CLIGEN hangs; check `cligen_*.log` in the working directory plus the captured `_tail()` output in raised exceptions.
- **Partial observed years.** CLIGEN generates days whose observed PRN fields use the `9999` sentinel. Multiple-interpolated builders retain those generated future values and overlay each radiation, dewpoint, or wind series only through its finite observed prefix. Missing internal dates remain errors.
- **Localization safeguards.** `par_mod` clamps wet days between 0.1 and `days_in_month - 0.25` and bounds adjustments to [50%, 200%] of the source values to keep CLIGEN stable. When extending localization logic, honor the same constraints.
- **NaN handling in revision paths.** `ClimateFile.replace_var` fails fast on missing values and does not partially rewrite the file. Sanitize revision inputs (`tdew`, `rad`, wind fields, etc.) before calling it.
- **Station heuristics.** `get_stations_heuristic_search`, `get_stations_eu_heuristic_search`, and `get_stations_au_heuristic_search` weight latitude distance, elevation, precipitation, and temperature with `[1, 1, 3, 1.5, 1.5]`. If you tweak these weights, update both the U.S. and EU/AU variants so downstream expectations stay aligned.

## Next Steps When Extending The Module
1. Mirror every public change in a `.pyi` (see `docs/prompt_templates/module_documentation_workflow.prompt.md`).
2. Rebuild or validate the station catalog with `_scripts/stations_sqlitedb_builder.py` whenever `.par` sources or metadata change.
3. Run `wctl run-pytest tests/climates/cligen -k geojson_export` and `wctl run-stubtest wepppy.climates.cligen` before sending a PR.
4. Document new workflows here—README coverage is required for new services, controllers, or heavy assets.
