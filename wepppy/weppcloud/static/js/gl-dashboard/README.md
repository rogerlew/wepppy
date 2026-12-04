# gl-dashboard Module Contracts

> Boundaries for the modularized gl-dashboard bundle. See also `wepppy/docs/ui-docs/gl-dashboard.md` for the user-facing spec.

## Module Responsibilities (post-refactor)
- **config.js** — Constants (colormaps, layer defs, graph defs); pure exports.
- **colors.js** — Colormap + normalization helpers; pure; no DOM/deck.
- **state.js** — Central mutable state + subscriptions; no DOM/deck.
- **scenario/manager.js** — Scenario + comparison switching, base data loads, diff ranges; injected callbacks for apply/legend updates.
- **data/query-engine.js** — Query Engine HTTP helpers (sitePrefix-aware).
- **data/wepp-data.js** — WEPP stat/yearly/event fetchers, ranges, base/comparison loads; uses injected Query Engine and picker helpers.
- **data/rap-data.js** — RAP summary refresh + active layer selection.
- **data/openet-data.js** — OpenET summary refresh for monthly layers (base-only).
- **ui/graph-mode.js** — Graph mode/layout controller; year-slider placement; idempotent sync; DOM guarded.
- **ui/year-slider.js** — Slider controller (init/show/hide/playback); DOM guarded.
- **ui/month-slider.js** — Slider controller for monthly layers (OpenET); DOM guarded.
- **graphs/timeseries-graph.js** — Canvas graph controller; DOM-bound to panel/canvas.
- **graphs/graph-loaders.js** — Graph data loaders (Omni/RAP/WEPP/OpenET); no DOM/deck.
- **layers/detector.js** — Overlay detection (raster/vector) with fetch; no DOM/deck. D8 Direction expects `dem/wbt/flovec.wgs.tif` via download routes and reads `WEPP_CELL_SIZE_M` from gdalinfo metadata.
- **layers/orchestrator.js** — Detection sequencing + state wiring; no DOM.
- **layers/renderer.js** — Sidebar controls and channel selection. The factory delegates ordered section construction to `layers/layer-sections.js`, legend rendering and editing to `layers/legends.js`, and the raster tolerance control to `layers/rusle-tolerance.js`. Each renderer instance uses the callbacks and state supplied by the dashboard.
- **map/layer-values.js** — Feature identity, visible overlay selection and shared summary value readers.
- **map/layer-tooltips.js** — Hover precedence, measure labels, units and precision for feature and raster tooltips.
- **map/layers.js** — Deck layer builders, legend helpers and the public layer utility factory. D8 Direction renders a hot-pink IconLayer sized in meters and uses WhiteboxTools D8 pointer mapping.
- **map/controller.js** — deck.gl wrapper for view state + layer stack.
- **map/raster-utils.js** — GeoTIFF/SBS loaders, gdalinfo fetch; sitePrefix-aware.
- **gl-dashboard.js** — Orchestrator wiring: imports, DI, DOM lookups, event binding, initializeDashboard, global hooks.

## Combined watershed collection entry

`combined-viewer.js` is the focused DOM/Deck.gl controller for the two combined
viewer URL variants. `combined-viewer-data.js` handles native averaged LOSS
queries, complete WEPP/Topaz joins, unit conversion and share URLs. These reuse
`map/controller.js`, `map/basemap-controller.js`, `batch-keys.js` and the existing
colormaps without coupling arbitrary legacy collections to BatchRunner state.
Keep the loaded FeatureCollection identity stable across color/unit updates so
Deck.gl can reuse geometry. See the [operator and contract guide](../../../../../docs/dev-notes/combined-watershed-viewer.md).

