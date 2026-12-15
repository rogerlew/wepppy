# Correctness and user experience review

2026-12-15 UTC. Independent reviewer contract_science and implementing agent Codex reviewed the channel calculator after [checkpoint 30744b3cb](20261215_contract_decision.md). Final implementation `72a610c626021b7c7572863ac7841053be147f68` follows [Public utilities, Variable Channel Critical Shear Calculator](../../../ui-docs/contracts/interfaces-utilities.md#variable-channel-critical-shear-calculator) and [ADR-0178](../../../adrs/ADR-0178-channel-critical-shear-calculator.md).

## User outcome and state coverage

Users compare three resistance curves, export numeric values and manually transfer one set of coefficients. No project state changes. The independent review passed with two low findings. Marking all invalid controls and hiding the inactive plot without JavaScript resolved both. No medium or high findings. See [security review](20261215_security_review.md).

| State or input | Expected result and evidence |
| --- | --- |
| Anonymous, no project, new page | Utilities menu and direct GET open three examples. Playwright checks the initial 21 rows, keyboard readout and CSV. |
| Legacy project without tcr_opts | Template test finds no calculator link. Public access remains available. |
| Options present but empty or populated | Actual channel template renders one protected new-tab link in both cases. No coefficients enter the URL. Browser readback confirmed null opener and empty referrer. |
| Valid edits, equal limits, positive fractional k and changed n | Immediate recalculation. Constant stress and midpoint verified. Browser checks included extreme positive exponents, resize and theme changes. |
| Empty, zero k, negative n, reversed limits, multiple invalid entries | Expected inline error at the first invalid field, all invalid fields marked, plot hidden, rows empty and download disabled. Correction or reset restores the results. Numeric fields and finite checks exclude malformed input. |
| No canvas context or JavaScript disabled | Browser test verifies table and export with no canvas. A separate scripting-disabled check found the workbook available, chart hidden and CSV disabled. |
| Other utility bookmarks and roles | Eight menu role cases, four prior pages rendered with existing two-pane layouts and active menu links. |

## Download and display evidence

The original second curve and third curve were checked alongside the first. Browser inputs produced a table and an actual [CSV download](examples.csv) with 21 rows and six columns (retained with LF line endings). Compared all 126 numbers to the workbook’s cached Fitting_curve cells A14:F34, with maximum absolute CSV difference 1.43 × 10⁻¹⁴ or less. Checked every displayed value against decimal half-up rounding. At slope 0.03 a reciprocal calculation initially put 63.75 just below the rounding tie. The bounded fraction now preserves the tie and the display reads 63.8. The smoke test guards it. An offline edit to n = 2 also passed all 21 CSV row comparisons against independently evaluated equations.

Like the Utilities QR download, this is a browser result. Successful calculations are immediately visible in the table. Invalid inputs remain visible for correction without a stale export. No server-side job, project record, archive or restoration path exists. The [workbook](../../../../wepppy/wepp/soils/resources/ChannelCriticalShear_Vs_ChannelSlope.xlsx) remains available separately.

## Visual evidence

Reviewed [desktop](desktop.png), [phone](phone.png), [desktop menu](menu-desktop.png) and [phone menu](menu-phone.png). The desktop coefficient columns align with three styled curve labels. On phones the paired fields stack under each curve, table overflow stays local and the long menu title wraps inside its panel. Improved the initial dark theme’s dim third trace and supporting text, then repeated the captures. No page overflow at 1366, 390 or 320 CSS pixels. The controls use the standard header, keyboard navigation, and theme selector.

## Verdict

Passed for the reviewed feature. Browser checks used a local Flask mount with the real blueprint, templates and static files, simulated anonymous and member contexts and a channel template fixture. No live account, production project, deployment or model run is claimed. Repository-wide status is recorded in the [tracker](../tracker.md).
