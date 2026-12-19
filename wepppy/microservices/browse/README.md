# Browse Microservice

> **See also:** [AGENTS.md](../../../AGENTS.md) for Flask web application and microservices architecture.

## Why this exists
- This service offloads all filesystem browsing and metadata endpoints from the Flask monolith onto a Starlette app that can be scaled and rate-limited independently.
- It protects the main site from aggressive crawlers that were hammering directory listings while keeping the familiar `/browse`, `/download`, and `gdalinfo` features intact.
- The microservice runs under gunicorn with uvicorn workers (port 9009 in production) and is fronted by Caddy in the Docker deployments; legacy systemd service files remain for non-Docker installs.

## Filesystem access contract

Browse, file inspection, downloads and aria2c manifests reflect actual directory
contents. Only security and PII guards may restrict existing files: authorization,
containment and sensitive-path protections remain mandatory. Stale, partial,
legacy or unreceipted model outputs are inspectable; generic file access does
not certify scientific results and does not take model lifecycle locks.
User-selected search/sort/pagination remains available. Raw retired archive files
are ordinary downloadable files, without virtual archive traversal. See the
[canonical filesystem contract](../../../docs/schemas/browse-filesystem-contract.md).

Pickle files (`.pkl` and `.pickle`, in any letter case) remain visible and
downloadable as original bytes. Preview and D-Tale actions are unavailable;
direct preview or D-Tale requests return HTTP 415. Existing raw download modes
remain available. These restrictions prevent server-side pickle execution;
supported table formats keep their existing behavior. This approved contract
amendment is implemented and locally validated; deployment pending.

## Opening a directory

You can follow a link as soon as the listing appears. A dash in the size
column means the folder count is pending or unavailable. Zero means Browse
checked that folder and found no visible entries. Counts cover one level.
If the count request fails, existing links still work.

The page requests `_browse_counts=1` once on its current URL when there
are directory rows. The server repeats authorization and page selection,
then streams one NDJSON record per available count. The browser matches
encoded filenames and ignores incomplete records. Files API clients continue
to receive directory metadata with their JSON response.

## High-level architecture
- **Application**: `wepppy/microservices/browse/browse.py`
  - Creates a Starlette app and registers the browse UI plus compatibility download and gdalinfo helper routes.
  - Reuses the existing Jinja templates (directory listings, text viewer, etc.) but renders them outside Flask.
  - Contains shims so templates that call `url_for(...)` or expect `SITE_PREFIX` still work.
- **Async execution**
  - Regular and runtime-managed directory scans run off the event loop. HTML and streamed results share the same page selection.
  - CSV/TSV previews that use pandas run in `asyncio.to_thread` so the event loop stays responsive.
  - Parquet previews and browse download CSV exports avoid Arrow-to-pandas conversion in `browse`; they use bounded DuckDB/PyArrow table queries and batch CSV writing.
- **Supporting modules**
  - `_download.py`: serves compatibility file downloads, parquet-to-CSV conversion, and aria2c manifests. Exact run archive ZIP delivery can be routed to the dedicated `download` service.
  - `dtale.py`: forwards supported tabular files to the D-Tale loader service and returns redirects.
  - `files_api.py`: JSON `/files` route parsing, validation, and payload assembly.
  - `listing.py`: manifest creation plus sorted/paginated directory listing helpers.
  - `_gdalinfo.py`: shells out to `gdalinfo -json` and returns raster metadata.

## Directory layout (key files)
```
wepppy/microservices/
  browse/
    browse.py            # Starlette application factory and browse UI logic
    _download.py         # Compatibility download + aria2c routes shared with browse
    dtale.py             # D-Tale loader bridge handlers and URL helpers
    files_api.py         # JSON files endpoint handlers
    listing.py           # Manifest + directory listing internals
    counts.py            # Authorized child counts and bounded NDJSON streaming
    README.md            # Browse service documentation
  _gdalinfo.py           # gdalinfo JSON route shared with browse
  _service_files/        # systemd / gunicorn configs (browse service runs on 9009)
```
Templates remain in `wepppy/weppcloud/routes/browse/templates/browse/`.

