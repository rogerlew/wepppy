# WEPPpy integration map

Reviewed at `rogerlew/wepppy@cfa40f838e9cf70d723dc68b3e06d9c8e24dc1b6`.
Paths start at the repository root unless a section gives a prefix. These
are change and verification boundaries. A listed caller need not change
when its shared owner supplies the behavior. This is a static inventory
plus [paired Linux](comparison.md) and [mapped output](mapped-probe.md) probes, with no live project execution.

## Who can choose a binary

| Boundary | Current owner and proposed action |
| --- | --- |
| Config and presets | `wepppy/nodb/configs/_defaults.cfg` (`_defaults.toml` symlink) selects `cligen_db`. Leave it and old presets alone. Support project-owned config and all Builder creators. Preserve both generator and observed policy. In `wepppy/nodb/project_config_snapshot.py` check `resolve_preset_snapshot`, locale projection, serializer and manifest. Keep the key out of `config_builder/preset_policies.toml` query overrides. |
| Overrides and legacy readers | `wepppy/microservices/rq_engine/project_routes.py` merges JSON, query and config tokens. Reserve dotted and colon names as for locales. Cover `wepppy/nodb/project_config_reader.py` (`_legacy_result`, `load_project_config`) and `wepppy/nodb/base.py` (reader disabled, defaults, `set_attrs`). `config_get_str` normalizes empty and null-like values. Read the raw option so only literal absence defaults. Honor existing flattened/parent authority and config-only warning states. |
| Builder model | Under `wepppy/nodb/config_builder/` extend `schema.py` (`BuilderSelections`), `snapshot.py` (closed payload, review and manifest), `registry.py` (deployed inventory revision, cache), `resolver.py` (allowed combinations, one writer and parent chain), public exports and affected `.pyi`. Keep the generator distinct from `wepp_binary`, `climate` and `climate_station_database`. Include an explicit selection in preview and idempotency identity. Omitted old payloads keep old interpretation. |
| Builder scope | Check `config_builder/profiles/{locales,climate}/` and `wepppy/nodb/locales/{locale_profiles,climate_catalog,capability_graph}.py`. Intersect with locale, station catalog and supported modes. Avoid a mutable capability axis. Preserve description v2 and stored graph v3 semantics. If the contract requires incompatible shape changes, version them and retain old-client omission behavior. |
| Builder client and API | `wepppy/microservices/rq_engine/builder_routes.py` (description, `_validated_candidate`, validate and create including replay), `wepppy/weppcloud/templates/config_builder.htm` and `controllers_js/config_builder.js` (under weppcloud). Expose the same supported IDs and observed routes to all creators. Use ordinary creation permissions, independently check writes, handle stale registry and reset review on edits. No CLIGEN role or group. |
| Updates | `wepppy/nodb/project_config_update.py` (`_builder_selections`, patch diff, preserved-shape validation, refresh), `project_config_capabilities.py`, `wepppy/microservices/rq_engine/project_config_update_routes.py` (`_PreservedClimateModel`), `wepppy/rq/project_config_update_rq.py` and `project_config_update.js`. Recomposition can offer missing keys as additions. Suppress backfill and switching. Preserve stored presence/value, verify manifest agreement when available and reject drift. Refresh currently permits exactly `cligen_db` in preserved climate. Keep generator outside the patch, asserting equality on both sides, or explicitly version that envelope. |
| Negative surfaces | No selector in `templates/controls/climate_pure.htm`, `controllers_js/climate.js`, `routes/nodb_api/climate_bp.py`, `routes/run_0/run_0_bp.py` under weppcloud, WEPP Exec, or `rq_engine/{schema_defaults_*,orchestration_read_routes}.py`. Check run updates, uploads, generic writes, recipe/API replay and reserved key aliases. Preserve seed controls and station ranking. |

**Preset discovery matters.** A top-level preset would appear through
`wepppy/nodb/base.py:get_configs`, `wepppy/weppcloud/routes/run_0/run_0_bp.py`,
`templates/run_0/create_index.htm`, `rq_engine/setup_discovery_routes.py` and
`routes/batch_runner/batch_runner_bp.py`. A separate public preset is
unnecessary. When exercising configured presets verify `preset_policies.toml`,
name and alias admission and the writer-disabled path. Named snapshots
use `<preset>.cfg`. Builder writes `config.cfg`. Require a project-owned
snapshot to pin an explicit opt-in. A legacy reader using mutable shared
defaults cannot freeze it. Test existing creation permissions before replay.
No new group, identity policy or special interface.

## From project to job

- `wepppy/nodb/core/climate.py` initializes the station database separately.
  Read a validated generator ID from effective config when building. Avoid a
  second writable selector in `climate.nodb`. Keep metadata for the last
  completed output independent of today's installation. Check `climate.pyi`
  and `stubs/wepppy/nodb/core/climate.pyi` when exposing any new methods.
