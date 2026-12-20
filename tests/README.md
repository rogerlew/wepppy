# WEPPpy Test Suite

> Quick guide for humans who just want to run the tests or understand the layout. Agents should see [`tests/AGENTS.md`](AGENTS.md) for the deep dive.

## What's in `tests/`

```
tests/
├── README.md        # Human-friendly quick-start (this file)
├── AGENTS.md        # Agent playbook: fixtures, patterns, expectations
├── conftest.py      # Shared pytest fixtures (Redis stub, helpers)
├── nodb/            # NoDb controller checks
├── weppcloud/       # Flask routes, microservices, websocket glue
├── climates/        # Climate data integrations
├── wepp/            # WEPP executables, translators, soils utilities
├── query_engine/    # DuckDB/MCP tests
├── observability/   # Synthetic secret canaries, API/log/file/process boundaries
└── data/            # Static fixtures and sample payloads
```

Most files mirror the module they cover. For example, `tests/weppcloud/routes/test_climate_bp.py` targets `wepppy/weppcloud/routes/nodb_api/climate_bp.py`.

## Running Tests (recommended workflow)

1. **Ensure environment variables are available**
   - Keep `docker/.env` populated with the shared defaults (UID/GID, secrets, host paths).
  - Optionally create a project-root `.env` (gitignored) or point `WCTL_HOST_ENV` at a personal override.
  - Export anything ad-hoc (`export OPENTOPOGRAPHY_API_KEY=…`) before running tests; `wctl` will fold it in.

2. **Run tests in an isolated container with `wctl`**

   ```bash
   # Fast feedback on a specific area
   wctl run-pytest tests/weppcloud/routes/test_climate_bp.py

   # Directory-level sweep
   wctl run-pytest tests/nodb

   # Final gate before you push or hand off work
   wctl run-pytest tests --maxfail=1
   ```

   See [worktree testing](../tools/wctl2/docs/worktree-tests.md) for prerequisite checks and runtime reuse.

3. **Helpful pytest flags**

   ```bash
   wctl run-pytest tests -k climate     # pattern match
   wctl run-pytest tests -vv            # verbose output
   wctl run-pytest tests --lf           # last failures only
   wctl run-pytest tests --cov=wepppy   # coverage (HTML report in htmlcov/)
   ```

## Broad and domain validation

Run the complete affected domains during development. Then use the broad command to catch regressions elsewhere. A domain path runs every case in that path, subject to existing prerequisites and independent opt-ins. For changes to shared code, include downstream consumers. If unsure, request the comprehensive run.

```bash
# Roads development and the native study
wctl run-pytest -- tests/roads tests/nodb/mods/roads_controller

# Disturbed soils and the separate native study
wctl run-pytest -- tests/nodb/mods/disturbed tests/nodb/test_mofe_scenario_artifacts.py tests/soils tests/disturbed --run-disturbed-matrix

# Ordinary broad discovery, also used by baseline CI
wctl run-pytest -- tests --maxfail=1

# Restore all cases deferred by broad discovery
wctl run-pytest -- tests --full-suite

# Also include the independent native Disturbed study
wctl run-pytest -- tests --full-suite --run-disturbed-matrix
```

The [pytest collection hook](pytest_selection.py) samples only a single repository or `tests` root, including default discovery. Explicit subdirectories, files, node IDs, multiple targets, `-k`, `-m`, `--lf`, `--ff` and coverage runs bypass sampling. Nightly coverage, the sharded runner and the isolation checker retain complete domain cases. This keeps their file inventories consistent. `--run-disturbed-matrix` controls only the 96 native simulations and three summaries. These stay opt-in even with `--full-suite`. Runtime profiles select prerequisites independently of pytest.

### When to run each complete file

Paths are relative to `tests/`. Pass them to `wctl run-pytest --` with the `tests/` prefix, alongside other tests for the change.