## Routes & options
| Route | What it does | Notable query params |
|-------|---------------|----------------------|
| `/weppcloud/runs/{runid}/{config}/browse/` | Top-level directory view with pagination and filters. | `page` (1-based start index), shell-style wildcard filter (`../output/p1.*`), `diff={runid}` to show diff links against another run. |
| `/weppcloud/runs/{runid}/{config}/browse/{subpath}` | Lists a directory or displays a file. Handles text, archives, tables, and binary downloads. | Same as above plus file-specific options: `repr=1` (management/soil annotation), `raw=1`, `download=1`. Parquet viewers additionally accept `pqf=<base64url-json-filter>`. |
| `/weppcloud/runs/{runid}/{config}/schema/{subpath}` | Returns parquet column metadata for browse row-level schema preview. | *(no additional options; parquet files only)* |
| `/weppcloud/runs/{runid}/{config}/download/{subpath}` | Direct file download. Exact `archives/*.zip` routes are served by the dedicated `download` service when Caddy cutover is active; browse continues to handle compatibility downloads and parquet CSV conversion. | `as_csv=1` for parquet conversion; parquet targets also accept `pqf=<...>` for filtered parquet/CSV output. |
| `/weppcloud/runs/{runid}/{config}/dtale/{subpath}` | Loads parquet/CSV/TSV/Feather/Arrow into the D-Tale service and redirects to the D-Tale dataset URL. | Parquet targets accept `pqf=<...>` when filter feature flag is enabled. |
| `/weppcloud/runs/{runid}/{config}/aria2c.spec` | Generates an aria2c manifest for pulling the entire run. | *(no additional options)* |
| `/weppcloud/runs/{runid}/{config}/gdalinfo/{subpath}` | Returns `gdalinfo -json` for a raster file. | *(no additional options)* |
| `/weppcloud/culverts/{uuid}/browse/{subpath}` | Browse culvert grouped-run artifacts. | *(same viewer params as run browse)* |
| `/weppcloud/culverts/{uuid}/schema/{subpath}` | Returns parquet column metadata for culvert browse rows. | *(no additional options; parquet files only)* |
| `/weppcloud/culverts/{uuid}/download/{subpath}` | Download culvert grouped-run artifacts. | `as_csv=1` for parquet conversion. |
| `/weppcloud/batch/{batch_name}/browse/{subpath}` | Browse batch grouped-run artifacts. | *(same viewer params as run browse)* |
| `/weppcloud/batch/{batch_name}/schema/{subpath}` | Returns parquet column metadata for batch browse rows. | *(no additional options; parquet files only)* |
| `/weppcloud/batch/{batch_name}/download/{subpath}` | Download batch grouped-run artifacts. | `as_csv=1` for parquet conversion. |

All routes honor the site prefix automatically (default `/weppcloud`). If the service is deployed behind another prefix, set `SITE_PREFIX` in the environment.

## Dedicated download service boundary

Critical run archive downloads are split out of `browse` into the dedicated [`download`](../download/README.md) microservice. The implementation package is [`docs/work-packages/20260619_dedicated_download_service/`](../../../docs/work-packages/20260619_dedicated_download_service/).

Current route ownership:

1. `browse` remains the interactive filesystem UI and metadata service for listing, previewing, filtering, schema lookup, D-Tale handoff, `gdalinfo`, and non-migrated compatibility routes.
2. The dedicated `download` service owns exact archive delivery for `/weppcloud/runs/{runid}/{config}/download/archives/*.zip`.
3. The download service runs in its own process/container path with independent worker counts, timeouts, concurrency controls, health checks, and logs.
4. Archive delivery is range/resume friendly and observable: full and partial responses record status, bytes sent, duration, file size, range start/end, client abort/error reason when known, sanitized path category, client address, and user agent.

This split is not expected to remove the shared NFS/run-root dependency by itself. It is intended to remove non-NFS common-cause vectors from critical downloads: browse directory scans, table previews, parquet/CSV export work, D-Tale bridge traffic, crawler pressure, and browse worker RSS growth should not compete with long archive streams once the route is active.

The dedicated service preserves the canonical browse authorization and path-boundary contracts. Download links exposed by browse remain stable for users; Caddy routing decides which backend receives the exact archive route during rollout.

## Parquet quick-look filters
- Feature flag: set `BROWSE_PARQUET_FILTERS_ENABLED=1` to enable parquet filter handling in browse, download/CSV, and D-Tale bridge flows.
- Preview cap: `BROWSE_PARQUET_PREVIEW_LIMIT` (default `500`) limits parquet browse preview rows for both filtered and unfiltered parquet previews.
- Preview pages must show one fixed top-of-page banner that states the rendered table is an HTML preview, not the full parquet file, and keeps full-file/CSV download actions visible. When a `pqf` filter is active, the filter summary/code appears inside the same banner; do not add a second standalone filter notice below it.
- The parquet preview banner, table preview, and directory-page Parquet Data Filter builder must use WEPPcloud theme tokens from `ui-foundation.css`/`all-themes.css` plus the persisted `wc-theme` bootstrap. The banner and builder are represented in Theme Lab so `wctl run-playwright --suite theme-metrics` samples their preview/filter/action/control contrast pairs for every catalog theme.
- Export cap: `BROWSE_PARQUET_EXPORT_MAX_ROWS` (default `2000000`) limits filtered parquet/CSV export rows.
- Query parameter: `pqf` is URL-safe base64 JSON with this tree contract:
  - Group node: `{"kind":"group","logic":"AND"|"OR","children":[...]}`
  - Condition node: `{"kind":"condition","field":"<string>","operator":"Equals|NotEquals|Contains|GreaterThan|LessThan","value":"<string>"}`
