# MC-01 security review

2026-12-18 UTC. Independent security reviewer, fix/cligen-station-ranking after bfeb5f06b. High triage and dedicated review because four public station list handlers emit HTML from saved data. See [decision](20261218_contract_decision.md).

## Boundaries and valid states

A saved station or label may contain unexpected characters. Escape option values and labels. Resolve off-list choices by exact catalog ID without treating them as paths. Unavailable values remain correctable. Preserve existing request authorization, upload handling and NoDb locking. Cached ranks may be used for read-only runs. Selection initialization remains inside the existing write lock on editable runs. No new service, privileges or endpoints.

## Findings and verdict

SEC-01, medium, 23:34 UTC. The initial read-only regional branches skipped Tenerife validation. All four now check station restrictions on read-only projects. The test_readonly_tenerife_rejects_unsupported_rankings cases verify rejection before rendering. Other route tests cover legitimate cached labels, hostile values, stale and partial identifiers, and POST then reload.

At 23:37:49 UTC the reviewer confirmed resolution. Pass with no outstanding medium or high findings. Existing substring lookup in the separate PAR and monthlies preview paths remains unchanged. This review covers station lists only.
