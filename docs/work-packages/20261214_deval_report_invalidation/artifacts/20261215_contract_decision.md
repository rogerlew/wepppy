# Deval cache decision

Base ac190360d954c2be7b7dd5a14b091363359dde0e. Operator direction on
December 14 Pacific time was “why is the deval report stale? it needs invalidation”.
This approves invalidation on rerun. The existing WEPPcloudR render contract
covers safe replacement but omitted input freshness. Amend its Deval cache
freshness section before implementation. RQ response and controller state,
NoDb concurrency and backend request schemas remain unchanged.

The reported HTML was saved at 18:03 UTC before new WEPP output at 18:31–18:47.
Check actual Deval input file generations when opening the report. A catalog
refresh alone cannot identify a new simulation. Keep the saved file until
successful fenced publication. Apply the existing skip_cache option to stale
results on both backends. No new queue, request fields, permission or access
changes. The legacy direct Plumber service is outside the queued workflow.

Test normal and forced requests with absent, empty, fresh, legacy, stale,
malformed and symlink state, active jobs, scenario roots and overlapping
renders. Check automatic bypass, HTML readback, reuse, and failed replacement.
Missing optional inputs are normal. Unsafe artifact paths remain errors
under the render contract. A superseded render cannot establish freshness.

## Independent reviews and disposition

At 01:07 UTC on 2026-12-15, before implementation, contract_compatibility
and contract_integrity independently approved the amendment against the base
above. Both identified interrupted first publication and delayed Kubernetes
reconciliation as regression risks. Accepted both. Mark managed state before
dispatch, retain the original inputs across Kubernetes retries and exercise
both in tests. No open contract findings.
