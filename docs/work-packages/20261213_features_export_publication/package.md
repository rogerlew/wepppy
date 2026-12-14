# Features Export publication refactor

**Status** Closed 2026-12-14 00:34 UTC

## Objective and scope

Simplify the three publication functions in `wepppy/nodb/mods/features_export/service.py` that bind a finished export to a profile, retrieve a published download and create a FileGDB companion. Keep public callers stable and make the checks that precede each write easy to review. The existing [Features Export specification](../../../wepppy/nodb/mods/features_export/specification.md) governs registry fields in section 6.5, manifests in section 11 and source verification in the file-content cache identity amendment.

## Compatibility, risk and budget

This is a faithful refactor. Keep the registry, cache, job result, ZIP layout and manifest schemas unchanged. Preserve snapshot checks, error status and details, profile aliases, historical retrieval and repair rules. No migration or numerical change is planned. Use private service helpers and at most one internal Python module with existing dependencies. Keep path containment, native conversion, filesystem operations, publication order and authorization in their existing boundaries. Security impact is low for internal metadata handling. No separate security review or parameterization ADR is required.

## Acceptance

Reduce the complexity of the three functions. Check existing and new regression cases on the original service and the candidate. Verify the registry and cache on disk, the companion archive through GDAL, its metadata against the original producer and the behavior after stale or invalid observations. Run the surrounding tests and the repository gate. The maintainer owns local acceptance. Remote integration and deployment are separate.

See the [tracker](tracker.md) and [execution plan](prompts/completed/implementation.md).

## Outcome

Implementation `55ff571e5` moves registry normalization, cache selection and producer checks into an internal metadata module. The service still owns file access, format validation and publication. All 250 focused tests passed, including 11 new cases. The [validation record](artifacts/validation.md) covers native artifact readback, reduced function complexity and the preexisting climate binding failure that stopped the full suite.
