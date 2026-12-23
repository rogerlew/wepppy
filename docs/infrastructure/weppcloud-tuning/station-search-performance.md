# Climate station search performance

Measured on Forest on 2026-12-23 UTC. Local candidate only. The US heuristic route exceeded the 40× goal for repeat reads. First reads remain below target.

## Flask route measurements

| Request | Baseline ms (n) | Candidate ms (n) | Speedup |
| --- | ---: | ---: | ---: |
| First heuristic request in a process | 15,811 (1) | 6,254 (1) | 2.5× |
| First heuristic request per fresh project, initialized worker | 7,984 (5) | 422 (3) | 18.9× |
| Repeat heuristic, live inputs on first request | 3,534 (2) | 15.8 (48) | 224× |
| Repeat heuristic, recorded provider values | 146.6 (11) | 15.3 (12) | 9.6× |
| Repeat closest | 152.8 (11) | 9.4 (12) | 16.3× |
| First closest | 139 (1) | 158 (1) | No measured gain |

Times are medians. Single observations illustrate startup cost. Samples are small and unpaired. Provider and filesystem latency varied. In particular, the five fresh-project baseline requests ranged from 1.57 to 11.84 seconds. With terrain they ranged from 384 to 450 ms, including 249–271 ms for PRISM. The assumed 40× budget for that baseline is 200 ms, less than the measured live PRISM call alone. First reads also persist the list and observation. These tests exclude browser, proxy and network time to Flask. They establish no cause or resolution for the 502s.

## What took time

- Three standalone USGS elevation queries took 7.6–14.8 seconds. The US route now samples the current project DEM at the centroid, with USGS fallback. See [ADR-0188](../../adrs/ADR-0188-station-centroid-dem.md). Recommendation order and the initial choice can change. Saved choices remain selected.
- A separate profile attributed 2.7 seconds on first use to loading the project capability registry, including executable hashing. This process startup cost remains. No validation changed.
- Across six profiled closest GETs, SQLite took 52 ms total, catalog construction including 16,590 station path checks took 430 ms, and 18 fsync calls took 722 ms. Retain SQLite and existing durability. Shortlist before building station objects, use up to 128 immutable shortlists per worker, and skip saving identical populated results. On repeated searches, local manager construction plus distance ranking fell from 37.92 to 0.138 ms (20 trials each). The standalone distance calculation on the full list took 3.76 ms.
- The 2015 SQLite catalog last changed in cf53d13a0 on 2024-12-19. The ranking code changed in f739b9d8d in November 2025 and 2afdee4d0 on 2026-12-18. See [ADR-0182](../../adrs/ADR-0182-cligen-station-elevation.md) for the meter correction and selection history.

## Reproduce and interpret

Run the [benchmark](../../work-packages/20261222_station_search_performance/artifacts/benchmark_station_routes.py) with the isolated Forest test runtime. The live cases send the public Mill Creek test point to metquery. Add `-k 'not live'` for offline checks.

```bash
wctl run-pytest --profile python -- docs/work-packages/20261222_station_search_performance/artifacts/benchmark_station_routes.py -q -s
```

The harness uses a Flask test client, temporary Climate files, controlled Ron and watershed information, real catalog and PAR files, and a saved Dayton selection. The synthetic raster holds the measured USGS elevation of 977.493469238 m so identical inputs should render identical options. All compared responses matched the baseline HTML digest. Tests with changed elevation separately verify ranking changes and preserved selection.

The [raw samples](../../work-packages/20261222_station_search_performance/artifacts/forest-route-timings.csv) use index zero for the first call in each case. The baseline at 702316f63 ran closest, live heuristic and recorded heuristic in one project. Baseline provider columns are blank where uninstrumented. A second detached baseline ran six projects with one live search each to isolate process startup. The interim USGS cache run preceded DEM support. The final DEM run uses independent projects per case, with 12 repeats each. Live cases include the initial worker and three subsequent projects. Recorded and fallback cases substitute fixed values for network calls. A zero duration denotes no measured call at millisecond precision. See [validation receipts](../../work-packages/20261222_station_search_performance/tracker.md).

## Operations

The [server contract](../../ui-docs/contracts/climate-station-ranking-contract.md#server-side-search) allows one complete observation per project for up to an hour. The exact centroid, source and current DEM value must match. Changed or missing terrain forces a new lookup when the source changes. Failed elevation requests cannot populate the cache. No database migration or new service is required.

After release, compare separate first and repeat timings for both station routes, provider failures, selection persistence, worker timeouts and 502 rates under similar load. Check a real projected DEM and a project without terrain. If sampling or reuse is incorrect, revert both server changes together or retain USGS-only source validation. Reverting only the DEM implementation to the intermediate cache revision could reuse a terrain elevation as USGS. Preserve existing choices and output files.
