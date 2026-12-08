# GridMET THREDDS fallback tracker

## Implementation and qualification

- 2026-12-08 19:07 UTC. Reproduced job 28bb5889-5e17-444a-8454-f17ac7cf82a5's upstream failure and verified daily data availability.
- 2026-12-08 19:12 UTC. Confirmed grid-subset metadata preserves packing. Recorded the fallback trigger and unchanged climate field contract in [ADR-0172](../../adrs/ADR-0172-gridmet-point-fallback.md).
- 2026-12-08 19:18 UTC. Implemented and wired all point modes. Independently compared the live fallback with yearly source files across 366 days and eight variables. Replayed the saved weather through CLIGEN and read back dates and winds. The [correctness review](artifacts/20261208_correctness_review.md) and [security review](artifacts/20261208_security_review.md) pass.
- Broad pytest preflight reached the configured candidate and validated the shape parser. The installed Node tree differs from the lock, the GeoParquet parser with provenance is missing, and the container database preflight cannot import comrak. Full-suite execution is pending a provisioned runtime.

The [execution plan](prompts/active/implementation.md) records qualification and remaining gates. Production rollout and incident rerun are outside this implementation.

## Test results

From this worktree, `wctl run-pytest --profile python -- tests/climates/gridmet tests/climates/test_gridmet_propagation.py tests/climates/daymet/test_daymet_singlelocation_client.py -q` passed 135 tests with 14 skipped. The receipt is `041a928c402c4db5b267df7eb8516df8`. Full-suite preflight receipt `85f84c42a79f432a97d0a69a731c8787` records the missing prerequisites. ADR metadata and package Markdown checks passed.

A live THREDDS request with `GridMetAdmissionConfig()` and a disposable loopback Redis returned 7.3 and 4.6 m/s for January 1–2, 2020. This directly exercised the enabled admission boundary in addition to the offline suite.

## Observed Daymet end-to-end result

On 2026-12-08 at 19:19 UTC, `build_observed_daymet` completed from live Daymet and GridMET requests using 46.73 N, 117 W, calendar year 2020, station id106152 and seed 84568. The primary GridMET API returned HTTP 500 and exhausted retries. The THREDDS fallback supplied wind, and the native CLIGEN run passed its standard quality guard. Readback of the [WEPP climate file](artifacts/daymet.cli.gz) matched the parquet calendar and both wind fields on all 366 dates. Maximum differences were 8.9e-16 m/s and 0 degrees. This was a disposable local run of the same build path as the incident.
