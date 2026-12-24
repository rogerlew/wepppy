# Delineation and hillslope statistics tracker

Started 2026-12-24 16:37 UTC at `410ae98791823db379b3bd5c055556aa51138202`. Closed 2026-12-24 18:01 UTC. See the [completed plan](prompts/completed/implementation.md).

- Done. Reconstructed the sequence on wepp2 and wepp1 and read the GeoJSON in the web container. The nine existing outlet tests passed. The outlet snapshot was populated. No production project writes.
- Done. Reviewed [DHS-1](artifacts/20261224_contract_decision.md) and committed the checkpoint at 16:39 UTC as `bd1cbcad745e4bda47a58eaeef0c90cbf956332e` before the regression tests or implementation.
- Done. Implemented both controller variants, route handling and statistics in `4a17b25ff`. See [correctness review and browser evidence](artifacts/20261224_correctness_review.md).
- Done. Completed broad validation for [PR #890](https://github.com/rogerlew/wepppy/pull/890). No merge or deployment requested.

## Validation

2026-12-24 16:59 UTC. Six new route cases and seven controller tests failed before implementation. After changes, 435 focused Python tests passed across the project, watershed, outlet, delineation and Pure control suites. Frontend lint, 1,215 Jest tests in 133 suites and 12 Node tests passed. No added broad exceptions. Code quality reporting showed unchanged peak complexity for both channel controllers and the shared utilities, and lower peaks for both subcatchment controllers. The shared reader adds 81 source lines to utils.js to keep the retry and supersession rules consistent. Radon was unavailable for Python complexity.

The initial broad preflight lacked the pinned comrak and joserfc packages, native parser artifacts and Chromium. Installed dependencies only under the disposable checkout using the pinned versions from docker/requirements-uv.txt. Used candidate Node dependencies, matching Playwright Chromium, the validated local shape parser and a locked GeoParquet parser build with provenance. All five preflight checks passed.

2026-12-24 17:08 UTC. [PR #890](https://github.com/rogerlew/wepppy/pull/890) is open against master. The original image raised a different OAuth exception during the domain run. With Authlib 1.9.10 from docker/requirements-uv.txt in the disposable pytest path, all 46 OAuth cases passed. The complete WEPPcloud domain then passed with 2,739 passed and 16 skipped. The isolated checkout receipt is `d8ce8473e85d4941acb4fda6ad1617e0`. An independent NumPy calculation agreed with all displayed lengths and each of the seven slope bins. The 71 Parquet IDs exactly matched the distinct GeoJSON IDs.

2026-12-24 18:01 UTC. Broad validation passed with 14,861 passed, 577 skipped, 1,154 deselected and 17 passing subtests. The first attempt used the image's OAuth dependency and overlapped a controller rebuild. The clean rerun used the pinned pytest dependencies and no competing build. Receipt `210ddc09128d4541a73220f1b9f51e08` confirms unchanged source and runtime. Documentation lint and the root size gate passed. This concludes the implementation and test scope. Integration and production verification remain separate.

## Signals and decisions

2026-12-24 16:37 UTC. Use current-build resource reads because the delineation pass checks raster presence. A missing map immediately after completion is recoverable. Persistent absence, repeated retries after replacement, access failures shown as waiting, incorrect percentages and an empty base report are failure signals. Watch the first week after deployment. Keep outlet behavior per the [existing contract](../../ui-docs/controller-contract.md#report-pages-and-optional-outlet-controls). See also [outlet visibility](../20261219_outlet_visibility/artifacts/20261219_contract_decision.md) and channel retry commit `5ed45ce60`.
