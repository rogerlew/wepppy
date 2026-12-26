# Station performance decision

Base 702316f631d4079865549fa94a0d0181a1e4be54. Operator requested faster distance and 40× heuristic route performance on Forest and discussed caching both. This is a bounded optimization of [station searches](../../../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search). Preserve ADR-0182, controller lifecycle, NoDb persistence and concurrency, project capability authority, E-OBS sampling, request payload and RQ state contracts. The operator permitted evaluating database changes. Retain SQLite. Do not substitute a different elevation source without approval.

## Compatibility and regression plan

Keep exact station IDs, distances, source order in ties, regional dispatch, candidate pools, units, ranking, selection and display. Read immutable catalog data by resolved file identity in wepppy/climates/cligen/cligen.py. Allocate fresh per-query candidates and finalize with the existing scalar distance. Preserve full manager and regional behavior. In wepppy/nodb/core/climate_station_catalog_service.py skip redundant writes only on unchanged populated results. Retain locked, read-only, initialization and mutation rules.

USGS accounted for 7.6–14.8 s over three isolated requests. Reuse only a valid successful USGS and PRISM observation for the exact same point for one hour. One hour limits reuse to a typical interactive period while bounding upstream staleness. Recompute ranks with current PAR files. No failure caching. The additive private Climate field stores numeric inputs, coordinates and acquisition time only. Old, missing, invalid, expired, partial and changed-centroid state misses. Older readers can ignore it. Revert restores live reads. No migration, new service or deployment. This affects repeat reads. Cold provider latency remains separately measurable.

Test disk reload, unchanged writes, stale and hostile cache data, interrupted providers, empty and populated choices, exact catalog parity, ties, concurrent isolation and CLI generation. Compare Flask rendered HTML and saved candidates with the baseline. High security review covers file selection, cache validation and unchanged public route handling.

## Review disposition

2026-12-23 01:59 UTC. Independent reviewers station_perf_review and station_perf_integrity approved subject to the same schema and renewal clarifications. Accepted both. The server contract explicitly permits the one optional observation, separates browser markup, excludes invalid numbers and requires a new valid observation to persist even if ranks match. No change to US elevation source is approved by this checkpoint.
