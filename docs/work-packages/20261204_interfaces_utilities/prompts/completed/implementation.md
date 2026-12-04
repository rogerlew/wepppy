# Deliver the four public WEPPcloud Utilities

Visitors can open Utilities on Interfaces and complete a task without signing in or creating a run. Maintain this plan under `docs/prompt_templates/codex_exec_plans.md`. The [Utilities contract](../../../../ui-docs/contracts/interfaces-utilities.md) specifies exact page paths, controls and processing notices.

## Progress

- [x] 2026-12-04 UTC — Scope, shared exporter decision and acceptance drafted.
- [x] 2026-12-04 UTC — Independent correctness, security and UX planning findings incorporated.
- [x] Implement and validate the shared header and four pages.
- [x] Verify shared exporter output and mounted service integration.
- [x] Complete screenshot iteration, scoped regression checks and implementation reviews.

- [x] Operator verified paste into Microsoft Word on Forest on December 4, 2026.

## Surprises & Discoveries

During planning, we found that the standalone service UI assumes it runs beneath its service mount. The Pure shell adds Flask CSRF headers to same-origin POSTs. The previous exporter used a fixed geometry column name and omitted the CRS field when the projection is unknown. Its reader interprets omission as OGC:CRS84.

The first mounted re-upload preserved the XYZ point in Parquet but returned HTTP 503 for its null row. Allowing null only at the row boundary fixed it. The first phone captures showed the wrapped Admin panel outside the viewport. A second pass anchored the menu to the navigation row and verified its bounds at 320 and 390 pixels.

## Decision Log

2026-12-04 UTC — The owner selected a single package and explicit null for unidentified coordinate systems. Fix the shared writer so every download has consistent meaning. Keep the existing input parser’s admitted profile. Use local decoding to keep bearer tokens in the browser and explicit Convert for server-side Markdown rendering.

2026-12-04 UTC — Bound the Markdown envelope before Flask-WTF reads form data. Use the normal Flask CSRF path for admitted JSON. Build the decoder and its MIT license from the npm lock. Accept the browser and Writer paste evidence separately and leave the Word check open.

## Milestone 1 — Public navigation and browser tools

From the repo root, register a Utilities blueprint in `wepppy/weppcloud/_blueprints_context.py`. Add public routes in `wepppy/weppcloud/routes/utilities.py`, update `wepppy/weppcloud/templates/interfaces.htm` and extend `base_pure.htm` through one shared tool layout. Expose all four bookmarked pages beneath the configured site prefix. Check keyboard order, Escape, responsive panels, shared branding and processing notices as anonymous, signed-in and dual-role visitors. Preserve existing More and Admin visibility.

Reuse `wepppy/weppcloud/static/js/qrcode.js`; scan downloaded PNGs back to the original Unicode input. Evaluate and lock Auth0 jwt-decode 4.0.0 in the frontend package, serve it locally and retain license and dependency evaluation evidence. Decode header and payload locally, mark the signature unverified and handle edits, malformed input and expired tokens. Confirm both tools work after disconnecting a loaded page and inspect network/storage with synthetic values.

## Milestone 2 — Convert Markdown and copy the result

Reuse the README editor layout and call `wepppy.markdown_render.render_markdown` directly from the public Utilities POST. Wire Convert as the sole submission trigger. Enforce bounded JSON before parsing, Flask CSRF, UTF-8 size limits and no-store responses. Display the preview without image fetches. Provide Copy formatted text with HTML and readable plain text in one clipboard item, and Copy HTML source. Compare API fragment, displayed source, literal paste and formatted paste in Word and a browser rich-text editor. Exercise invalid CSRF, oversized input/output, edits during submission, clipboard denial, and synthetic source text exclusion from logs on success and error. Check no-store and log exclusion on app-level errors raised before the route, including CSRF rejection. Record the Word client/version and actual pasted bold text, list and link.

## Milestone 3 — Export and inspect geographic files

First update the durable service spec in `wepppy/microservices/shape_converter/docs/specification.md` for shared writer behavior. In `wepppy/microservices/shape_converter/serialization.py`, keep the customary geometry name when free, choose a free column name on collision and use it consistently in the table and geo metadata. For unknown source coordinates explicitly encode null and update the warning. On re-upload explain that WGS84 conversion requires an identified source CRS. For XYZ input write dimension-aware geometry types (e.g. Point Z) and standard 3D WKB encoding. Reuse the existing point/null fixture in tests/shape_converter/integration/test_parser_ipc_semantics.py and verify the downloaded file itself re-imports with all three ordinates and the null record intact. Verify the generated artifact with PyArrow, including literal property values, geometry and primary column metadata. Re-submit that file to the real parser. Known projection inputs must reproduce the direct WGS84 conversion. The unknown projection case must preserve coordinates on export and decline reprojection. Existing omitted-field files retain their specified CRS84 interpretation.

Connect the public page directly to the existing Shape Converter `v1/inspect`, `v1/convert` and metadata endpoints under the configured public service mount. Accept ZIP and the admitted single-file GeoParquet profile. Construct fresh multipart data with only archive for inspection and archive, output_format, target_crs and response_mode for conversion. Through the actual proxy verify field names and credential-header absence for a signed-in user, including form-injected CSRF tokens. Record names or presence only. Reject off-mount metadata URLs and redirects and preserve the successful download. Exercise each of the three conversions, a retry, a superseded inspection, missing metadata and parser unavailability. Record local service image and parser readiness with the readback results. Keep download success distinct from metadata lookup failure.

## Validation, recovery and handoff

From the repository root run `wctl run-pytest tests/shape_converter/unit/test_output_serialization.py tests/shape_converter/unit/test_geoparquet_input.py tests/shape_converter/integration/test_convert_api.py` plus the point/null worker test and new Utilities route tests. Name the new route tests tests/weppcloud/test_public_utilities.py and run wctl run-pytest tests/weppcloud/test_public_utilities.py. Use the title “Public Utilities” for the scoped smoke tests and run wctl run-playwright --suite full --grep "Public Utilities" against the candidate stack. Exercise the real application and converter through the configured development proxy. Capture Interfaces and all populated tools at 1440×900 and 390×844. Check fit at 320 CSS pixels. Capture Utilities and each adjacent menu open separately for dual-role and anonymous layouts where visible. Identify theme, role, viewport and revision for each comparison, covering light/dark themes and long output. Inspect alignment, clipping, padding and focus, make adjustments and recapture the same states. Retain synthetic fixtures, succinct evidence, final captures and review dispositions in this package.

Work on the task branch. Use fresh synthetic inputs on each retry. Roll back application and service changes via their scoped commits if validation fails. Previously downloaded files cannot be corrected by a rollback. Preserve their read conventions and report the affected revision. Update the tracker, contract and implementation reviews with actual test commands and results before closing.

## Outcomes & Retrospective

The four tools and shared writer are implemented on this branch. The mounted checks include direct and round-trip downloads, offline browser processing, real parser outage recovery and clipboard readback. Scoped tests passed 51 converter cases, 12 Utilities route cases, 28 Interfaces regressions and six browser cases in each of three sessions. Both independent reviews recorded fixes and verified their dispositions. The operator confirmed Word paste. The subsequent Forest review restored Admin and verified the shared result tabs and symmetric menu spacing. See the [tracker](../../tracker.md) for the reviews, generated files, screenshots and commands.
