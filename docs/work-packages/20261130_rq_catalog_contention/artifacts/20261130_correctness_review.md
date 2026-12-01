# Correctness review

Reviewed on 2026-11-30 UTC against WEPPpy master b2aed0679. This is an implementation review by the author. The decision is recorded in the [catalog refresh contract](../../../schemas/query-engine-catalog-refresh-contract.md#migration-policy-and-interfaces).

## Incident and caller coverage

The watershed producer already records a subtree receipt. Its RQ wrapper started a second full scan. A digest mismatch in that scan could mark a completed scientific stage failed. The incident run subsequently recovered. Identify recurrence by the leaf traceback and the catalog revision check. Verify the Parquet files and downstream report before any recovery action.

| Caller or state | Completion behavior | Verification |
| --- | --- | --- |
| Watershed RQ, including gzip inputs and deferred cleanup | Finish the interchange, generate its README and emit the ordinary completion event. Markdown is outside the catalog's supported extensions. | Stage-post tests check conversion call count, output waits, cleanup and status. |
| TotWatSed RQ | Wait for a stable aggregate and request indexing of the exact file. | Stage-post test verifies the requested path. |
| Return-period producer and direct loader | Compute and read events and ranks by file path. Request indexing of the two outputs after writing both. | Dataset pipeline reads back Parquet and compares sediment values with the daily aggregate. Tests cover baseline, Roads, cache reuse and readonly runs. |
| Managed batch leaf | Request full reconciliation of that leaf after post-processing. | Batch retry selection and phase rehydration tests. |
| Culvert completion and Roads report readiness | Publish synchronously. One competing publication triggers one new scan for the original incarnation. A second conflict or lifecycle change remains visible. | Finalizer tests inject a competing publication and a replacement between attempts. Existing Culvert and Roads tests exercise the callers. |
| Catalog-dependent readers, scoped queries, Geneva and offline migration | Preserve access, freshness checks and synchronous compatibility. | Query catalog tests cover source selection, schema verification, malformed data, and readonly or replaced projects. |
| Peridot's legacy migration and the RUSLE unsupported README | Existing migration and unsupported-type handling use their established contracts. Normal Peridot and RUSLE data producers already request indexing. | Call-site review. |

## Artifact and concurrency evidence

The integration case uses WEPP output fixtures, DuckDB, PyArrow, a disposable Redis server and the RQ maintenance worker. Between catalog collection and guarded publication it materializes TotWatSed, stages and reads events and ranks, and publishes a competing CSV entry. It checks the actual surviving catalog, exact pending paths, retry backoff and the catalog produced by a successor. The simulation advances only the disposable retry deadline. Unit tests exercise the ordinary watershed and TotWatSed RQ wrappers separately. This scenario replays the metadata race using fixture inputs.

The publication guard checks scope and digest before strict validation, checks source/schema validity under the guard, and acknowledges only receipts included in a successful publication. Review identified that strict subtree validation could otherwise report new files as skipped before noticing the competing revision. The integrated case requests the whole interchange subtree to cover this ordering. A retry validates the original project before initializing any catalog metadata. Scoped workers checkpoint access at publication.

## Recovery and release

Normal contention leaves a pending receipt with error code `catalog_revision_conflict`. The catalog scheduler observes the existing retry deadline. A corrupt required dataset, failed filesystem write or replaced project requires its own diagnosis. Inspect catalog status, files and receipt count before replay. Reverting the source is sufficient for rollback. The package introduces no persistent format change. Production canary and rollout require a separate deployment decision.
