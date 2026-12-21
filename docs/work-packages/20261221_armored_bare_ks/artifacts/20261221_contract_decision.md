# Armored Bare conductivity decision

Start at 7a5b61f56. On 2026-12-21 at 22:30 UTC the operator explicitly selected 1 mm/h for Armored Bare through the Disturbed lookup. This is an intended amendment to [ADR-0179](../../../adrs/ADR-0179-armored-bare-pilot.md#surface-conductivity-amendment-21-december-2026) and the [Soils contract](../../../ui-docs/contracts/armored-bare.md#pilot-evidence-and-state). The ADR records scientific evidence, uncertainty and rollback.

Change only Armored Bare avke from 6 or 10 to 1 in the bundled base, extended and management export tables. Leave class selection, ordinary Bare, user edits and extended table authority unchanged. New defaults and already supported missing-row resolution use the bundled entries. Existing saved rows retain their values. Empty, missing, invalid and unsupported project states retain current handling. No UI, schema, persistence, permission, request or worker code changes. Security impact is low. No dedicated security review is required.

Use direct table and existing parser readback for the literal edit. Check the old catalog assertion that requires avke equality with Bare for conflict with this decision. No new numeric snapshot test. Update the user reference to explain project-level adjustment.

## Independent reviews before implementation

At 22:32 UTC, ks_scope approved the scientific scope after verifying sand loam evidence and the upper 200 mm mapping. ks_compatibility approved compatibility and security scope. Both reviewers flagged the old catalog equality requirement. Accept the finding and remove only avke from the obsolete cross-class equality group. This retires a contradictory invariant without asserting a literal. Preserve all independent checks. Accept the compatibility advice to explain active-table edits, legacy Base resolution when all Armored Bare rows are absent, and the risk of losing unrelated changes on reset. No blockers remain.
