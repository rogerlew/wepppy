# Scripts
Scripts in this directory are meant to be copyable into Culvert_web_app with minimal edits.

## Pre-Built Test Payload
A ready-to-use Santee payload is available for quick testing:
```
tests/culverts/test_payloads/santee_10m_no_hydroenforcement/payload.zip  (~1.5 MB)
```

Quick submit to test server:
```bash
# Either export WEPPCLOUD_TOKEN, or set it in scripts/.env (submit_payload.py auto-loads it).
WEPPCLOUD_HOST=forest.tail305ec9.ts.net \
WEPPCLOUD_TOKEN=$MY_RQ_ENGINE_TOKEN \
python submit_payload.py \
  --payload /workdir/wepppy/tests/culverts/test_payloads/santee_10m_no_hydroenforcement/payload.zip
```
## build_payload.py - Payload Builder

Creates `payload.zip` from a Culvert_web_app project for submission to wepp.cloud.

### Requirements

- Python 3.9+
- GDAL/OGR command-line tools: `gdalinfo`, `ogrinfo`, `ogr2ogr`, `gdalsrsinfo`

### Usage

```bash
# From the user_data directory
cd /wc1/culvert_app_instance_dir/user_data

# Basic usage - auto-discovers project across user directories
python /path/to/build_payload.py "Santee_10m_no_hydroenforcement"

# Specify user ID (if project exists in multiple user directories)
python build_payload.py "Santee_10m_no_hydroenforcement" --user-id 1

# Custom output path
python build_payload.py "Santee_10m_no_hydroenforcement" -o /tmp/my_payload.zip

# Dry run - validate without creating files
python build_payload.py "Santee_10m_no_hydroenforcement" --dry-run

# Extract to directory for inspection
python build_payload.py "Santee_10m_no_hydroenforcement" --out-dir ./payload_contents

# With model parameter overrides
python build_payload.py "Santee_10m_no_hydroenforcement" \
    --nlcd-db custom_nlcd.db \
    --base-project-runid lt_wepp_template
```

### Required Source Files

The script expects these files in the Culvert_web_app project:

| Source Path | Payload Path | Description |
|-------------|--------------|-------------|
| `outputs/{project}/WS_deln/breached_filled_DEM_UTM.tif` | `topo/breached_filled_DEM_UTM.tif` | Breached/filled DEM |
| `outputs/{project}/hydrogeo_vuln/main_stream_raster_UTM.tif` | `topo/streams.tif` | Stream network raster |
| `outputs/{project}/WS_deln/pour_points_snapped_to_RSCS_UTM.shp` | `culverts/culvert_points.geojson` | Culvert locations (RSCS-snapped) |
| `outputs/{project}/WS_deln/all_ws_polygon_UTM.shp` | `culverts/watersheds.geojson` | Watershed polygons |

**Open Standards Preference:** wepp.cloud uses **GeoTIFF** (OGC) and **GeoJSON** (IETF RFC 7946)—open,
nonproprietary formats. This ensures compatibility with domestic and international open data
requirements:

| Organization | Scope | Relevant Standards |
|--------------|-------|-------------------|
| FGDC (US) | US Federal agencies | FGDC-endorsed formats (GeoTIFF, GeoJSON, OGC services) |
| INSPIRE (EU) | EU Member States | OGC/ISO-based (GML, WMS/WFS, ISO 191xx metadata) |
| USGS, EPA, NGA | US agencies | GeoTIFF, GeoJSON, OGC web services |
| National SDIs | India, UK, Australia, etc. | OGC/ISO, FAIR principles |

Shapefiles are converted to GeoJSON during payload creation to maintain open format compliance.

### Output Payload Structure

```
payload.zip
  topo/
    breached_filled_DEM_UTM.tif    # Copy of WS_deln/breached_filled_DEM_UTM.tif
    streams.tif               # Copy of main_stream_raster_UTM.tif
  culverts/
    culvert_points.geojson    # Converted from Pour_Point_UTM.shp
    watersheds.geojson        # Converted from all_ws_polygon_UTM.shp
  metadata.json               # Project metadata (schema v1)
  model-parameters.json       # Model configuration (schema v1)
```

### Validation

The script validates:
- All required files exist
- `Point_ID` attribute exists in both shapefiles
- CRS matches across all rasters and vectors (proj4 comparison)

### Example: Testing with Santee_10m_no_hydroenforcement

