# Local terrain decision

Base c997fc9c2e195b44f7310b4aa4b2a076630adfcb. Intended breaking retirement. On 2026-12-22 Pacific time the operator chose both paths and required hard deletion with no opt-in. Remove the remote elevation client and exports, map hover HTTP service, proxy, ports, configuration, client methods, events, display and special playback and URL handling. No alias, redirect, stub, flag or alternate service. Earlier clients and scripts must update. Preserve unrelated replay and composite project URL behavior.

[ADR-0189](../../../adrs/ADR-0189-local-station-terrain.md) and the [station contract](../../../ui-docs/contracts/climate-station-ranking-contract.md) govern local inputs and unavailable ranking. All six catalogs have finite heights. Older optional observations miss unless current DEM data matches. No migration or model rebuild. [Map behavior](../../../ui-docs/map-specification-and-behavior.md) and control inventory require local coordinates only. Preserve controller lifecycle, access, NoDb locks, RQ contracts, read-only browsing and [declarative DEM checks](../../../schemas/declarative-dem-v1-contract.md#selected-consumer-and-fixture). The validator imported a service helper. Require the canonical TIFF and preserve rejection of a competing VRT. Use direct projected cell readback. No changes to queue wiring.

Validate built JS, cursor hover, leave, return, outlet handling, composite URL construction, station ranking with invalid and valid height, old cache, CLI header, declarative artifact tampering and worker integration. Inspect rendered Compose and Caddy and scan active sources. Dedicated security and correctness reviews required. Local only. No running stack changes.

The [controller contract](../../../ui-docs/controller-contract.md#run-map-cursor) owns local hover. The query-engine catalog refresh and safe traceback schemas, controller guidance and profile recorder specification are aligned. Old recordings referencing deleted requests have no replay exception.

## Independent reviews

2026-12-23 05:08 UTC. Correctness reviewer station_perf_review and integrity reviewer station_perf_integrity approved the amended checkpoint after finding stale cursor, replay, service inventory and catalog requirements. Accepted and corrected all references. Keep protected paths and post-freeze publication restrictions.
