# weppcloud integration spec for Culvert_web_app
> Draft integration spec for connecting Culvert_web_app (culvert-at-risk.org) to wepp.cloud.
> Context source: docs/culvert-at-risk-integration/AGENTS.Culvert_web_app.md

## Context
- Culvert_web_app runs in the same rack as wepp.cloud with 10G connectivity.
- Culvert_web_app currently has a nonfunctional WEPP integration (placeholders only).
- We need a wepp.cloud API that accepts processed culvert inputs, runs WEPP per culvert, and returns artifacts for download.
- Initial focus: working integration with a simple auth model; later: long-lived JWT + webhooks for RQ jobs.

## Goals
- Provide a wepp.cloud API endpoint to accept a culvert project payload (processed DEM + culvert/watershed data).
- Kick off an RQ job that runs delineation for each culvert using WhiteboxToolsTopazEmulator, builds landuse, and soils, stochastic PRISM revision climates, and runs WEPP
- Persist and expose standardized artifacts for download by Culvert_web_app.
- Return an RQ job id for status polling.

## Non-goals
- Implementing Culvert_web_app changes (we provide payload spec and documentation for integration).
- Replacing Culvert_web_app's existing ws_deln pipeline.
- Final auth model (JWT + webhook registration) or full user auth alignment.
- Tracking Culvert_web_app end-user identity inside wepp.cloud (culvert app remains the system of record).

## Assumptions
- Culvert_web_app will do the initial hydro-enforcement, DEM conditioning, road burn/breach, and culvert watershed identification.
- Culvert_web_app will send a single ZIP payload with standardized contents and no shapefile sidecars.
- Inputs are delivered as GeoJSON + GeoTIFF, not ESRI shapefiles.
- wepp.cloud is authoritative for WEPP execution and artifact storage.

## Storage layout and naming
- Batch root: `/wc1/culverts/<culvert_batch_uuid>/`.
- Extract payload to `/wc1/culverts/<culvert_batch_uuid>/`.
- Canonical DEM path: `/wc1/culverts/<culvert_batch_uuid>/topo/breached_filled_DEM_UTM.tif`.
- Each culvert is a canonical weppcloud project at `/wc1/culverts/<culvert_batch_uuid>/runs/<culvert_id>/`.
  - DEM symlink/VRT: instead of fetching/copying the DEM for each culvert project, create a per-run DEM reference. When cropping is disabled, symlink `/dem/dem.tif` → `/topo/breached_filled_DEM_UTM.tif`. When cropping is enabled, build `/dem/dem.vrt` using a shared crop window and persist crop metadata for downstream VRTs (see DEM symlink manager below).
- `_base` project initialization: `culvert.cfg` specifies a `base_runid` key pointing to a template project that gets copied to `/wc1/culverts/<culvert_batch_uuid>/_base/`. This mirrors the BatchRunner pattern and stages shared parameters and defaults.

## End-to-end flow (proposed)
1. User creates a project in Culvert_web_app.
2. User uploads a high-res DEM (optional) and culvert/road inputs.
3. Culvert_web_app runs hydro-enforcement and identifies culvert watersheds.
4. Culvert_web_app packages outputs into a ZIP and POSTs to wepp.cloud API.
5. wepp.cloud validates payload, creates batch root, enqueues an RQ job, returns job id.
6. Culvert_web_app polls job status; on completion, downloads artifacts.

## API surface (wepp.cloud)
### POST /rq-engine/api/culverts-wepp-batch/
Create a batch and enqueue a culvert WEPP job. Implemented in rq-engine to avoid weppcloud 30s timeout enforcement for blocking workers.
Heavy topo generation (flovec/netful pruning/chnjnt) runs inside the RQ job, not the API handler, so the API stays fast and resilient under load.

Request (multipart/form-data):
- file: `payload.zip` (required; `payload.zip` is the preferred form key, but `payload` / `file` are accepted aliases)
- optional form fields: `zip_sha256` (string), `total_bytes` (int as string)

Response (JSON):
- job_id (standard RQ response payload)
- culvert_batch_uuid
- status_url: `/rq-engine/api/jobstatus/{job_id}`
- browse_token: batch-scoped bearer JWT for `/weppcloud/culverts/<culvert_batch_uuid>/*` browse/download access
- browse_token_expires_at: JWT `exp` (Unix timestamp seconds)