- Validation limits: max depth `6`, max nodes `50`, field length `128`, value length `512`.
- Operator semantics:
  - `Contains` is case-insensitive.
  - `GreaterThan` and `LessThan` are numeric-only.
  - Numeric comparisons gracefully exclude missing/`NaN` values.
- Error contract:
  - Invalid payload/schema/operator -> HTTP `422`, `error.code = "validation_error"`.
  - Valid filter matching zero rows in export flows -> HTTP `422`, `error.code = "no_rows_matched_filter"`.
  - Filtered export exceeding configured row cap -> HTTP `413`, `error.code = "parquet_filter_row_limit_exceeded"`.
- Cross-reference: `docs/schemas/weppcloud-browse-parquet-filter-contract.md`.

## Browse tree theming
- Directory tree and tree-style not-found pages load `ui-foundation.css`, `all-themes.css`, and `theme.js`, with the same pre-paint `wc-theme` bootstrap used by other standalone browse templates.
- The Default theme preserves the legacy directory row colors exactly: odd rows `#ffffff`, even rows `#f6f6f6`, and hover rows `#d0ebff`.
- Named themes override those row variables through generic `:root[data-theme]` values. Odd rows use the theme surface, while even and hover rows mix the theme alternate surface with the theme border token so every catalog theme has distinct odd/even/hover row styling without hand-maintained per-theme CSS.
- Browse tree row contrast is represented in Theme Lab and covered by `wctl run-playwright --suite theme-metrics`; add new tree row states there before relying on theme metrics coverage.

## Parquet memory behavior
- `browse` must not call `pd.read_parquet(...)` or `table.to_pandas()` in request paths. Long-lived Gunicorn workers can retain high RSS after Arrow-to-pandas conversion, even after Python objects are released.
- HTML parquet previews use DuckDB `read_parquet` with the preview row cap and render the resulting Arrow table directly.
- Unfiltered parquet-to-CSV downloads write PyArrow record batches to CSV and drop pandas physical index columns from the output header.
- Filtered parquet and filtered CSV downloads reuse the existing DuckDB filter contract and enforce `BROWSE_PARQUET_EXPORT_MAX_ROWS` before materializing the bounded Arrow result.
- Parquet preview/export paths log operation name, basename, file size, row count when known, duration, worker RSS before/after, and status. They must not log file contents, auth tokens, or raw filter payloads.
- D-Tale remains a separate service. The browse bridge only forwards validated path/filter metadata; any pandas conversion inside the D-Tale service is outside `browse` worker RSS.

## Auth policy
- Canonical policy: [`docs/schemas/weppcloud-browse-auth-contract.md`](../../../docs/schemas/weppcloud-browse-auth-contract.md).
- Run routes (`/runs/...`) support public-run anonymous browse for non-sensitive paths.
- Group routes (`/batch/...`, `/culverts/...`) enforce token-based auth and claim scoping.
- Culvert downloads (`/weppcloud/culverts/{uuid}/download/*`) require current human `culvert_runner` group access or the registered Culvert integration's batch-bound browse credential. Broad human roles do not substitute for group membership; normal token signature, expiry, revocation, scope, and resource binding still apply.
- Batch browse re-auth uses a bridge redirect via `/weppcloud/runs/batch;;<batch_name>;;_base/?next=...` to mint browse session cookies for browser flows.
- Root-only paths (`_logs`, exception logs) require `Root` role on all route families.

## Behavior details
- **Security**
  - Path traversal is blocked by comparing real paths against the resolved run directory.
  - Missing resources return 404/JSON errors rather than Flask responses.
- **Hidden entries**
  - Dot-prefixed entries are always omitted from listings.
- **Performance**
  - The primary scan still reads and sorts the current directory. Child counts are independent of that page load.
  - Parquet previews and CSV conversions avoid pandas DataFrame materialization in `browse`; non-parquet table conversions still run in thread executors.
- **Template shims**
  - `url_for` supports the common `command_bar.static` and `static` endpoints. Extend the shim before pulling additional Flask templates.
