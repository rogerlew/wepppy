# Separate Features Export publication checks from orchestration

Completed locally 2026-12-14 00:34 UTC in `55ff571e5`. All 250 focused cases passed. The [validation record](../../artifacts/validation.md) explains the native GeoPackage and FileGDB evidence and the unrelated climate failure in the repository suite.

## Purpose and context

Maintainers need to see why a completed artifact can be published or downloaded and why a companion conversion may fail. The three public functions in `wepppy/nodb/mods/features_export/service.py` currently mix cache selection, record construction and persistence. A FileGDB companion is a zipped geodatabase produced from a previously accepted GeoPackage.

## Progress

- [x] 2026-12-14 00:28 UTC — Inspect existing tests, service code and the Features Export specification.
- [x] 2026-12-14 00:30 UTC — Passed 34 baseline cases including seven additional cases.
- [x] 2026-12-14 00:32 UTC — Simplified the three functions and verified output in 250 passing focused cases.
- [x] 2026-12-14 00:34 UTC — Recorded the broad run and local checks and archived the outcome.

## Surprises & Discoveries

A download may repair a missing cache key from the same artifact. A new publication requires valid identity components from the selected cache key. Reusing the download fallback for a new publication would change behavior.

## Decision Log

2026-12-14 00:28 UTC — Codex will keep the public service interface and all write boundaries. The existing CacheKeyParts representation already carries the three fields used for registry repair. The specification requires verified producer evidence only for creating new companions.

2026-12-14 00:34 UTC — Codex kept new-publication and historical-download selection separate and shared the normalized cache identity. Comparing the repaired record to the original preserves idempotence without a flag for each field. The service retains the error and persistence boundaries.

## Milestones and plan of work

First extend `tests/nodb/mods/test_features_export_freshness.py` using its disposable GeoJSON and Parquet fixture. Exercise absent and empty registry state, populated matching bindings, legacy keys and invalid producer metadata. Check stale responses and persisted bytes. Confirm the cases pass with the unmodified service.

Then separate metadata selection and validation into `wepppy/nodb/mods/features_export/publication_metadata.py` and private service functions. Keep canonical profile resolution, path checks, conversion, final snapshot verification and cache writes in service order. Exercise `publish_profile_artifact`, `resolve_published_artifact_path` and `co_create_post_wepp_geodatabase_artifact` through their existing signatures.

Finally update the module README and compare the source, output and test evidence with the base. Run the broad suite and document failures separately from local acceptance.

## Concrete steps and acceptance

From the task worktree root with the isolated wctl runtime, run the following commands. For broad preflight and execution use the verified browser and native parser options in the validation record before the argument separator.

    wctl run-pytest --profile python -- tests/nodb/mods/test_features_export_freshness.py tests/nodb/mods/test_features_export_service.py -q -rs
    wctl run-pytest --profile python -- tests/nodb/mods/test_features_export*.py tests/rq/test_features_export_rq.py tests/microservices/test_rq_engine_features_export_routes.py -q -rs
    /workdir/wepppy/.venv/bin/lizard wepppy/nodb/mods/features_export/service.py
    python3 tools/check_broad_exceptions.py --enforce-changed --base-ref 0dc39b516
    wctl run-pytest --preflight-only -- tests
    wctl run-pytest -- tests --maxfail=1

Require focused tests to pass. Read the native feature value from the archive and compare the included manifest with its persisted copy. Confirm rejection leaves prior bindings intact. Check public signatures and complexity, run scoped documentation lint and record results in the tracker.

## Interfaces, dependencies and recovery

Keep the public exports, cache schema version, profile identifiers, lookup precedence and error codes. The service retains the run-relative path resolver and GDAL conversion seam. Tests use temporary run directories and can be repeated. Revert the implementation commit to restore the original organization without a data migration.

## Outcomes & Retrospective

The original service passed all 34 freshness and service cases with real GDAL conversion and cache readback. Four additional cases covered absent, empty, missing-file and out-of-run registry state on the candidate. All 250 focused cases passed. Complexity fell from 30 to 6 for downloads, 28 to 10 for conversion and 18 to 12 for publication. The broader suite stopped at the same native climate mismatch recorded on the base.

Initial revision 2026-12-14 00:28 UTC to bound the publication refactor.

Revised 2026-12-14 00:34 UTC to capture the implemented separation, test scope and acceptance boundary.