```bash
# Navigate to user_data directory
cd /wc1/culvert_app_instance_dir/user_data

# Run dry-run first to validate
python /workdir/wepppy/docs/culvert-at-risk-integration/dev-package/scripts/build_payload.py \
    "Santee_10m_no_hydroenforcement" --dry-run

# Build actual payload
python /workdir/wepppy/docs/culvert-at-risk-integration/dev-package/scripts/build_payload.py \
    "Santee_10m_no_hydroenforcement" \
    --output santee_payload.zip \
    --out-dir santee_payload_contents

# Inspect contents
ls -la santee_payload_contents/
cat santee_payload_contents/metadata.json
```

### JSON Schemas

#### metadata.json (v1)

```json
{
  "schema_version": "culvert-metadata-v1",
  "source": {
    "system": "Culvert_web_app",
    "project_id": "Santee_10m_no_hydroenforcement",
    "user_id": "1"
  },
  "created_at": "2026-01-05T15:30:00+00:00",
  "culvert_count": 63,
  "crs": {
    "proj4": "+proj=utm +zone=17 +datum=WGS84 +units=m +no_defs"
  },
  "dem": {
    "path": "topo/breached_filled_DEM_UTM.tif",
    "width": 1234,
    "height": 5678,
    "resolution_m": 9.33,
    "nodata": -9999
  },
  "streams": {
    "path": "topo/streams.tif",
    "nodata": 0
  },
  "culvert_points": {
    "path": "culverts/culvert_points.geojson",
    "feature_count": 63,
    "point_id_field": "Point_ID"
  },
  "watersheds": {
    "path": "culverts/watersheds.geojson",
    "feature_count": 36,
    "point_id_field": "Point_ID"
  },
  "hydro_enforcement_select": "hydroenf_required"
}
```

#### model-parameters.json (v1)

```json
{
  "schema_version": "culvert-model-params-v1",
  "base_project_runid": "lt_wepp_template",
  "nlcd_db": "custom_nlcd.db",
  "flow_accum_threshold": 100,
  "order_reduction_passes": 2
}
```

All fields except `schema_version` are optional.

| Field | Type | Description |
|-------|------|-------------|
| `schema_version` | string | Required. Schema version identifier. |
| `base_project_runid` | string | Optional. Base project runid for template parameters. |
| `nlcd_db` | string | Optional. NLCD database path override. |
| `flow_accum_threshold` | integer | Optional. Flow accumulation threshold used for stream extraction in Culvert_web_app (extracted from `user_ws_deln_responses.txt`). Used only for order-reduction pass mapping; streams are pre-computed in the payload. |
| `order_reduction_passes` | integer | Optional. Overrides `culvert_runner.order_reduction_passes` when present. |

## submit_payload.py - SSL Payload Submission

Uploads `payload.zip` to the wepp.cloud culvert batch endpoint and polls until job completion.
The culvert batch endpoints require a bearer token; set `WEPPCLOUD_TOKEN` or use `--token-file`.

### Requirements

- Python 3.9+
- `requests` library (`pip install requests`)

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WEPPCLOUD_HOST` | `wepp.cloud` | Target host (no protocol prefix) |
| `WEPPCLOUD_TOKEN` | unset | Bearer token for authenticated endpoints |

If `scripts/.env` exists, the script loads values from it (without overriding
existing environment variables).

### Usage

```bash
# Submit to production (wepp.cloud)
python submit_payload.py --payload /path/to/payload.zip

# Submit with bearer token (environment)
WEPPCLOUD_TOKEN=token-value python submit_payload.py --payload payload.zip

# Submit to test server
WEPPCLOUD_HOST=forest.tail305ec9.ts.net python submit_payload.py --payload payload.zip

# Or use --host flag
python submit_payload.py --payload payload.zip --host forest.tail305ec9.ts.net

# With pre-computed hash/size (skips local computation)
python submit_payload.py --payload payload.zip \
    --zip-sha256 abc123def456... \
    --total-bytes 12345678

# Custom polling configuration
python submit_payload.py --payload payload.zip \
    --poll-seconds 10 \
    --timeout-seconds 7200

# Provide token via file
python submit_payload.py --payload payload.zip --token-file /path/to/token.txt
```

### CLI Options

| Option | Required | Default | Description |
|--------|----------|---------|-------------|
| `--payload` | Yes | - | Path to payload.zip |
| `--host` | No | `WEPPCLOUD_HOST` or `wepp.cloud` | Target host |
| `--zip-sha256` | No | (computed) | SHA256 hash of payload |
| `--total-bytes` | No | (computed) | Payload size in bytes |
| `--poll-seconds` | No | 5 | Polling interval |
| `--timeout-seconds` | No | 3600 | Maximum wait time |
| `--token` | No | `WEPPCLOUD_TOKEN` | Bearer token for authenticated endpoints |
| `--token-file` | No | - | Read bearer token from file |

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Job completed successfully |
| 1 | Job failed or error occurred |
| 2 | Timeout exceeded |
| 3 | Invalid arguments or payload not found |

### Example: End-to-End Workflow
```bash
# 1. Build the payload
cd /wc1/culvert_app_instance_dir/user_data
python /workdir/wepppy/docs/culvert-at-risk-integration/dev-package/scripts/build_payload.py \
    "Santee_10m_no_hydroenforcement" \
    --output santee_payload.zip