## Critical Conventions
- All fetches honor `ctx.sitePrefix` (browse/gdalinfo/query-engine) to avoid missing-run errors.
- `syncGraphModeForContext()` must be idempotent (context-key guard) to prevent applyLayers/graph mode loops.
- Year slider placement: climate/OpenET Yearly/outlet graphs → bottom; RAP/WEPP Yearly → top; cumulative/omni → hidden; hide when no timeline context.
- Monthly slider: OpenET-only and only when the graph context resolves to OpenET; hide for Omni/Cumulative/Climate/WEPP Yearly even if OpenET remains selected.
- OpenET overlays/graphs are base-only; use `postBaseQueryEngine` even when a scenario is selected.
- Module cache-busting: `gl-dashboard.js` appends its own query string to module imports; `state.js` merges defaults into `window.__GL_DASHBOARD_STATE__` to prevent split-state bugs when modules are cached out of sync.
- Guard DOM operations (sliders, graph panel, buttons) so partial renders/tests do not throw.
- Use injected callbacks/state (`getState`, `setValue`, `applyLayers`, etc.); avoid new globals.
- Query Engine endpoints are root-scoped (`/query-engine/...`); do **not** prepend `ctx.sitePrefix` when calling them.
- Detection failures for expected absences stay console-only; do not surface UI banners/toasts for missing rasters.
- Scenario selector only affects map overlays (landuse/soils/WEPP layers); graphs use their own scenario list and loaders.
- Base scenario labels: default to “Undisturbed”; switch to “Burned” when an SBS map is detected. UI (scenario display/select + base graph series) reflects this label.
- Omni scenarios use the same watershed delineation as base (subcatchments/channels/topaz + WEPP IDs); scenario switches reuse existing geometry instead of redrawing hillslopes.
- Channel overlays (Channel Order + WEPP channels + WEPP Yearly channels) share the `wepp-channel-overlay` radio group and must clear each other.
- Channel layers require `channelsVisible`; channel labels require both `channelsVisible` + `channelLabelsVisible`.
- WEPP Yearly legend max edits are user overrides by mode and must persist across year slider changes until the user changes them again.
- D8 Direction overlay is WBT-only: it consumes `dem/wbt/flovec.wgs.tif` (EPSG:4326) plus `WEPP_CELL_SIZE_M` metadata for meter sizing. The pointer mapping follows the WhiteboxTools grid (`64 128 1 / 32 0 2 / 16 8 4`).

## Module Contracts (injection signatures)
- `createScenarioManager({ ctx, getState, setValue, setState, postQueryEngine, postBaseQueryEngine, fetchWeppSummary, weppDataManager, onScenarioChange, onComparisonChange })`
- `createGraphModeController({ getState, setValue, domRefs, yearSlider, monthSlider, timeseriesGraph, onModeChange })`
- `createYearSlider({ el, input, valueEl, minEl, maxEl, playBtn })`
- `createMonthSlider({ el, input, valueEl, minEl, maxEl, playBtn, formatLabel })`
- `createWeppDataManager({ ctx, getState, setValue, setState, postQueryEngine, postBaseQueryEngine, pickActiveWeppEventLayer, WEPP_YEARLY_PATH, WEPP_LOSS_PATH })`
- `colors.js` exports: `normalizeModeValue`, `resolveColormapName`, `hslToHex`, `soilColorForValue`, `hexToRgbaArray`, `rgbaStringToArray`, `normalizeColorEntry`, `createColorScales`, `viridisColor`, `winterColor`, `jet2Color`, `divergingColor`, `rdbuColor`

## Common Pitfalls
- Forgetting `await` on detector/data calls leaves overlays empty with no error.
- Bypassing state setters (direct mutation) skips subscribers and legends/apply updates.
- Recomputing legends/tooltips in the renderer: consume payloads from `map/layers` instead.
- Comparison mode relies on base data + diff ranges; ensure `weppDataManager` is injected into scenario manager.

## Adding New Layers or Graphs
- **Map layers (raster/vector):**
  - Add paths/labels to `config.BASE_LAYER_DEFS` (rasters) or implement a detector that fetches summaries/geojson and returns layer descriptors with `visible` flags.
  - Keep detection pure (no DOM); wire it through `layers/orchestrator.js` and update state via `setState`.
  - Extend `map/layers.js` with a builder for the new layer type and map/layer-tooltips.js for hover text; update renderer legend handling only if format changes.
  - Ensure URLs use `buildBaseUrl`/`buildScenarioUrl` and include `ctx.sitePrefix`.
  - Update smoke tests to assert the layer appears in the sidebar and toggles affect legends/deck layer stack.
- **Graph layers (graphs list):**
  - Add entries to `config.GRAPH_DEFS` with keys/labels.
  - Provide a loader in `graphs/graph-loaders.js` (use Query Engine helpers; avoid DOM).
  - Register graph activation in the orchestrator and ensure `graph-mode` handles context/layout; update legends if new sources impact diverging/slider placement.
  - Add Playwright coverage for the new graph selection and expected layout (mode + slider).

## Troubleshooting + Testing
- Syntax check: `node --check wepppy/weppcloud/static/js/gl-dashboard.js`.
- Playwright smoke (run from `wepppy/weppcloud/static-src`):
  - `GL_DASHBOARD_URL="https://forest.tail305ec9.ts.net/weppcloud/runs/minus-farce/disturbed9002_wbt/gl-dashboard" npm run smoke -- tests/smoke/gl-dashboard-*.spec.js`
  - `GL_DASHBOARD_URL="https://forest.tail305ec9.ts.net/weppcloud/runs/walk-in-obsessive-compulsive/disturbed9002_wbt/gl-dashboard" npm run smoke -- tests/smoke/gl-dashboard-*.spec.js`
