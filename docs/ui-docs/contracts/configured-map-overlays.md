# Configured reference overlays

Applies to newly created projects. The project config selects the reference layers available on the run page and its run-scoped GL dashboard. These layers provide geographic context only. The existing boundary continues to govern project extent admission.

## Config and project snapshot

Use an ordered list of IDs under `[map]`. For each ID read exactly one section named `[map.overlay.<id>]` from the effective creation config. Section order has no significance. Example with the complete initial Palouse definition:

```ini
[map]
overlays = ["caf-aec-2017"]

[map.overlay.caf-aec-2017]
label = "Agroecological classes (2017)"
type = "raster-tiles"
url = "https://tiles.arcgis.com/tiles/SyUSN23vOoYdfLC8/arcgis/rest/services/dynamicAec_mapTiles_20180309/MapServer/tile/{z}/{y}/{x}"
max_zoom = 15
opacity = 0.74
visible = false
credit = "USDA-ARS Cook Agronomy Farm LTAR"
credit_url = "https://www.cafltar.org/tools/agroecological-classes/"
legend_labels = ["Stable Annual Crop", "Stable Annual Crop Fallow Transition", "Stable Grain Fallow", "Irrigated", "Stable Orchard", "Dynamic Annual Crop", "Dynamic Annual Crop Fallow Transition", "Dynamic Grain Fallow", "Dynamic Orchard", "Unstable"]
legend_colors = ["#247400", "#A8A800", "#744D00", "#005BE6", "#FF0000", "#6FA800", "#FFFF00", "#E69900", "#FF7F7F", "#4F4F4F"]
```

To add a second layer, append its ID to `overlays` and supply its section in the same config. Use canonical flat string lists for IDs, legend labels and colors. Pair the two legend lists by index. Require equal nonzero lengths. ID syntax is `[a-z][a-z0-9-]*`. An absent option or empty list resolves to zero overlays. Every listed section requires all example fields as explicit values. A second ID may use the same tile origin. Validate the list, unique IDs and distinct trimmed display labels within the reference group, supported type, nonblank text, boolean visibility, finite opacity in [0,1], integer native maximum zoom in [0,30], and a nonempty ordered list of nonblank labels with six-digit hex RGB colors. Accept Web Mercator 256-pixel XYZ image pyramids, native zoom zero through max_zoom. Require one each of {z}, {x}, {y} in the path and reject other substitutions. Use public HTTPS URLs with literal hosts, no credentials, query or fragment. Limit requests to approved tile origins (initially https://tiles.arcgis.com). Treat labels and credits as plain text, and serialize page context with the template JSON encoder.

Overlay definitions belong to operator-maintained presets and defaults. Keep overlay selection, definitions and origin approvals outside user overrides, Builder inputs and config-token query parameters. Validate the explicit sections without ConfigParser DEFAULT inheritance. Reject attempts to set these reserved values in the creation request before allocating a run. Preserve supported unrelated overrides. A new ordinary Builder project has an empty list. Forks and archive restores carry their saved state through the existing copy/restore path.

Resolve the normalized values during creation before run allocation for named preset requests. Use the same validated definitions to initialize Ron. A malformed selection fails creation through the existing HTTP 400 `project_config_validation_failed` contract on the public preset creation route. Identify the section and option without echoing raw values. Store the normalized ordered list of plain objects on Ron in its normal creation lock/dump. Each object contains `id` plus the typed scalar fields above and `legend`, an ordered array of objects with string fields `label` and `color`. The flat legend lists are config-only. Both pages receive that exact array as `map.referenceOverlays` in their respective contexts. Missing snapshot means an empty list. Reading a project never reparses a newer preset or writes a migration. A snapshot fixes definitions and legend values. The publisher still controls the served imagery.

## Behavior on both surfaces

Offer a “Reference overlays” checkbox group only when the list has entries. On the run map, place the checkboxes under the existing Overlays heading in the on-map Layers picker, where users look for map layers. The inspector Layers tab displays the active legends. The dashboard uses its Reference overlays group. Initialize each from its own visible flag on page load. Selections are local to the current page. Preserve them across basemap switches, map redraws, and dashboard result/scenario changes within that page. Identity is the configured ID even when labels coincide with existing layers. Provide a keyboard-operable checkbox and associated label for each entry. When visible, show its titled legend, ordered labeled swatches and linked credit. List active reference legends topmost first alongside existing legends. Hide its legend and credit when disabled.

Draw enabled layers immediately above the basemap in config order (last entry on top), below model, boundary, and editing layers. Toggle order cannot change stacking. Use configured opacity and non-pickable tiles. Preserve drawing, hillslope selection, tooltips and analysis-layer selections. Only enabled overlays request tiles. Beyond native maximum zoom reuse the highest available level. Treat transparent imagery, HTTP 204 and tile-level HTTP 404 as empty coverage. The CAF cache returns 404 outside coverage. A successful known-coverage tile is required to qualify a new source. On a network, other HTTP or decode failure keep successful tiles, surface an accessible status scoped to that overlay, and keep other layers interactive. Disable/re-enable retries the layer and clears stale request status. Canceled requests from disabled layers do not report errors.

## Source and acceptance

Palouse ships with the single definition above, initially off. Labels, colors, native zoom and opacity derive from the published service and web map. The source is a 2017 classification. Identify, polygon summaries, management assignment, data ingestion and a batch dashboard overlay catalog are outside this release. The browser fetches visible tiles directly using CORS, credentials omitted, redirects rejected and no referrer. Use an exact normalized origin match with an operator-owned approved-origin list independent of the project data. Apply the same destination check before issuing a request from saved state. A new service on an approved origin needs only its preset definition. A new origin also needs operator approval. Credit links suppress referrers. Enabling imagery discloses the viewer’s IP and requested tile coordinates to its publisher. Omit automatic source probes on page load for disabled overlays. [CAF map](https://www.cafltar.org/tools/agroecological-classes/) · [Web map definition](https://www.arcgis.com/sharing/rest/content/items/346268d6b72e4c25a105276cb3e81edc/data?f=json) · [Service legend](https://tiles.arcgis.com/tiles/SyUSN23vOoYdfLC8/arcgis/rest/services/dynamicAec_mapTiles_20180309/MapServer/legend?f=pjson)

Acceptance requires a new Palouse project with recognizable CAF imagery and a two-overlay project on both pages. Observe A, B, both, neither, reverse toggle order, page reload, basemap change, picking, independent legends and one-source failure. Retain overlay-only extracts from the Ron readback and both page payloads, sanitized tile request observations and cropped rendered views from disposable projects. Use distinguishable overlapping test tiles to verify stacking visually.
