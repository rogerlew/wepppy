# Local verification, 2026-12-24 UTC

## Producer handoff

WEPPpy producer `245d6684b6863b32bc85a11fc2d094becd982096` on
`feature/gridmet-dewpoint` descends from the [contract checkpoint](20261224_contract_decision.md).
For separate A4b-STOCH work, use newly acquired point or spatial Parquet.
After selection or interpolation, WEPPpy takes the arithmetic mean of
Tmin and Tmax in °C and the arithmetic mean of RHmin and RHmax in percent.
MetPy's `dewpoint_from_relative_humidity` supplies `tdew(degc)`. Use both
original RH extrema. Earlier acquisitions can have lost dry-day values.
Equality at Tmin alone does not establish prior clipping. No calibration,
generator release, deployment or field ET comparison is part of this PR.

## Direct evidence

The pre-change run `698d5ea0e10d4a588c254965b409674f` failed 14 cases,
including all six writer/generator combinations. Each disagreed with the
independent TD calculation on 365 of 366 days. The controller regression
also failed before wiring.

- `test_gridmet_precision` uses a synthetic point response and a uniform
  five-by-five grid with the actual interpolator. Tmin 3.729 °C, Tmax
  12.89 °C and RH 30.13–86.9% yield about 0.6523 °C. February 29 uses
  85–99% RH and stays above Tmin. Check acquired TD against the source
  calculation to 1e-12 °C. Compare RH exactly. Read back staged forcing,
  mapped v2 and unchanged Rust text. Both PRN paths retain the default
  floor. Separate cases check equality, internal gaps, unpublished
  suffixes, partial mapped data and missing-value sentinels.
- With seed 17 and identical weather, `test_jimf_dewpoint_rebuild`
  checks implicit and explicit Jimf. Default and enabled scaled text
  match byte-for-byte. Clearing changes the dry day from 3.7 to 0.7 °C
  with identical PRN bytes and non-TD fields. Read the active report and
  compare `wepp/runs/p1.cli` and `pw0.cli` with active text. Run
  `wepp_260803` on the hillslope and require a finite loss report.
  Restore the active files and explicit false using real archive tasks.
- Project cases verify Rust PRN and mapped weather even with saved false,
  precipitation scaling, both PRISM revision treatments and real process
  workers. The stale test reads both generated series before a concurrent
  edit. It checks prior CLI and report bytes, failed-attempt status,
  acquisition, Browse downloads in the test app,
  archive members and restored bytes. Tests use disposable projects and
  synthetic source data, without contacting gridMET.
- SNOTEL receives the historical floored series at replacement. Its
  existing CSV row indices do not match calendar dates, so generated TD
  stays unchanged. The test checks both facts. DEP NEXRAD text uses
  gridMET Tmin. Changing SNOTEL date matching would alter a separate
  source and is outside ADR-0192.
- Rendered the actual Climate include with the Climate reader. Chromium
  opened Advanced options and located the checkbox by role and label.
  Space sent JSON false with the form and a second Space with an injected
  transport failure restored false. This isolated browser check used
  the candidate controller and a test transport. Separate Flask requests
  used real authorization, CSRF and NoDb persistence. The rendered include
  tests cover the hint association, invalid state, false, read-only and
  both Rust policies.

## Executable identities

| Binary | SHA-256 |
| --- | --- |
| Jimf cligen532 | `119ba1de5bc48757901224c8d6e91022a91bf255a45043a98579199e681aaddc` |
| cligen-rs 6.0.0 | `6a23dbf0d25227974520c42a7022e02998d1858066215592b31db2e9f4d4e7d9` |

## Environment

