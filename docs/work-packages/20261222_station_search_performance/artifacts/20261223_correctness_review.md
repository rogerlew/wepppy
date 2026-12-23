# Correctness and user experience review

Independent reviewer station_perf_review, 2026-12-23 UTC. The author recorded the disposition. On perf/wepp1-recorder-opt-in, base 702316f63 precedes the [server contract](../../../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search) checkpoint 4c04a1564 and implementation 2811f0940. The [DEM amendment](20261223_contract_decision.md) at 475dd3647 precedes its implementation. Both reviews approved before their respective code changes. See the [security review](20261223_security_review.md) and [validation receipts](../tracker.md).

## User outcome and coverage

The slow route repeated external lookups, station file checks and durable writes for unchanged data. Confirmed shared consumers are closest and US heuristic list reads. The regional rankings use distinct selection algorithms and direct CLIGEN callers lack a project DEM. Preserve those paths. No finding attributes proxy errors to this code.

| State or operation | Outcome and direct check |
| --- | --- |
| Missing or empty selection | Initialize only from nonempty candidates. Service tests cover all four methods. |
| Saved station | Keep it across both routes, updated terrain and reload. The Flask test reads selected options and climate.nodb. |
| Legacy, malformed or expired state | Refresh missing candidates and invalid observations. Tests exercise old missing attributes, null rows and hostile numbers. |
| Valid or replaced terrain | Read the projected containing cell. Real GeoTIFF, VRT, symlink, edge and negative samples are covered. Different elevations can reorder suggestions. |
| Invalid or absent DEM | Use USGS. Exercise corrupt, masked, out-of-domain, scaled and unsupported rasters. USGS failure retains degraded behavior with a subsequent retry. No change to PRISM error policy. |
| Locked or read-only | Preserve existing return of available lists. Writes retain Climate ownership. |
| Catalog replacement | Compare full sorts and independent mutable results across six catalogs. Exercise ties and a missing database. |

The direct Mill Creek fixture checks scores and reads Dayton, 533 m and wa452030.par from a generated wepp.cli. The route benchmark reads ten rendered options with a saved selection. No downstream WEPP run or production data change belongs to this list search. Forest evidence uses disposable state, a controlled centroid and synthetic terrain. Independent read-only sampling also matched GDAL on a real Forest project DEM. Live project route and proxy behavior remain unverified.

## Findings and disposition

Missing legacy attributes, malformed prior list entries and missing SQLite recovery required changes. New regressions cover each. The second review reproduced a GDAL projection-domain error that bypassed RasterioError. After narrow handling and an orthographic raster test the reviewer independently confirmed fallback on Rasterio 1.4.4. Pass for local implementation, no open correctness finding. Performance limits are tracked separately.
