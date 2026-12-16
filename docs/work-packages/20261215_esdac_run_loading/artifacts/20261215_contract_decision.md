# ESDAC page availability decision

Base 39a097ca08b2a2737b3a84299712b80375e2c6c7. On 2026-12-15 Pacific the operator explicitly directed that this setting must never prevent project loading, authorized repairing the project and asked for a governance directive. Implementation conformance pending.

## Scope and compatibility

The decoder violates saved-value round trips. The former support-only run error policy also requires a behavior change. Amend [ESDAC project defaults](../../../schemas/esdac-soil-source-contract.md#project-defaults-for-a-missing-subsoil-material) and [shared presentation](../../../ui-docs/controller-contract.md#page-availability). Apply the same rule in AGENTS.md and the contract-first standard. Preserve ADR-0151, the ESDAC sections of request-payload-contract and rq-controller-state-contract, and nodb-persistence-concurrency-contract. No change to defaults, computations, public request keys, storage schema, jobs or generated outputs. No data migration on page load.

| Stored state | Load and editor | Regression evidence required |
| --- | --- | --- |
| Absent, null or empty mapping | Existing preset | Render six values |
| Complete canonical | Preserve custom values | Save, cold reload and render |
| Exact historical pair of renamed keys with four other canonical keys | Restore both names in memory, validate normally | Exercise disk and cache paths, save canonical names |
| Partial, mixed, extra, out of range or hostile | Open page with local guidance and empty fields | Render without raw values or writes, reject invalid build |
| Legacy summary | Preserve old property migration | Exercise legacy object alongside modern profile |

Separately test eligible gridded, inactive mode, excluded builder and read-only controls. A valid replacement uses normal admission. Omission with corrupt data and incomplete submissions still fail explicitly. Unexpected errors follow existing handling. Exercise the actual failing reader and Jinja include. Rendering is the changed output. No writer or scientific result changes. Security impact is low because no untrusted raw content is emitted and existing privilege and validation checks remain.

## Failure class

The whole serialized document was treated as a legacy summary. Scope key changes to their owners, preserving unrelated dictionaries and text values. Soils disk, detached and recovery paths share preprocessing. Cached loads share the post-load hook. Only the soil editor reads this setting during page construction. Admission and direct builds require strict validated values. Other controllers have distinct replacement tables and no confirmed ESDAC consumer. A support-only error page, an unconditional reset and blanket exception handling all lose either access, saved intent or error visibility.

## Independent review and disposition

- 2026-12-16 00:26:57 UTC. UX reviewer approved. Accepted UX-01. Expand Advanced options for an active invalid profile, include units and give read-only users appropriate guidance.
- 2026-12-16 00:27 UTC. Correctness reviewer approved. Retain mixed-key rejection and test unrelated string preservation and mode switching. No blockers.