The isolated wctl runner mounted the candidate. The existing local test
image `wepppy-gridmet-dewpoint:local` (ID
`525bff051c8789ee8cccfa87ede0a0545f76a9597522a2bfc11f8cca3b518de7`)
supplied Comrak and the standard WhiteboxTools mount. Borrowed matching
Chromium and dependencies via `--runtime-root /workdir/wepppy-palouse-fallow-till-qa`.
Each invocation used a private disposable Redis socket with the RQ test
marker and no TCP listener. Set `RQ212_TEST_REDIS_SOCKET` to that socket
and clear `VECTOR_UPLOAD_RUN_FILESYSTEM_ID` and
`VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT` in the isolated test override, as in
[archive fixture isolation](../../20261223_cligen_rs_integration/artifacts/gates.md#archive-fixture-isolation).
No shared service or production configuration was changed.

## Gate history

The implementation SHA above is the producer. Final validation used
`0b1fece83ebca963e7de8dca71ec11ff2c3c88aa`, which adds a test correction
and merges master `410ae98791823db379b3bd5c055556aa51138202`. There
are no changes under `wepppy/` between those revisions. Commands below
use the runtime options described above. Counts overlap.

| Gate | Result | Receipt |
| --- | --- | --- |
| Pre-change producer, save and persistence tests | 14 failed as expected, 2 passed | `698d5ea0e10d4a588c254965b409674f` |
| Focused including full postfire M3 and climate races, producer revision | 1,166 passed, 15 skipped | `4b945db65dff453b89aa549a21494f42` |
| Isolated candidate stub checks | Both passed | `393feeeb416940d1bfc6651b7407935a` |
| Redis admission on dedicated loopback Redis 7.4.12 | 14 passed | `47eed2cd631f48519b9a65bcbbe741cc` |
| First broad run | Stopped at 1 failure, 5,412 passed, 84 skipped, 1,154 deselected | `006813848afc4ea5977bd02328930e75` |
| Final focused including full batch climate/RAP contention and climate races | Exit 0, 1,140 passed, 15 skipped | `5a338c76ce874514af19b7561952aeb7` |
| Final broad preflight | Exit 0, all five checks ready | `fc48d0db73f84183b514d4acf70bfac8` |
| Final broad suite | Exit 0, 15,117 passed, 328 skipped, 1,154 deselected, 34,404 warnings in 37m 06s | `ee644a9561bd4c369f89fb6812496c1f` |

The first broad run caught an exact keyword assertion in
`test_observed_gridmet_unrelated_rewrite_survives`. Require the new
`clip_dewpoint_to_tmin=True` argument and retain all other checks.
Added stale single-collection and failed status readback to the same file.
The first focused run included `tests/nodb/mods/test_postfire_debris_flow_runtime_m3.py`
in place of that contention file. The 15 focused skips were the missing
historical breakpoint project `/wc1/runs/co/cowled-apparatchik` and the
14 Redis tests. The latter were rerun with a disposable Redis executable
from the local redis:7-bookworm image in the isolated container, bound to
loopback only, including the four pause tests. No project data was
fabricated for the unavailable historical check.

```bash
wctl run-pytest --profile python -- tests/weppcloud/routes/test_pure_controls_render.py tests/weppcloud/routes/test_climate_bp.py tests/weppcloud/routes/test_climate_report_template.py tests/nodb/test_cligen*.py tests/nodb/test_climate*.py tests/climate/test_cligen_*.py tests/climates/gridmet tests/climates/test_gridmet_propagation.py tests/nodb/test_base_unit.py tests/nodb/test_base_misc.py tests/nodb/test_build_climate_race_conditions.py tests/nodb/test_batch_climate_rap_contention.py tests/microservices/test_rq_engine_climate_routes.py tests/rq/test_climate_{attempt,rehydration}.py tests/nodb/test_wepp_prep_service.py -q --tb=short -rs
wctl run-pytest --preflight-only -- tests
wctl run-pytest -- tests --maxfail=1
```

The broad command uses repository sampling. Skips and deselections
provide no evidence. Use the focused files above for complete domain
discovery. The [raw broad receipt](pytest-receipt.json.gz) includes
before and after source hashes, runtime identities and exit status.

All 12 changed Markdown files passed scoped doc-lint. ADR metadata validation passed for 194 ADRs.

The controller builder, candidate `wctl run-npm lint` and `wctl run-npm test`
passed (133 Jest suites, 1,198 tests and 12 Node tests).
`wctl check-test-stubs` and `wctl run-stubtest wepppy.nodb.core.climate`
use the shared checkout. Repeated both underlying commands in the
isolated candidate to verify these sources. Changed exception gate passed
with zero net change. Quality telemetry flagged existing large modules.
The added code is confined to the preference, UI, text consumer and
publication boundary. The additional staging work keeps active files
intact on stale builds and preserves inspectable failure records.