| Change affects | Complete file | Ordinary broad coverage |
| --- | --- | --- |
| Roads, study inputs, native runner, shared slope, soil or management writers | `roads/test_roads_matrix.py` | Three native profiles cover no traffic, the reference template and four-segment geometry |
| Disturbed, lookup tables, treatments, Omni, Rosetta or soil preparation | `nodb/mods/disturbed/test_treatment_soil_artifacts.py` | Single-segment thinning, five-segment mulch and a second mixed soil build |
| Land use, management, Omni or multi-segment input assembly | `nodb/test_mofe_scenario_artifacts.py` | Three cover values, three treatments and all cases outside those grids |
| Postfire M3, WhiteboxTools, climate export, WEPP input copying, source acquisition or publication | `nodb/mods/test_postfire_debris_flow_runtime_m3.py` | A fresh run and retry, climate file rematerialization and rejection after legacy input changes. Verify native prerequisites for this suite |
| Soil generation, retention, staging, worker startup or binary layer limits | `soils/test_native_capacity_integration.py` and `soils/test_ssurgo_retention.py` | Large-profile preparation and rejection, material lineage, ordinary output and missing proof |
| Deployment, Compose, wctl, worker registration, governance or release scripts | `scripts/test_deploy_production_execution.py` | Separate plan and Compose tests run. Execution permutations require focused validation |
| Climate, playback, Redis, queues or NoDb locking | `nodb/test_build_climate_race_conditions.py` | Concurrent requests and the separate lock suite |
| PATH CE, reports, assets or rendering dependencies | `nodb/mods/path_ce/test_report_render_integration.py` | Browser sweep columns. Real rendering requires Quarto |
| Worker imports, packaging, notification credentials | `rq/test_optional_discord_imports.py` | Fresh interpreter without a token |
| DEM, worker execution, project state, NoDb or Git | `rq/test_declarative_dem_integration.py` | Refusal and a successful module entry point |

The postfire terrain fixture needs `STALEY_WBT_EXECUTABLE` or the default mounted WhiteboxTools path. A skipped fixture gives no evidence of native execution.

Broad discovery retains publication checks. Never use partial matrix output for a report or scientific comparison. Run the complete producer and its analysis for that purpose.

In modules listed in `BROAD_EXAMPLES`, new cases join domain validation by default. In mixed modules, only functions listed in `BROAD_PARAMETERS` are narrowed. When renaming an example, update the selection and compare ordinary and full `--collect-only -q` results. A missing example in a collected group stops broad discovery.

## Opt-In Integration Toggles

Certain long-running tests reach remote services and stay skipped unless you explicitly enable them. Each flag treats `1`, `true`, `yes`, or `on` (case-insensitive) as “enabled”.

- `WMESQUE_INTEGRATION=1` – allows `tests/services/test_wmesque_retrieve.py` to hit the production WMesque raster service and compare ArcGrid vs GeoTIFF outputs. Expect multi-minute runs and real network traffic.
- `SSURGO_INTEGRATION=1` – enables `tests/soils/test_ssurgo.py` to call the NRCS SDM endpoints and build WEPP soils from live SSURGO/STATSGO datasets. Requires the local SSURGO caches plus network access; plan for heavy IO.
- `OSM_ROADS_POSTGRES_INTEGRATION=1` – includes `tests/topo/test_osm_roads_postgres_integration.py` in broader pytest selections (for example, `tests/topo` or `tests`). The dedicated file path can be run directly without this flag. Requires the compose Postgres service and credentials (`POSTGRES_*` or `WEPPPY_OSM_ROADS_CACHE_DB_URL`).

Export the flag(s) before invoking pytest, e.g.:

```bash
WMESQUE_INTEGRATION=1 wctl run-pytest tests/services/test_wmesque_retrieve.py
SSURGO_INTEGRATION=1 wctl run-pytest tests/soils/test_ssurgo.py
wctl run-pytest tests/topo/test_osm_roads_postgres_integration.py
OSM_ROADS_POSTGRES_INTEGRATION=1 wctl run-pytest tests/topo -k osm_roads_postgres_integration
```

## Tips

