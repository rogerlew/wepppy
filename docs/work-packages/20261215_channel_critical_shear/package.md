# Variable Channel Critical Shear Calculator

Opened 2026-12-15 16:51 UTC. The operator requested a specification-first replacement for the spreadsheet prompt. WEPPcloud users can compare three editable slope curves without installing a spreadsheet editor or changing a project.

## Scope and complexity budget

Faithfully reproduce the workbook equation and grid, change the optional Channel Parameters link, expose one public Utilities page, retain the source and static workbook, and export numeric CSV locally. Reuse Pure, Canvas 2D and the existing blueprint. No new dependencies, protocols, services, run state, model changes or deployment.

## Success and review gates

The [contract](../../ui-docs/contracts/interfaces-utilities.md#variable-channel-critical-shear-calculator) and [ADR-0178](../../adrs/ADR-0178-channel-critical-shear-calculator.md) govern the implementation. Verify both entry points and compare the rendered table and actual downloaded CSV to the workbook. Check static bytes, reset, invalid edits, themes and small screens. The CSV is a browser download with no project archival lifecycle. Security impact is high by public page and download scope. Require dedicated security and correctness reviews before closure.

See the [tracker](tracker.md) for progress and evidence.

## Closure notes

Closed 2026-12-15 for local calculator implementation. Contract checkpoint `30744b3cb` preceded implementation `72a610c62`. Both entry points, local graph and table, CSV and workbook paths passed scoped checks. [Correctness and visual review](artifacts/20261215_correctness_review.md) and [security review](artifacts/20261215_security_review.md) passed. See the [tracker](tracker.md) for repository-wide limitations. No deployment or integration performed.
