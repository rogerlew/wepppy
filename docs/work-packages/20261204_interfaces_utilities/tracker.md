# Utilities implementation tracker

## Status

Implemented on `docs/interfaces-utilities` on December 4, 2026. Microsoft Word paste with source formatting is the outstanding acceptance check. The independent correctness and security reviews have no unresolved implementation findings.

| Deliverable | Result and evidence |
| --- | --- |
| Public navigation and offline tools | Four bookmarked pages. Eight role combinations checked. The downloaded QR scanned back to its exact Unicode input. Expired JWT claims decoded locally as literal text. [Correctness review](artifacts/implementation-correctness.md) |
| Markdown conversion and clipboard | Bounded JSON, CSRF, no-store and log exclusion verified. Rich-text, plain-text and HTML-source paste passed. LibreOffice Writer 24.2.7.2 retained bold text, bullets and a hyperlink in the saved [DOCX](artifacts/clipboard/field-study.docx). No Microsoft Word session was available. |
| Shared exporter and mounted converter | 51 scoped converter tests passed. Browser downloads round-tripped with the original properties, XYZ and null geometry. Unknown CRS was explicit null. Existing omitted-CRS files retained CRS84 interpretation. [Image, parser identity and file digests](artifacts/shape/readback.json) |
| Browser and visual review | 12 Utilities route tests and 28 Interfaces regressions passed. Six Playwright cases passed in each of three sessions: anonymous, User, and Admin + Root. All four populated pages and each visible menu were recaptured after the phone layout correction. [Commands and screenshots](artifacts/browser-validation.md) |
| Privacy and recovery | Real upstream requests excluded credentials and CSRF headers. A parser outage preserved the selection for successful retry. Off-mount, redirected and missing metadata preserved the download. [Security review](artifacts/20261204_implementation_security_review.md) |

## Decisions

The [public Utilities contract](../../ui-docs/contracts/interfaces-utilities.md) governs the four pages, their processing notices, and the clipboard representations. The shared [GeoParquet writer specification](../../../wepppy/microservices/shape_converter/docs/specification.md#geoparquet-writer) applies to all service consumers. The [browser CSRF contract](../../schemas/weppcloud-csrf-contract.md#browser-client-requirements) identifies the two anonymous multipart POSTs. The local [decoder evaluation](artifacts/jwt-dependency.md) records the dependency and build decision.

## Implementation review dispositions

The [correctness reviewer](artifacts/implementation-correctness.md) verified fixes for the null-row re-import, missing static build target, and retry advice on HTTP 408 and 429. The [security reviewer](artifacts/20261204_implementation_security_review.md) verified admission before CSRF form parsing and reproducible local decoder assets. The [visual review](artifacts/browser-validation.md#visual-iteration) records the clipped phone menu and table-header corrections.

The shared writer and its regression fixtures are in `83bb8af3e`. The public application is in `681832a9e`. The final screenshot harness is in `193321652`. Reverting the writer affects future exports. Previously downloaded files retain their encoded CRS and attributes.

Planning reviews remain available for [correctness and UX](artifacts/20261204_correctness_review.md) and [security](artifacts/20261204_security_review.md). The [active plan](prompts/active/implementation.md) remains open for Word verification.

## Forest review deployment

On December 4, 2026, Forest deployed revision `b2aea4ac2` on `deploy/forest-interfaces-utilities` using its existing development checkout and service images. The deployment adds Utilities beside Forest’s existing More menu and retains the role links on that baseline. All four public URLs returned HTTP 200 over Tailscale HTTPS, and the converter reported both parsers ready. All six public browser smoke cases passed against Forest, including clipboard readback and a browser download/re-upload comparison. Microsoft Word paste remains open. [Forest MD to HTML](https://forest.tail305ec9.ts.net/weppcloud/utilities/md-to-html/)
