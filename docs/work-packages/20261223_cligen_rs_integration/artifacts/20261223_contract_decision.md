# Proposed CLIGEN selection contract

2026-12-24 04:37 UTC • WEPPpy `cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`
• **Pending operator decision and canonical review**.

The operator chose config and Config Builder only, equal visibility for
all Builder creators, comprehensive initial coverage and both observed
routes including mapped v2. Lifetime and scientific policies below
are proposals for the [contract-first checkpoint](../../../standards/contract-first-change-standard.md#required-pre-implementation-checkpoint).
The discrepancy is a new interface with a measured difference between
generator variants. No defect in the faithful upstream implementation is implied.

| Current authority | Proposed delta and regression proof |
| --- | --- |
| [Project-owned config](../../../schemas/project-owned-config-contract.md), creation, snapshots, Builder description and refresh | A project-owned config or Builder creation may choose closed `cligen_binary` and `cligen_observed_input` values. Recommend pinning both at creation. Preserve historical omission even when a preset gains an option. Omission selects the existing path. Require an exact string when present. Preserve the effective value, absence, writer, registry revision and historical manifests across fork/restore, updates, preview, stale retries and capability refresh. No ambient selection. |
| [Access governance](../../../schemas/feature-access-governance-contract.md) | Allow every existing Builder creator to see and select the same supported choices. Keep ordinary validation, creation, replay and project authorization. No extra user, role or group check. |
| [RQ agent API](../../../schemas/rq-engine-agent-api-contract.md), [responses](../../../schemas/rq-response-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) | Allow typed generator and observed policy selections in Builder validation and creation. Describe the pinned release, seed behavior and dataset routes to all creators. Recheck ordinary authorization on both operations. Reject unauthorized or incompatible creates before reserving a run. Test crafted requests, stale clients, alternate create paths and job replay. Preserve auth and canonical errors. |
| [Seed contract](../../../ui-docs/contracts/climate-cligen-seed-contract.md), build propagation | Existing argv semantics stay exact on legacy. On Rust preserve absence, explicit zero and each positive effective burn as resolved by the caller. In modified PRISM, E-OBS and AGDC resolve automatic to 12345. Retain the actual CLI invocation, structured requested and effective burn, stream scheme and command echo separately. No fabricated `-r` execution. Propose native K1–K9 burns. Document and test [K10 divergence](comparison.md) and within-release replay. |
| [Station ranking](../../../ui-docs/contracts/climate-station-ranking-contract.md), [scaling](../../../schemas/climate-precipitation-scaling-contract.md), [historic PRISM](../../../schemas/prism-historic-climate-contract.md) and [observed supervision](../../../dev-notes/cligen-observed-runtime-contract.md) | Preserve station selection, adjustments, existing flags, timeouts, retries and mode defaults. Cover all active launchers. Specify route-specific adjustment, raw TD, spatial derivatives, trace precipitation and strict versus silent-pass diagnostics per the [observed plan](observed.md). Record ADRs where required. |
| [NoDb](../../../schemas/nodb-persistence-concurrency-contract.md), [climate lineage](../../../schemas/climate-parquet-lineage-contract.md), [WEPP inputs](../../../schemas/wepp-run-input-contract.md) | Keep config as authority. Freeze identity per attempt. Commit only current successful products, with raw and derivative hashes. Test changed settings, late workers, supersession, restore and direct input readback. Require PRN text and mapped text plus v2 with versioned companions. Preserve existing staged failure boundaries, report schema and WEPP Exec. |
| New `docs/schemas/cligen-executable-selection-contract.md` and [binary lifecycle](../../../binary-lifecycle.md) | Specify pinned pair, installation and ownership, allowed combinations, diagnostic and artifact paths, attribution, browser, archive and rollback behavior. Verify under worker identities. Preserve historical results when a pin is unavailable. |

The [security review](20261223_security_review.md) covers hostile cases.
The [correctness review](20261223_correctness_review.md) covers valid states.
The scaffold reviews precede the amendments. After operator approval, record
the final choices here, amend the canonical documents with conformance
pending, commission two independent read-only contract reviews and resolve
their findings. Commit that checkpoint separately and record its SHA before
any implementation. No approval of new roles, defaults or deployment inferred.
