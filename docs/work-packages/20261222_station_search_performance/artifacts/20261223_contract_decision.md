# US station elevation amendment

Base 2811f0940890e5926bdf9c2621a6c27c296cb695. Intended change to the [station contract](../../../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search) only. Operator approval on 2026-12-22 Pacific time explicitly chose “Use the project DEM when valid, with USGS as fallback” after disclosure of possible new ordering and defaults. [ADR-0188](../../../adrs/ADR-0188-station-centroid-dem.md) records rationale and rollback. The [earlier decision](20261222_contract_decision.md) continues to govern other behavior including ADR-0182, access, locks, controller lifecycle and regional providers.

Use only the Ron-owned project raster at the exact centroid. Check the current cell before reuse. Add an explicit source to the optional private observation, reject unknown or absent source, changed source or changed DEM elevation. No raster path in persisted state. Earlier untagged observations miss. To roll back, revert both optimizations or keep source checks with USGS only. No existing project migration. High security relevance of the file read requires dedicated review. Test actual georeferenced files, masks and invalid data, fallback, both source transitions, replacement at the same point, changed ranks, saved choice and live versus simulated first and repeat timings. Deployment remains pending.

## Review disposition

2026-12-23 02:08 UTC. Independent correctness (station_perf_review) and integrity (station_perf_integrity) reviews approved before implementation. Accept their test recommendations for projected coordinates, masks, offsets, valid zero and negative elevations, edges, symlink and VRT access through Ron, provider transitions and rollback. No open objections.
