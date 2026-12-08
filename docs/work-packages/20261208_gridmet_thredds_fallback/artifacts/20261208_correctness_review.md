# GridMET THREDDS fallback correctness review

Codex independent correctness reviewer, 2026-12-08 UTC. Reviewed the candidate on `feat/gridmet-thredds-fallback`, including the public point entry points, shared acquisition policy, NetCDF3 decoder, tests and generated climate artifacts. The [acquisition contract](../../../schemas/gridmet-redis-admission-contract.md#single-location-thredds-fallback) and [ADR-0172](../../../adrs/ADR-0172-gridmet-point-fallback.md) define the intended outcome.

## User outcome and failure-class coverage

The original job failed while obtaining supplemental wind for observed Daymet. The shared assumption was that all GridMET point requests could depend on the primary JSON API. The candidate wires the common fallback into precipitation monthlies, supplemental wind and full daily series. The latter two reach Daymet, PRISM and GridMET climate builds through their existing entry points. The spatial downloader already uses THREDDS. MACA requests a different product. Existing public interfaces still own the dataframe transformations, including conversion from kelvin and the calculation of dewpoint.

## Valid states and error policy

| Service or resource state | Expected outcome | Evidence |
| --- | --- | --- |
| Primary serves valid JSON | Return the primary data immediately | Public precipitation, wind and full-series tests in `test_download_clients.py` |
| Primary exhausts retryable failures and THREDDS has the requested data | Retrieve the requested fields, with the same inclusive calendar and units | Live full-year public entry point and independent annual file comparison below |
| Admission is disabled, enabled or lost | Use the passed configuration for each attempt. Stop on permit failure | Both providers use the existing `request_point_payload` permit boundary. Admission client regression suite and terminal-error tests |
| Primary gives terminal HTTP error | Surface the acquisition error immediately | Existing low-level HTTP tests and terminal-error dispatch regression |
| THREDDS has empty, truncated, incomplete or mislocated data | Reject the affected response, apply bounded retries and fail explicitly on exhaustion | Tests exercise duplicate dates, a truncated file, missing packing metadata, fill values, an invalid unit and a wrong cell |
| Several requested variables succeed before another fails | Discard the local partial result when the failing request raises | Assembly occurs in a local mapping. Callers receive a complete dataframe or an exception |
| Existing or newly created project | Same entry points, artifact names and formats | No persistence migration. Existing project data readers and writers are unchanged |

The fallback processes each variable sequentially, logs a provider switch and identifies the variable on subsequent acquisition failure. Requests retain redacted transport errors, connection limits and per-attempt deadlines. Admission failure, packed missing values and incomplete date coverage cannot silently become substitute weather observations.

## Generated artifact evidence

A live public full-series request at 46.73° N, 117° W for calendar year 2020 hit the primary HTTP 500 and recovered 366 daily rows with 12 output columns. I compared its dataframe against eight independent annual-file NetCDF subsets published under `/thredds/ncss/grid/MET/<code>/<code>_2020.nc`. I decoded the annual files with netCDF4, selected the nearest center from their coordinate axes, and compared every date. For temperature, I subtracted 273.15 to match the public dataframe. All 2,928 source observations agreed to floating-point precision.

| Quantity | Maximum absolute difference |
| --- | ---: |
| Precipitation (mm/day) | 1.78e-15 |
| Shortwave radiation (W/m²) | 2.85e-14 |
| Minimum and maximum temperature (°C) | 3.56e-15 |
| Wind speed (m/s) | 4.45e-16 |
| Wind direction (degrees) | 0 |
| Minimum and maximum relative humidity (%) | 1.43e-14 |

A real observed GridMET climate build wrote `gridmet_2020-2020.parquet` and `gridmet.prn` in a disposable working directory. An initial CLIGEN attempt using Walla Walla station and seed 84568 stopped on its existing August precipitation quality guard after acquisition had succeeded. Replaying the persisted live fallback parquet with nearest station id106152 passed the standard CLIGEN guard. Readback of the resulting WEPP climate input confirmed all 366 dates, a maximum wind-speed difference of 8.9e-16 m/s and zero wind-direction difference from the source. The original failed project has no deployment or rerun evidence in this review.

## Findings

The initial decoder permitted simultaneous calls into native netCDF4 from multiple library callers. The revised implementation serializes the native decode inside a process while keeping HTTP reads and retry waits outside the lock. Closed after source readback.

## Artifact observability and verdict

No new project artifact or archive member is introduced. NetCDF subsets are transient transport responses. Successful acquisition feeds the same per-run weather data and climate writer as the primary API. Both-provider failures surface through the existing job failure path. No production browser or archive behavior changed in the reviewed diff.

The acquisition correctness gate passes locally with zero open high, medium or low findings. Deployment and recovery of the original job require separate evidence. Signed by Codex independent correctness reviewer on 2026-12-08 UTC.
