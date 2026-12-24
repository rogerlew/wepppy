# CLIGEN-01 contract checkpoint

Implementation base `4c1a977428be749c0cdd1b06516c328f8842de5b`, unchanged
production source from `cfa40f838`. On 2026-12-23 Pacific the operator
explicitly pinned the executable at creation, ordered execution and approved
the package recommendations across Builder, NoDb, RQ and climate generation.
This approval includes the matrix below, the [selection contract](../../../schemas/cligen-executable-selection-contract.md)
and [ADR-0190](../../../adrs/ADR-0190-cligen-observed.md). New interface and
opt-in numerical differences. No baseline defect, other domain closeout,
queue topology, authorization, WEPP Forest or production default change.
See [local qualification](verification.md). [Boundary inventory](touchpoints.md)
and [producer matrix](observed.md) define source scope and regression tests.

| Current authority | Approved delta and regression proof |
| --- | --- |
| [Project-owned config](../../../schemas/project-owned-config-contract.md), creation, snapshots, Builder description and refresh | A project-owned config or Builder creation may choose closed `cligen_binary` and `cligen_observed_input` values. Pin both at creation. Preserve historical omission even when a preset gains an option. Omission selects the existing path. Require an exact string when present. Preserve the effective value, absence, writer, registry revision and historical manifests across fork/restore, updates, preview, stale retries and capability refresh. No ambient selection. |
| [Access governance](../../../schemas/feature-access-governance-contract.md) | Allow every existing Builder creator to see and select the same supported choices. Keep ordinary validation, creation, replay and project authorization. No extra user, role or group check. |
| [RQ agent API](../../../schemas/rq-engine-agent-api-contract.md), [responses](../../../schemas/rq-response-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) | Allow typed generator and observed policy selections in Builder validation and creation. Describe the pinned release, seed behavior and dataset routes to all creators. Recheck ordinary authorization on both operations. Reject unauthorized or incompatible creates before reserving a run. Test crafted requests, stale clients, alternate create paths and job replay. Preserve auth and canonical errors. |
| [Seed contract](../../../ui-docs/contracts/climate-cligen-seed-contract.md), build propagation | Existing argv semantics stay exact on legacy. On Rust preserve absence, explicit zero and each positive effective burn as resolved by the caller. In modified PRISM, E-OBS and AGDC resolve automatic to 12345. Retain the actual CLI invocation, structured requested and effective burn, stream scheme and command echo separately. No fabricated `-r` execution. Use native K1–K9 burns. Document and test [K10 divergence](comparison.md) and within-release replay. |
| [Station ranking](../../../ui-docs/contracts/climate-station-ranking-contract.md), [scaling](../../../schemas/climate-precipitation-scaling-contract.md), [historic PRISM](../../../schemas/prism-historic-climate-contract.md) and [observed supervision](../../../dev-notes/cligen-observed-runtime-contract.md) | Preserve station selection, adjustments, existing flags, timeouts, retries and mode defaults. Cover all active launchers. Specify route-specific adjustment, raw TD, spatial derivatives, trace precipitation and strict versus silent-pass diagnostics per the [observed plan](observed.md). Record ADRs where required. |
| [NoDb](../../../schemas/nodb-persistence-concurrency-contract.md), [climate lineage](../../../schemas/climate-parquet-lineage-contract.md), [WEPP inputs](../../../schemas/wepp-run-input-contract.md) | Keep config as authority. Freeze identity per attempt. Commit only current successful products, with raw and derivative hashes. Test changed settings, late workers, supersession, restore and direct input readback. Require PRN text and mapped text plus v2 with versioned companions. Preserve existing staged failure boundaries, report schema and WEPP Exec. |
| New `docs/schemas/cligen-executable-selection-contract.md` and [binary lifecycle](../../../binary-lifecycle.md) | Specify pinned pair, installation and ownership, allowed combinations, diagnostic and artifact paths, attribution, browser, archive and rollback behavior. Verify under worker identities. Preserve historical results when a pin is unavailable. |
| [EDDE source](../../../schemas/edde-v2-experimental-client-contract.md), [EDDE project](../../../schemas/edde-v2-weppcloud-contract.md) and [MACA](../../../schemas/maca-cmip5-selection-contract.md) | Bounded Rust PRN exception to fixed 5.3.2, argv and diagnostics. Preserve direct defaults, verify actual identity, strict handling and staged EDDE scaling. |

The [security review](20261223_security_review.md) covers hostile cases.
The [correctness review](20261223_correctness_review.md) covers valid states.

## Independent read-only review

2026-12-24 04:59 UTC. Configuration and runtime reviewers independently
flagged the EDDE client’s fixed Fortran requirement. Both requested an
explicit exception covering strict supervision and project-only identity.
The integrator amended both EDDE contracts and MACA, linked them from
CLIGEN-01 and added their regression obligations above. Both reviewers
rechecked the amendments and passed the contract checkpoint at 04:59 UTC.
No unresolved contract findings. Implementation review remains separate.