- Targeted checks: graph-modes (layout/slider), layers (subcatchment labels toggle, rasters detected), diverging legend in comparison runs.
## Querying Omni Scenario Data

**CRITICAL**: Scenario data is queried via the `scenario` body parameter, NOT URL path manipulation.

### Architecture

The query flow for scenarios:

1. **Frontend**: `scenarioPath(scenario)` builds a path like `_pups/omni/scenarios/mulch_30`
2. **HTTP Helper**: `postQueryEngineForScenario(path, payload)` extracts the scenario name from the path and adds `{ scenario: "mulch_30" }` to the request body
3. **Server**: Extracts `scenario` from body and passes to `resolve_run_context()`
4. **Query Engine**: Resolves `{run_root}/_pups/omni/scenarios/mulch_30/` and overlays scenario parquet files

### Correct Usage

```javascript
// In graph-loaders.js - use scenarioPath() + postQueryEngineForScenario()
const path = scenarioPath(scenario);  // "_pups/omni/scenarios/mulch_30"
const result = await postQueryEngineForScenario(path, payload);
```

### Common Mistakes (AVOID)

```javascript
// ❌ WRONG: Appending scenario path to URL - server will reject with 400
const url = `${baseUrl}/_pups/omni/scenarios/mulch_30/query`;
await fetch(url, { body: JSON.stringify(payload) });

// ❌ WRONG: Using postQueryEngine with modified URL
await postQueryEngine(payload, `${prefix}/_pups/omni/scenarios/mulch_30`);
```

### Debugging Identical Scenario Data

If boxplots/cumulative graphs show identical values for all scenarios:

1. **Check browser DevTools Network tab**: Verify requests include `"scenario": "name"` in the body
2. **Verify server log**: Confirm `scenario=name` is logged in resolve_run_context calls
3. **Test directly with curl**:
   ```bash
   # Base (no scenario)
   curl -X POST /query-engine/runs/RUNID/CONFIG/query \
     -d '{"datasets": ["wepp/output/interchange/loss_pw0.hill.parquet"]}'

   # Scenario (should return different data)
   curl -X POST /query-engine/runs/RUNID/CONFIG/query \
     -d '{"scenario": "mulch_30_sbs_map", "datasets": ["wepp/output/interchange/loss_pw0.hill.parquet"]}'
   ```
4. **Verify scenario directory exists**: `ls -la {run_path}/_pups/omni/scenarios/mulch_30_sbs_map/`

### Related Files

- `data/query-engine.js` - HTTP helpers including `postQueryEngineForScenario()`
- `graphs/graph-loaders.js` - `scenarioPath()` and scenario data loading
- `wepppy/query_engine/README.md` - Server-side scenario query documentation
- `wepppy/query_engine/app/server.py` - Server endpoint implementation

## Flow-duration graph

`graphs/flow-duration-data.js` owns daily validation, m³/s conversion, independent
Weibull populations and page-local raw/ranked caches. Query projections preserve
nonfinite tokens as VARCHAR; no row limit or common-date join is applied.
`graphs/flow-duration-controls.js` uses dashboard state for source/year/x-scale.
`graphs/flow-duration-renderer.js` handles numeric probability axes, inverse-log
hover, stable legend visibility and keyboard/touch inspection inside the shared
graph host. It does not reuse calendar years as probability coordinates.

`routes/gl_dashboard_flow_duration.py` supplies read-only source readiness and
translated outlet IDs through the authorized page bootstrap. Daily files and
catalog root/entries must belong to the named scenario. Shared topology may
resolve to its authorized parent project; it must not escape that project.
Missing optional state never takes down the rest of the dashboard. Source
replacement during a page session requires reload; bootstrap checks are a
snapshot, not a query-time race guarantee.

Canonical behavior and rationale:
[flow-duration contract](../../../../../docs/ui-docs/contracts/gl-dashboard-flow-duration-contract.md).
Focused tests: `wctl run-npm test -- --runInBand flow-duration` and
`wctl run-pytest tests/weppcloud/routes/test_gl_dashboard_flow_duration.py`.
Browser test: `tests/smoke/gl-dashboard-flow-duration.spec.js`; optionally set
`FDC_ORACLE_PATH` to a direct-source oracle JSON for numerical integration checks.

The shared map controller accepts optional `eventRecognizerOptions` at Deck construction. Only the standalone combined viewer supplies a five-second stationary-click allowance for measured software-GPU picking delays; other callers preserve Deck defaults. See the combined-viewer contract for the gesture rationale and keyboard alternative.

