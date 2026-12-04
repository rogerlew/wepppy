# Interfaces Utilities implementation security review

Independent reviewer: security_reviewer, 2026-12-04 UTC. Reviewed the working candidate on `docs/interfaces-utilities`, based on `f746c34cc`. Security impact is high because the package adds anonymous upload, browser token inspection, Markdown rendering and a client-side CSRF propagation exception.

## Findings and dispositions

| ID | Severity | Observation | Disposition |
| --- | --- | --- | --- |
| IMPL-SEC-01 | Medium | Flask-WTF reads `request.form` before blueprint handlers. The initial implementation bounded the body inside the Markdown view, allowing the form parser to run first for a multipart request. | Resolved. The app registers `bound_markdown_request` before `CSRFProtect`. The guard rejects non-JSON, envelopes with a missing or excessive length and sets the per-request byte cap. The unread-stream regression in `test_public_utilities.py` covers admission order. A benign text POST received the utility's 400 before CSRF. A JSON POST without CSRF received Flask's 400. Both sent no-store. |
| IMPL-SEC-02 | Low | The initial copy of jwt-decode and its license lived in ignored build output. A clean static build needed a reproducible source. | Resolved. The lockfile pins 4.0.0 with SHA-512 integrity and zero runtime dependencies. The static builder copies the ESM module and MIT license into distribution. Both files matched the installed package byte-for-byte across dist and the served asset directory. |

## Mounted browser evidence

The loopback candidate used Gunicorn with the actual Flask app under `/weppcloud`, the development Caddyfile with local upstream names and HTTP listener, and the converter under `/utils/shape-converter/`. The reviewer logged in through the normal password and Cap widget flow using the development agent account. The rendered page reported an authenticated user and the Interfaces Admin menu was available. A fresh anonymous Chromium context exercised the same workflows. The checks below ran after the admission-order change.

- **JWT and QR.** Loaded both tools from local assets, then disconnected Chromium. An expired, unsigned synthetic JWT with Unicode and a markup-like claim decoded as literal text. Editing cleared it and a malformed input produced an inline message. QR generation enabled the PNG download offline. The claim marker and encoded token were absent from observed network URLs, bodies, headers, browser console output, local storage, session storage, document cookies and page URL. Static review found no persistence or telemetry calls in either tool.
- **Markdown.** Editing and pausing produced zero conversion POSTs. Convert produced one, returning 200 with no-store. Relative and external image references generated zero image requests and both alt text and source remained available. A raw HTML emphasis tag was excluded from the preview DOM. The mounted route returned JSON 400 for malformed JSON and missing/invalid CSRF, and 413 when UTF-8 input or rendered output exceeded the limit. Every checked response carried no-store. A unique synthetic source marker had zero matches in candidate Gunicorn stdout/stderr, Caddy stdout/stderr and the writable WEPPcloud security log after successful and rejected requests.
- **Shapefile and metadata.** Selecting the file caused zero service requests. Both contexts had a shell-injected hidden CSRF field. A test observer inside the real converter reported the parsed multipart field names and credential-header presence shown below. An injected off-mount metadata path and an injected metadata 302 each left the downloaded GeoJSON readable and produced the metadata-unavailable status. Neither contacted the off-mount destination.
- **Parser availability.** Started another process using the same image and service code with the GeoParquet parser path set to an absent file. Through Caddy, readiness identified GeoParquet as unavailable. Inspect and Convert both returned 503 `vector_converter_unavailable`, and the UI offered retry. Returning requests to the ready parser without reselecting the file downloaded `known_wgs84.geojson` with two features. [Image, parser provenance and artifact readback](shape/readback.json)
- **Valid states and retained data.** Signed-in and anonymous users could render Markdown with CSRF, inspect a ZIP and download its GeoJSON. The service continued to use its existing admission, temporary scratch cleanup, metadata cache and parser identity. The utility's retention disclosure describes temporary public metadata, including extent, field names and file fingerprints. URLs containing real tokens, clipboard contents from users and account credentials were excluded from evidence.

| Real upstream request | Multipart fields | Cookie | Authorization | X-CSRFToken | X-CSRF-Token |
| --- | --- | --- | --- | --- | --- |
| POST `/v1/inspect` | `archive` | absent | absent | absent | absent |
| POST `/v1/convert` | `archive`, `output_format`, `response_mode`, `target_crs` | absent | absent | absent | absent |
| GET `/v1/convert/metadata/{id}` | None | absent | absent | absent | absent |

## Verdict

**Security gate passed.** Both implementation findings and all three planning checks have dispositions. Open high, medium and low findings: zero. The caller controls the separately generated HTML they paste into a document. A receiving editor can load preserved image URLs on paste. Browser preview suppression was verified on the candidate. Clipboard/Word interoperability, screenshot review and the overall acceptance decision belong to the package tracker. [Planning security checks](20261204_security_review.md) · [Tracker](../tracker.md)
