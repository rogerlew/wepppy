# RQ catalog contention

Implemented and reviewed locally on 2026-11-30 UTC. Owner: WEPPpy. Baseline: b2aed0679.

A watershed interchange job on November 24 produced its outputs and then failed when another publisher changed the catalog during its forced scan. Managed artifact producers should complete while durable indexing work is pending. Consumers promising discoverability must verify publication.

The write set covers normal RQ post-processing, return-period staging and loading, batch finalization, revision-conflict handling, regression tests and the catalog contract. Reuse the existing catalog queue, filesystem receipts and retry policy. Scientific formats, topology and privileges are outside scope. Rollback is a source revert. Existing receipts remain compatible. Security impact is low. Retain scoped access and readonly checks. Acceptance requires a deterministic competing publication, readable artifacts while indexing is pending, eventual discovery, and preservation of project replacement guards.

See the [completed plan](prompts/completed/implementation.md), [validation tracker](tracker.md) and [correctness review](artifacts/20261130_correctness_review.md). The repository-wide gate remains red on a reproduced baseline debris-flow failure. Release and a production canary are pending.