- `wepppy/microservices/rq_engine/climate_routes.py` admits and saves a
  `build_payload`. `wepppy/rq/project_rq.py:2154` reloads and replays it under
  the directory lock. Reject overrides at ingress and in `climate_input_parser.py`
  before mutation. Compare a server-derived identity at admission and execution
  with existing job metadata, never a client-supplied command. Test stale job
  selection in `wepppy/rq/climate_attempt.py` (display only), directory
  locking and orphan processes in `wepppy/rq/directory_locks.py` and worker retry. No queue edge change.
- In `wepppy/nodb/core/climate_build_router.py:107–145` non-staged builds
  clear filenames and prior files before mode validation. Admit mode, spatial
  setting, scaling, resolved seed and installed release **before** that branch.
  Guard direct `Climate.build(attrs=...)` too. Revalidate mutable inputs at
  commit under the owner lock. `climate_multiple_build.py` captures and compares
  immutable inputs, `climate_edde_build.py` has a separate capture. Give every
  child the same selection, with independent file names and attempts.
- `wepppy/nodb/batch_runner.py` starts builds and explicitly synchronizes
  selected fields in `BASE_PROJECT_RESYNC_RULES`. Keep seed override distinct
  from runtime seed. Check config authority and invalidate affected descendants
  on retry. An incompatible leaf fails without copying a new runtime choice.
  Check `wepppy/rq/culvert_rq.py` direct jobs and `wepppy/rq/batch_rq.py`.
- Verify paired config preservation in `wepppy/rq/project_rq.py` forks,
  `project_rq_archive.py` and `wepppy/nodb/mods/omni/omni_clone_contrast_service.py`.
  Parent-owned and symlinked climates retain original attribution. No implicit
  regeneration or rebinding through a different host's default.

## Execution paths

Start in `wepppy/nodb/core/climate_mode_build_services.py`. In this table
bare filenames refer to `wepppy/nodb/core/` and `climates/` starts at `wepppy/`.

