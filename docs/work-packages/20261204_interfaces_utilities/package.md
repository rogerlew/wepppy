# Public Utilities on Interfaces

Opened 2026-12-04 UTC. Owner: WEPPcloud maintainers. Closed 2026-12-04 after Forest review and operator confirmation of Microsoft Word paste.

## Outcome and scope

Anyone can open Utilities immediately left of More and use QR Code Generator, JWT Decoder, Shapefile Converter and MD to HTML, including from a direct bookmark. Each page shares the WEPPcloud Utilities header and explains where its input is processed. One package delivers the public pages, the Markdown conversion endpoint and shared GeoParquet writer corrections for unknown CRS, attribute collisions and 3D geometry metadata. The [Utilities contract](../../ui-docs/contracts/interfaces-utilities.md) owns behavior, processing notices and acceptance.

## Complexity budget and compatibility

Use the existing Pure shell, QR implementation, Flask app, Comrak adapter and Shape Converter mount. The only new runtime dependency budgeted is the pinned, locally served Auth0 browser decoder. Preserve the standalone converter, API field names, known CRS encodings and Admin visibility. For previously exported files with an absent CRS field the reader continues to follow GeoParquet semantics. New exports distinguish unknown CRS and preserve user attributes that collide with the geometry column name.

## Security impact and exit criteria

High. Anonymous uploads and rendering, potentially sensitive tokens and a new browser dependency require a dedicated security review. The owner accepts the package after all four tools work under the configured mount, downloaded artifacts and pasted output pass semantic checks, privacy notices match observed behavior and reviewed desktop/phone captures show the final layout. Use scoped tests. Retain independent implementation correctness and security sign-off and resolve medium/high findings before closing.

[Implementation plan](prompts/completed/implementation.md) · [Tracker and review evidence](tracker.md)