- **Logging**
  - `/health` polling is filtered from gunicorn/uvicorn access logs.

## Manifest-backed directory listings
- Status: **unstable/disabled** in runtime listing paths. `listing.get_page_entries` forces filesystem discovery and does not serve cached rows from `manifest.db`.
- `manifest.db` is created when a project flips to readonly; it lives at the run root and is built by `create_manifest` in `browse.py` using the same traversal logic as on-demand browsing.
- SQLite stays in WAL mode with `synchronous=NORMAL` for fast reads. The `entries` table stores `dir_path`, `name`, `entry_type` (file, directory, symlink), `size_bytes`, `mtime_ns`, `child_count`, and `symlink_target`. `entry_type` sorts with raw byte ordering so listings match `ls`.
- Directory rows carry a `child_count` so pagination never shells out. Symlink rows capture `symlink_is_dir` so the UI can label folder links correctly and suppress download buttons for directory links.
- The manifest response badge path remains in code for rollback/re-enable work, but should stay inactive while manifests are disabled.
- Queries fall back to on-demand scans whenever the manifest is missing, unreadable, or a pattern cannot be expressed with SQLite `GLOB` semantics.

### Creation workflow
- `project_rq.set_run_readonly_rq(runid, readonly)` performs the toggle: it updates the `READONLY` sentinel, removes any stale manifest, and rebuilds `manifest.db` for non-child runs.
- The worker publishes start/complete/error messages through `StatusMessenger` so `Project._notifyCommandBar` can report progress without changing the browser contract.
- The project blueprint queues `set_run_readonly_rq`; the worker flips the `READONLY` sentinel and handles manifest creation/removal before reporting back to the UI.
- Clearing readonly removes `manifest.db` (if present) after the sentinel file disappears.

### Browse integration
- `get_page_entries` currently skips manifest reads and serves listings via live filesystem discovery.
- Directory rows compute counts from live filesystem state and symlink metadata so links render correctly.
- Symlink directories inherit the folder styling and omit download links; file symlinks still show download buttons and targets (`name -> dest`).
- `using_manifest`/`cached` indicators should remain false/absent while manifest reads are disabled.

### Known limitations
- The manifest only refreshes when readonly changes; manual edits to a readonly tree are not detected until a rebuild runs.

## Operating the service

For slow navigation, check `Slow Browse` warnings for the run, relative
directory, phase (`listing`, `nodir` or `count`) and elapsed seconds over five.
The optional count pool uses up to three threads per worker across clients.
With eight workers this allows up to 24 concurrent optional scans. Leaving a
page stops new submissions. An already running filesystem call can finish.
The counter checks the opened directory via Linux `/proc/self/fd`. If it
cannot verify or read a directory the count stays unavailable.

- Systemd unit: `wepppy/microservices/_service_files/gunicorn-browse.service` (binds to 0.0.0.0:9009 with uvicorn workers).
- Docker/Caddy wiring: `docker/docker-compose.dev.yml`, `docker/docker-compose.prod.yml`, `docker/docker-compose.prod.wepp1.yml`, `docker/caddy/Caddyfile`, and `docker/caddy/Caddyfile.wepp1` route browse traffic to `browse:9009`; exact archive ZIP traffic can route to `download:9011`.
- Health check: `GET /health` returns `OK`; Caddy or HAProxy health handling depends on the deployment.
- Restart after code changes: `systemctl restart gunicorn-browse` (or equivalent in your environment).

## Future enhancements
- Expand the `url_for` shim (or replace it) before migrating more Flask templates.
- Consider caching popular directory listings or large file renders once LRU caching is revisited.
- Centralize run-context resolution so `_download.py`, `_gdalinfo.py`, the dedicated download service, and future helpers reuse a single implementation.

## Native CSV downloads

CSV downloads are generated on demand by the required Rust converter and streamed
from a completed temporary file. They are not saved as project outputs: retained
copies could become stale or make users expect automatic generation. Raw Parquet
files remain available if conversion fails. Filtered CSV uses the same native path
for run, directory-backed, culvert and batch requests.

CSV conversion has no environment settings or Python fallback. Two shared slots
cover staging, conversion and response consumption across all workers; busy
requests receive503 with Retry-After. Filters are always enabled for CSV with a
fixed2,000,000 matched-row limit; unfiltered exports retain their separate larger
resource envelope. Existing preview/D-Tale/filtered-Parquet settings are unchanged.
See the [integration contract](../../../docs/schemas/parquet-csv-integration-contract.md)
for fixed paths, limits, errors and cleanup, and the
[CLI guide](../../../tools/parquet_csv_cli/README.md) for build/preflight commands.