### POST /rq-engine/api/culverts-wepp-batch/{batch_uuid}/retry/{point_id}
Retry a single culvert run within an existing batch (flake-checking runs). The server removes the existing run directory and enqueues a fresh `run_culvert_run_rq` job.

Response (JSON):
- job_id
- culvert_batch_uuid
- point_id
- status_url: `/rq-engine/api/jobstatus/{job_id}`
- browse_token
- browse_token_expires_at

### POST /rq-engine/api/culverts-wepp-batch/{batch_uuid}/finalize
Enqueue the culvert batch finalizer to rebuild rollup artifacts after one or more retries complete.

Response (JSON):
- job_id
- culvert_batch_uuid
- status_url: `/rq-engine/api/jobstatus/{job_id}`
- browse_token
- browse_token_expires_at

### Job status (existing)
Use existing RQ engine endpoints instead of custom status routes:
- `/rq-engine/api/jobstatus/{job_id}`
- `/rq-engine/api/jobinfo/{job_id}` (if richer metadata is needed)

`jobstatus` is open by default and is governed by `RQ_ENGINE_POLL_AUTH_MODE`:
`open` accepts anonymous polling, `token_optional` accepts anonymous polling
but validates a supplied bearer token, and `required` requires a bearer token
with `rq:status`. These modes and the existing polling rate limit are unchanged.

Successful `jobstatus` responses may contain an optional advisory `queue`
object. It reports the one-based current Redis-list rank of the earliest queued
member in the requested registered job tree. A Culvert root that has already
started or finished may therefore report a queued `jobs:*` per-culvert child or
the dependent finalizer in `batch`; it does not have to report the root ID.
The object contains `rank`, `jobs_ahead`, `name`, `position_job_id`, the exact
`basis` value `next_queued_job_in_tree`, and UTC `observed_at`. Treat it as a
current advisory snapshot, not an ETA or promise. It is optional and may be
absent for terminal/started-only/deferred-only/scheduled-only trees, mixed or
missing queue origins, or normal status/Redis races. Never infer failure or job
loss from its absence. Use `status` for the RQ lifecycle and `batch`, when present,
for result settlement.

Production polling runs in `open` mode. Clients should poll the returned
`status_url` without a bearer token.
The renewed `culvert-batch-submit-90d` service JWT has only
`culvert:batch:submit`. Its registered `culvert_runner` access also permits
Culvert batch cancellation. Retry and authenticated polling require
independently authorized scopes. Use the returned `browse_token` only for
batch artifacts.

