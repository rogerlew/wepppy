# Utilities correctness and UX review

Scope: package and public contract on `docs/interfaces-utilities`, based on `3ad0b3307`. Stage: design review, 2026-12-04 UTC. Runtime acceptance remains open. [Contract](../../../ui-docs/contracts/interfaces-utilities.md) · [Security review](20261204_security_review.md)

## States and required observations

| State or boundary | Expected result to verify during implementation |
| --- | --- |
| Fresh anonymous, signed-in, Admin and dual-role visitors | Same public tools and valid direct links. Adjacent More and Admin behavior follows existing role rules. |
| Empty or edited inputs | Accurate status, copy/download only for the current successful result. Late requests cannot overwrite newer input. |
| QR and JWT with Unicode | Scan the actual PNG and compare decoded JSON with synthetic values. Token claims remain literal, local and visibly unverified. |
| Markdown conversion and clipboard | Compare safe Comrak HTML, preview, formatted paste and plain source. Valid text survives formatting, a rejected request or clipboard denial permits recovery. |
| Valid ZIP, supported GeoParquet and standalone clients | Open all three downloads. Compare direct GeoJSON with GeoJSON generated from the downloaded GeoParquet. Inspect geometry, attributes, CRS and metadata in the actual artifacts. |
| Legacy absent CRS and freshly exported null CRS | Existing absent-field semantics remain. New unknown-CRS output preserves original coordinates, warns and fails WGS84 normalization explicitly. |
| Unsupported input, unavailable parser or metadata lookup failure | Actionable, format-specific feedback distinguishes validation, retry and partial success. |

These utilities have no run-scoped persistence. For closeout retain synthetic source, submitted options, generated artifact and readback from its actual consumer, plus rendered UI captures and environment revision. For an unknown-CRS ZIP compare original and exported coordinates. For a geometry attribute collision compare the literal value before and after re-upload.

## Planning findings and disposition

Independent reviewers: package_correctness and package_ux, 2026-12-04 UTC. Accepted all findings below into the ExecPlan. Runtime evidence is due at implementation review.

| Finding | Disposition and verification |
| --- | --- |
| COR-01 — 3D shapefile exports can fail re-import | Reviewer read back a Point(10,20,3) export with XYZ WKB and metadata declaring Point. The service reader observes Point Z and rejects the mismatch. Milestone 3 requires matching dimension declarations, standard WKB and a real 3D/null round trip. |
| UX-01 — Responsive comparison was underspecified | Require separate open panels, matching first/final captures, role and theme labels, desktop/phone sizes and a 320px fit check. |
| UX-02 — Unknown-CRS refusal needs useful recovery | Explain that WGS84 requires an identified source CRS. Verify the warning and refusal using the actual unknown-CRS download. |
| UX-03 — Clipboard structure alone cannot establish Word behavior | Record a real Word paste and client version alongside rich-text and plain-text results. Mark outstanding if the client is unavailable. |
