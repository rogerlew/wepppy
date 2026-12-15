# Deval invalidation correctness and user experience review

Reviewed 2026-12-15 UTC on fix/wepp-report-catalog-wait after contract
decision cfe3cabf9. The independent reviewer contract_compatibility checked
the report route, RQ worker and cache helper against
[Deval cache freshness](../../../schemas/weppcloudr-render-execution-contract.md#deval-cache-freshness).
Both findings closed after re-review. Force every miss before computing the
Kubernetes request digest. Reconcile a retry before rejecting changed inputs.

## Failure class and scope

HTML existence was treated as evidence of current results at the Flask route
and both one-shot renderer entry points. A catalog refresh leaves the same
HTML path in place. The observed report dated 18:03:03 UTC on December 14
predated all four current interchange tables, written from 18:31:40 through
18:46:35. The route now compares active project or scenario inputs, bypasses
both backend caches on a miss and checks the opened file before returning HTML.
The worker checks for an overlapping rerun. Separate direct Plumber requests
are outside the queued report contract. Verification and permissions are unchanged.

## Valid states and evidence

| State | Expected result | Evidence |
| --- | --- | --- |
| First visit or empty artifact | Load a fresh report, reject empty render output | Route absence and worker empty-output cases |
| Legacy fresh HTML | Serve immediately | Cached route and scenario readback tests |
| Stale HTML and ordinary visit | One forced render, retain old file until publication | Scenario rerun test and Docker smoke |
| Active job or manual refresh | Poll the existing job or force a new one when idle | Job selection and loading tests |
| New results during a render or read | Decline stale hit or fail superseded render and allow reopen | Worker overlap, Kubernetes retry and opened-file tests |
| Interrupted first publication or malformed key | Miss, including if HTML appears newer | Worker interruption and invalid record tests |
| Replaced or removed input | Miss even with restored mtime | Worker replacement and removal tests |
| Unsafe paths | Reject symlinks at the existing safety boundary | Artifact, directory and cache record tests |

Missing optional inputs have a stable absent generation. A changed input
during rendering is an exceptional failed job. The user can reopen the page
when WEPP is done. A normal rerun requires no manual refresh option.

## Artifact evidence

The failing baseline returned HTTP 200 with old HTML where 202 was expected.
With the fix, a disposable project copied only the template inputs from a
local watershed and started with sentinel HTML. Two route requests against
isolated Redis queued one forced job. The real RQ SimpleWorker and Docker R
renderer completed job ff66390b-a684-489d-8c8e-68e656c69d49. The job status
changed from queued to finished. The next HTTP 200 response matched all
15,347,671 published bytes, contained the disposable run title and excluded
the sentinel. Touching totalwatsed3.parquet caused another 202 with a new job.
The smoke isolated authentication, routing context, loading markup and
interchange preparation. Automated tests cover the access gates and Kubernetes
reconciliation. No live Kubernetes run or production mutation occurred.

Focused route, worker, backend and control plane suites passed 119 tests
(receipt b824da2871a544488c7c5093c9a030fc). Broad validation stopped after
359 passes and 27 skips in the unrelated PRISM historic dewpoint test.
The installed cli_revision rejected raw_tdmean_c, as before this change
(receipt 34ed927347e64d45807fad8fae1e20b5).
