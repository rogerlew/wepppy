# ADR-0178: Channel critical shear calculator

Status: Accepted
Date: 2026-12-15

## Context

Channel Parameters previously sent users to a workbook to compare curves before entering one set of coefficients. A browser calculation must preserve the spreadsheet’s meaning, especially the slope units.

## Decision

Use the [workbook](../../wepppy/wepp/soils/resources/ChannelCriticalShear_Vs_ChannelSlope.xlsx) examples and slope grid in a public [utility](../ui-docs/contracts/interfaces-utilities.md#variable-channel-critical-shear-calculator). With slope S in m/m, use τ = τmin + (τmax − τmin) Sⁿ / (kⁿ + Sⁿ) in N/m². Use 100 S for percent and atan(S) × 180/π for degrees. For positive k and n, evaluate the fraction with a bounded ratio to avoid overflowing powers. Zero slope gives τmin and S = k gives the midpoint. Plot only positive slopes.

## Decision provenance

The operator approved the calculator in the Codex conversation on 2026-12-15 (recorded 16:51 UTC). Participants were the requesting operator as decision owner and Codex as implementer.

## Change summary and rationale

The browser adds a live view of the same calculation. The three examples have no effect on project defaults, model parameterization, input validation or generated files. Display rounding stays separate from CSV precision. Requiring Excel impedes comparison. An automatic write to the project would bypass the user’s choice of curve and units.

## Evidence

The [WEPP-Forest change](https://github.com/wepp-in-the-woods/wepp-forest/commit/57943e52908b1977c9ef3d302a4ed550a01c2ac5) uses the last channel segment’s slope and reads taumin, taumax, kch and nch from tcr.txt. [Bunte et al. (2013)](https://doi.org/10.1002/2012WR012672) provides background on steep streams. The [work package](../work-packages/20261215_channel_critical_shear/package.md) tracks parity testing.

## Consequences, risk and rollback

Manual transfer requires matching the project’s displayed units. Label examples and units explicitly. If parity fails, restore the spreadsheet link and remove the utility registration. No persisted data needs migration.