- Unit tests use the Redis stub in `tests/conftest.py`. Explicit Redis integration tests require their configured Compose or disposable Redis server.
- Tests assume no network access. If you must touch external services, stub the call or drop mock payloads into `tests/data/`.
- Mirror source layout when creating new tests—if you add `wepppy/foo/bar.py`, expect to create `tests/foo/test_bar.py`.
- Reach for the shared factories under `tests/factories/` instead of hand-rolling Redis/Queue stubs. `rq_environment` (auto-installed via `tests/conftest.py`) gives you a recorder-backed `RedisPrep` + `Queue` pair, while `singleton_factory` helps build NoDb-style controllers with locking/parse stubs.
- Disturbed blueprint coverage (`tests/weppcloud/routes/test_disturbed_bp.py`) demonstrates pairing `singleton_factory` with `rq_environment` to stub NoDb controllers cleanly while exercising `parse_request_payload` paths—use it as the playbook for similar route tests.
- Batch runner coverage lives in `tests/weppcloud/test_batch_runner_endpoints.py` (blueprint flows) and `tests/weppcloud/routes/test_rq_api_batch_runner.py` (queue wiring). Both rely on the shared factories—follow the pattern when expanding coverage.
- Example usage: `tests/weppcloud/routes/test_rq_api_debris_flow.py` demonstrates patching `_redis_conn`, `Queue`, and `RedisPrep` via `RQRecorder` + `singleton_factory` while driving the view function through `app.test_request_context`.
- Frontend helpers/controllers have their own tooling—run `wctl run-npm lint` and `wctl run-npm test` (or `wctl run-npm check`) before shipping JS changes.
- Finish by verifying stubs: `wctl check-test-stubs` ensures `sys.modules` shims match their real module APIs.
- Add or update pytest markers when you touch a test. Every test should declare a category (e.g., `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.routes`) and mark long-running cases with `@pytest.mark.slow`.
- Check [`tests/AGENTS.md`](AGENTS.md) for guidance on fixtures, NoDb serialization patterns, and expectations when adding new suites.

## Smoke Tests

Run `wctl run-pytest --profile python -- tests/test_0_imports.py` to check required runtime imports, including GDAL and the WEPPpy RQ worker. An unavailable optional module produces a skip. An import error inside an installed module fails the check.

For an exploratory inventory, run `python -m tools.diagnose_imports` from a disposable checkout in the development environment. Importing modules executes their top-level code. The command reports failed module names and exits 1 if it observes import failures, including optional integrations. Run it separately from the acceptance suite.

- Playwright smoke harness lives under `wepppy/weppcloud/static-src/tests/smoke`. See [`README.smoke_tests.md`](README.smoke_tests.md) for setup, environment variables, and provisioning/cleanup instructions (`npm run smoke`).

Happy testing! Keep the muscles fresh by running `wctl run-pytest tests --maxfail=1` early and often.

## Omni controller tests

Run the controller and service cases from the repository root with Bash.

```bash
wctl run-pytest --profile python -- tests/nodb/mods/test_omni*.py
```

Choose a controller module by responsibility.

- [Scenarios and controller state](nodb/mods/test_omni.py)
- [Workspace cloning and copied paths](nodb/mods/test_omni_clone.py)
- [Contrast selection and previews](nodb/mods/test_omni_contrast_selection.py)
- [Stream-order grouping and rebuilds](nodb/mods/test_omni_stream_order.py)
- [Contrast sidecars, exports and report readback](nodb/mods/test_omni_contrast_artifacts.py)
- [Contrast preparation, freshness and execution](nodb/mods/test_omni_contrast_execution.py)

## Feature export service tests

Run all service cases from the repository root with Bash.

```bash
wctl run-pytest --profile python -- tests/nodb/mods/test_features_export_service*.py
```

The original [service module](nodb/mods/test_features_export_service.py) covers
execution, cache reuse and publication. The sibling service modules cover
[submission](nodb/mods/test_features_export_service_submission.py),
[materialization](nodb/mods/test_features_export_service_materialization.py),
[source discovery and joins](nodb/mods/test_features_export_service_sources.py),
[identity and units](nodb/mods/test_features_export_service_identity_and_units.py)
and [temporal layouts](nodb/mods/test_features_export_service_temporal.py).

## Roads parameter validation

See [the Roads suite](roads/README.md) for the portable 516-profile matrix,
four-texture comparisons, optional full-site checks and published report workflow.


## Safe traceback validation

Run `wctl run-pytest tests/observability`. The real RQ persistence case is opt-in:
pass `--f5-redis-socket <container-visible Unix socket>` for a disposable Redis
server whose `f5-disposable-server` key is `synthetic-only`. It never uses or
flushes shared Redis. The test checks stored failure strings, callbacks and
actual worker-pool/PFDF/spawn process output. The mounted-file container probe
is `tests/docker/safe_traceback_probe.py`; its fixture and operational limits
are documented in `docs/schemas/safe-traceback-contract.md`.

The session Redis stub also replaces rq-engine's middleware/auth constructor
aliases captured during collection. Tests that exercise those real boundaries
must explicitly supply their own connection; ordinary auth integration tests
must not contact deployment Redis because of import order.

Explicit Compose Redis tests request `runtime_redis_credentials` to restore the
configured password-file path after unit-test environment cleanup. The fixture
captures path metadata only; it does not read or retain credential values.
Disposable-socket tests keep their own connection configuration.
