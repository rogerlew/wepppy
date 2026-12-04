# Utilities implementation tracker

## Status

2026-12-04 UTC — Package scoped; implementation pending. The [active plan](prompts/active/implementation.md) owns the milestones.

| Deliverable | Status | Acceptance evidence |
| --- | --- | --- |
| Public navigation, branding and browser tools | Planned | Role matrix, network observations, decoded PNG and JWT |
| Markdown converter | Planned | Explicit POST, formatted and literal clipboard results, privacy checks |
| Converter and GeoParquet fixes | Planned | Mounted service downloads and round-trip metadata/attribute checks |
| Layout iteration and implementation review | Planned | Before/after captures and scoped test results |

## Decisions

2026-12-04 UTC — Include the shared exporter corrections in this package. Owner approved explicit null for an unidentified coordinate system. See the [export contract](../../ui-docs/contracts/interfaces-utilities.md#geoparquet-export-with-unknown-coordinates).

## Review

[Correctness and UX](artifacts/20261204_correctness_review.md) · [Security](artifacts/20261204_security_review.md)

## Review disposition

2026-12-04 UTC — Correctness, UX and security agents completed planning review. The plan now covers XYZ and null geometry round trips, actionable unknown-CRS recovery, viewport-specific screenshots, manual Word paste, multipart credential exclusion, metadata redirect handling and privacy on error paths. Implementation and release verification remain open.
