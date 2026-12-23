# Shorten Climate station lookups

## Purpose and context

Opening Climate Options should return ranked stations quickly without changing an explicit selection. The public Flask handlers in wepppy/weppcloud/routes/nodb_api/climate_bp.py render station options. ClimateStationCatalogService in wepppy/nodb/core/climate_station_catalog_service.py owns the locked NoDb update, which saves the candidates in the project. The CLIGEN manager in wepppy/climates/cligen/cligen.py reads SQLite station rows, resolves PAR parameter files and ranks the candidates. For US heuristic ranking, elevation comes from USGS and monthly precipitation from metquery. Preserve the active ranking contract and ADR-0182.

## Progress

- [x] 2026-12-23 01:56 UTC. Isolated provider delays, ran the baseline Flask benchmark on Forest and inspected history.
- [x] 2026-12-23 02:06 UTC. Recorded compatibility, committed shortlist and observation changes locally and tested the affected paths.
- [x] 2026-12-23 02:12 UTC. After operator approval and a second contract checkpoint, implemented DEM sampling with USGS fallback. Added a projection-domain regression after review.
- [ ] Rebuild measurements, review the result, update the tuning guide and record limits.

## Surprises & Discoveries

Three separate USGS point requests took 7.6 to 14.8 seconds each. Loading the 2,765 station catalog dominated local manager work. Every constructed StationMeta checks its PAR path.

In a profile of six closest GETs, 18 fsync operations took 722 ms. The SQLite queries took 52 ms total. The first heuristic GET in a worker also initialized the capability registry. A failed raster projection can surface as a GDAL error outside RasterioError.

## Decision Log

2026-12-23 UTC. Measure before changing storage. Keep the bundled SQLite files unless evidence requires a catalog migration. Changing the US elevation source would require explicit authorization because the ordering can change.

2026-12-23 02:09 UTC. The operator approved DEM-first US rankings with USGS fallback. ADR-0188 records the new input authority. Always sample current terrain, including on observation hits. Preserve provider behavior in direct CLIGEN calls. No changes to registry or artifact validation.

## Plan of work and acceptance

At the repository root profile the two Flask GETs against temporary NoDb state with fixed centroid and identical inputs. Compare all ten IDs, distances, scores, selected HTML and generated climate header. Record before and after times and separate cold requests from warm and simulated calls. Optimize the measured components, keeping mutable results isolated between users. Compare direct searches across catalog boundaries and edge cases. Run wctl run-pytest on tests/climates/test_cligen_station_search.py, tests/nodb/test_climate_station_catalog_service.py and tests/weppcloud/routes/test_climate_bp.py plus affected suites. Require unchanged authorization and locked writes. Document rerun steps and actual results in docs/infrastructure/weppcloud-tuning. Review correctness and security before closeout. Use disposable projects for retries. Recovery is a reviewed revert. Do not change existing projects or deploy during this task.

## Outcomes & Retrospective

Initial measurements recorded in the tracker. No production effect measured.
