# MC-01 contract decision

Base `ee6a64f08b3a6bee468de7364eeaabb8c702355c`, 2026-12-18 UTC. The operator explicitly requested an ADR, fix, commit, PR and merge of the two identified defects and required contract-first sequencing. The scope is ranking and refresh, excluding catalog-ID migration, production edits, deploy and climate rebuilds.

## Authority and discrepancy

[Station ranking contract](../../../ui-docs/contracts/climate-station-ranking-contract.md) and [ADR-0182](../../../adrs/ADR-0182-cligen-station-elevation.md) resolve two previously unspecified behaviors. Convert PAR feet exactly once to compare with metric elevations and preserve a saved station across ranking reads. A wrong recommendation was persisted by the same action that displayed it. Implementation pending.

Preserve the [controller contract](../../../ui-docs/controller-contract.md#page-availability), [NoDb locking](../../../schemas/nodb-persistence-concurrency-contract.md), [E-OBS failure behavior](../../../schemas/eobs-monthly-sampling-contract.md), [project capability authority](../../../schemas/project-owned-config-contract.md) and [RQ input requirements](../../../schemas/rq-controller-state-contract.md). No change to those obligations.

## Compatibility and regression plan

In wepppy/climates/cligen/cligen.py check the shared resolver, US, EU, AU and distance results against fixed observations, raw catalog rows and service fallback. In wepppy/nodb/core/climate_station_catalog_service.py and wepppy/weppcloud/routes/nodb_api/climate_bp.py check selection after initialization, explicit choice and refresh. Retain locked saves and cache schema. Compare the rendered station list and persisted ID after real NoDb round trips, including a non-leading choice, an out-of-list choice, an absent or empty choice and malformed input. Verify a generated CLI header against a real PAR. No changes to unrelated consumers, CLI format or existing files.

Security impact is high under the public route rule. A dedicated security review is required. No new endpoints, privileges or request fields. Keep auth and validation, render catalog text safely, never trust an arbitrary saved ID as markup or a path. Failure preserves state. No new infrastructure.

Include wepppy/weppcloud/controllers_js/climate.js in the refresh boundary. Exercise a delayed response after reselection, all read-only lists including EU and AU, exact identity versus substring matches, hostile IDs and cached labels. Escape output for the HTML context. Reject stale browser responses without changing the wire contract.
