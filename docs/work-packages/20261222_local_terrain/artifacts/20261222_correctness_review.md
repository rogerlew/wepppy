# Correctness and user experience review

Independent reviewer station_perf_review, 2026-12-23 UTC. The author recorded this assessment of perf/retire-elevation-proxies against [contract checkpoint](20261222_contract_decision.md) 39080af5f. See the [security review](20261222_security_review.md) and [tracker](../tracker.md).

## User outcome and coverage

The [run map cursor](../../../ui-docs/controller-contract.md#run-map-cursor) shows coordinates without a server round trip. The [station search](../../../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search) uses local heights. No conclusion about the cause of the 502s follows from this removal.

| State | Expected result and evidence |
| --- | --- |
| Absent project terrain or empty observation | Search remains available. The Climate route test reads the initial selection and checks the file for a missing cache entry. |
| Populated | The same test reads options and saved state after changing terrain from 0 to 1900 m. Lists change and the selection stays fixed. |
| Legacy or expired | Ignore stale sources and invalid ages. Recompute where possible. No migration. |
| Malformed | Invalid heights and unusable rasters never seed a reusable observation. PRISM errors retain existing behavior. |
| Read-only or hostile | The declarative tests compare protected manifests across direct cell sampling. A symlink, changed bytes or competing VRT blocks finalization. |

Separately exercise closest, US heuristic, regional and direct catalog searches, pointer move, leave, return and outlet selection. Test composite run URLs and ordinary replay. Old scripts, recordings and cached pages may request deleted paths and fail. Refresh the page or update the caller. Stale clients have no compatibility route.

## Artifact evidence and verdict

The Mill Creek fixture reads the generated Dayton CLI header. The declarative lifecycle test opens a projected raster directly after the worker phase per [selected consumer and fixture](../../../schemas/declarative-dem-v1-contract.md#selected-consumer-and-fixture). No new project records, report outputs, archive exclusions or permissions. No downstream WEPP run is required to list stations. Chromium used a rendered form, built controller and simulated Deck events. No production request was made.

Pass for local implementation. No open correctness findings. The author subsequently removed the unreferenced Flask module and its stubs and verified import absence. Rollout requires a fresh client and verification of container cleanup.
