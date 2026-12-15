# Concurrent WEPP report reads

## Production evidence

Read-only checks on wepp1 on December 15 UTC used the run directory on shared storage, `wctl docker compose ps`, RQ `Job.fetch`, bounded container logs, PyArrow and catalog entry verification. No model replay, catalog repair or report generation ran against the user project.

The December 14 run started at 18:18:58.663 UTC and finished at 18:47:49.043 UTC. The hillslope job took 129.35 seconds. Watershed execution took 1,224.06 seconds and started 41 milliseconds after enqueue. Overlapping stages cannot be summed. The annual hillslope loss table has 47,800 rows across 100 years, the summary has 478 hillslopes and the class table has five rows. All seven inputs used by landuse and sediment passed targeted catalog validation at readback. A nine-row landuse cache was written later.

The catalog's generation timestamp is 18:49:14.457 UTC, after collection. Publication recorded 25 requests at 18:49:15.956 UTC. The requests directory last changed at 18:49:17.322 UTC. The 86.95 seconds from pipeline completion to publication include an unknown interval before collection. No matching RQ job or retained scan start established the full elapsed refresh time.

Two reader attempts recorded zero requests and source conflicts at 18:49:29.271 and 18:49:29.329 UTC. Both tracebacks enter the pending branch in `ensure_catalog_fresh`. Once a competitor drains the observed requests, the former reader treated an empty snapshot as a full reconciliation. That scan checks mutable files outside the report's inputs. The exact changing file was not recorded.

The separate Deval HTML was last written at 18:03 UTC, before the second run. Its `?no-cache` regeneration option and verification gate are unchanged.

## Failure-class assessment

Reviewed Python and browser consumers under `wepppy` by following catalog paths, activation, entry updates, context resolution, dataset checks, query planning and report constructors back to their routes and exports. The [reader contract](../../../schemas/query-engine-catalog-refresh-contract.md#synchronous-report-recovery) retains synchronous recovery. GL's browser preparation, explicit maintenance, report cache provenance and source authorization remain independent.

| Consumer and state | Disposition and evidence |
| --- | --- |
| Landuse and sediment HTML/CSV during a refresh | Confirmed defect. The same constructors serve both formats. Real CSV readback produced Forest and five classes under a competing publication. |
| Outlet, hillslope and channel loss tables | Confirmed shared reader defect. A forced collision still produced the expected outlet area and both TOPAZ IDs. Repeated contention must not appear as a missing table. |
| Daily streamflow | Confirmed shared reader defect. Direct context and SQL preparation returned the expected time series under contention. |
| First activation, held contexts, source changes with or without queued requests | Confirmed shared defect. Filesystem tests force publication before guard entry and during first activation, pending collection and required-entry publication. Continuous mutation retains intent. Replacement rejects retry. |
| Scoped Roads and Omni summaries | Same fixed constructors. Existing scope and parent-selection tests cover selection. A live concurrent export of every child variant remains unverified. |
| Return periods and Geneva | Ordinary staged return-period reads bypass the catalog. Synchronous staging and Geneva use the affected entry updater. Tests preserve a competing entry and refuse project replacement. Scenario discovery still requires the contracted readable catalog. |
| GL wait mode, explicit refresh and lifecycle guards | Verified unaffected in catalog tests. Stale browser sources still request preparation, explicit empty reconciliation still scans and replacement invalidates old attempts. |
| Storm Event Analyzer and other synchronous HTTP queries | Shared reader recovery applies to context and query planning. Browser concurrency across all clients remains unverified. |
| Deval | First activation shares catalog handling. The older report is a separate HTML cache issue, unresolved by catalog recovery. |

## Validation

The original implementation failed six of seven injected race cases in isolated receipt `5c9b5955c66a4f5993091d3cf4e53e09`. The changed routes exercise real DuckDB queries and CSV serialization using the decimal-pleasing interchange fixture. HTML assertions inspect the data passed to the template. Authentication, controller lookup and template rendering are isolated. No production browser acceptance or deployment is claimed.

Local `wctl run-pytest` receipts on December 15 UTC used the isolated worktree based on `829277feb` and the existing Palouse beta 6 validation image.

- `f5a58f5b7a2145b585f264ff7529e573` passed 566 tests across the query engine, WEPP reports, WEPP blueprint, Geneva event measures and WEPPcloudR proxy. Two external benchmark runs were absent. The persistent-conflict fixture creates a catalog so absent landuse inputs do not select the independent historical path.
- `1454a3784a6a4f4396533aefa530f3f3` passed 25 tests including the Usersum page, its template link and return-period scenario discovery. The container lacked Redis for 59 tests. A shared test socket retained state between cases. With an isolated Redis executable from the local Redis 7 Bookworm image and a fresh server per test, `0f13508eec62447d87d0f0ae473d91cb` passed all 60 catalog RQ tests.
- Broad preflight passed. `72fd6e2e56634b428e340c35ce19ef9f` stopped after 359 passes and 27 skips on the [previously recorded PRISM failure](../../20261213_pure_render_contracts/tracker.md#repository-wide-result). The native climate function rejects `raw_tdmean_c`. No climate files changed.

The broad-exception checker keys exemptions by source line. The unchanged Parquet diagnostic handler moved from line 462 to 483. Its existing record follows that line without changing the handler or extending the review date.