| Path | Actual launch or bypass | Disposition |
| --- | --- | --- |
| Vanilla | `climate.py:1653` → `Cligen.run_multiple_year` in `climates/cligen/cligen.py:2212`. Option 5, first year 1, requested years, staged station. | Test all supported catalogs, years, seeds, scales and spatial derivatives. Preserve exact station, names, monthlies, text and log semantics. |
| Modified stochastic | `climate.py:1489`, `climate_build_helpers.py:1195–1346` and `climates/prism/__init__.py`, `wepppy/eu/climates/eobs/eobs.py`, `wepppy/au/climates/agdc/agdc.py` → `par_mod` and `_run_cligen_posix`. | Separate launch. Default burn 12345. Preserve modified station and catalog, process-pool propagation and retry controls. Cover automatic, zero and positive seeds. Document [K10](../../../binary-lifecycle.md#cligen-seeds-and-storm-timing). |
| Observed and ObservedPRISM | `climate_observed_build.py` stages Daymet. `climate_build_helpers.py` builds Daymet and interpolated variants. | Qualify PRN and mapped Daymet. Preserve temperature, dew point, wind, radiation bounds and monthlies. |
| GridMetPRISM | `climate_observed_build.py` and `climate_gridmet_multiple_build_service.py` → GridMET helpers. | Qualify PRN and mapped GridMET. Cover watershed and per-hill interpolated calls, station staging and observed prefix replacement. |
| Historic Prism800m | `climate_prism_build.py` → `climates/prism/wepp_adapter.py`. | Qualify both routes. Keep native cells, wind, model dew point floor, observed bounds, cache receipts and staged publication. Review raw mapped TD and trace events. |
| Future and EDDE | `climate.py:1704` → `build_future` (MACA). `climate_edde_build.py` and `climates/edde/cligen.py:89–109` explicitly use 5.3.2 and hash `runner.cligen532`. | Qualify both via PRN with strict supervision, EDDE identity and replay. Current producers lack directly mappable humidity. |
| Multiple and MultipleInterpolated | `_prism_revision`, `run_prism_revision`, Daymet and GridMET process pools and separate Prism800m cell loop. | Distinguish deriving children from a master and independently generating each child. Test concurrency, per-child receipts, supersession and partial failure before admission. |
| SingleStorm and SingleStormBatch | `climate.py` guards deprecated authoring. `climates/cligen/single_storm.py` still launches option 4 with percentage conversion. | Do not enable. Preserve saved-input handling and existing direct helpers. |
| Independent callers | `StationMeta.build_ghcn_daily_climate` in `climates/cligen/cligen.py:1749`, `build_observed_prism` and `build_observed_snotel` helpers, `climates/validation/{24_us_stations/build_us_climates,build_snotelf2}.py`. | Inventory separately from project routing. Direct legacy Python calls retain defaults. |
| Existing files | ObservedDb, FutureDb, DepNexrad, `Climate.set_user_defined_cli`, `climate_upload_revision.py` and `rq_engine/upload_climate_routes.py`. | Copy, download or upload without launching a generator. Never stamp them as Rust output. Undefined and invalid modes keep existing errors. |

## Binary, output and delivery

1. Keep `wepppy/climates/cligen/binary_provenance.py` strict for `cligen532`.
   Other basenames may be labeled unverified. Never reuse that path for Rust.
   `tools/vendor_cligen_release.py` expects a Fortran build. Add a separate
   reviewed release importer and a small adapter beside `cligen.py`.
   `cliver` has legacy catch-all branches. Dispatch explicitly before them.
2. Use the exact prepared `.par`. For PRN preserve `df_to_prn` units,
   quantization, sentinel padding and MX .5 P adjustment. Legacy `run_observed`
   uses `-t6 -I2`, retries only timeouts, and scans combined stdout/stderr
   for convergence markers. Rust uses YAML `observed.prn` and Fourier interpolation. Compare
   runtime diagnostics, EOF, year caps and quality handling before admission.
   For [mapped Parquet](observed.md) branch before the PRN writer. Include the
   GridMET, Daymet and PRISM producer owners, native revision and v2 readback.
   Keep v2 files, raw text and metadata reachable as a matched set.
3. Keep raw outputs separate from postprocessing. `wepppy/nodb/_derived_build.py`
   publishes flat regular files. `climate_observed_build.py` copies staged
   entries and `climate_prism_build.py` filters files. Use unique attempt
   staging and an explicit publish list. Never let raw CLI copies enter
   ordinary file discovery. `climate_scaling_service.py` can select `scale_`
   derivatives. Record raw and active hashes separately.
4. Verify `ClimateFile` parsing, `climate_artifact_export_service.py`,
   `wepppy/climates/cli_parquet.py` and `wepppy/wepp/interchange/_utils.py`.
   Preserve `climate/wepp_cli.parquet`, its `wepppy_cli_source` receipt, peak
   intensities and frequency CSV. Rust `.cli.parquet` is a different product.
   Read back `wepppy/rq/wepp_rq_stage_prep.py`, `wepp_prep_service.py:608`
   and `wepp.py:2772` copies to `wepp/runs/p<ID>.cli` and `pw0.cli`.
   Verify an actual model run, reports, downloads and completed-run citations.
5. Check `docker/Dockerfile`, `docker/docker-compose.{dev,prod,prod.worker,prod.wepp3}.yml`,
   active overlays and `scripts/deploy-production.sh`. Verify packaged assets
   under worker identities and mounts including batch, Builder cache refresh
   and archive-reader compatibility. Keep installed wctl deployment authority.
   No deployment or change to openWEPP infrastructure is requested.

## Other consumers to regression check

Preserve the five-record metadata positions and daily text semantics for
`wepppy/wepp/interchange/hill_chemistry.py`, `wepppy/wepp/reports/return_periods.py`,
`wepppy/weppcloud/bootstrap/pre_receive.py`, `wepppy/rq/wepp_rq_stage_helpers.py`,
ash, RHEM, RUSLE and Geneva under `wepppy/nodb/mods/`. Inspect
`wepppy/weppcloud/templates/reports/climate.htm` and
`wepppy/weppcloud/routes/gl_dashboard.py` for attribution and year indexing.
`wepppy/export/export.py` copies the whole climate tree for WinWEPP.
Test exports, Browse and archive membership for attempt files. Keep the
station-based ERMiT export and existing usersum help accurate. These are
downstream checks, with no new selection authority.

Three consumer groups have concrete filename assumptions. Use these as
regression checks when selecting the attempt layout.

| Under `wepppy/` | Assumption to preserve |
| --- | --- |
| `mcp/report_files.py:37`, `nodb/mods/swat/swat_recall_mixin.py:367`, `profile_recorder/{assembler,playback}.py` | File lists, fallback selection and replay can see extra top-level `*.cli` files. Retain raw and failed attempts in visible subdirectories, outside that search. |
| `nodb/mods/roads/_native_runner.py`, `nodb/mods/ag_fields/{ag_fields,concept1_inputs,corpus_execution,watershed_integration}.py`, `rq/{omni_rq,watershed_timeout}.py`, `wepp/interchange/versioning.py` | Preserve the prepared per-hill and channel names, formats, relative paths and freshness behavior. |
| `nodb/mods/postfire_debris_flow/production.py`, `query_engine/storm_event_analyzer.py`, `nodb/skeletonize.py`, `weppcloud/routes/nodb_api/return_period_scenarios.py` | Keep `climate/wepp_cli.parquet` as the active text-derived report. Test reduced project copies and child scenarios too. |

Repeat the call-site search at implementation start, including tests and
any new wrappers. Use `git grep -nE 'Cligen\(|cligen532|par_mod\(|run_multiple_year\(|run_observed\(|build_climate_rq\(|climate\.build\(' -- '*.py'`
and a second pass for `cligen_db|cligen_seed|climate_station_database|wepp_binary`.
Check deployed plugins and external consumers separately.