Use `progress` for live RQ job counts and a version-1 `batch` for settlement and
download decisions. See the [client integration guide](dev-package/README.md#get-rq-engineapijobstatusjob_id)
for a production response and the UI decision flow.

### Artifacts access (existing)
Use the browse service for listing/downloading artifacts instead of a culvert-specific endpoint.

**Browse service URL scheme:**
- Batch root browse: `/weppcloud/culverts/<culvert_batch_uuid>/browse/`
- Per-culvert browse: `/weppcloud/culverts/<culvert_batch_uuid>/browse/runs/<culvert_id>/`
- Direct file download: `/weppcloud/culverts/<culvert_batch_uuid>/download/runs/<culvert_id>/<path>`

Send `Authorization: Bearer <browse_token>` for browse/download access. `browse_token` is a batch-scoped service JWT (`token_class=service`, `service_groups` includes `culverts`, and `runs` includes the batch UUID).

This scheme mirrors the existing `/runs/{runid}/{config}/browse/` pattern. The same approach is used for the batch runner (`/weppcloud/batch/{batch_name}/browse/`).

### DevOps system-engineering guidance
- Keep rq-engine as a thin API layer (upload, validation, extraction, enqueue, respond).
- Run CPU/IO-heavy work (topo generation, pruning, WEPP runs) inside RQ workers to avoid request timeouts and keep interactive workers responsive.
- Prefer idempotent batch steps in RQ so retries can resume without re-uploading payloads.

## Live code path (retained policies; before original-outlet amendment) (current)
This is the concrete request-to-run flow in the current codebase (paths shown for clarity):
1. **API ingest + enqueue:** `wepppy/microservices/rq_engine/culvert_routes.py::culverts_wepp_batch`
   - validates payload, extracts ZIP, writes `batch_metadata.json`
   - enqueues RQ job `run_culvert_batch_rq(culvert_batch_uuid)`
   - returns the parent RQ job ID without creating or mutating `culverts_runner.nodb`
2. **Batch topo + fan-out:** `wepppy/rq/culvert_rq.py::run_culvert_batch_rq`
   - creates/loads `CulvertsRunner` and persists the parent RQ job ID
   - generates `flovec.tif` + `netful.tif`
   - prunes short streams → builds Strahler order → prunes order (binary output on final pass)
   - regenerates `chnjnt.tif` and generates `chnjnt.streams.tif` for fallback streams
   - orders `run_ids` by descending watershed area (LPT)
   - enqueues per-run jobs `run_culvert_run_rq` with 1s delay between submissions (reduces VRT file contention)
3. **Per-run setup:** `wepppy/rq/culvert_rq.py::run_culvert_run_rq`
   - requires the parent-initialized `CulvertsRunner` and matching `culvert_batch_uuid`
   - calls `CulvertsRunner.create_run_if_missing` to create/sync run dirs and symlinks
   - writes results only to the run-local `run_metadata.json`; it does not mutate shared `_runs`
4. **Stream selection per run:** `wepppy/nodb/culverts_runner.py::CulvertsRunner.create_run_if_missing`
   - rasterizes the watershed polygon to `dem/target_watershed.tif`
   - checks for stream pixels inside the watershed boundary
   - if none, falls back to `topo/streams.tif` and uses `topo/chnjnt.streams.tif`
   - otherwise uses `topo/netful.tif` + `topo/chnjnt.tif`
5. **Culvert point validation:** `wepppy/rq/culvert_rq.py::_process_culvert_run`
   - validates the culvert point is inside the watershed polygon using `WatershedFeature.contains_point`
   - on failure, writes `run_metadata.json` with `CulvertPointOutsideWatershedError` and skips modeling
   - enforces `culvert_runner.minimum_watershed_area_m2` when `area_sqm` is present (fails with `WatershedAreaBelowMinimumError`)
6. **Per-run stream junction generation:** `wepppy/rq/culvert_rq.py::_generate_masked_stream_junctions`
   - clips `netful.vrt` to `target_watershed.tif` mask → `netful.masked.tif`
   - runs `wbt.stream_junction_identifier(d8_pntr=flovec.vrt, streams=netful.masked.tif)` → `chnjnt.tif`
   - Note: per-run chnjnt.tif must be regenerated because stream junction topology changes when the stream network is masked to the watershed boundary
7. **Outlet + modeling:** `wepppy/rq/culvert_rq.py::_process_culvert_run`
   - `Watershed.find_outlet()` (uses `dem/target_watershed.tif` if already built)
   - subcatchments → abstraction → landuse/soils/climate → WEPP

### Shared-state writer ownership

- The rq-engine submit route owns upload staging, enqueue, and the immediate API response. RQ metadata and the response are the live receipt before the worker starts; the route does not write NoDb state after enqueue.
- The parent worker is the only writer of its RQ receipt and planned child `job_id` records. Its initial shared-state transaction uses bounded lock retry and refreshes `CulvertsRunner` after `NoDbStaleWriteError` before retrying.
- Parallel child workers own distinct `runs/<Point_ID>/` directories. They never create the shared runner, lock it, or mutate `_runs`; success and failure details are durable in each `run_metadata.json`.
- The finalizer scans the run directories, merges `run_metadata.json` into `_runs`, and persists the shared summary in one locked transaction. RQ remains the live source for job status.
- The NoDb generation guard remains mandatory. A stale write is retried only after rehydrating current state; it is never accepted as success.

## DEM symlink manager
The `Ron` class gains a new method to handle preexisting DEMs without fetching or copying:

```python
def symlink_dem(
    self,
    dem_path: str,
    *,
    as_cropped_vrt: bool = False,
    crop_window: Optional[Tuple[int, int, int, int]] = None,
) -> None:
    """
    Create a symlink (or windowed VRT) to an external DEM and populate self.map.
    
    Used by culvert batch processing where the DEM is already available
    at a canonical location. Replaces the fetch_dem() flow.
    
    Args:
        dem_path: Absolute path to the source DEM (e.g., breached_filled_DEM_UTM.tif)
        as_cropped_vrt: When True, build dem.vrt using crop_window instead of a symlink.
        crop_window: Pixel window (xoff, yoff, xsize, ysize) for VRT cropping; required when as_cropped_vrt=True.
    
    Side effects:
        - Creates <wd>/dem/ directory if needed
        - Creates <wd>/dem/dem.tif symlink or <wd>/dem/dem.vrt (cropped)
        - Reads raster metadata and sets self.map (extent, crs, resolution)
        - Persists crop metadata for reuse by other VRT symlinkers
    """
```

This method:
1. Creates the `<wd>/dem/` directory if it does not exist
2. Creates either a symlink `<wd>/dem/dem.tif` → `dem_path` or a cropped `<wd>/dem/dem.vrt`
3. Opens the target raster and populates `self.map` with extent, CRS, and resolution metadata
4. Does NOT copy the DEM (saves disk I/O and storage for large batches)

## Payload ZIP contract (proposed)
Top-level files/directories (required unless noted):
- `topo/breached_filled_DEM_UTM.tif` (GeoTIFF, UTM projection—see CRS rules below)
- `topo/streams.tif` (GeoTIFF, UTM projection; binary stream raster, same projection/extent/resolution as DEM)
- `culverts/culvert_points.geojson` (same CRS as rasters—see CRS rules below)
- `culverts/watersheds.geojson` (watershed polygons with `Point_ID` attribute linking to culvert points; watershed rasters are deleted by Culvert_web_app after polygon creation)
- `metadata.json` (schema v1; project-level fields for observability)
- `model-parameters.json` (schema v1; optional processing overrides—excludes `mcl`/`csa` since streams are pre-computed)

Note: avoid ESRI shapefiles and sidecars entirely.

**Stream raster notes:**
- The `streams.tif` from Culvert_web_app (typically `main_stream_raster_UTM.tif`) is used to generate batch-level `topo/netful.tif`.
- Since streams are provided, `mcl` (minimum channel length) and `csa` (critical source area) parameters are NOT included in `model-parameters.json`—these were already applied when Culvert_web_app generated the stream network.
- wepp.cloud further post-processes `topo/netful.tif` at batch ingest: prune short stream segments, reduce stream order, then regenerate `chnjnt.tif` from the final `netful.tif`. This is needed because Culvert_web_app stream rasters can be extremely dense, which explodes hillslope counts and pushes WEPP into regimes outside typical watershed calibrations. Pruning yields a channel network closer to the scale WEPP watershed was tuned for, reducing unrealistic hillslopes and unstable channel erosion behavior.
- Per-run fallback: if a watershed polygon contains no stream pixels in the pruned `netful.tif`, the run switches to the full `streams.tif` and uses `chnjnt.streams.tif` so junctions align with the fallback map.

### `metadata.json` schema (v1)
- `schema_version` (string, required; `culvert-metadata-v1`)
- `source` (object, required: `system` string, `project_id` string, `user_id` string optional)
- `created_at` (ISO 8601 string, required)
- `culvert_count` (int, required)
- `crs` (object, required: `proj4` string, `epsg` int optional)
- `dem` (object, required: `path` string, `resolution_m` number, `width` int, `height` int, `nodata` number)
- `streams` (object, required: `path` string, `nodata` number, `value_semantics` = `binary`)
- `culvert_points` (object, required: `path` string, `point_id_field` = `Point_ID`, `feature_count` int optional)
- `watersheds` (object, required: `path` string, `point_id_field` = `Point_ID`, `feature_count` int optional)
- `flow_accum_threshold` (int, optional; preserved for traceability when provided in metadata)
- `hydro_enforcement_select` (string, optional; normalized from `hydroEnforcementSelect`)

Notes:
- `culvert_batch_uuid` is minted by wepp.cloud and returned in the API response (not required in `metadata.json`).
- Payload hash/size are computed by wepp.cloud at upload time and are not required in `metadata.json`.
- `hydro_enforcement_select` is captured for traceability only; no branching behavior depends on it yet.

### `model-parameters.json` schema (v1)
- `schema_version` (string, required; `culvert-model-params-v1`)
- `base_project_runid` (string, optional)
- `nlcd_db` (string, optional; overrides `landuse.nlcd_db`)
- `order_reduction_passes` (integer, optional; overrides `culvert_runner.order_reduction_passes`)
- `flow_accum_threshold` (integer, optional; flow accumulation threshold used for stream extraction in Culvert_web_app, extracted from `user_ws_deln_responses.txt`)
Notes:
- Climate duration uses defaults from `culvert.cfg` (no override keys in v1).
- Culvert point containment uses `culvert_runner.contains_point_buffer_m` (meters) from `culvert.cfg`. Legacy `contains_point_buffer_px` is still honored when present.
- `order_reduction_mode` is configured in `culvert.cfg` (`fixed` or `map`). In `map` mode, `flow_accum_threshold` scales order-reduction passes based on DEM resolution (defaults to 100 if missing).
- `order_reduction_passes` in `model-parameters.json` overrides both the config default and the map-mode calculation when present.
- `flow_accum_threshold` is preserved for traceability and only used to map order-reduction passes; streams are still pre-computed in the payload.

### Per-run pruning candidates

New batches start with four passes through effective resolution 1.5 m, three
through 3 m, two through 6 m, and one above 6 m. Effective resolution is
`cellsize_m * sqrt(flow_accum_threshold / 100)` (threshold defaults to100).
Before pruning, resolve the modeled outlet with native FindOutlet on the original
supplied stream network and watershed mask. Keep the supplied road-constrained
culvert point unchanged; it need not occupy a stream cell. Each culvert tries
successively finer candidates until its resolved original outlet is retained and
its watershed contains stream coverage. Use that same outlet for delineation.
Zero uses original supplied streams; unresolved outlets fail individually.
New admissions record selection_basis=original_outlet_v1 and original_outlets.json;
retained policies keep their prior semantics. See the canonical selection contract.

Explicit `order_reduction_passes` sets the starting maximum; it does not disable
connection-preserving fallback. An explicit zero selects original streams.
`stream_selection.json` in each run records selected passes and rejected candidates.
Batch `stream_selection_policy.json` and `stream_candidates.json` distinguish
new-policy preparation from retained legacy batches. Inspect these artifacts to
diagnose incomplete preparation, selection failures, or unexpectedly fine runs.
Ready candidates are immutable; missing or changed files are errors, not fallback.
The run skeleton ZIP retains policy/candidate artifacts and receipts, but remains
a skeleton export rather than a claim of a fully standalone executable project.
See [the canonical selection contract](../schemas/culvert-stream-selection-contract.md).


### Coordinate system rules
- **Rasters must be in UTM projection.** Culvert_web_app reprojects all inputs to UTM during its `ws_deln` pipeline (source: `subroutine_nested_watershed_delineation.py::get_utm_crs_from_wgs84()` determines zone from boundary centroid, then `reproject_raster_from_path()` reprojects DEM unconditionally). Output files are named with `_UTM` suffix (e.g., `DEM_UTM.tif`, `D8flow_dir_UTM.tif`).
- **GeoJSON must use the same UTM CRS as the rasters.** Since DEMs can have 1m resolution, keeping all assets in the same projected CRS avoids reprojection artifacts and ensures pixel-accurate alignment.
- wepp.cloud will validate that all inputs share a common projected CRS (UTM expected) and reject payloads where rasters and vectors have mismatched projections or use geographic coordinates (WGS84).
- GeoJSON `crs` objects are required and must define a named CRS that matches the rasters.

### Culvert ID attribute
The `culverts/culvert_points.geojson` must include a `Point_ID` attribute on each feature:
- **Field name:** `Point_ID` (matches Culvert_web_app convention)
- **Type:** integer or string (unique within the batch)
- **Usage:** Used to create per-culvert run directories (`/runs/<Point_ID>/`) and to join WEPP outputs back to culvert locations
- **Geometry:** Point (each feature must be a Point geometry)

### Watershed GeoJSON structure
The `culverts/watersheds.geojson` contains one polygon feature per culvert watershed:
- **Geometry:** Polygon (or MultiPolygon) representing the drainage area for each culvert
- **Required attribute:** `Point_ID` (integer or string) — must match the corresponding culvert in `culvert_points.geojson`
- **Optional attribute:** `area_sqm` (float) — used for validation metrics when present
- **Nested watersheds:** Watersheds may overlap (downstream culverts contain upstream culverts' watersheds). Each polygon represents the **total contributing area** to that culvert, not the incremental area.
- **CRS:** Must match the DEM projection (UTM or other meter-based projected CRS)

Note: Culvert_web_app deletes watershed rasters after polygon creation, so the GeoJSON polygons are the source of truth for watershed geometry in the payload. Older Culvert_web_app projects used a partitioned watershed algorithm that truncates contributing area; those polygons are not appropriate for WEPP runs (they can omit upstream area). Use nested watershed polygons for wepp.cloud payloads.

Example feature:
```json
{
  "type": "Feature",
  "properties": {
    "Point_ID": 42,
    "area_ha": 125.3
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [[[...], ...]]
  }
}
```

**Important:** The watershed geometry is used by `Watershed.find_outlet()` to locate the outlet pixel on the DEM (see Per-culvert processing below).

## wepp.cloud job behavior

For new original_outlet_v1 admissions, resolve and persist outlets on original
streams before pruning as specified in Per-run pruning candidates. Retain supplied
road points separately. The older initialization/processing sequence below applies
to retained policies; new-basis runs install the frozen original outlet and do not
seed streams or rerun FindOutlet after selection. Implemented locally; production deployment pending.

### Batch initialization
Payload validation/extraction happens in the rq-engine API handler; batch topo generation and run orchestration happen inside the RQ job (`run_culvert_batch_rq`).
- Place breached/filled DEM at `/wc1/culverts/<culvert_batch_uuid>/topo/breached_filled_DEM_UTM.tif`.
- Generate batch-level topo rasters from the shared DEM + streams:
  - `wbt.d8_pointer(dem=relief_fn, output=flovec_fn, esri_pntr=False)` → `topo/flovec.tif`
  - Copy `topo/streams.tif` → `topo/netful.tif` (no pruning yet)
- Prune short streams using a cellsize-based minimum length:
  - `min_length = 2 * cellsize_m`
  - `wbt.remove_short_streams(d8_pntr=flovec_fn, streams=topo/netful.tif, output=topo/netful.tif, min_length=min_length)`
  - Build a Strahler order raster from the pruned binary stream map:
    - `wbt.strahler_stream_order(d8_pntr=flovec_fn, streams=topo/netful.tif, output=topo/netful.strahler.tif)`
  - Reduce stream order `N` times (uses `culvert_runner.order_reduction_passes` from `culvert.cfg`, final pass emits a binary stream mask):
    - `wbt.prune_strahler_stream_order(streams=topo/netful.strahler.tif, output=topo/netful.tif, binary_output=true)`
  - `wbt.stream_junction_identifier(d8_pntr=flovec_fn, streams=topo/netful.tif, output=chnjnt_fn)` → `topo/chnjnt.tif`
- Create per-culvert runs under `/wc1/culverts/<culvert_batch_uuid>/runs/<Point_ID>/` using the `culvert` config.

The batch `_base` copy and each new per-culvert copy establish fresh query-catalog
lifecycle identities before controller or RedisPrep access. They use
`invalidate_catalog_incarnation`, retaining copied refresh receipts as history
and invalidating copied freshness, as required by the
[catalog lifecycle contract](../schemas/query-engine-catalog-refresh-contract.md).
The source template and existing-run retry identities are preserved. This avoids
rejecting valid submissions when the source template already has catalog metadata;
scope validation remains strict. A batch that already failed with
`Catalog identity belongs to another project scope` needs explicit recovery or a
fresh submission after the fix; retrying its unchanged copied tree is insufficient.

### Per-culvert processing (retained policies)
For each culvert (identified by `Point_ID`):

1. **Link DEM and topo rasters:** Use `Ron.symlink_dem()` to reference the shared hydro-enforced DEM. When VRT cropping is enabled (culvert has watershed geometry), compute a crop window from the watershed polygon (pad px from `culvert.cfg`) and pass it to `Ron.symlink_dem(as_cropped_vrt=True, crop_window=...)` so downstream VRT symlinks can reuse the same window. Similarly link or VRT-crop the shared `flovec.tif`/`netful.tif` into each run.

2. **Validate culvert point is inside watershed polygon:**
   - Load the culvert point from `culvert_points.geojson` for the current `Point_ID`.
   - Use `WatershedFeature.contains_point()` to assert the point is inside the watershed polygon; apply a buffer of `culvert_runner.contains_point_buffer_m` (meters) to tolerate small alignment offsets.
   - If the point is outside, mark the run failed with `CulvertPointOutsideWatershedError` (written to `run_metadata.json`, merged into `culverts_runner.nodb`, and surfaced in `runs_manifest.md`) and skip modeling.
   - If `culvert_runner.minimum_watershed_area_m2` is configured and the watershed feature provides `area_sqm`, reject runs below the threshold with `WatershedAreaBelowMinimumError`.

3. **Find outlet from watershed geometry:**
   ```python
   # Load the watershed polygon for this culvert from watersheds.geojson
   watershed_geom = get_watershed_geometry(Point_ID)

   # Use Watershed.find_outlet() to locate the outlet pixel
   # This finds the lowest elevation point on the watershed boundary
   # that intersects the stream network (from netful.tif)
   outlet_col, outlet_row = Watershed.find_outlet(watershed_geom)
   ```
   The `find_outlet()` method analyzes the watershed polygon against the DEM and stream network raster to determine the pour point pixel coordinates. This is more robust than using the culvert point directly, as it ensures the outlet is on the actual flow path.

   **Edge-case fallback (NoOutletFoundError; retained policies only):**
   - Parse candidate row/col from the `find_outlet` error message (all candidates must converge).
   - Ensure `dem/target_watershed.tif` exists (rebuild from the watershed polygon if missing).
   - If `culvert_runner.minimum_watershed_area_m2` is set and `area_sqm` is available, reject below-threshold watersheds before mask extension.
   - Extend the watershed mask to include the candidate pixel (single-pixel extension).
   - Seed `netful` at the candidate location and ensure `chnjnt` contains a junction at that pixel.
   - Retry `find_outlet` using the cached mask.

4. **Delineate subcatchments/channels:** Use the WBT Topaz emulator with the identified outlet and the shared `flovec.tif`/`netful.tif` (or their cropped VRTs). Since streams are pre-computed by Culvert_web_app, no `mcl`/`csa` parameters are needed—the stream network is used as-is. Use a WBT-only `symlink_channels_map` flow (raster mode) instead of `build_channels`, then generate `netful.geojson` via:
   - `polygonize_netful(self.netful, self.netful_json)`
   - `json_to_wgs(self.netful_json)`

5. **Build inputs:** Generate landuse, soils, and climate inputs.
   - For culvert batches, retrieve NLCD + SSURGO once at 30m for the DEM extent, resample to the shared DEM grid (matches `subwta.tif`), and symlink the batch rasters into each run before `Landuse.build()`/`Soils.build()`. When VRT cropping is enabled, create `nlcd.vrt`/`ssurgo.vrt` using the shared crop window.
   - Use `retrieve_nlcd=False` and `retrieve_gridded_ssurgo=False` so the per-run build skips cleanup and remote retrieval.
   - Disturbed soils: guard `pct_coverage` recalculation when `total_area <= 0.0` to avoid divide-by-zero (set to `0.0` and log a warning).

6. **Run WEPP:** Execute using stochastic PRISM revision climates (100-year simulation).

7. **Collect results:** Store per-culvert outputs and compile into Parquet summaries.

### Batch finalization
- Generate consolidated artifacts at batch level.
- Write `run_metadata.json` in each run with success/failure status.
- Skeletonize per-run directories to the agreed allowlist.
- Write `runs_manifest.md`, update `culverts_runner.nodb` with parent-planned job IDs plus finalizer-merged status/error and summary, and emit `weppcloud_run_skeletons.zip`.
- Compute validation metrics (culvert/outlet UTM coords, distance, target watershed area, bounds area) and store them in `culverts_runner.nodb` + `runs_manifest.md`.

## Output artifacts (current)

- Per-run (in run root after skeletonization):
  - `run_metadata.json`
  - `landuse/landuse.parquet`, `soils/soils.parquet`
  - `watershed/hillslopes.parquet`, `watershed/channels.parquet`, `watershed/network.txt`, `watershed/structure.json`
  - `dem/wbt/*.geojson`
  - `wepp/output/interchange/` (interchange outputs)
- Batch-level:
  - `runs_manifest.md` (human-readable summary + job metadata + status/error + validation metrics)
  - `culverts_runner.nodb` (machine-readable state + batch summary + validation metrics)
  - `weppcloud_run_skeletons.zip` (archived skeletonized `runs/` tree)
  - Shared rasters (batch root, not in skeleton zip): `landuse/nlcd_30m.tif`, `landuse/nlcd.tif`, `soils/ssurgo_30m.tif`, `soils/ssurgo.tif`
Notes:
- `_logs/` directories from the profile recorder are not retained in skeletonized runs.
## Observability
- RQ job status exposed via existing RQ engine endpoints (polling).
- Optional: emit status events into Redis DB 2 so Culvert_web_app can subscribe later.
- Follow BatchRunner conventions; add a `CulvertsRunner` NoDbBase for culvert batch logs/status.

## Auth and access (after proof of concept)
- JWT tokens
- Optional webhook callbacks for all `rq-engine/api` routes on job-completion.
- Treat the culvert app as the authenticated client (no per-end-user identity).

## Error handling
- Validation errors return HTTP 400 with structured error list.
- Per-run validation errors (e.g., culvert point outside watershed polygon) are treated as failed runs with `CulvertPointOutsideWatershedError` in `run_metadata.json`, and are merged into `culverts_runner.nodb` + `runs_manifest.md`.
- Runs below `culvert_runner.minimum_watershed_area_m2` (when `area_sqm` is present) fail with `WatershedAreaBelowMinimumError`.
- For retained policies only, `NoOutletFoundError` triggers the mask-extension + outlet seeding fallback; if it still fails, the run is marked failed with the error payload.
- An execution failure can produce aggregate RQ status `failed` while a version-1 batch publishes partial results. Use `batch.state` and `batch.results_available` for settlement, and `jobinfo` and batch artifacts for diagnostics.
- Artifacts access relies on the browse service; missing outputs should be surfaced there.

## Performance and limits
- Max ZIP size (2Gb)
- Max culvert count per batch (300).
- Max DEM size/resolution  (tbd).
- RQ worker concurrency and job timeouts (similar to batch).
- Run culvert watersheds in parallel (similar to batch).

## Missing details / open questions
- ~~Payload contract finalization: exact filenames, required metadata schema, CRS rules, optional inputs.~~ (CRS rules documented above)
- ~~GeoJSON attributes: canonical culvert id field and any required properties.~~ (Point_ID documented above)
- ~~Watershed raster encoding: confirm by inspecting Culvert_web_app pipeline.~~ (Changed to GeoJSON polygons; raster not needed)
- ~~Browse service path and expected UI flow for culvert downloads; may require a custom route.~~ (URL scheme documented above)
- ~~Stream raster in payload.~~ (streams.tif provided by Culvert_web_app; used for batch `netful.tif` generation; mcl/csa not needed)
- Retry and idempotency semantics for duplicate POSTs.
- Long-term auth model (JWT issuance, refresh, key rotation) and webhook payload schema/retry policy.
- Data retention policy and cleanup schedule in `/wc1/culverts/` (required).
- `Watershed.find_outlet()` edge cases: mask extension + seeding handle NoOutletFoundError candidates, but WBT junction errors remain (e.g., "Current cell is not recognized as a junction").

## Per-run pruning policy transition

The [per-run stream selection contract](../schemas/culvert-stream-selection-contract.md)
and ADR-0144 supersede the single batch-level pass selection and immediate
unpruned fallback described above for new-policy batches. Implementation is
pending its contract checkpoint. Retained batches without a policy intent marker
continue using the legacy behavior; do not migrate them implicitly.
