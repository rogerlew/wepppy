# Independent implementation correctness review

Reviewed the task branch derived from `f746c34cc` on December 4, 2026. Reviewed the Flask blueprint, templates, JavaScript clients, dependency build, shared writer, parser-output validation and generated files. The corrected converter and browser tools passed the checks below. A Microsoft Word paste remains open.

## Findings and dispositions

| Finding | Disposition |
| --- | --- |
| High · COR-I01. Re-uploading an actual Point Z and null-row download returned HTTP 503. The Python boundary tried to validate the null row as a geometry object. | Fixed in `convert.py` at the top-level row check. Nested geometry and numeric validation are preserved. The existing point/null test now submits the actual download, checks standard WKB type 1001, two colliding text fields, three ordinates and the null geometry. Repeated the mounted round trip using a fresh synthetic archive. |
| High · COR-I02. The local decoder module and license lived in a gitignored vendor directory. A fresh distribution needed a build step to recreate them. | The frontend build now copies the pinned package's ESM entry point and license into the production vendor bundle. Verified the build targets, local module URL and offline decoding. |
| Low · COR-I03. HTTP 408 and 429 displayed advice about repairing the selected file. | The client now instructs the visitor to retry with the same file. Injected each status into a browser inspection, checked the filename was preserved and completed the following inspection through Caddy. |

## Mounted converter readback

The candidate used the Compose development service with its configured UID 10001, read-only root, scratch tmpfs and candidate Python sources. The development Caddy route stripped `/utils/shape-converter/` and forwarded the prefix. The readiness endpoint reported both parsers available and verified binary binding. Image and parser digests, selected options, returned filenames, warnings and download hashes are in the [readback](shape/readback.json).

The [known ZIP](shape/known.zip) contains a synthetic EPSG:32611 point and a null geometry. Fiona read the point at (580174.2598424428, 4872358.885429497, 321.5). Both source properties named `geometry` and `geometry_1` retained their literal text. PyArrow found one WKB column named `geometry_2`, listed under that primary name in the geo metadata. Its geometry type was `Point Z`; its WKB type was 1001. The [actual GeoParquet](shape/known.geoparquet) re-uploaded to produce the same feature data as the direct conversion, including longitude −116, latitude 44, elevation 321.5, all twelve properties and the null record. [Direct GeoJSON](shape/direct.geojson) · [Round-trip GeoJSON](shape/roundtrip.geojson)

The [ZIP without a projection](shape/unknown.zip) produced unchanged coordinates and an explicit null CRS with a warning. Submitting the [download](shape/unknown.geoparquet) for WGS84 returned HTTP 400 with the identified-CRS requirement. For the legacy case, we removed only the CRS declaration from the metadata of a [WGS84 export](shape/wgs84.geoparquet). The [legacy file](shape/legacy.geoparquet) re-imported as OGC:CRS84 and produced [matching features](shape/legacy.geojson).

## Scoped test run

From the candidate root, the following invocation used executables and adjacent JSON provenance copied from the candidate service. Both parser source inventories matched during preflight. The receipt `1afe567366c34be389f9cdab4b01c9cb` recorded unchanged source and runtime, exit 0. Pytest reported 51 passed in 22.53 seconds and two dependency deprecations.

```sh
wctl run-pytest --profile native \
  --shape-parser "$PWD/.wctl-test-runs/utilities-review/shape_parser_cli" \
  --geoparquet-parser "$PWD/.wctl-test-runs/utilities-review/geoparquet_parser_cli" -- \
  tests/shape_converter/unit/test_output_serialization.py \
  tests/shape_converter/unit/test_geoparquet_input.py \
  tests/shape_converter/integration/test_convert_api.py \
  'tests/shape_converter/integration/test_parser_ipc_semantics.py::test_real_worker_output_semantics_and_cleanup[point_null-geojson]' \
  'tests/shape_converter/integration/test_parser_ipc_semantics.py::test_real_worker_output_semantics_and_cleanup[point_null-geoparquet]'
```

## Independent browser and clipboard readback

Chromium 141.0.7390.37 loaded each local tool from the mounted site, then went offline. The downloaded QR scanned with libzbar to the exact 39 UTF-8 input bytes including a line break, URL parameters and an emoji. Editing disabled download and an over-capacity value produced an error. JWT decoding recovered the expired claim set including literal markup and Unicode. Editing cleared the previous result and a five-part token produced an error. Neither page initiated a request during the offline actions. [Downloaded PNG](clipboard/reviewer-qr.png) · [QR input](clipboard/reviewer-qr-input.txt)

1. Opened the mounted MD to HTML page in headed Chromium under an isolated Xvfb display and entered **Field study**, a blank line, and a two-item list containing a link to the survey note. Converted once and chose **Copy formatted text**.
2. Read one clipboard item with `text/html` exactly equal to the [displayed fragment](clipboard/field-study.html). The plain representation read `Field study\n\nFirst observation\nRead the survey note.`. Pasted with Ctrl+V into a textarea and a browser contenteditable. Verified paragraph spacing in plain text, bold text, two list items and the expected link target in rich text.
3. Opened a new LibreOffice Writer 24.2.7.2 document on the same X display. Used Writer's ordinary Paste command via UNO, saved as DOCX, and reopened the ZIP/XML. The “Field study” run used the Strong style with bold enabled, both list paragraphs referenced a bullet numbering definition, and “survey note” had an external hyperlink relationship to the expected HTTPS URL. [Resulting document](clipboard/field-study.docx)
4. Chose **HTML source** and **Copy HTML source** in the original browser and pasted into an empty textarea. The pasted characters matched the complete fragment.

The host provides LibreOffice Writer. Verification in the requested Microsoft Word client still requires an available Word session with source formatting enabled.
