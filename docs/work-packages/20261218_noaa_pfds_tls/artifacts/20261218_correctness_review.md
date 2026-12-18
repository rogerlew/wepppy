# Correctness and user experience review

Codex operator evidence, 2026-12-18 UTC, branch `ops/noaa-pfds-tls`. Independent sign-off pending. Scope is the [four production containers](../tracker.md#production-receipts) and the [temporary recovery decision](../package.md#decision-and-removal). Apply the [failure-class assessment](../../../standards/hardening-lifecycle-standard.md#2a-failure-class-assessment-required) and [artifact evidence standard](../../../standards/generated-artifact-validation-standard.md#evidence-chain).

## Outcome and failure class

Users need precipitation estimates for supported locations. Both clients assumed the server provided a chain to a locally trusted root. Searching the PFDS URL, atlas14.download, fetch_pf and the generated CSV name traced these paths.

| Consumer and state | Disposition and evidence |
| --- | --- |
| Climate export, 2015 database and supported centroid | Confirmed TLS defect mitigated in four containers. Direct export and report parser passed. |
| Legacy debris-flow precipitation depth | Same URL and trust failure. Direct fetch_pf parsed the live depth table in four containers. No complete debris-flow simulation. |
| Climate report, Geneva and postfire consumers of existing artifacts | Local file readers have no TLS call at that boundary. Climate reader passed. Other end-to-end results remain untested. |
| Dedicated queues and unrelated applications | Outside the default and batch invocation path. No changes. Forest still requires its original diagnostic override. Other environments unresolved. |

## States and errors

| State | Expected behavior and evidence |
| --- | --- |
| Absent optional CSV | Report parser returned None. Fresh export created a readable file. |
| Empty or malformed existing CSV | Existing export can return the cached path and reader can omit the comparison. Unchanged and outside repair. |
| Populated | Report parser returned numeric rainfall. Cache lookup reused the file. |
| Supported legacy | Legacy cache hit and separate English depth request passed. |
| Hostile or unexpected | Wrong hostname failed. Empty CA file, symlink and invalid issuer were refused in rehearsal. |

The fresh input was a temporary directory and a simple climate context with longitude −120.07724 and latitude 38.94443. No saved project, generated model input or model execution was involved. The live intensity request used metric PDS means. The report reader parsed a new `atlas14_intensity_pds_mean_metric.csv` with 19 durations and 10 intervals, including 36 mm/hour at 60 minutes and 100 years. The separate depth request returned 1.43 inches. Out-of-coverage points, absent centroids and ineligible databases retain their existing skip behavior by inspection. TLS or network failure can still omit the optional comparison or yield no legacy depth. No new product error messages.

## Verdict

Environment validated through report parsing in fresh service-user processes. No RQ job, browser report, historical project recovery or upstream resolution claimed. No medium or high finding in operator checks. Hold package closure for independent review and retirement.