# 2. Submit to test server and wait for completion
#    NOTE: This uses the rq-engine bearer token (WEPPCLOUD_TOKEN).
WEPPCLOUD_HOST=forest.tail305ec9.ts.net \
WEPPCLOUD_TOKEN=$MY_RQ_ENGINE_TOKEN \
python /workdir/wepppy/docs/culvert-at-risk-integration/dev-package/scripts/submit_payload.py \
    --payload santee_payload.zip

# 3. Download the skeleton archive
#    NOTE: This uses the batch-scoped browse/download token (browse_token).
WEPPCLOUD_HOST=forest.tail305ec9.ts.net \
WEPPCLOUD_BROWSE_TOKEN=$MY_BROWSE_TOKEN \
python /workdir/wepppy/docs/culvert-at-risk-integration/dev-package/scripts/download_skeletons.py \
    --batch-uuid <batch_uuid> \
    --out /tmp/weppcloud_run_skeletons.zip

# 4. Results will be available at:
#    https://forest.tail305ec9.ts.net/weppcloud/culverts/<batch_uuid>/browse/   (interactive)
```

### Observability

The script logs each step with timestamps:

```
2026-01-05 10:30:00 [INFO] ============================================================
2026-01-05 10:30:00 [INFO] Culvert Batch Payload Submission
2026-01-05 10:30:00 [INFO] ============================================================
2026-01-05 10:30:00 [INFO] Host: wc.bearhive.duckdns.org
2026-01-05 10:30:00 [INFO] Base URL: https://wc.bearhive.duckdns.org
2026-01-05 10:30:00 [INFO] Upload target: https://wc.bearhive.duckdns.org/rq-engine/api/culverts-wepp-batch/
2026-01-05 10:30:00 [INFO] Payload file: santee_payload.zip
2026-01-05 10:30:00 [INFO] Payload size: 45,678,901 bytes
2026-01-05 10:30:01 [INFO] Computing SHA256 hash...
2026-01-05 10:30:02 [INFO] Payload SHA256: abc123def456...
2026-01-05 10:30:02 [INFO] Uploading payload...
2026-01-05 10:30:15 [INFO] Upload completed in 13.2s, status: 200
2026-01-05 10:30:15 [INFO] Response: job_id=abc-123-def
2026-01-05 10:30:15 [INFO] Response: culvert_batch_uuid=xyz-789-uvw
2026-01-05 10:30:15 [INFO] Response: status_url=/rq-engine/api/jobstatus/abc-123-def
2026-01-05 10:30:15 [INFO] ------------------------------------------------------------
2026-01-05 10:30:15 [INFO] Polling status: https://wc.bearhive.duckdns.org/rq-engine/api/jobstatus/abc-123-def
2026-01-05 10:30:15 [INFO] Poll interval: 5s, timeout: 3600s
2026-01-05 10:30:15 [INFO] Poll 1 (0s): status=started
2026-01-05 10:35:20 [INFO] Poll 61 (305s): status=started
2026-01-05 10:40:25 [INFO] Job completed successfully after 610.2s
2026-01-05 10:40:25 [INFO] ============================================================
2026-01-05 10:40:25 [INFO] Final Summary
2026-01-05 10:40:25 [INFO] ============================================================
2026-01-05 10:40:25 [INFO] Job ID: abc-123-def
2026-01-05 10:40:25 [INFO] Batch UUID: xyz-789-uvw
2026-01-05 10:40:25 [INFO] Final Status: finished
2026-01-05 10:40:25 [INFO] Browse results: https://wc.bearhive.duckdns.org/weppcloud/culverts/xyz-789-uvw/browse/
```

## browse_token (download token)

The culvert batch API returns a batch-scoped `browse_token` (JWT) in responses from:
- `POST /rq-engine/api/culverts-wepp-batch/`
- `POST /rq-engine/api/culverts-wepp-batch/{batch_uuid}/retry/{point_id}`
- `POST /rq-engine/api/culverts-wepp-batch/{batch_uuid}/finalize`

Use `browse_token` (not `WEPPCLOUD_TOKEN`) as:
- `Authorization: Bearer <browse_token>`

For:
- `GET /weppcloud/culverts/{batch_uuid}/browse/`
- `GET /weppcloud/culverts/{batch_uuid}/download/weppcloud_run_skeletons.zip`

## download_skeletons.py - Run Skeleton Archive Download

Downloads `weppcloud_run_skeletons.zip` using the batch-scoped `browse_token`.

### Requirements

- Python 3.9+
- `requests` library (`pip install requests`)

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WEPPCLOUD_HOST` | `wepp.cloud` | Target host (no protocol prefix) |
| `WEPPCLOUD_BROWSE_TOKEN` | unset | Batch-scoped browse/download token (JWT) |

