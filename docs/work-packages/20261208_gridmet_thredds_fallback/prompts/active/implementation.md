# Recover point acquisition from an upstream outage

## Purpose and context

The Daymet climate build calls retrieve_historical_wind in wepppy/climates/gridmet/gridmet_singlelocation_client.py. Other consumers request precipitation or a full daily weather record. Recover after primary retries by reading equivalent daily point subsets from the public THREDDS service.

## Progress

- [x] 2026-12-08 UTC. Confirmed primary failure and public dataset availability.
- [x] Verify packed units and calendar semantics and implement the client.
- [x] Wire all point callers, validate failure boundaries and qualify live output.

## Plan of work and milestones

First verify service dimensions, units, scale, missing values and date coverage. Second add the direct client and invoke it only on exhausted upstream failures. Third run the GridMET tests and exercise a public point entry point with live records. Confirm date and value parity and record the test outcomes.

## Validation and recovery

Run wctl run-pytest tests/climates/gridmet from the candidate worktree and then wctl run-pytest tests --maxfail=1. Inspect actual daily records returned for January 1 and 2, 2020 near Moscow, Idaho, and verify a full-year result. Acquisition is read-only and can be repeated. No run migration is needed.

## Surprises & Discoveries

The public CSV labels its wind speed as m/s but a first observation was 73. Verify packing before using any numeric output.

## Decision Log

2026-12-08 UTC. Retain the primary service and reuse the existing point admission limit to preserve current behavior and aggregate concurrency.

## Outcomes & Retrospective

Live acquisition, eight-variable annual source parity, nearest-station CLIGEN replay and independent reviews passed. See the tracker for the remaining repository-wide environment gate.

## Qualification record

The THREDDS station NetCDF also omits packing attributes. NCSS grid subsets around the requested point preserve them. Use a bounded subset and select the nearest native grid cell. The direct result for January 1, 2020 at 46.73 N, 117 W was 7.3 m/s at 261 degrees. The full-year output includes February 29.

On December 8 the implementation was exercised through the public point facade. Independent annual-file comparisons verified all 2,928 source values. The final climate file retained the same 366 daily wind records. The first CLIGEN station tripped its precipitation guard. The nearest station completed with the normal guard enabled. Retained artifacts and review details are linked in the package.

Plan revision 2026-12-08 UTC. Chose grid subsets after source-format verification, added native-reader serialization during review and recorded the independent broad-suite preflight failure.

The 19:19 UTC live observed Daymet run also exercised the original incident path end-to-end with the final candidate. Its generated climate file passed all 366 wind comparisons. See the tracker for conditions and artifact.
