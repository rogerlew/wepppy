# tests/AGENTS.md
> Agent playbook for maintaining and extending the WEPPpy test suite.

## Authorship
**This document is owned by the AI agents maintaining the repository. Update it whenever you extend the test harness, add new suites, or change execution requirements.**

## Purpose
Human contributors rely on `tests/README.md` for the quick-start view. This file captures the deeper guidance agents need to keep the suite healthy: structure, fixtures, patterns, and expectations when authoring new tests.

A test used as a gate must fail when its acceptance condition fails. Keep informational sweeps that collect failures outside default pytest collection so a green test count has a clear meaning.

## Test Taxonomy

| Area | Location | Focus |
|------|----------|-------|
| Pure template rendering | `tests/weppcloud/routes/test_pure_controls_render.py` | Add cases under `tests/weppcloud/routes/pure_controls/` and import each case and fixture in the entry module. Run that file to exercise all template families. Use `mutable_jinja_env` for changes to globals, filters or nested state. |
| Account identity | `tests/weppcloud/routes/test_account_security.py`, `test_security_oauth_routes.py`, `tests/weppcloud/bootstrap/test_account_identity.py`, `tests/weppcloud/test_account_identity_migration.py` | Real auth forms/CSRF, mailbox sink, signed OIDC/JWT, ORM identity separation, nullable-email consumers and additive migration |
| Forest-RS soils | tests/soils/test_forest_rs.py and tests/nodb/mods/disturbed/test_modify_soils_mofe.py | For native verification expose wepppyo3.forest_soils API 1 and set TEST_FOREST_SOIL_EXPORTER to a local Forest-RS build. See the 20261226_forest_rs_soils work package. |
| Native dependency consumers | `tests/test_pillow_consumers.py`, `tests/test_pycurl_transport.py` | Decode pixels, render WOFF2 and Agg, read compressed HTTP(S) bodies and verify TLS rejection |
| Smoke/import checks | `tests/test_0_imports.py` | Required runtime imports must succeed. Exploratory imports run separately via `tools/diagnose_imports.py`. |
| ADR authoring gate | `tests/tools/test_check_adr_dates.py` | Isolated CLI, explicit date semantics, malformed/absent source, template enforcement and real ADR inventory |
| Diagnostic sanitation | `tests/observability/` | Canary readback of API/file/log/status/RQ outputs, isolated subprocess hooks, explicit disposable Redis socket |
| Utility modules | `tests/test_all_your_base*.py` | Core helpers used across controllers, raster IO, geometry utilities |
| Dependency evidence import | `tests/tools/test_import_dependency_evidence.py` | Private manual retention, exact hashes/image identity, hostile paths and file types, atomic completion, durability failure cleanup; never policy clearance |
| Notification inbox | `tests/weppcloud/test_notifications.py` | Disposable PostgreSQL schemas and unique advisory keys, real TTL/CSRF boundaries, recipient scope and pagination |
| Disturbed OSS | `tests/microservices/test_disturbed_oss.py` | Ordinary Builder isolation. Replay paired projects, forks and restore only with the [private fixtures](../docs/work-packages/20261226_forest_rs_soils/artifacts/r10.md). |
| NoDb controllers | `tests/nodb/` | Singleton behavior, locking semantics, serialization |
| RedisPrep snapshots | `tests/nodb/test_redis_prep_snapshots.py` | Disposable real Redis, deterministic process/file failures, archive and receipt consumer readback; optional marked `RQ212_TEST_REDIS_SOCKET` |
| Culvert batches | `tests/culverts/test_culverts_runner.py`, `tests/culverts/test_culvert_batch_live.py` | Managed clone identity states; opt-in real HTTP admission, parallel workers, all-child success and authenticated artifact readback; live gate uses `redis.StrictRedis` to avoid the autouse recorder |
| Climate/soils/wepp | `tests/climates/`, `tests/wepp/`, `tests/soils/` | Integration against data pipelines and WEPP executables |
| Disturbed matrix | `tests/disturbed/` | 96 canonical hourly hillslope cases including young forest; committed finite climate; legacy/v3 PASS and event-accounting contracts |
| Roads matrix | `tests/roads/` | 516 site-derived native profiles across four textures; declared paired sensitivity helper with exact runtime/calendar guards; separate opt-in full-project checks; reviewed Usersum report |
| Roads generated-soil benchmark | `tests/tools/test_roads_soil_benchmark.py` | Common native report and calendar validation; opt-in cross-binary study under `docs/work-packages/20261029_roads_soil_benchmark/` |
| Roads prepared-soil hydraulics | `tests/tools/test_roads_prepared_soil_hydraulics.py` | Layer-depth and deeper-material preservation; isolated follow-up experiment under `docs/work-packages/20261029_roads_prepared_soil_hydraulics/` |
| Roads OFE budgets | `tests/tools/test_roads_ofe_budget.py` | Finite/calendar checks, unequal-area water transfers, independent sediment reconciliation and factorial invariants; isolated `20261029_roads_ofe_budget` study |
| Roads buffer drainage | `tests/tools/test_roads_buffer_drainage.py`, `test_roads_buffer_reconciliation.py` | Buffer-only material invariants, native depth threshold expectations and explicit upstream-coupling diagnostics; `20261029_roads_buffer_drainage` study |
| Roads drainage validation | `tests/tools/test_roads_drainage_validation.py`, `test_roads_drainage_runtime.py` | Buffer-only invariants, zero references, native UI activation and runtime inventory; `20261029_roads_drainage_validation` study |
| Roads parameterization program | `tests/tools/test_roads_parameterization_*.py`, `test_roads_engineered_surface.py` | Generated-material preservation, conductivity cap scope, numerical/physical gates and failed-case denominators; native runs remain isolated study artifacts |
| Microservices | `tests/microservices/` | Starlette/FastAPI endpoints, payload validation |
| Fork source activity | `tests/microservices/test_fork_source_activity.py` | Real RQ worker, RedisPrep receipts and leases using the RQ lifecycle fixture and optional `RQ212_TEST_REDIS_SOCKET` |
| WEPP admission persistence | `tests/microservices/test_wepp_admission_persistence.py` | Real NoDb rejection/readback, disposable Redis leases/replay, and prepared soil inputs; uses the RQ lifecycle fixture and optional `RQ212_TEST_REDIS_SOCKET` |
| Shared project asset declarations | `tests/test_project_assets.py`, `tests/nodb/test_shared_asset_publication.py` | Declaration invariants, real writer output, managed refresh receipts, query values and Feature Export source digests |
| Query engine | `tests/query_engine/` | DuckDB-backed analytics, MCP endpoints |
| Go microservices | `services/status2/internal/**/_test.go` (Go) | Go-based WebSocket and checklist services (`status2`, `preflight2`) |

