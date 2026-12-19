# Correctness and user experience review

Reviewer counts_contract_ux, 2026-12-19 19:02:55 UTC. Base 654815500,
standalone ancestor c3fbdc088, implementation on fix/browse-async-counts.
See [decision](20261219_contract_decision.md), [security](20261219_security_review.md)
and [test evidence](../tracker.md#local-execution-2026-12-19-utc).
Authority is the Browse filesystem contract, Deferred directory counts,
and the shared page availability rule.

## User outcome and failure-class coverage

A child count must never gate a parent link. Blocking directory scans
also delayed unrelated requests on the same worker. Searched the Browse
service for listing, count and runtime listdir call sites, including
indirect Files API dependencies, run, batch and culvert routes.

| Consumer | Disposition and evidence |
| --- | --- |
| HTML via flow and listing | Confirmed waiting for counts. Removed eager counts. Real route tests and Chromium on the public fixture demonstrate early links and independent updates. |
| Runtime directories via flow | Confirmed synchronous scan. Blocked climate test proves a second request completes before release. |
| Files API list and metadata | Confirmed shared synchronous directory work. Offloaded scans. Files route tests preserve eager metadata. |
| Batch and culvert | Shared renderer. Tested grouped listings and 101 batch folders over two pages. |
| Download, preview, manifest generation | Separate byte and generation paths, unchanged. Download, Files and D-Tale tests pass. |
| Production | Unresolved until authorized rollout. No estimate of actual NFS latency from local tests. |

## Valid states and user-reachable error policy

| State | Required result and direct check |
| --- | --- |
| No directories or no JavaScript | Ordinary HTML links and sizes. File-only Node test and server-rendered page assertions. |
| Empty, populated and legacy files | Verified zero differs from unavailable. Real filesystem tests include a legacy pickle and an empty directory. |
| Large or changing directory | Current page only, match by encoded name. Browser read 13,587 files. Stale name and fragmented-record tests pass. |
| Runtime-managed and legacy roots | Real climate directory works. Existing archive and mixed-root decisions remain upstream. |
| Expected missing child, permission failure or changed target | Leave a dash if no count is available. Symlink replacement test, file target 400 and failed fetch check. |
| Exceptional broken or partial stream | Keep completed values and links, discard unfinished data. Chromium 503 and truncated stream checks. |
| Unauthorized or hostile | Normal denial or authentication redirect. See security review. |

Tested inputs include sort direction, wildcard, page, special characters,
group route, unknown count flag, disconnected clients and concurrent requests.
No persisted data, generated model artifacts or restoration workflow changed.

## Findings and verdict

Root recorder access initially included hidden entries. The corrected check
and real `_logs/.hidden` regression passed. The first transport test revealed
work continued after disconnect. The real proxy retest verified three starts
out of 100 and no refill. Approved locally with no open correctness findings.
