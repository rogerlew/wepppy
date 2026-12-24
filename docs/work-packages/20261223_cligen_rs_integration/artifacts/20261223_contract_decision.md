# Proposed CLIGEN selection contract

2026-12-24 04:37 UTC • WEPPpy `cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`
• **Pending operator decision and canonical review**.

The operator chose config and Config Builder only. The following deltas
are proposals for the [contract-first checkpoint](../../../standards/contract-first-change-standard.md#required-pre-implementation-checkpoint).
The discrepancy is a new interface with a measured difference between
generator variants. No defect in the faithful upstream implementation is implied.

| Current authority | Proposed delta and regression proof |
| --- | --- |
| [Project-owned config](../../../schemas/project-owned-config-contract.md), creation, snapshots, Builder description and refresh | A project-owned config or authorized Builder creation may choose a closed `cligen_binary` ID. Omission selects the existing path. Require an exact string when present. Preserve the effective value, absence, writer, registry revision and historical manifests across fork/restore, updates, preview, stale retries and capability refresh. No ambient selection. |
| [Access governance](../../../schemas/feature-access-governance-contract.md) | Proposed privilege applies at selection only. Verify a current human identity before validation, creation and replay. Rebuild, fork and read checks retain existing project authorization. No Internal interface registration. Verify no preset discovery bypass. |
| [RQ agent API](../../../schemas/rq-engine-agent-api-contract.md), [responses](../../../schemas/rq-response-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) | Allow one optional typed selection only in Builder validation and creation. Filter description and recheck permission on both operations. Reject unauthorized or incompatible creates before reserving a run. Test crafted requests, stale clients, alternate create paths and job replay. Preserve auth and canonical errors. |
| [Seed contract](../../../ui-docs/contracts/climate-cligen-seed-contract.md), build propagation | Existing argv semantics stay exact on legacy. For the pilot translate omission to omitted YAML burn and explicit zero to `rng.burn: 0`. Retain the actual CLI invocation, structured requested and effective burn, stream scheme and command echo separately. No fabricated `-r` execution. Gate positive effective burns pending decision. Test [observed divergence](comparison.md). |
| [Station ranking](../../../ui-docs/contracts/climate-station-ranking-contract.md), [scaling](../../../schemas/climate-precipitation-scaling-contract.md), [historic PRISM](../../../schemas/prism-historic-climate-contract.md) and [observed supervision](../../../dev-notes/cligen-observed-runtime-contract.md) | Preserve station selection, adjustments, existing flags, timeouts, retries and mode defaults. Keep unqualified modes out of Rust dispatch. No new interpolation or parameterization implied. |
| [NoDb](../../../schemas/nodb-persistence-concurrency-contract.md), [climate lineage](../../../schemas/climate-parquet-lineage-contract.md), [WEPP inputs](../../../schemas/wepp-run-input-contract.md) | Keep config as authority. Freeze identity per attempt. Commit only current successful products, with raw and derivative hashes. Test changed settings, late workers, supersession, restore and direct input readback. Do not change report schema or WEPP Exec. |
| New `docs/schemas/cligen-executable-selection-contract.md` and [binary lifecycle](../../../binary-lifecycle.md) | Specify pinned pair, installation and ownership, allowed combinations, diagnostic and artifact paths, attribution, browser, archive and rollback behavior. Verify under worker identities. Preserve historical results when a pin is unavailable. |

The [security review](20261223_security_review.md) covers hostile cases.
The [correctness review](20261223_correctness_review.md) covers valid states.
The scaffold reviews precede the amendments. After operator approval, record
the final choices here, amend the canonical documents with conformance
pending, commission two independent read-only contract reviews and resolve
their findings. Commit that checkpoint separately and record its SHA before
any implementation. No approval of new roles, defaults or deployment inferred.