The bootstrap also supplies `observed` readiness and narrow daily records from
`observed/observed.csv`. Its zero-based Julian is normalized to one-based and
empty flow cells become null. Both source choices share the full-record Observed
curve, using project totalwatsed3 maximum Area for depth-to-discharge conversion.
`includeObserved` defaults false. Canonical Omni children use their parent
project's observation and area; simulated sources remain scenario-owned. Reads
are capped at 16 MiB and 100,000 rows with explicit rejection, never truncation.
No model-fit computation or query-catalog refresh is required. Reload after
uploads change. No run files are written by this feature.

## WEPP-WQ

The baseline dashboard discovers run-local daily chemistry after ordinary project authorization. The map and Omni graph share the measure definitions and annual Query Engine summaries in `data/water-quality.js`. It reads the validated full-period OFE shape before selecting surface or deepest-layer rows, then combines complete OFEs by modeled area. All Years groups by calendar year and hillslope in a single query per target and measure. The client caches those annual summaries for reuse when the statistic changes. `ui/water-quality.js` owns the two views, matched scenario population and keyboard inspection. [Display contract](../../../../../docs/ui-docs/contracts/gl-dashboard-wepp-wq.md)

## Physical MOFE event water

Selected and comparison event P/ET use local OFE area weighting. Event Q selects
the known terminal OFE separately for each native hill, then combines volumes
and full native footprints after feature mapping. Full-source topology is read
before date filtering. Missing/duplicate terminals or invalid geometry/fluxes
remain unavailable through ranges, differences, colors and tooltips. The emitted
payload uses Query Engine dataset0's bound relation for topology subqueries;
`test_gl_dashboard_et_sql.py` executes both builders' SQL against real DuckDB.
See the [water aggregation contract](../../../../../docs/schemas/hillslope-water-aggregation-contract.md).

## Roads detachment and output scope

`roads.js` owns the optional Roads request state, centerline layer, literal-text
tooltip/details/table, jet2 numeric legend and scope URL serialization. It consumes
one authorized `resources/roads.json?view=detachment` response; do not split its
geometry/CRS/manifest/profile reads in the browser or use query-engine's global
unavailable latch for optional Roads reads. The route helper `routes/nodb_api/_roads_detachment.py`
materializes the response inside the existing shared current-result guard.

Scope navigation reloads the existing `output_scope` URL with a whitelisted
display snapshot in the hash. Restore data-driving preferences before detection,
then apply visible selections through their normal data activation paths. Do not
restore cached data, map scenario/comparison state or unsupported Flow Duration
into Roads scope. `roads=on` is used by the Roads results entry; the scope selector
preserves the independently selected visibility.

Current-root query lifecycle failures invalidate the scoped scene and preserve the
server recovery guidance. Named child/contrast failures remain graph-local; graph
loaders rethrow lifecycle errors without caching empty series. An empty scenario
path still addresses the current root and must retain root invalidation.

Focused regressions: `tests/nodb/mods/test_roads_detachment_view.py`, route tests
for Roads/GL Dashboard, and `__tests__/roads.test.js`. Live smoke accepts
`GL_DASHBOARD_ROADS_URL` and runs `tests/smoke/gl-dashboard-roads.spec.js`. It checks
actual generated summary/geometry propagation, numerical aggregation, keyboard
details and both scope directions. The canonical behavior is
[Roads GL dashboard contract](../../../../../docs/schemas/roads-gl-dashboard-contract.md).

## Forest Service basemap contract amendment

[FSBASE-01](../../../../../docs/ui-docs/contracts/forest-service-basemap-contract.md)
governs the optional vector basemap, default/state preservation, credit, and
loading/failure lifecycle. Preserve the raster factory used by combined-viewer.js
without requiring a vector renderer for its OSM-only definitions.

The implementation injects the shared `WCForestBasemap` adapter into the dashboard
basemap controller. `createBaseLayer('forestService')` returns no raster layer;
Deck's onAfterRender keeps the passive underlay synchronized. The optional adapter
argument leaves the OSM-only combined viewer's raster factory unchanged. Unknown
interactive keys are no-ops; initial unknown keys resolve to Terrain.

Operator checks: style/tile/font/sprite failures show “Forest Service basemap
unavailable. Choose another basemap.” Inspect browser requests to the official
service and same-origin `static/vendor/maplibre/` assets. Retry by switching away
and back. Rebuild controller and landing exports together; use the normal
frontend rollout/reload workflow. Rollback restores package-owned source and
regenerates those assets; no project migration, proxy, or CSP change is involved.

### Query catalog preparation

The standard dashboard uses `data/query-engine.js` for result queries. It shares
one catalog readiness wait per target, including base and scenario comparisons.
The surrounding map can render during the wait. A pending SQL response
restarts the target's readiness check. Leave retries in the shared client and
preserve preparation errors until the affected UI can reload the work.

See the [GL catalog readiness contract](../../../../../docs/ui-docs/contracts/gl-catalog-readiness-contract.md).