## Execution Strategy

- **Isolated worktrees:** use `wctl run-pytest --preflight-only -- tests`
  before a broad run, then the same command without `--preflight-only`. See
  [worktree testing](../tools/wctl2/docs/worktree-tests.md) for explicit runtime
  prerequisites and source receipts. Do not invent per-task mount wrappers.
- **Always run through the Docker wrapper.** `wctl run-pytest …` guarantees Redis stubs, optional dependencies, and env variables match production images.
- **Run complete affected domains first.** Follow the [domain table](README.md#when-to-run-each-complete-file).
  Include downstream domains for shared writers, tools and infrastructure.
  Ordinary broad discovery samples eleven expensive files. Use explicit domain
  paths or `tests --full-suite` to restore them. The native Disturbed study
  independently requires `--run-disturbed-matrix` for its 96 simulations and
  three summaries. Only complete study outputs qualify for publication.
- **Check for unrelated regressions after focused work.**
  - Example focused run: `wctl run-pytest tests/weppcloud/routes/test_climate_bp.py`
  - Broad pre-handoff check for substantive code changes
    `wctl run-pytest tests --maxfail=1`
- **Literal config edits are not test work.** Do not create, modify, or delete a
  test merely to pin a requested config string/number/boolean. Do not run
  pytest, including the full sweep, for a literal-only config edit unless the
  user explicitly requests tests or executable logic also changed.
- **CI vs local parity.** Add new fixtures or stubs so tests pass with no network access and without real Redis/WEPP executables. If a test needs large artifacts, drop them under `tests/data/` and reference them relative to `Path(__file__).parent`.
- **Frontend harness.** When controller changes require Jest or other npm scripts, invoke them via `wctl run-npm <script>` so the `npm --prefix wepppy/weppcloud/static-src` prefix is handled consistently (for example, `wctl run-npm test`).
- **Smoke auth accounts.** For Playwright smoke/axe account provisioning and credential file conventions, read `wepppy/weppcloud/static-src/tests/smoke/AGENTS.md`.
- **Go microservices.** Leverage the compose-managed builders so the toolchain stays isolated:
  - `wctl run-status-tests` runs `go test ./...` for `services/status2`, after a `go mod tidy`. Pass extra arguments (e.g., `-tags=integration ./internal/server`) to widen coverage.
  - `wctl run --rm status-build sh -lc 'PATH=/usr/local/go/bin:$PATH go test -tags=integration ./internal/server'` is the raw escape hatch when you need ad-hoc Go commands.
  - `wctl run-preflight-tests` mirrors the status workflow for `services/preflight2`; tack on `-tags=integration` when you need the Redis/WebSocket flow.
  - Integration cases (tagged `//go:build integration`) spin up `miniredis` and real WebSocket flows; expect to supply `-tags=integration` when you need them.

## Fixtures & Stubs

- `tests/conftest.py` installs a lightweight Redis stub that satisfies `redis`, `redis.exceptions`, and `redis.client.Pipeline` imports. Extend it rather than importing the real Redis client.
- Prefer `tmp_path`/`tmp_path_factory` for on-disk work. For NoDb controllers, pass `str(tmp_path)` to `getInstance`.
- Need a clean environment variable? Use `monkeypatch.setenv` and `monkeypatch.delenv` inside tests.
- Reuse the shared factories in `tests/factories/` whenever you need RedisPrep/Queue/NoDb stubs. `rq_environment` (imported in `tests/conftest.py`) provides recorder-backed helpers so blueprints can assert on queued jobs without copy/pasting mocks.

- RQ orchestration unit tests can explicitly request `wepp_cache_clear_calls`
  or the module-targeted `record_nodb_cache_clear` fixture from
  `tests/rq/conftest.py` to record scoped invalidation without deployment
  filesystem access. Cache-behavior tests retain their real/ordering boundaries.

### Module Stub Management

The [isolation checker](../docs/dev-notes/test-isolation.md) measures collection
and test execution separately from pytest startup/shutdown. Do not retain
collection-time dependency stubs when the canonical runtime supplies real libraries.

**Critical**: When creating stubs for `wepppy` modules via `sys.modules` to isolate tests from heavy dependencies, follow these rules:

1. **Prefer shared fixtures over per-test stubs.** If multiple tests need the same stub, create a session-scoped fixture in `conftest.py` rather than duplicating stub logic.

2. **Match the full public API.** When stubbing a module, inspect its `__all__` export list and implement **every** public function/class that other code might import:
   ```python
   # Check the real module's exports first
   from wepppy.all_your_base import __all__
   print(__all__)  # ['isint', 'isfloat', 'isnan', ...]
   
   # Then ensure your stub covers all of them
   stub.isint = lambda x: ...
   stub.isfloat = lambda x: ...
   stub.isnan = lambda x: ...
   ```

3. **Document stub coverage.** Add a comment listing which functions the stub implements and why certain ones are omitted (if any).

4. **Centralize common stubs.** If `wepppy.all_your_base` stubs appear in multiple test files, extract them to `conftest.py` or a dedicated `tests/stubs.py` module that all tests can import.

5. **Avoid `sys.modules` pollution during collection.** If test modules execute stub creation at module level (outside fixtures), those stubs persist across the entire pytest session. This caused the `isint` import error when:
   - `test_wepp_soil_util.py` created an incomplete stub at import time
   - `test_disturbed_bp.py` later tried to import routes that need `isint`
   - The stub was still in `sys.modules` but missing `isint`

6. **Prefer fixture-scoped stubs when possible:**
   ```python
   @pytest.fixture(autouse=True)
   def stub_all_your_base():
       original = sys.modules.get('wepppy.all_your_base')
       stub = types.ModuleType('wepppy.all_your_base')
       stub.isint = lambda x: ...
       stub.isfloat = lambda x: ...
       sys.modules['wepppy.all_your_base'] = stub
       yield
       if original:
           sys.modules['wepppy.all_your_base'] = original
       else:
           sys.modules.pop('wepppy.all_your_base', None)
   ```

7. **Test stub completeness.** When adding imports to production code from stubbed modules, grep for existing stubs and update them simultaneously:
   ```bash
   # Added 'from wepppy.all_your_base import isint' somewhere?
   git grep "sys.modules\[\"wepppy.all_your_base\"\]"
   # Then update ALL stub sites with the new function
   ```

8. **Run the automated checker.** Execute `wctl check-test-stubs` (or `python tools/check_stubs.py`) before committing to ensure every stub matches the module's `__all__`.

**Recent example:** The `isint` import error occurred because:
- `/workdir/wepppy/wepppy/weppcloud/controllers_js/unitizer_map_builder.py` created a stub with only `isfloat` and `isnan`
- `/workdir/wepppy/tests/wepp/soils/utils/test_wepp_soil_util.py` created a stub with only `try_parse`, `try_parse_float`, and `isfloat`
- Both were missing `isint`, which `/workdir/wepppy/wepppy/weppcloud/utils/helpers.py` imports

**Fix:** Added `isint` to both stubs to match the real module's `__all__` list.

### Test Marker Guidelines

- Treat markers as mandatory metadata. Every test should declare a category marker such as `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.routes`, or `@pytest.mark.microservice`. Pick the one that best matches the subsystem exercised.
- Add `@pytest.mark.slow` for tests that consistently exceed ~2 seconds. Combine with the category marker (`@pytest.mark.integration + @pytest.mark.slow`) as needed.
- Use environment markers (`@pytest.mark.requires_network`, `@pytest.mark.requires_docker`, etc.) when the test depends on optional services. Guard the body with `pytest.importorskip` or fixture checks so it skips cleanly if the requirement is missing.
- Place decorators directly above the test function or class. When an entire module shares the same requirement, set `pytestmark = pytest.mark.<marker>` at the top of the file.
- Avoid conflicting combinations (e.g., `unit` plus `slow`). Either refactor the test to be fast or promote it to an integration-style test.
- When editing legacy tests that lack markers, backfill them as part of the change. We want full coverage across the suite.
- Until the planned `wctl check-test-markers` helper lands, reviewers should manually verify marker usage. Running targeted selections like `pytest -m "not slow"` should still leave a healthy subset of tests.

## NoDb Test Patterns

```python
from wepppy.nodb.core.landuse import Landuse, LanduseMode

def test_landuse_serialization(tmp_path):
    wd = str(tmp_path)
    landuse = Landuse(wd, "project.cfg")

    with landuse.locked():
        landuse.mode = LanduseMode.Gridded
        landuse.dump_and_unlock()

    clone = Landuse.getInstance(wd)
    assert clone is landuse
    assert clone.mode == LanduseMode.Gridded
```

- Always wrap state mutations with `with controller.locked():`.
- Call `dump_and_unlock()` before assertions that require persisted state.
- When testing error handling, patch `controller._logger` to confirm telemetry if relevant.

## Flask Route Tests

- Use `pytest.importorskip("flask")` near the module import to skip neatly when Flask is unavailable.
- Patch `load_run_context`, `get_wd`, and controller singletons to keep tests hermetic.
- Prefer Flask’s test client from a locally constructed app to avoid pulling in the full WEPPcloud factory.

Example from `tests/weppcloud/routes/test_climate_bp.py`:
```python
app = Flask(__name__)
app.config["TESTING"] = True
app.register_blueprint(climate_module.climate_bp)
```

- When routes enqueue Redis jobs, use monkeypatch to replace queue objects with sentinel collectors.

## Microservice & Query Engine Tests

- Import guards (`pytest.importorskip("starlette")`, etc.) keep optional dependencies from breaking the run.
- Stub network calls with `responses` or `httpx.MockTransport`. Never hit real upstream APIs.

## Adding New Tests

1. Mirror the package path: e.g., new module `wepppy/weppcloud/routes/foo.py` → `tests/weppcloud/routes/test_foo.py`.
2. Put fixtures under `tests/data/<area>/` to avoid collisions.
3. Update `tests/__init__.py` or `tests/README.md` only if new top-level directories are added.
4. Document the new suite in this file under “Test Taxonomy”.
5. For substantive production-code or test-harness changes, run:
   ```bash
   wctl run-pytest tests/<path>/...
   wctl run-pytest tests --maxfail=1
   ```

## Quality Expectations

- Deterministic tests only—no reliance on system locale, timezone, or network.
- Keep runtimes fast: integration tests should wrap heavy processes in fixtures that cache generated artifacts.
- Record common gotchas and required fixtures here for future agents.
- Never mock GDAL executables merely to assert command construction or touched
  output paths. Tests claiming GDAL integration or raster conversion coverage
  must invoke the real executable through `wctl`, open the produced artifacts,
  and assert relevant raster semantics such as dimensions, bands, projection,
  nodata, palette, or pixel values. Mocking remains acceptable only for a
  deliberately injected non-GDAL boundary failure and must not be presented as
  evidence that a GDAL workflow works.

---

Keep this document aligned with the suite. When you add new categories or fixtures, update the appropriate sections so the next agent knows the ground truth.
