# Contract decision, 2026-12-15

Starting revision `853083e1abb77b3bce498f5e1826a29cae5847cd`. This is an intentional new capability. The operator explicitly approved the proposed public client-side calculator and ordered layout, requested a specification-first work package, and directed replacement of the channel prompt while retaining the workbook in source and static assets.

## Authority and compatibility

Amend [Public utilities on Interfaces](../../../ui-docs/contracts/interfaces-utilities.md) for the fifth tool, processing notice, entry points and behavior. [ADR-0178](../../../adrs/ADR-0178-channel-critical-shear-calculator.md) records equation provenance. Preserve [shared presentation](../../../ui-docs/controller-contract.md), [CSRF](../../../schemas/weppcloud-csrf-contract.md) and existing run controls. Public GET and local CSV introduce no new POST, file selector on the server, privilege, session mutation or project input changes. Keep the allowlist and static path fixed. No model defaults or formulas change.

## Validation matrix

Check anonymous and signed-in navigation, no project, absent legacy options, populated and empty project settings, direct bookmark and existing tool panes. Valid edits and reset recalculate locally. Blank, malformed, nonfinite or reversed values show inline errors and prevent stale export. Verify three curves, zero and midpoint, theme and width changes, all 21 downloaded rows and fixed workbook bytes, no edit requests and no opener access. Treat public downloads as high security impact. Record independent reviews and disposition before implementation.

## Independent reviews and disposition

On 2026-12-15 at 16:52 UTC, contract_science checked the workbook, UX and authority and passed the specification. Its low finding was to explain reset to configured defaults outside the project bounds and manual unit matching. Verified in Wepp._guard_unitized_value and incorporated above in the canonical contract. Independent reviewer contract_boundary passed compatibility, access and validation. Its low finding was to preserve both noopener and noreferrer. Adopted and added to browser verification. No medium or high findings.
