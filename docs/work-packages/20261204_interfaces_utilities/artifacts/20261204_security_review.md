# Utilities security review

Scope: public browser tools, anonymous Markdown endpoint, uploads through the mounted Shape Converter and the frontend dependency. Branch `docs/interfaces-utilities` based on `3ad0b3307`. Planning review dated 2026-12-04 UTC. Impact: high. Implementation security gate pending. [Correctness and valid states](20261204_correctness_review.md)

## Boundaries and required evidence

| Surface | Checks to retain before release |
| --- | --- |
| Browser inputs | Synthetic JWT and QR values stay local. Inspect network, logs, storage and literal markup display. Use offline decoding and a locally served pinned dependency. |
| Anonymous and signed-in Markdown POST | Enforce bounded JSON, UTF-8 input and output limits, CSRF and safe Comrak rendering. Confirm no-store on success and failure and exclusion of synthetic source and rendered text from application logs. |
| Preview and clipboard | Prevent relative and external image requests during preview. Check formatted, plain and source representations and clipboard-denied recovery. |
| Upload and metadata requests | Inspect requests received through the real proxy using synthetic credentials. Verify the service receives no session, authorization or CSRF material and metadata remains within the configured mount. |
| File processing and disclosure | Use admitted formats and existing bounded parser, temporary scratch cleanup and metadata behavior. Compare public retention copy with service implementation and configuration. |

Re-run the security review against the implementation and retain scoped positive and negative evidence for each changed boundary. Planning review does not authorize release.

## Planning findings and disposition

Independent reviewer: package_security, 2026-12-04 UTC. All findings accepted into the plan. Implementation verification and release sign-off remain pending.

| Finding | Disposition and verification |
| --- | --- |
| SEC-01 (medium) — Shared shell can insert CSRF material into the multipart body as well as headers | Build an explicit field allowlist. Check received field names and header presence through the proxy, retain no secret values, and confirm valid and invalid Flask Markdown POSTs still exercise CSRF. |
| SEC-02 (low) — Off-mount metadata URLs or redirects | Enforce the mount on metadata fetches, test both forms of escape and verify the downloaded artifact remains available when lookup fails. |
| SEC-03 (low) — Application-level errors bypass the success handler | Check no-store and synthetic source-marker exclusion on success, invalid CSRF and application error responses. |
