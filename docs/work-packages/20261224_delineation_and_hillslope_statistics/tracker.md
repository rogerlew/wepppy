# Delineation and hillslope statistics tracker

Started 2026-12-24 16:37 UTC at `410ae98791823db379b3bd5c055556aa51138202`. Active work follows the [plan](prompts/active/implementation.md).

- Done. Reconstructed the sequence on wepp2 and wepp1 and read the GeoJSON in the web container. The nine existing outlet tests passed. The outlet snapshot was populated. No production project writes.
- In progress. The operator requested implementation, tests, reviews, commits and a PR. [DHS-1](artifacts/20261224_contract_decision.md) records the approved scope.
- Pending. Record the contract ancestor, regressions, implementation, [correctness review](artifacts/20261224_correctness_review.md), rendered evidence and PR. No deployment requested.

## Signals and decisions

2026-12-24 16:37 UTC. Use current-build resource reads because the delineation pass checks raster presence. A missing map immediately after completion is recoverable. Persistent absence, repeated retries after replacement, access failures shown as waiting, incorrect percentages and an empty base report are failure signals. Watch the first week after deployment. Keep outlet behavior per the [existing contract](../../ui-docs/controller-contract.md#report-pages-and-optional-outlet-controls). See also [outlet visibility](../20261219_outlet_visibility/artifacts/20261219_contract_decision.md) and channel retry commit `5ed45ce60`.