### Usage

```bash
# `browse_token` and `culvert_batch_uuid` come from the submit/retry/finalize response JSON.
export BATCH_UUID=<batch_uuid>
export WEPPCLOUD_BROWSE_TOKEN=<browse_token>

python download_skeletons.py --batch-uuid "$BATCH_UUID" --out /tmp/weppcloud_run_skeletons.zip
```

Notes:
- If the download returns `404`, the archive is not built yet. Poll the batch job until `finished` and retry.
- After point retries, call `/rq-engine/api/culverts-wepp-batch/{batch_uuid}/finalize` to rebuild `runs_manifest.md` and the skeleton ZIP.

### Integration Reuse

The script exposes a copy/paste-friendly helper (only depends on `requests`).
It streams to `<out>.part`, validates ZIP magic (`PK`), then atomically renames.

```python
from pathlib import Path

from download_skeletons import download_run_skeletons_zip

download_run_skeletons_zip(
    base_url="https://wepp.cloud",
    batch_uuid=batch_uuid,
    browse_token=browse_token,
    out_path=Path("/tmp/weppcloud_run_skeletons.zip"),
)
```

## Batch Artifacts (Outputs)

### runs_manifest.md (human-readable)
Location: `/wc1/culverts/<batch_uuid>/runs_manifest.md`

This markdown file includes a Source section (from `metadata.json`), a Batch Summary, and a table of runs. The table includes `Point_ID`, watershed label (from `watershed_` when present), subcatchment/channel counts (when available), the run slug, and job metadata. Job fields are best-effort: a failed worker can leave them as `-`.

### culverts_runner.nodb (machine-readable)
Location: `/wc1/culverts/<batch_uuid>/culverts_runner.nodb`

This is the machine-readable NoDb state for the batch. It stores the batch summary and a per-run record (run directory, run id, job id, job status, job created timestamp). Treat it as JSON (jsonpickle) for programmatic ingestion.

### Skeletonized runs
Each run is skeletonized after completion to reduce storage pressure from large DEMs and intermediate rasters. Only a curated allowlist of outputs is retained, and `_logs/` directories from the profile recorder are intentionally dropped. The archive `weppcloud_run_skeletons.zip` bundles the skeletonized `runs/` tree along with `runs_manifest.md` and `culverts_runner.nodb` for download.

### Run skeleton allowlist
| Keep pattern | Description |
| --- | --- |
| `*.log` | Run logs for tracing pipeline steps and errors. |
| `climate.nodb` | Climate controller state for the run. |
| `disturbed.nodb` | Disturbed controller state (if used). |
| `landuse.nodb` | Landuse controller state. |
| `nodb.version` | NoDb version marker. |
| `soils.nodb` | Soils controller state. |
| `redisprep.dump` | Redis prep snapshot for run hydration. |
| `ron.nodb` | Ron controller state (DEM linkage). |
| `run_metadata.json` | Per-run observability summary and status. |
| `unitizer.nodb` | Unitizer controller state. |
| `watershed.nodb` | Watershed controller state. |
| `wepp.nodb` | WEPP controller state. |
| `climate/*` | CLIGEN/PRISM climate artifacts and summaries. |
| `dem/wbt/*.geojson` | WBT-derived GeoJSON outputs (netful, channels, subcatchments). |
| `disturbed/disturbed_land_soil_lookup.csv` | Disturbance lookup table (if present). |
| `landuse/landuse.parquet` | Landuse output parquet. |
| `soils/soils.parquet` | Soils output parquet. |
| `watershed/channels.parquet` | Channel attributes parquet. |
| `watershed/hillslopes.parquet` | Hillslope attributes parquet. |
| `watershed/network.txt` | Network topology summary. |
| `watershed/structure.json` | Serialized watershed structure graph. |
| `wepp/output/interchange` | WEPP interchange outputs (parquet/JSON). |
