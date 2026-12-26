# Controllers JS Architecture

> **See also:** [AGENTS.md](../../../AGENTS.md) for Front-End Development section and controller bundling overview.  
> Agent workflow specifics live in [controllers_js/AGENTS.md](./AGENTS.md).  
> **Controller Contract:** See [docs/ui-docs/controller-contract.md](../../../docs/ui-docs/controller-contract.md) for explicit requirements all controllers must follow.

This note explains how the controller JavaScript in `wepppy/weppcloud` is organized, how individual controller modules cooperate with the shared infrastructure, and what needs to happen when you extend the system.

## Presentation conventions

Follow the [established presentation contract](../../../docs/ui-docs/controller-contract.md#established-presentation-conventions):
inspect a comparable controller and reuse the shared Pure macros and layout before
creating custom markup. Keep familiar fields, uploaded filenames, summaries, and
errors consistent across controls; verify the rendered page against that reference.

## Adding a Mods-menu control

Start with the [new-mod integration checklist](../../../docs/dev-notes/dynamic-mod-loading-patterns.md#required-integration-checklist).
It names every registry, template, bootstrap and controller integration point.
First enable from a never-used/off project and disable/re-enable must work through
the actual Mods checkbox without reload. Rendering an already-enabled control is
only the full-page path. The [shared contract](../../../docs/ui-docs/controller-contract.md#dynamic-mods-handling)
defines the required behavior.

## Controller Contract Test Workflow

Audit and repair one controller at a time. Establish intended behavior, render
the actual Jinja template, and assert the field `id`, submitted `name`, option
tokens, and selected/default state. Add focused JavaScript, route, persistence/
reload, and RQ tests only for seams the value actually crosses.

When a test confirms a mismatch, keep the regression and make the smallest
backward-compatible repair. Start with direct assertions; extract a stateless
test helper only after at least two tests repeat the same logic and the helper
makes the mapping clearer. Do not build a registry, manifest, dependency engine,
or new CI workflow for this loop. See the
[controller contract](../../../docs/ui-docs/controller-contract.md) for the
complete convention.

## Layout and Bundling
- Authoring happens in `wepppy/weppcloud/controllers_js/*.js` (one file per controller plus shared helpers such as `dom.js`, `http.js`, `forms.js`, `events.js`, `control_base.js`, and `status_stream.js`).
- The browser still downloads a single bundle, `wepppy/weppcloud/static/js/controllers-gl.js`. The bundle is rendered from `controllers_js/templates/controllers.js.j2`, which now loops over the discovered `.js` files automatically; simply dropping a new controller file into the directory is enough for it to be included.
- The `build_controllers_js.py` helper (same directory) renders the template with Jinja, stamps a build date, and writes the bundle just before Gunicorn starts. Core infrastructure files now load in this order to guarantee that controllers see every helper namespace:
  1. `dom.js`, `events.js`, `forms.js`, `http.js`
  2. `utils.js`, `modal.js`, `unitizer_client.js`, `status_stream.js`, `control_base.js`, `project.js`
  3. Remaining controllers alphabetically
- Controllers can assume that `window.WCDom`, `window.WCEvents`, `window.WCForms`, and `window.WCHttp` exist before their module executes.

## Stale Bundle Detection (controllers-gl.js)
Weppcloud surfaces a fixed-position banner when the HTML expects a newer `controllers-gl.js` bundle than the one currently executing (most commonly a stale cache).

How it works:
- `controllers_js/templates/controllers.js.j2` stamps the bundle build date and assigns `window.__weppControllersGlBuildId = "<UTC build date>"`.
- The Flask context processor (`wepppy/weppcloud/_context_processors.py`) parses the `Build date:` line from the on-disk `controllers-gl.js` via `resolve_controllers_gl_build_id` (`wepppy/weppcloud/utils/assets.py`) and injects it into `<body data-controllers-gl-expected-build-id="...">`.
- `static/js/controllers_gl_stale_check.js` (both scripts load with `defer`, with stale-check after `controllers-gl.js`) compares expected vs actual on page load and renders: "Update available. Reload to load the latest UI."
- Banner stacking listens for `wepp:session-heartbeat-expired` (from `static/js/session_heartbeat.js`) and offsets above the session-expired banner.

Scope (wired pages/templates):
- `wepppy/weppcloud/routes/run_0/templates/runs0_pure.htm`
- `wepppy/weppcloud/routes/fork_console/templates/rq-fork-console.htm`
- `wepppy/weppcloud/routes/archive_dashboard/templates/rq-archive-dashboard.htm`
- `wepppy/weppcloud/routes/readme_md/templates/readme_editor.htm`
- `wepppy/weppcloud/templates/reports/_base_report.htm` (and legacy `wepppy/weppcloud/templates/reports/_page_container.htm`)

Limitations:
- Page-load only: a tab left open across a deploy/rebuild will not show the banner until it navigates/reloads.

Deployment notes:
- Production serves `/weppcloud/static/*` from `/srv/weppcloud/static` (Caddy). Keep `STATIC_ASSET_SYNC_DIR=/srv/weppcloud/static` and `CONTROLLERS_JS_EXTRA_OUTPUTS=/srv/weppcloud/static/js/controllers-gl.js` aligned so the expected build id matches what clients download.

Troubleshooting (banner persists after reload):
- In devtools console, compare `document.body.dataset.controllersGlExpectedBuildId` with `window.__weppControllersGlBuildId`.
- If `__weppControllersGlBuildId` is missing, rebuild the bundle (restart `weppcloud` or run `python wepppy/weppcloud/controllers_js/build_controllers_js.py`).
- If the expected id is empty, the server can’t read the bundle header at runtime; check the static asset path/mount and `STATIC_ASSET_SYNC_DIR`.
## Dynamic Mod Loading
**⚠️ Critical for new mod controllers:** When mods are dynamically enabled via the Mods dialogue, the controller's singleton instance may be created *before* the DOM elements exist. This causes null references that persist even after the HTML is inserted.

**Required patterns:**
1. **Re-query elements in `bootstrap()`**: Check if critical elements are null and re-query them
2. **Defensive element access**: Always verify elements exist before using them
3. **Test dynamic loading**: Don't just test initial page load—test enabling the mod via checkbox

**See:** [docs/ui-docs/controller-contract.md](../../../docs/ui-docs/controller-contract.md) for explicit contract requirements and [docs/dev-notes/dynamic-mod-loading-patterns.md](../../../docs/dev-notes/dynamic-mod-loading-patterns.md) for comprehensive patterns and alternatives.

**Quick template for new controllers:**
```javascript
controller.bootstrap = function bootstrap(context) {
    // Re-query critical elements if they weren't found during createInstance()
    if (!controller.form || !controller.form.element) {
        var formElement = dom.qs(SELECTORS.form);
        if (formElement) {
            controller.form = formElement;
            // Re-query child elements that depend on form
            controller.button = dom.qs(SELECTORS.button, formElement);
        }
    }
    
    // Now proceed with bootstrap logic
    // ...
};
```

## Vanilla Helper Modules
- **`dom.js` (`window.WCDom`)** — Query helpers (`qs`, `qsa`, `ensureElement`), class/visibility utilities (`show`, `hide`, `toggle`, `toggleClass`), delegated event wiring (`delegate`), and light ARIA helpers. Each function accepts either selector strings or actual nodes and fails fast with descriptive errors when misused.
- **`events.js` (`window.WCEvents`)** — Lightweight event emitter factory with `on/off/once/emit`, DOM bridge (`emitDom`), piping (`forward`), and `useEventMap` for opt-in event name validation during development.
- **`forms.js` (`window.WCForms`)** — Form serialization compatible with jQuery semantics (`serializeForm`, `serializeFields`, `formToJSON`), value hydration (`applyValues`), and CSRF discovery (`findCsrfToken`). Checkboxes become booleans for object/JSON formats and remain URL encoded for query strings.
- **`http.js` (`window.WCHttp`)** — Fetch wrapper that handles `site_prefix`, query params, timeout cancellation, CSRF propagation, and rich error reporting via `HttpError`. Convenience helpers `getJson`, `postJson`, and `postForm` encapsulate the common call patterns used across controllers. **All controller network requests must flow through `WCHttp` (or its helpers) so global interceptors, audit logging, and recorder tooling can observe traffic consistently.**
- **`recorder_interceptor.js`** — When [recording](../../profile_recorder/PROFILE_TEST_ENGINE_SPEC.md#recording-policy) is enabled, wraps `WCHttp.request` to emit recorder events before/after each backend call. Recorder batches use credentialed same-origin `fetch` with `keepalive` and the `X-CSRFToken` discovered through `WCHttp`; do not use `sendBeacon` for this CSRF-protected Flask route because Beacon cannot attach the required header reliably. Controllers do not interact with the interceptor directly, but the file must load immediately after `http.js` so audit capture stays reliable.

Controllers should destructure what they need from the globals:

```javascript
const { qs, delegate, show, hide } = WCDom;
const { request, postForm, HttpError } = WCHttp;
const { serializeForm, applyValues } = WCForms;
const { createEmitter, forward } = WCEvents;
```

Bundled modules remain global so legacy controllers can incrementally migrate away from jQuery without build tooling changes.

## Singleton Controller Modules
- Each controller file exposes a global (for example `var Project = function () { … }();`). The module keeps a private `instance` and returns an object containing `getInstance`, so we effectively have singletons.
- The singleton pattern avoids repeated DOM wiring and ensures components like WebSocket connections are not duplicated. Callers must use `ControllerName.getInstance()` rather than constructing their own copy.
- Controllers are expected to initialize inside existing forms (usually via document ready hooks in the templates). They usually cache references to form elements (`that.form = $('#wepp_form')`), register AJAX handlers, and expose methods that other controllers can call.

### Bootstrap Contract (2025 refresh)
- Controllers now expose an idempotent `instance.bootstrap(context)` method. The context is a plain object built by the page bootstrapper (`run_page_bootstrap.js.j2`) and contains:
  - `run`, `user`, `mods`, `flags`, and `map` metadata for cross-controller coordination
  - `jobIds` (RQ names → last-known job ids for link/poll hydration, not active-lock inference) and `data` (domain flags such as `hasChannels`, `hasRun`, `precipScalingMode`)
  - Optional `controllers[controllerName]` overrides for controller-specific hints (for example default color maps)
- The helper `bootstrap.js` publishes `window.WCControllerBootstrap` so pages can:
  - `setContext(context)` — cache the run context once per page load
  - `bootstrapMany(entries, context)` — resolve controller singletons and call `bootstrap`
  - `resolveJobId(context, key)` / `getControllerContext(context, name)` — utility lookups used by controllers for fallbacks
- Controllers should read only the slices of context they need, e.g. `const climateData = (context.data && context.data.climate) || {};`. Guard against missing keys; the contract intentionally stays flexible so templates can omit data on lightweight pages.
- Every controller continues to operate without `WCControllerBootstrap` (tests stub it out). Always fall back to `context.jobIds` or `context.controllers` data when helpers are absent.
- Page templates must no longer poke controller internals directly. Instead they build the context once, call `bootstrapMany`, and let the controllers wire their own events (job id assignment, report hydration, color map defaults, etc.).

### Project Controller Contract (2024 refresh)

`project_config_update.js` separately enhances the shared run header. It makes
one authenticated, read-only availability request at page load, exposes a
nonblocking digest warning, and loads the complete additive/capability preview
only when the user opens the labelled modal. Additive updates send one reviewed
trigger. An eligible schema-v3 Builder capability refresh shows the complete
same-locale delta and keeps Apply disabled until the exact warning is checked;
the checkbox resets on preview, error, close, and success. Apply sends the
server-issued opaque preview ID and preview-shaped acknowledgment through
`WCHttp.requestWithSessionToken`, prevents duplicate submission, and polls
canonical rq-engine job status. Terminal failures recheck read-only availability
to distinguish not-applied, committed/recovered, and indeterminate outcomes.
Table and diagnostic content is rendered with `textContent`. Canonical server
`details` and `error_id` remain visible in the modal, while availability-time
registry failures remain visible in the run header rather than hiding the
control. Authorization, acknowledgment, and freshness remain server-enforced.

### Climate Controller Reference (2024 helper migration)
- Spatial mode availability follows the run catalog. On load and dataset changes, the hint lists the visible modes unavailable with that dataset. A disabled saved value stays checked on load. Read-only state alone does not trigger the hint.
- For Jimf gridMET, save `clip-dewpoint-to-tmin` through the dedicated run POST with a JSON Boolean `state`. Keep the last confirmed choice across dataset changes. See [CLIGEN-01](../../../docs/schemas/cligen-executable-selection-contract.md#jimf-advanced-option).
- The Climate singleton starts the initial station search and monthly summary. Repeated page bootstrap restores job and report context without restarting either request. Keep explicit refreshes and the summary update after ranking, which can initialize a station. See the [Forest request counts](../../../docs/infrastructure/weppcloud-tuning/climate-station-search.md).
- Mode changes may reuse the [current tab’s station lists](../../../docs/ui-docs/contracts/climate-station-ranking-contract.md#page-local-reuse). The cache key is the run-scoped endpoint for each method. A direct `refreshStationSelection()` bypasses completed entries. Never reuse a browser-selected default as a confirmed station. Older job completions replayed on load must leave the initial search intact.
- A ranked list supplies the initial station only when none is saved. Ignore delayed list responses after a newer request, station choice or mode change. The [station contract](../../../docs/ui-docs/contracts/climate-station-ranking-contract.md) covers off-list selections and unavailable IDs.
- **DOM contract**: templates expose `data-climate-action` hooks on radios, checkboxes, selects, and buttons plus `data-climate-section` / `data-precip-section` wrappers for conditional panels. Hidden inputs tagged with `data-climate-field` mirror controller state (`climate_catalog_id`, `climate_mode`). Catalog metadata ships via `<script id="climate_catalog_data" type="application/json">` so the controller can hydrate offline datasets without extra requests.
- **Event surface**: `Climate.getInstance().events = WCEvents.useEventMap([...])` emits `climate:dataset:changed`, `climate:dataset:mode`, `climate:station:mode`, `climate:station:selected`, `climate:station:list:loading`, `climate:station:list:loaded`, `climate:build:started`, `climate:build:completed`, `climate:build:failed`, `climate:precip:mode`, `climate:upload:completed`, `climate:upload:failed`, `climate:gridmet:updated`, `climate:mxpt5:updated`, and `climate:silent-pass-observed-quality-guard:updated`. Subscribe instead of scraping DOM so status dashboards and RRED tooling stay decoupled.
- **Transport**: all mutations travel through JSON payloads (`WCHttp.postJson`) or `FormData` uploads; the paired Flask routes now call `parse_request_payload` so either JSON bodies or legacy form submissions succeed. `Climate.parse_inputs` receives native ints/bools and persists the catalog selection, spatial mode, precipitation scaling, optional CLIGEN seed, and single-storm fields. The seed accepts `0` through `99999`; an omitted field preserves the stored override, while an empty or null field clears it.
- **Status + telemetry**: the controller attaches `StatusStream` to the climate panel, feeds `controlBase` for RQ job wiring, and fans out lifecycle events (`CLIMATE_*`) into the emitter so reports refresh once builds finish.
- A Climate build or CLI upload clears the Summary immediately. While the enqueue response is pending, a completion from the previous job cannot reload its report. A fresh page still uses the saved climate availability flag to display the current report.
- **Testing**: coverage lives in `controllers_js/__tests__/climate.test.js` (jsdom) and `tests/weppcloud/routes/test_climate_bp.py` (pytest). Keep both suites green when changing payload schemas or UI wiring; add fixtures for new events/endpoints as they appear.

- **Spatial dataset switching**: the template retains spatial radios supported by selectable datasets in the supplied run catalog, plus the stored current mode. It disables modes unsupported by the selected dataset; the controller enables them when datasets change. This keeps interpolated DAYMET/GRIDMET available without a reload while preserving restricted catalogs. Disabled stored selections remain represented in the initial template markup.

### Map Controller Reference (2025 helper migration)
- **DOM contract**: `map_pure_gl.htm` exposes `data-map-action="go|find-topaz|find-wepp"` on toolbar buttons and keeps status hooks (`#mapstatus`, `#mapstatus-cursor`, `#drilldown`, `#sub_legend`, `#sbs_legend`) for helper-driven updates. The inspector tabset sits under `#setloc_form [data-tabset]`—maintain its `role`/ARIA attributes so the controller’s tab manager stays accessible when adding panels.
- **Event surface**: `MapController.getInstance().events = WCEvents.useEventMap([...])` emits `map:ready`, `map:center:requested`, `map:center:changed`, `map:search:requested`, `map:drilldown:requested`, `map:drilldown:loaded`, `map:drilldown:error`, `map:layer:toggled`, `map:layer:refreshed`, and `map:layer:error`. Subscribe to these signals instead of scraping DOM for viewport, drilldown, or overlay state.
- **Module boundaries**: map logic is now split across `map_gl.js` (controller/runtime orchestration), `map_gl_shared.js` (shared constants and pure helpers), `map_gl_layer_control.js` (base/overlay control rendering + ordering), `map_gl_scale_control.js` (unitizer-aware scalebar overlay), and `map_gl_feature_ui.js` (hover tooltip + feature modal). Keep behavior-preserving changes scoped to the owning module when possible.
- **Transport**: hover displays coordinates locally. Drilldown summaries fetch HTML via `WCHttp.request`, and remote overlays (USGS gage, SNOTEL, `addGeoJsonOverlay`) refresh through `WCHttp.getJson`, inheriting `site_prefix` automatically.
- **Authenticated overlays**: `addGeoJsonOverlay({ url, loadJson })` accepts an optional JSON loader. Controllers serving overlays from authenticated rq-engine routes pass a loader backed by `WCHttp.requestWithSessionToken`; public overlays omit it and retain the default `WCHttp.getJson` path.
- **Testing**: `controllers_js/__tests__/map_gl.test.js` exercises tabset activation, delegated toolbar actions, event emission, local coordinate updates and delayed clearing, overlay refresh, and Deck/overlay integration using mocked helpers. Extend this suite whenever the map gains new events or touches additional endpoints.

### Subcatchment Delineation Controller (2025 helper migration)
The first build or abstraction completion starts one refresh of the subcatchments and pass-two channel layers. Each controller uses `createDelineationMapReader` in `utils.js`. Only a missing file with the [delineation error code](../../../docs/ui-docs/contracts/delineation-results.md) can trigger a wait. Keep the map notices separate from the summary and job link. A newer request supersedes any pending map or pass result. The initial page load covers jobs known to have finished before navigation. Poll timestamps have one-second precision, so a retained job ending in the navigation second is eligible for a refresh.

- **DOM contract**: templates surface `data-subcatchment-action="build"` on the primary button, while radios/sliders now ship with `data-subcatchment-role="cmap-option"` / `"scale-range"` so `WCDom.delegate` owns all change events. Legend markup still lives in the map template, but `setSubLegend` abstracts the jQuery/vanilla mismatch in `MapController.sub_legend`.
- **Event surface**: `SubcatchmentDelineation.getInstance().events = WCEvents.useEventMap([...])` exposes `subcatchment:build:started`, `subcatchment:build:completed`, `subcatchment:build:error`, `subcatchment:map:mode`, and `subcatchment:legend:updated`. Legacy `triggerEvent` hooks remain so Channel and WEPP controllers keep responding to `BUILD_SUBCATCHMENTS_TASK_COMPLETED` and `WATERSHED_ABSTRACTION_TASK_COMPLETED`.
- **Transport**: `WCForms.serializeForm(form, { format: "json" })` feeds `WCHttp.postJsonWithSessionToken(url_for_run("build-subcatchments-and-abstract-watershed", { prefix: "/rq-engine/api" }), payload, { form })`. The rq-engine route calls `parse_request_payload`, normalizing booleans (`clip_hillslopes`, `walk_flowpaths`, `mofe_buffer`, `bieger2015_widths`), floats, and integer `mofe_max_ofes` (clamped to `1..19`) before mutating the `Watershed` singleton and queuing RQ work.
- **Testing**: Jest coverage (`__tests__/subcatchment_delineation.test.js`) locks in build submission, delegated color-map toggles, and error emission; pytest coverage (`tests/weppcloud/routes/test_rq_api_subcatchments.py`) guards RedisPrep/queue integration and batch short-circuit behavior. Run both alongside the standard `wctl run-npm test` / `wctl run-pytest` cadence.


- **Data hooks**: templates expose `data-project-field`, `data-project-toggle`, `data-project-action`, and `data-project-unitizer` attributes. The controller relies exclusively on `WCDom.delegate` to listen for updates, so avoid inline `on*` handlers when extending the UI.
- **Scoped events**: `Project.getInstance().events` is a `WCEvents.useEventMap` wrapper that emits `project:name:updated`, `project:name:update:failed`, `project:scenario:updated`, `project:scenario:update:failed`, `project:readonly:changed`, `project:readonly:update:failed`, `project:public:changed`, `project:public:update:failed`, `project:unitizer:sync:started`, `project:unitizer:preferences`, `project:unitizer:sync:completed`, and `project:unitizer:sync:failed`. Subscribe through the emitter instead of poking controller internals.
- **Command bar + globals**: the controller routes every status message through `controlBase` and `initializeCommandBar`. The legacy `window.setGlobalUnitizerPreference` helper now delegates to `Project.handleGlobalUnitPreference`, keeping command-bar shortcuts and third-party scripts working without bespoke DOM glue.
- **Backend payloads**: paired routes (`tasks/setname/`, `tasks/setscenario/`, `tasks/set_public`, `tasks/set_readonly`, `tasks/set_unit_preferences/`) all parse requests via `parse_request_payload`. Name/scenario inputs trim whitespace, toggles expect native booleans, and unit preferences accept JSON or form posts containing `{category_key: preferred_unit}`. NoDb setters (`Ron.name`, `Ron.scenario`, `Unitizer.set_preferences`) coerce native types so controllers can post JSON without adding `"on"`/`"off"` shims.

## ControlBase and Job Orchestration
- `control_base.js` provides the common behavior that every controller mixes in. Calling `controlBase()` returns an object with helper methods for:
  - Tracking RQ job state (`set_rq_job_id`, `fetch_job_status`, `render_job_status`).
  - Managing the command button UI (disabling while a job is active, restoring afterwards).
  - Writing stack traces and error messages to the standard output areas.
  - Polling for job status and stopping when work reaches a terminal state.
- `control_base.attach_status_stream` is the preferred way to consume the websocket status channel. It wires spinners, DOM events, and stacktrace enrichment automatically, and fabricates hidden panels when a template only exposes the legacy form shell.
- Before dispatching a new RQ task, call `reset_panel_state(self, options)`. Controllers with their own task status and hints can call `clear_task_panels(self)` directly. The base clears Summary and Exceptions inside the submitting form. Mark custom Summary content leaves with `data-task-summary` so headings, links to saved input reports, and interactive controls keep their structure. Bootstrap and polling use `set_rq_job_id` independently of this reset.
- `StatusStream` (in `status_stream.js`) is the shared live-telemetry surface for dashboards and controllers. It renders against `[data-status-panel]`/`[data-status-log]` markup, batches DOM updates, bounds retained messages while preferring lifecycle/error entries, defers hidden-page rendering, manages reconnection/backoff, emits `status:*` custom events, and hydrates stack traces through optional fetchers. RQ job lifecycle remains authoritative through `controlBase` polling; ephemeral stream triggers may prompt an immediate poll but must not override server job state.
- Controlled RQ failures with an `error.message` are rendered as the primary
  instructional summary, with the correlation `error_id` when present.
  `controlBase` and `StatusStream` do not substitute a raw traceback for that
  guidance; ordinary unstructured failures retain the existing stacktrace
  behavior. Controlled guidance renders once in the normal summary area; its
  distance, count, and error ID render as labeled metadata below the message,
  and its empty stacktrace/details panel remains hidden.
- Together, these two components are the contract for any control that launches asynchronous work: provide the DOM IDs, call `set_rq_job_id`, and the infrastructure handles the rest.
- Controllers with domain-specific active-task latches (for example multi-action queue buttons) must treat bootstrap job IDs as hints only and reconcile stale local latches against authoritative server status before blocking user actions.
- Run and report headers initially show a disabled **More** button with an hourglass and **Loading…** and hide the native disclosure. Project replaces the button with the disclosure once it has installed the handlers and applied the initial settings. Reports call `getInstance()` without `bootstrap()`. If More stays disabled, check that the page loaded the matching rebuilt `controllers-gl.js` and inspect the browser console for initialization errors.
- For **More → Readonly** and the command bar, the POST confirms submission only. Project uses `controlBase` to wait for the returned job to finish before changing editing controls and emitting `project:readonly:changed`. Worker messages about `manifest.db` are progress updates. A run page reloaded during the change resumes polling only when its latest `set_readonly` job matches a pending request in tab storage. This prevents a stale page from asking the user to uncheck twice. To diagnose a discrepancy, compare the job’s requested boolean, terminal status, the run’s `READONLY` marker and the reloaded checkbox.

### Polling Interval Reference (Client)
| Surface | Poll target | Interval | Approx max rate | 429 behavior | Source of truth |
| --- | --- | --- | --- | --- | --- |
| `controlBase` default (shared across `set_rq_job_id` callsites) | `/rq-engine/api/jobstatus/<job_id>` | `2000 ms` | `30 req/min` per active job | Status-first (`HTTP 429`); exponential backoff (`x2`) up to `30000 ms`; reset to base interval after next successful poll | `wepppy/weppcloud/controllers_js/control_base.js` (`DEFAULT_POLL_INTERVAL_MS`) |
| `PathCE` `controlBase` override | `/rq-engine/api/jobstatus/<job_id>` | `2000 ms` | `30 req/min` per active job | Inherits `controlBase` status-first 429 backoff/reset behavior | `wepppy/weppcloud/controllers_js/path_ce.js` (`controller.job_status_poll_interval_ms`) |
| Migration status page (non-controller template, tracked here due rq-engine load) | `/rq-engine/api/jobstatus/<job_id>` | `5000 ms` | `12 req/min` per active page | Status-first (`HTTP 429`) with payload fallback (`error.code=rate_limited` or canonical message); backoff to `30000 ms`; reset after success; keep polling | `wepppy/weppcloud/routes/run_0/templates/run_0/rq-migration-status.htm` |
| `PathCE` status/results loop | `api/path_ce/status` + `api/path_ce/results` | `5000 ms` | `12 req/min` each endpoint | N/A (`path_ce` endpoints, not rq-engine job poll routes) | `wepppy/weppcloud/controllers_js/path_ce.js` (`POLL_INTERVAL_MS`) |
| RQ Job Dashboard | `/rq-engine/api/jobinfo/<job_id>` | Dynamic `1000-5000 ms` | `60-12 req/min` | Status-first (`HTTP 429`) with payload fallback; backoff to `30000 ms`; returns to dynamic baseline after success | `wepppy/weppcloud/routes/rq/job_dashboard/templates/dashboard_pure.htm` |
| DEVAL loading page | `/rq-engine/api/jobstatus/<job_id>` | `800 ms` | `75 req/min` while active | Status-first (`HTTP 429`) with payload fallback; backoff to `30000 ms`; reset after success; 429 does not increment `MAX_POLL_ERRORS` | `wepppy/weppcloud/templates/reports/deval_loading.htm` |
| Runs page delete poll | `/rq-engine/api/jobstatus/<job_id>` | Backoff `2000 -> 8000 ms` | `30 -> 7.5 req/min` per job | Retries until max attempts | `wepppy/weppcloud/templates/user/runs2.html` |
| Batch Runner runstate | `/batch/_/<name>/runstate` | `10000 ms` | `6 req/min` | N/A (`batch` endpoint, not rq-engine job poll routes) | `wepppy/weppcloud/controllers_js/batch_runner.js` |
| Run Sync dashboard status | `/rq-engine/api/run-sync/status` | `10000 ms` | `6 req/min` | N/A (status endpoint not under poll limiter) | `wepppy/weppcloud/controllers_js/run_sync_dashboard.js` |

`set_rq_job_id(...)` appears in 23 client files, and every one inherits the `controlBase` default unless it sets `job_status_poll_interval_ms` explicitly.

#### Client Polling Strategy (Recommended)
1. Use `setTimeout` loops, not `setInterval`, so each cycle schedules exactly one next poll.
2. Keep one timer handle per poller; clear it before scheduling and set it to `null` when firing.
3. Classify rate limits by status first: treat `HTTP 429` as rate-limited even if payload parsing fails; use payload checks (`error.code=rate_limited`, canonical message) as fallback.
4. Keep `baseIntervalMs` and `activeIntervalMs` separate; on 429 use bounded exponential backoff (`active = min(max(active*2, base), 30000)`), and reset `active` to `base` after the next successful poll.
5. Keep polling during rate-limited and transient transport errors, while keeping user feedback visible (for example, `Retrying in Xs`).
6. Stop polling on terminal states (`finished`, `failed`, `stopped`, `canceled`,
   `not_found`) and on `deferred`. A deferred receipt remains visible for
   diagnostics but is retryable: the command stays enabled and the submission
   endpoint atomically removes the superseded deferred workflow before enqueue.
## Views and DOM Contract
- The HTML that controllers operate on lives under `wepppy/weppcloud/templates/controls/`. Each control has its own template (Pure variants such as `wepp_pure.htm`, `landuse_pure.htm`, etc.) and they extend the markup defined in `_pure_base.htm` (legacy `_base.htm` remains only for archived Bootstrap views).
- `_pure_base.htm` defines the canonical form structure: `#status`, `#info`, `#rq_job`, `#stacktrace`, `#preflight_status`, and other fields that the JS expects. As long as new controls keep those IDs, `controlBase` can update the UI without per-controller duplication. Legacy `_base.htm` persists only for archived Bootstrap-era controls.
- Higher-level pages (for example `templates/controls/poweruser_panel.htm`) compose multiple control templates, which in turn rely on the singleton controllers to bind behavior once the bundle loads.

## Build Script and Startup Integration
- `wepppy/weppcloud/controllers_js/build_controllers_js.py` is the entry point for producing the bundle. It configures Jinja to treat the controller files as literal text (so existing `{{ }}` tokens meant for client-side templating survive), renders `controllers.js.j2`, and writes the output to `static/js/controllers-gl.js`.
- Production images call the builder during `docker build` (see `docker/Dockerfile`), so the resulting image always contains a current bundle even before the container starts.
- Development containers (Compose using `Dockerfile.dev`) run `docker/weppcloud-entrypoint.sh` before Gunicorn boots. The entrypoint rebuilds the bundle on the live filesystem—handy when the source tree is bind-mounted in dev—and aborts the startup if rendering fails.
- Production deployments can optionally execute the entrypoint (or `build_controllers_js.py`) as a pre-start hook, but it's no longer invoked automatically once the image is built.
- Bare-metal or Kubernetes deployments can execute the same script as a pre-start hook; the only requirement is that the Python environment in use has Jinja and the rest of the stack already installed.
- You can run the same command manually inside the virtualenv: `python wepppy/weppcloud/controllers_js/build_controllers_js.py`. The generated file header includes a UTC build timestamp so you can confirm the rebuild in the browser.

## Working With Controllers
- When adding a controller, create a new `controllers_js/<name>.js` and add the matching template under `templates/controls/`. The bundler will auto-include the new module the next time it runs. Reuse the `_base.htm` structure or extend it if you need additional UI elements.
- Keep controller methods focused on DOM wiring and async orchestration. Shared logic should live in helper modules under `controllers_js/` so that other controllers can `include` them via the bundle template.
- Because the bundle is rebuilt when the entrypoint runs (container start or explicit call), restart the container or rerun the script whenever you edit controller sources. `.vscode/settings.json` is configured to ignore the built
`controllers-gl.js` file.
- `control_base.js` now uses `WCHttp`/`WCDom` internally. Controllers may continue supplying legacy jQuery objects, but new code should pass native elements (the base normalizes both).

## Project Controller Modernization
- `project.js` now consumes `WCDom`, `WCHttp`, and `WCForms` exclusively—jQuery hooks have been replaced with delegated listeners that target `data-project-field`, `data-project-toggle`, and `data-project-action` attributes in the header and power-user templates. Update templates with those attributes instead of inline `on*` handlers when expanding the control.
- Command bar feedback and unitizer integration are still exposed through `Project.getInstance()`, but outbound network calls flow through `WCHttp.postForm`/`postJson`, enabling native Promise semantics and shared error handling.
- The established run page owns its document title as the exact route `runid`. Project name and scenario saves update their fields, events, and command-bar feedback but must not mutate `document.title`.
- Regression coverage lives in `controllers_js/__tests__/project.test.js`. Run it via `wctl run-npm test` (wrapper for `npm --prefix wepppy/weppcloud/static-src test`). The suite verifies name/scenario saves, debounce behavior, and failure handling so future refactors can rely on automated guardrails.
- Style checks: `wctl run-npm lint` lints `controllers_js/**/*.js`; `wctl run-npm check` runs lint followed by Jest in one step.

## WEPP Controller Modernization
- `wepp.js` now uses the helper namespaces exclusively. Templates advertise `data-wepp-action` and `data-wepp-routine` attributes so the controller wires event listeners without inline handlers, and network calls go through `WCHttp`.
- The [pollutants contract](../../../docs/schemas/wepp-pollutants-contract.md) defines per-release modes and request ownership. `pollutants.js` reads the server-rendered mode map, restores the saved draft, and switches between the legacy Phosphorus control and Pollutants. Its cloned fields have labels and unique IDs but no form names. Only full Run and Prep send the nested panel. No-prep reads the checkout and watershed-only reuses prepared hillslopes. Child projects show an inherited, read-only list.
- `wepp.js` waits for hourly updates and validates before resetting status. Only explicit confirmation of the spatial-input conflict retries a request, once, with the supplied fingerprint. Keep the confirmation out of saved settings. Exercise these paths with `controllers_js/__tests__/pollutants.test.js`.
- File uploads (user cover transforms) move through `FormData` bodies handled by `WCHttp.request`, matching the conventions used elsewhere in the bundle.
- Jest coverage in `controllers_js/__tests__/wepp.test.js` exercises run submission, advanced option toggles, phosphorus defaults, and summary fetches. Execute it with `wctl run-npm test`.

## Ash Controller Modernization (2024 helper-first baseline)
- `ash.js` eliminates jQuery entirely—DOM wiring travels through `WCDom.delegate` listening to `data-ash-*` hooks (`data-ash-depth-mode`, `data-ash-action`, `data-ash-upload`). Template JSON (`#ash-model-params-data`) hydrates calibration defaults without global scripts.
- The controller registers `ash.events = WCEvents.useEventMap([...])` and emits lifecycle signals: `ash:mode:changed`, `ash:model:changed`, `ash:transport:mode`, `ash:run:started`, `ash:run:completed`, and `ash:model:values:capture`. Downstream consumers should subscribe to these instead of poking private properties.
- Long-running work posts `FormData` via `WCHttp.requestWithSessionToken(url_for_run("run-ash", { prefix: "/rq-engine/api" }))` so raster uploads survive, while lightweight toggles (`set_ash_wind_transport`) send JSON through `WCHttp.postJson`. The rq-engine route uses `parse_request_payload` and `Ash.parse_inputs` accepts native booleans/ints/floats.
- Jest coverage lives in `controllers_js/__tests__/ash.test.js` (depth mode toggles, cache restores, run submission, error handling). Backend parsing is exercised by `tests/weppcloud/routes/test_rq_api_ash.py`. Run these alongside linting when editing the controller:
  ```bash
  wctl run-npm lint
  wctl run-npm test -- ash
  python wepppy/weppcloud/controllers_js/build_controllers_js.py
  wctl run-pytest tests/weppcloud/routes/test_rq_api_ash.py
  ```

Keep this document updated when the bundling flow or controller contract changes.

## Migration Patterns
- Replace jQuery DOM calls with `WCDom` helpers (`qs`, `qsa`, `delegate`, `show`, `hide`, `toggleClass`). This keeps selectors scoped, plays nicely with document fragments, and matches our progressive enhancement strategy.
- Swap `$.ajax`/`$.get` with `WCHttp.request` or the convenience wrappers (`getJson`, `postJson`, `postForm`) so CSRF, timeouts, and Accept headers stay consistent across controllers.
- Use `WCForms.serializeForm(..., { format: 'json' })` when controllers need native booleans/arrays and `FormData` only when file uploads are involved.
- When controllers still rely on `controlBase` UI adapters, follow the pattern introduced in `landuse.js` and `soil.js`—wrap raw DOM nodes in lightweight adapters that expose `show/hide/text/html` to preserve legacy expectations without reintroducing jQuery.
- Audit templates for inline `$()` usage during migrations; move bootstrap logic to dedicated modules so controllers can initialize via `DOMContentLoaded` or direct module execution.

## Testing & Tooling Notes
- Run `wctl run-npm lint` before committing controller changes; ESLint is configured to flag remaining jQuery dependencies.
- Execute `wctl run-npm test` (or `wctl run-npm check` for lint + test) to keep the jsdom suites green. Tests live under `wepppy/weppcloud/controllers_js/__tests__/`.
- The Landuse migration added `__tests__/landuse.test.js` covering delegated report events, FormData submissions, and helper-driven error handling. Treat it as the template for future controller suites—each test boots the controller with stubbed helpers and asserts against helper calls rather than DOM snapshots.
- Landuse mapping failures must not block report hydration: when `modify_landuse_mapping_rq` reaches a terminal error (`job:error`) for the active mapping job, the controller still refreshes `report/landuse/` so users can keep working without rebuilding landuse.
- Landuse mode contract for MOFE projects: `Single landuse for watershed` is disabled because MOFE management assignment requires a gridded landuse raster for per-OFE intersections. The Pure template surfaces this in the control description, and rq-engine rejects `mode=1` or build requests that still have persisted Single mode instead of enqueueing a job that would fail later on a missing raster.
- The WEPP migration introduced a scoped `WCEvents` emitter (`wepp:run:*`, `wepp:report:loaded`) and expanded `__tests__/wepp.test.js` to exercise lifecycle signals, delegated uploads, and error propagation. Use this suite when adding new run-control behaviors or subscribing to WEPP events from neighboring modules.
- The Soils migration added `__tests__/soil.test.js`, which validates mode toggles, ksflag updates, and disturbed payload routing via the helper stack; reuse its setup when migrating remaining run controls.
- Rebuild the bundle with `python wepppy/weppcloud/controllers_js/build_controllers_js.py` after large refactors to catch syntax errors outside of Jest.

### Landuse Modify Controller Reference (2025 helper migration)

- Selection is hillslope-only: channel TOPAZ IDs ending in `4` are excluded from
  the selectable overlay, click/box selection, pasted IDs, and submitted IDs.
  Refresh the page after deploying the rebuilt controller bundle. Existing saved
  landuse assignments are not changed by this UI correction.
- **DOM contract**: `modify_landuse.htm` now exposes `data-landuse-modify-action="toggle-selection|submit"` and `data-landuse-modify-field="topaz-ids|landuse-code"`. Selection mode wiring runs through `WCDom.delegate`, and map interactions continue to depend on `MapController`/Leaflet—use the existing hooks rather than reintroducing inline handlers when the UI grows.
- **Event surface**: `LanduseModify.getInstance().events = WCEvents.useEventMap(['landuse:modify:started', 'landuse:modify:completed', 'landuse:modify:error', 'landuse:selection:changed', 'job:started', 'job:completed', 'job:error'])`. Consumers should subscribe to these signals instead of scraping textarea values or controller internals.
- **Transport**: modification requests post JSON (`{ topaz_ids: [...], landuse: '<code>' }`) to `url_for_run("modify-landuse", { prefix: "/rq-engine/api" })` via `WCHttp.requestWithSessionToken`. Rectangle selections post JSON extents to `tasks/sub_intersection/`. Successful runs refresh dependent controllers (`Landuse`, `SubcatchmentDelineation`) via the emitter/`controlBase` lifecycle events.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/landuse_modify.test.js` (selection toggles, event emission, error handling). Backend expectations sit in `tests/weppcloud/routes/test_landuse_bp.py`; include both in your `wctl run-npm test` and targeted `wctl run-pytest` runs whenever payload contracts change.

### Omni Controller Reference (2024 helper migration)
- **DOM contract**: templates expose `data-omni-action` hooks for primary buttons (`add-scenario`, `run-scenarios`, `delete-selected`, `confirm-delete`) plus delegated selectors tagged with `data-omni-role="scenario-select"` and per-row checkboxes marked `data-omni-role="scenario-select-toggle"` with controls hosted under `data-omni-scenario-controls`. The controller renders scenario rows at runtime—no inline scripts remain—so keep markup minimal and document any new `data-omni-*` attributes whenever scenarios or controls expand.
- **Event surface**: `Omni.getInstance().events = WCEvents.useEventMap([...])` emits `omni:scenario:added`, `omni:scenario:removed`, `omni:scenario:updated`, `omni:scenarios:loaded`, `omni:run:started`, `omni:run:completed`, and `omni:run:error`. Subscribe to these instead of scraping DOM state when other controls (unitizer, dashboards) need to react to Omni runs.
- **Transport**: scenario submissions build a `FormData` payload containing a JSON `scenarios` list plus any SBS uploads, then call `WCHttp.requestWithSessionToken(url_for_run("run-omni", { prefix: "/rq-engine/api" }), { method: "POST", body: formData })`. The rq-engine endpoints (`/rq-engine/api/.../run-omni`, `/rq-engine/api/.../run-omni-contrasts`) call `parse_request_payload` so JSON and multipart payloads share a single parser; New SBS files stage in unique directories under `omni/_limbo`; saved `sbs_file_path` associations survive hydration and resubmission independently of row indexes. The `data-omni-saved-sbs` attribute retains the accepted reference. Current filenames use the canonical display; pending replacements remain separate. See [Omni SBS control contract](../../../docs/ui-docs/contracts/omni-sbs-control-contract.md).
- **Validation**: SBS uploads are screened client-side (extension + 100 MB limit) before requests fire; backend helpers mirror those guards through the existing raster upload boundary. Errors drive `omni:run:error` and populate the legacy status/stacktrace panels through `controlBase`.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/omni.test.js` (FormData serialization, scenario hydration, validation). Backend regression tests reside in `tests/microservices/test_rq_engine_omni_routes.py` covering JSON payloads, upload handling, and Redis queue wiring. Run them alongside `wctl run-npm test -- omni` and `wctl run-pytest tests/microservices/test_rq_engine_omni_routes.py`.

### Outlet Controller Reference (2025 helper migration)
- The saved outlet uses the shared icon as an alpha mask. Deck.gl tints it hot pink (`#FF69B4`) and keeps it at least 32 CSS pixels tall so it stands out on the blue channel network. The tip stays anchored as the map zooms.
- **DOM contract**: the template exposes `data-outlet-root` to scope delegated listeners, `data-outlet-mode-section` for cursor/entry panels, `data-outlet-entry-field` on the coordinate input, and `data-outlet-action="cursor-toggle|entry-submit"` on command buttons. Panels start hidden via the `hidden` attribute; visibility toggles through `WCDom.toggle` so avoid reinstating inline CSS.
- **Event surface**: `Outlet.getInstance().events = WCEvents.useEventMap([...])` emits `outlet:mode:change`, `outlet:cursor:toggle`, `outlet:set:start`, `outlet:set:queued`, `outlet:set:success`, `outlet:set:error`, and `outlet:display:refresh`. These sit alongside `controlBase` lifecycle events (`job:started`, `job:completed`, `job:error`) for orchestration telemetry.
- **Transport**: submissions call `WCHttp.requestWithSessionToken(url_for_run("set-outlet", { prefix: "/rq-engine/api" }), { json: { latitude, longitude }, form })` (or a `{ coordinates: { lat, lng } }` envelope). The rq-engine route consumes payloads via `parse_request_payload`, normalizes floats, clears `RedisPrep` timestamps, and enqueues `set_outlet_rq`.
- **Testing**: Jest coverage in `controllers_js/__tests__/outlet.test.js` exercises mode toggling, delegated actions, job submission, and completion events. Backend regression tests live in `tests/weppcloud/routes/test_rq_api_outlet.py`. Run `wctl run-npm test -- outlet` (or the full suite) plus `wctl run-pytest tests/weppcloud/routes/test_rq_api_outlet.py`.

### BAER Controller Reference (2025 helper migration)
- **DOM contract**: radio groups, buttons, and fire-date actions publish hooks via `data-baer-*`. Radios expose `data-baer-mode` so `Baer` can drive `WCDom.show/hide` on `#sbs_mode{0,1}_controls`. Command buttons use `data-baer-action="upload|remove|build-uniform|set-firedate|modify-classes|modify-color-map"` with optional `data-baer-uniform` (severity) and `data-baer-target` (selector) metadata. The legend container (`#sbs_legend`) hosts a generated slider (`#baer-opacity-slider`) that emits `input/change` events back through the controller.
- **Event surface**: `Baer.getInstance().events = WCEvents.useEventMap([...])` emits `baer:mode:changed`, `baer:upload:started`, `baer:upload:completed`, `baer:upload:error`, `baer:remove:started`, `baer:remove:completed`, `baer:remove:error`, `baer:uniform:started`, `baer:uniform:completed`, `baer:uniform:error`, `baer:firedate:updated`, `baer:firedate:error`, `baer:classes:updated`, `baer:classes:error`, `baer:color-map:updated`, `baer:color-map:error`, `baer:map:shown`, `baer:map:error`, and `baer:map:opacity`. These pair with `controlBase` lifecycle notifications (`job:started`, `job:completed`, `job:error`) so RQ dashboards and telemetry stay in sync.
- **Transport**: uploads send `FormData` via `WCHttp.requestWithSessionToken(url_for_run("tasks/upload-sbs/", { prefix: "/rq-engine/api" }))`; removals hit `tasks/remove_sbs`; uniform rasters call `tasks/build_uniform_sbs/<value>`. JSON mutations (`tasks/set_firedate/`, `tasks/modify_burn_class`, `tasks/modify_color_map`) now flow through `parse_request_payload`, which delivers trimmed strings plus native integers for class breaks before reaching the NoDb mods. Map previews read from `query/baer_wgs_map/` and render the SBS legend client-side.
- **Testing**: Jest coverage (`controllers_js/__tests__/baer.test.js`) validates delegated events, HTTP dispatch, slider opacity updates, and error handling. Backend parsing and response semantics live in `tests/weppcloud/routes/test_disturbed_bp.py`. Run `wctl run-npm test -- baer`, `python wepppy/weppcloud/controllers_js/build_controllers_js.py`, and `wctl run-pytest tests/weppcloud/routes/test_disturbed_bp.py` to exercise the stack.

### Disturbed Controller Reference (2025 helper migration)
- **DOM contract**: `controls/disturbed_sbs_pure.htm` handles SBS upload/uniform actions via `data-sbs-action` + `data-sbs-uniform`; `controls/disturbed_modal.htm` handles lookup lifecycle/actions via `[data-disturbed-action]`, lookup selection radios (`[data-disturbed-lookup-variant]`), and optional selected-link highlighting (`[data-disturbed-modify-link]`). Loading the extended lookup now prompts for explicit confirmation from the load action before the task request is sent. Hint nodes (`#hint_upload_sbs`, `#hint_remove_sbs`, `#hint_low_sbs`, `#hint_moderate_sbs`, `#hint_high_sbs`) remain the inline feedback surface for SBS actions.
- **Event surface**: `Disturbed.getInstance().events = WCEvents.useEventMap(['disturbed:mode:changed', 'disturbed:sbs:state', 'disturbed:lookup:reset', 'disturbed:lookup:extended', 'disturbed:lookup:deleted', 'disturbed:lookup:synced', 'disturbed:lookup:variant', 'disturbed:lookup:error', 'disturbed:upload:started', 'disturbed:upload:completed', 'disturbed:upload:error', 'disturbed:remove:started', 'disturbed:remove:completed', 'disturbed:remove:error', 'disturbed:uniform:started', 'disturbed:uniform:completed', 'disturbed:uniform:error', 'disturbed:firedate:updated', 'disturbed:firedate:error'])`. The controller also dispatches `CustomEvent('disturbed:has_sbs_changed')` for legacy listeners and propagates `controlBase` lifecycle events with task identifiers such as `disturbed:upload` and `disturbed:lookup:reset`.
- **Transport**: lookup lifecycle tasks `POST` empty payloads (`tasks/reset_disturbed`, `tasks/load_extended_land_soil_lookup`, `tasks/delete_extended_land_soil_lookup`, `tasks/sync_base_to_extended_land_soil_lookup`); lookup radio changes persist server-side via `POST tasks/set_lookup_variant` (`{"lookup_variant":"base|extended"}`), and refresh state from `GET api/disturbed/lookup_meta` (including `has_extended_lookup` for extended-control enablement). Explicit `lookup=extended` requests hard-fail with `LOOKUP_VARIANT_UNAVAILABLE` when extended lookup is absent (no silent base fallback). Uniform rasters post JSON to `tasks/build_uniform_sbs` (`{"value": int}`) while retaining the legacy `<value>` path; fire dates post JSON to `tasks/set_firedate/`; uploads remain `FormData`; `has_sbs` polls `api/disturbed/has_sbs/`. Every route runs through `parse_request_payload`, delivering native booleans/ints to the NoDb layer.
- **Testing**: Jest coverage (`controllers_js/__tests__/disturbed.test.js`) verifies delegated wiring, event emission, cache refresh, and HTTP payload shape. Backend regression lives in `tests/weppcloud/routes/test_disturbed_bp.py`, now powered by `tests/factories.singleton_factory` and `tests/factories.rq_environment`. Execute `wctl run-npm test -- disturbed`, rebuild the bundle, `wctl run-pytest tests/weppcloud/routes/test_disturbed_bp.py`, and `wctl run-pytest tests --maxfail=1` when shared infrastructure shifts.

### Debris Flow Controller Reference (2025 helper migration)
- **DOM contract**: `debris_flow.htm` and `debris_flow_pure.htm` expose `data-debris-action="run"` on the command button inside `#debris_flow_form`. Templates no longer ship inline `onclick` handlers—`WCDom.delegate` now owns wiring, so future UI tweaks should add new `data-debris-*` hooks instead of global listeners.
- **Event surface**: `DebrisFlow.getInstance().events = WCEvents.useEventMap(['debris:run:started', 'debris:run:completed', 'debris:run:error'])`. Pair these with `controlBase` lifecycle broadcasts (`job:started|completed|error`) and the existing `DEBRIS_FLOW_RUN_TASK_COMPLETED` WebSocket trigger to keep telemetry dashboards and neighboring controllers in sync.
- **Transport**: runs post JSON via `WCHttp.postJsonWithSessionToken(url_for_run("run-debris-flow", { prefix: "/rq-engine/api" }), {})`. The rq-engine route relies on `parse_request_payload`, coercing optional `clay_pct` and `liquid_limit` floats plus an optional `datasource` string before enqueuing `run_debris_flow_rq(runid, payload=…)`. The RQ task accepts those native values and forwards them to `DebrisFlow.run_debris_flow(cc=…, ll=…, req_datasource=…)`, eliminating the last `"on"` checks.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/debris_flow.test.js` (delegated wiring, lifecycle events, error handling). Backend assertions sit in `tests/weppcloud/routes/test_rq_api_debris_flow.py` (route parsing and queue wiring) and `tests/rq/test_project_rq_debris_flow.py` (task payload handling). Run them alongside `wctl run-npm test -- debris_flow`, `python wepppy/weppcloud/controllers_js/build_controllers_js.py`, and the targeted pytest commands when you revisit this control.

### Roads Controller Reference (2026 helper migration)

The secondary OpenStreetMap download uses the run-scoped, CSRF-protected POST at `api/roads/osm.geojson`. The controller downloads the returned FeatureCollection in the browser. Empty results and recoverable errors appear next to the action. An enabled project without a Roads controller can download before its first upload. See the [download contract](../../../docs/schemas/roads-osm-download-contract.md).

- **DOM contract**: `roads_pure.htm` renders a helper-first upload + queue workflow under `#roads_form`: file input `#roads_geojson_file`, progress shell `#roads_geojson_file-progress`, upload action `data-roads-action="upload"`, queue actions `data-roads-action="prepare-segments|run"`, status `#roads_status_panel`, stacktrace `#roads_stacktrace_panel`, and job hint `#hint_run_roads`. Keep these IDs/hooks stable so dynamic mod toggles and status telemetry continue to work.
- **Event surface**: `Roads.getInstance().events = WCEvents.useEventMap(['roads:upload:started', 'roads:upload:completed', 'roads:upload:error', 'roads:prepare:started', 'roads:prepare:completed', 'roads:prepare:error', 'roads:run:started', 'roads:run:completed', 'roads:run:error', 'job:started', 'job:completed', 'job:error'])`. Queue completion must remain idempotent for both websocket triggers and poll fallback (`ROADS_PREPARE_TASK_COMPLETED`, `ROADS_RUN_TASK_COMPLETED`).
- **Transport**: upload posts multipart payloads to `url_for_run("tasks/roads/upload_geojson")` with CSRF header support from `WCHttp.getCsrfToken(form)`. Prepare/run posts use `WCHttp.request(url_for_run("tasks/roads/prepare_segments|run"), { method: "POST", form })`, then set `poll_completion_event` before `set_rq_job_id` so `controlBase` poll fallback mirrors status-stream triggers.
- **Testing**: controller behavior is covered by `controllers_js/__tests__/roads.test.js` (upload progress, queue submissions, completion idempotency). Template contract is covered by `tests/weppcloud/routes/test_pure_controls_render.py` (`controls/roads_pure.htm` assertions). Run `wctl run-npm test -- roads`, rebuild with `python wepppy/weppcloud/controllers_js/build_controllers_js.py`, and execute targeted pytest for route/template checks when touching this domain.

### Geneva Controller Reference (2026 helper migration)
- **DOM contract**: `geneva_pure.htm` renders a helper-first control shell under `#geneva_form` and seeds endpoint/config data through `#geneva_controller_data[data-geneva-config]`. Geneva queue submission is a single delegated action `data-geneva-action="run-workflow"` on `#geneva_run_batch`; the summary, status, stacktrace, and results nodes remain in the standard control shell (`#info`, `#status`, `#stacktrace`, `#geneva-results`). Queue job hints now render below the submit control via `#hint_run_geneva_run_workflow` (with legacy hint ids retained as hidden fallbacks).
- **Event surface**: `Geneva.getInstance().events = WCEvents.useEventMap(['geneva:state:loaded', 'geneva:config:saved', 'geneva:workflow:queued', 'geneva:state:error'])`. Queue completion reconciles through the rq-engine state endpoint, and `GENEVA_STATE_SYNC_REQUESTED` is the controller's completion trigger for websocket or poll fallback refresh.
- **Transport**: configuration still posts JSON to Flask `api/geneva/config`, but runtime state and queue submission use rq-engine session-token flows: `GET /rq-engine/api/.../geneva/state` and `POST /rq-engine/api/.../geneva/run-workflow`. The workflow payload nests `prepare`, `panel`, and `run_batch`; rq-engine enforces `prepare.force_rebuild=true` and `panel.rebuild=true` before enqueuing the chain (`prepare -> panel -> run_batch`). Bootstrap `jobIds` remain last-known hints only; active job locks and config hydration must come from the rq-engine Geneva state payload.
- **Testing**: front-end coverage lives in `controllers_js/__tests__/geneva.test.js`, template/render coverage in `tests/weppcloud/routes/test_pure_controls_render.py`, rq-engine coverage in `tests/microservices/test_rq_engine_geneva_routes.py`, and bootstrap wiring coverage in `tests/weppcloud/routes/test_run_0_openet_admin_gate.py`. Run `wctl run-npm lint`, `wctl run-npm test -- geneva`, rebuild the bundle, and execute the targeted pytest slices whenever Geneva controller or state contracts change.

### Geneva Summary Report Controller Reference (2026 map update)
- **Map layer stack**: `geneva_summary_report.js` renders a Google Terrain deck.gl `TileLayer`/`BitmapLayer` as the base layer (`geneva-summary-base-google-terrain`) and overlays the HRU choropleth `GeoJsonLayer` above it.
- **Behavior contract**: map clear/reset paths must preserve the terrain base layer so empty/error states still render geospatial context while HRU overlays are removed.
- **Selection/layout contract**: map event source is `selected_storm_id` only (chart marker and table row selection); the report no longer exposes a dedicated map-event dropdown. Template `reports/geneva/summary.htm` overlays the legend inside the map viewport (top-left), keeps `geneva-summary__map-layout` single-column/full-width at desktop breakpoints, and renders map empty/error alerts below the map status line.
- **Interaction contract**: wheel zoom is cooperative (requires `Ctrl` + scroll); non-`Ctrl` wheel input is allowed to bubble to page scroll and is blocked from map zoom via capture-phase wheel handling on the map canvas. Report UI includes an on-map tip and deck tooltip styling for readability.
- **Transport**: base tiles resolve from `https://{s}.google.com/vt/lyrs=p&x={x}&y={y}&z={z}` (`mt0..mt3` subdomains); HRU map geometry and rows continue to load from run-scoped Geneva query endpoints.
- **Testing**: `controllers_js/__tests__/geneva_summary_report.test.js` validates that map renders include both base and overlay layers and that immutable `fitBounds()` return values are handled safely.

### DSS Export Controller Reference (2025 helper migration)
- **DOM contract**: Legacy and Pure templates expose `data-action="dss-export-mode"` on the mode radios, `data-action="dss-export-run"` on the command button, and reuse `#dss_export_mode1_controls` / `#dss_export_mode2_controls` wrappers so `WCDom.show/hide` can toggle between channel lists and order filters. Status, stacktrace, info, and hint panels still live inside `#dss_export_form` for `controlBase` integration, and the run TOC entry is shown/hidden through the controller rather than inline jQuery.
- **Event surface**: `DssExport.getInstance().events = WCEvents.useEventMap(['dss:mode:changed', 'dss:export:started', 'dss:export:completed', 'dss:export:error', 'job:started', 'job:completed', 'job:error'])`. Domain listeners consume the `dss:*` events (mode switches, queue lifecycle, errors) while `controlBase` continues to raise `job:*` for dashboards and status widgets.
- **Transport**: submissions post JSON via `WCHttp.postJsonWithSessionToken(url_for_run("post-dss-export-rq", { prefix: "/rq-engine/api" }), { dss_export_mode, dss_export_channel_ids, dss_export_exclude_orders })` so the session JWT is minted on demand. The rq-engine route mirrors Flask’s `parse_request_payload`, coalescing JSON or legacy form posts into native ints/booleans, deriving channel IDs from `Watershed.chns_summary` when mode 2 is requested, and persisting via NoDb property setters (`wepp.dss_export_mode`, `wepp.dss_excluded_channel_orders`, `wepp.dss_export_channel_ids`).
- **Testing**: Jest coverage (`controllers_js/__tests__/dss_export.test.js`) exercises delegated wiring, payload assembly, WebSocket completion handling, and error paths. Backend assertions live in `tests/weppcloud/routes/test_rq_api_dss_export.py` using `tests/factories.singleton_factory` + `tests/factories.rq` to validate queue wiring and NoDb updates. Run `wctl run-npm test -- dss_export`, rebuild the bundle, and execute `wctl run-pytest tests/weppcloud/routes/test_rq_api_dss_export.py` (plus the full suite when shared helpers change).

### Observed Controller Reference (2025 helper migration)
- **DOM contract**: The legacy and Pure templates expose a shared `#observed_form` shell with status (`#status`), stacktrace (`#stacktrace`), info (`#info`), and RQ job (`#rq_job`) nodes so `controlBase` can drive telemetry. The run button publishes delegated clicks via `data-action="observed-run"`, while the textarea keeps its canonical id/name (`observed_text`) for `WCForms.serializeForm`. Visibility toggles occur on the nearest `.controller-section`, so the controller can hide or show the control without inline jQuery.
- **Event surface**: `Observed.getInstance().events = WCEvents.useEventMap(['observed:data:loaded', 'observed:model:fit', 'observed:error', 'job:started', 'job:completed', 'job:error'])`. `observed:data:loaded` fires whenever the controller shows or hides the control (including the climate post-run probe), `observed:model:fit` emits `status: 'started' | 'completed'`, and `observed:error` surfaces both HTTP failures and backend validation issues. `controlBase` still raises the standard `job:*` lifecycle events for dashboards.
- **Transport**: Submissions call `WCHttp.postJson("tasks/run_model_fit/", { data })`, where `data` is captured from the textarea via `WCForms.serializeForm(form, { format: "json" })`. `onWeppRunCompleted` checks `query/climate_has_observed/` through `WCHttp.getJson`, keeping enabled controls and retained results visible while using the boolean response for legacy climate-driven visibility. Flask routes now parse bodies with `parse_request_payload(trim_strings=False)`, accept either `data` or `observed_text`, and return 400s when no payload is supplied.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/observed.test.js` (delegated run wiring, telemetry, error propagation, visibility updates). Backend assertions live in `tests/weppcloud/routes/test_observed_bp.py`, which uses `tests.factories.singleton_factory` to stub the NoDb controller. Run `wctl run-npm test -- observed`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/routes/test_observed_bp.py` when iterating on the observed domain.
- **Visibility and remounting**: The run page renders Observed only when selected in Mods, when retained results exist (`results is not None`, including legacy empty result mappings), or in authorized preview. Empty initialized `observed.nodb` is not activation. Bootstrap skips absent controls, refreshes references/delegates on replacement, and keeps enabled controls and retained results visible after WEPP completion. Missing state serializes `hasResults: false`. The registry Runtime Semantics and shared Singleton + bootstrap contract own this behavior. Do not delete initialized state to hide a section.

### Rangeland Cover Controller Reference (2025 helper migration)
- **DOM contract**: `rangeland_cover.htm` and the pure template now expose helper-friendly hooks. The shared `#rangeland_cover_form` shell still houses status (`#status`), stacktrace (`#stacktrace`), info (`#info`), hint (`#hint_build_rangeland_cover`), and RQ job (`#rq_job`) nodes so `controlBase` can manage telemetry. Mode radios carry `data-rangeland-role="mode"` / `data-rangeland-mode="<value>"`, the RAP year container is tagged with `data-rangeland-rap-section`, the year input uses `data-rangeland-input="rap-year"`, and the build button exposes `data-rangeland-action="build"`. These hooks let `WCDom.delegate` own all interactions (including readonly checks) without inline handlers.
- **Event surface**: `RangelandCover.getInstance().events = WCEvents.useEventMap(['rangeland:config:loaded', 'rangeland:mode:changed', 'rangeland:rap-year:changed', 'rangeland:run:started', 'rangeland:run:completed', 'rangeland:run:failed', 'rangeland:report:loaded', 'rangeland:report:failed'])`. The controller still dispatches the legacy `RANGELAND_COVER_BUILD_TASK_COMPLETED` DOM event for Subcatchment listeners but now mirrors it with helper-first `rangeland:run:*` emissions so dashboards and neighboring modules subscribe without scraping state.
- **Transport**: Mode updates post JSON to `tasks/set_rangeland_cover_mode/` via `WCHttp.postJson`, sending `{ mode, rap_year }`. Builds post JSON to `tasks/build_rangeland_cover/` with `{ rap_year, defaults: { bunchgrass, forbs, sodgrass, shrub, basal, rock, litter, cryptogams } }`. The paired Flask routes rely on `parse_request_payload` for JSON/legacy form inputs, coerce ints/floats before assigning to the NoDb controller, and continue returning `success_factory()` payloads so legacy consumers stay compatible.
- **Testing**: Jest coverage in `controllers_js/__tests__/rangeland_cover.test.js` verifies helper bootstrap, delegated handlers, lifecycle events, Subcatchment integration, and error handling. Backend assertions live in `tests/weppcloud/routes/test_rangeland_cover_bp.py`, which uses `tests.factories.singleton_factory` to validate payload coercion and form fallbacks. Run `wctl run-npm test -- rangeland_cover`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/routes/test_rangeland_cover_bp.py` when iterating on this control.

### Rangeland Cover Modify Controller Reference (2025 helper migration)
- **DOM contract**: `modify_rangeland_cover.htm` now exposes helper-first hooks instead of inline jQuery IDs. The shared `#modify_rangeland_cover_form` shell keeps the status (`#status`), stacktrace (`#stacktrace`), and RQ job (`#rq_job`) nodes for `controlBase`, while the selection toggle advertises `data-rcm-action="toggle-selection"`, the submit button uses `data-rcm-action="submit"`, the Topaz textarea carries `data-rcm-field="topaz-ids"`, and each cover input maps to `data-rcm-field="<measure>"` (`bunchgrass`, `forbs`, `sodgrass`, `shrub`, `basal`, `rock`, `litter`, `cryptogams`). Map mode relies on the same checkbox to attach Leaflet listeners, with `WCDom.delegate` wiring every interaction.
- **Event surface**: `RangelandCoverModify.getInstance().events = WCEvents.useEventMap(['rangeland:modify:loaded', 'rangeland:modify:selection:changed', 'rangeland:modify:run:started', 'rangeland:modify:run:completed', 'rangeland:modify:run:error', 'rangeland:modify:error', 'job:started', 'job:progress', 'job:completed', 'job:error', 'RANGELAND_COVER_MODIFY_TASK_COMPLETED'])`. Subscribe to the helper-first events for selection, summary hydration, and run lifecycle updates; the legacy DOM event remains for historical Subcatchment wiring. `controlBase.triggerEvent` still relays the `job:*` lifecycle so dashboards stay in sync.
- **Transport**: Selection summaries post JSON to `query/rangeland_cover/current_cover_summary/` (returning the canonical cover mix). Box selections stream extents to `tasks/sub_intersection/`. Submit calls `tasks/modify_rangeland_cover/` with `{ topaz_ids, covers }`, where the controller already coerces covers to native floats and deduplicates Topaz IDs. The Flask route now uses `parse_request_payload`, normalizes ID arrays, validates that every cover falls within `0–100`, and returns `exception_factory` payloads when validation fails or an unknown Topaz ID is supplied.
- **Telemetry & refresh**: Job lifecycle flows through `controlBase` (`job:*` events, RQ badge updates). Successful runs still emit `RANGELAND_COVER_MODIFY_TASK_COMPLETED` and immediately refresh `SubcatchmentDelineation` (color map + raster overlay) and `RangelandCover.report()` so downstream views stay current. Summary/box-select errors push stacktraces via `controlBase.pushResponseStacktrace` while emitting `rangeland:modify:error` for observers.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/rangeland_cover_modify.test.js`, exercising summary hydration, payload composition, event emission, and validation failures. Backend assertions sit in `tests/weppcloud/routes/test_rangeland_cover_bp.py`, which now validates Topaz ID normalization, cover range checks, and legacy form fallbacks for the modify route. Run `wctl run-npm test -- rangeland_cover_modify`, rebuild the bundle, and execute `wctl run-pytest tests/weppcloud/routes/test_rangeland_cover_bp.py` when iterating on this controller, updating `docs/work-packages/20251023_controller_modernization/notes/archived-plans/rangeland-cover-modify-controller-plan.md` with any contract changes.

### Treatments Controller Reference (2025 helper migration)
- **DOM contract**: `treatments_pure.htm` tags `#treatments_form` with `data-treatments-form`, scopes mode radios via `data-treatments-role="mode"` + `data-treatments-mode`, and wraps selection/upload stacks with `data-treatments-panel="selection"` / `"upload"`. The select, file input, status hint, and RQ job badge expose `data-treatments-role` hooks so `WCDom.delegate` owns interactions without inline handlers while `controlBase` keeps telemetry wired through the form shell.
- **Event surface**: `Treatments.getInstance().events = WCEvents.useEventMap(['treatments:list:loaded', 'treatments:scenario:updated', 'treatments:mode:changed', 'treatments:mode:error', 'treatments:selection:changed', 'treatments:run:started', 'treatments:run:submitted', 'treatments:run:error', 'treatments:job:started', 'treatments:job:completed', 'treatments:job:failed', 'treatments:status:updated'])`. Consumers should subscribe to these helper-first signals instead of scraping DOM text or reading private controller fields.
- **Transport**: Mode changes post JSON to `tasks/set_treatments_mode/` with `{ mode, single_selection }`. The Flask route now uses `parse_request_payload`, accepts JSON or legacy form posts, coerces `mode` to the `TreatmentsMode` enum, and continues returning `success_factory()` for compatibility. Build submissions stream `FormData` (plus optional rasters) via `WCHttp.requestWithSessionToken(url_for_run("build-treatments", { prefix: "/rq-engine/api" }), { method: "POST", body: formData })`, with the controller emitting run lifecycle events and forwarding StatusStream job telemetry.
- **Telemetry**: The controller attaches to the `treatments` channel via `controlBase.attach_status_stream` (including stacktrace enrichment). `appendStatus` keeps status, hint, and RQ job nodes synchronized while emitting `treatments:status:updated` payloads for dashboards and observers.
- **Testing**: Jest coverage lives in `controllers_js/__tests__/treatments.test.js` (helper bootstrap, delegated mode/selection updates, job orchestration, and error handling). Backend assertions are in `tests/weppcloud/routes/test_treatments_bp.py`, which relies on `tests.factories.singleton_factory` to confirm enum coercion and legacy form fallbacks. Run `wctl run-npm lint`, `wctl run-npm test -- treatments`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/routes/test_treatments_bp.py` before handoff, updating `docs/work-packages/20251023_controller_modernization/notes/archived-plans/treatments-controller-plan.md` with any contract changes.

### RHEM Controller Reference (2025 helper migration)
- **DOM contract**: `rhem.htm` and `rhem_pure.htm` expose the run trigger through `data-rhem-action="run"`, keep status, stacktrace, hint, and RQ job nodes scoped to `#rhem_form`, and render report content inside `#rhem-results`. Optional stage toggles (`clean`, `prep`, `run`) use native checkbox inputs so `WCForms.serializeForm(form, { format: "object" })` yields real booleans for the backend.
- **Event surface**: `Rhem.getInstance().events = WCEvents.useEventMap(['rhem:config:loaded', 'rhem:run:started', 'rhem:run:queued', 'rhem:run:completed', 'rhem:run:failed', 'rhem:status:updated'])`, while the inherited `job:*` lifecycle events continue to flow from `controlBase`. Subscribe to these helper-first signals instead of scraping DOM text or relying on legacy WebSocket messages.
- **Transport**: Job submissions call `WCHttp.postJsonWithSessionToken(url_for_run("run-rhem", { prefix: "/rq-engine/api" }), WCForms.serializeForm(form, { format: "object" }))`. The rq-engine route normalizes JSON or form posts via `parse_request_payload`, coercing the `clean`, `prep`, and `run` flags before enqueuing `run_rhem_rq(payload=…)`. The RQ task honors those booleans, skipping `clean()`, `prep_hillslopes()`, or `run_hillslopes()` when a flag is `False` while still publishing StatusStream telemetry.
- **Telemetry**: `controlBase.attach_status_stream` streams logs and stack traces on the `rhem` channel. `rhem.appendStatus` keeps DOM panels updated and emits `rhem:status:updated` payloads so dashboards stay in sync with queue progress.
- **Testing**: Jest coverage in `controllers_js/__tests__/rhem.test.js` exercises helper bootstrap, delegated interactions, lifecycle events, and error handling. Backend assertions live in `tests/weppcloud/routes/test_rhem_bp.py` (report/query endpoints) and `tests/weppcloud/routes/test_rq_api_rhem.py` (queue wiring + payload coercion) using the shared singleton and RQ factories. Run `wctl run-npm lint`, `wctl run-npm test -- rhem`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/routes/test_rhem_bp.py` / `wctl run-pytest tests/weppcloud/routes/test_rq_api_rhem.py` before handoff, recording any contract changes in `docs/work-packages/20251023_controller_modernization/notes/archived-plans/rhem-controller-plan.md`.

### Team Controller Reference (2026 helper migration)
- **DOM contract**: `team.htm` / `team_pure.htm` expose helper hooks (`data-team-action="invite"`, `data-team-action="remove"`, `data-team-field="email"`) and keep status, stacktrace, info, and hint nodes inside `#team_form` so `controlBase` and StatusStream continue to drive telemetry. Removal buttons rendered in `reports/users.htm` inherit `disable-readonly`, letting readonly projects hide destructive affordances without additional controller logic.
- **Events**: `Team.getInstance().events = WCEvents.useEventMap(['team:list:loading', 'team:list:loaded', 'team:list:failed', 'team:invite:started', 'team:invite:sent', 'team:invite:failed', 'team:member:remove:started', 'team:member:removed', 'team:member:remove:failed', 'team:status:updated'])`. Legacy DOM events (`TEAM_ADDUSER_TASK_COMPLETED`, `TEAM_REMOVEUSER_TASK_COMPLETED`) and `job:*` triggers still bubble via `controlBase.triggerEvent` for backward compatibility.
- **Transport**: Invites post JSON to `tasks/adduser/` with `{ email }` (legacy `adduser-email` form payloads remain accepted). Removals post `{ user_id }` to `tasks/removeuser/`. The project blueprint normalizes inputs with `parse_request_payload`, consults `user_datastore.find_user`, handles duplicate membership idempotently (`Content.already_member` / `Content.already_removed`), and preserves historical logging/exception semantics through `success_factory` / `error_factory`.
- **Testing**: Jest coverage in `controllers_js/__tests__/team.test.js` exercises initial hydration, invite/remove flows, event emission, and error handling. Backend assertions live in `tests/weppcloud/routes/test_team_bp.py`, which stubs the datastore/query layers to validate payload coercion and messaging. Run `wctl run-npm lint`, `wctl run-npm test -- team`, rebuild the bundle, and execute `wctl run-pytest tests/weppcloud/routes/test_team_bp.py` when iterating on this domain.
- **Docs**: Contract details, payload schemas, and open follow-ups are tracked in `docs/work-packages/20251023_controller_modernization/notes/archived-plans/team-controller-plan.md`; update it alongside controller or route changes.

### RAP Time Series Controller Reference (2025 helper migration)
- **DOM contract**: `rap_ts.htm` (legacy) and `rap_ts_pure.htm` wire the acquisition button through `data-rap-action="run"` and expose schedule metadata via `<script id="rap_ts_schedule_data" type="application/json" data-rap-schedule>…</script>`. Status, stacktrace, hint, and RQ job nodes remain under `#rap_ts_form` so `controlBase` and `StatusStream` can manage telemetry without inline handlers.
- **Event surface**: `RAP_TS.getInstance().events = WCEvents.useEventMap(['rap:schedule:loaded', 'rap:timeseries:run:started', 'rap:timeseries:run:completed', 'rap:timeseries:run:error', 'rap:timeseries:status', 'job:started', 'job:completed', 'job:error'])`. Subscribe to these helper-first emissions—or the inherited `job:*` lifecycle events—in dashboards and neighboring modules instead of scraping DOM text or listening for the legacy `RAP_TS_TASK_COMPLETED` trigger.
- **Transport**: Job submissions call `WCHttp.postJsonWithSessionToken(url_for_run("acquire-rap-ts", { prefix: "/rq-engine/api" }), WCForms.serializeForm(form, { format: "json" }))`. The rq-engine route normalizes optional `datasets`, `schedule`, and `force_refresh` fields via `parse_request_payload` before enqueuing `fetch_and_analyze_rap_ts_rq(payload=…)`, which logs the metadata then runs the climate-driven acquisition pipeline.
- **Testing**: Jest coverage (`controllers_js/__tests__/rap_ts.test.js`) exercises helper bootstrap, payload submission, lifecycle events, and error handling. Backend assertions (`tests/weppcloud/routes/test_rq_api_rap_ts.py`) rely on the shared RQ + singleton factories to verify payload coercion and job bookkeeping. Run `wctl run-npm test -- rap_ts`, rebuild the bundle, and execute `wctl run-pytest tests/weppcloud/routes/test_rq_api_rap_ts.py` before handing off changes.

### Path CE Controller Reference (PATH-CE v2)
- **DOM contract**: `path_cost_effective_pure.htm` exposes helper-friendly hooks: thresholds and filters ship with `name` attributes so `WCForms.serializeForm` can hydrate, treatment rows render through a delegated `<tbody>` driven by `data-pathce-field` controls (readonly derived `label` and `quantity`, a `scenario` `<select>` over the mulch scenarios, `unit_cost`, `fixed_cost` — label and rate re-derive on scenario change), and user actions run through buttons tagged `data-pathce-action="run" | "add-treatment" | "remove-treatment"` (no save button: the run payload persists the config server-side). New v2 surfaces: `#path_ce_preconditions` (actionable Omni-provisioning failures parsed from status messages) and `#path_ce_results_panel` (a WEPP-Run-Results-style panel rendered into `#path_ce_links`: report + artifact CSV links, each with a description hint; hidden until results exist). Status, hint, stacktrace, and job metadata live under the `#path_ce_form` shell so `controlBase` manages telemetry without inline handlers.
- **Units**: the Sddc threshold input and treatment `unit_cost` inputs are unitizer-managed (`weight-annual` canonical `tonne/yr`; `currency-area` canonical `$/acre` per ADR-0023/D4); the treatments table's Unit Cost header carries a live `data-unitizer-label` span. The controller stores canonical values in `dataset.unitizerCanonicalValue` and prefers them at harvest only when `UnitizerClient` is present; the Sdyd threshold stays a plain input (its artifact unit, tonnes/acre, has no unitizer category). Summary Sddc values (Total Sddc Reduction, Final Sddc) render through `UnitizerClient.renderValue` multi-unit blocks (canonical `tonne/yr` text as the no-client fallback), so they follow the global unit preference like report tables do.
- **Event surface**: `PathCE.getInstance().events = WCEvents.useEventMap(['pathce:config:loaded', 'pathce:config:error', 'pathce:treatment:added', 'pathce:treatment:removed', 'pathce:treatment:updated', 'pathce:status:update', 'pathce:results:update', 'pathce:run:started', 'pathce:run:completed', 'pathce:run:error', 'job:started', 'job:completed', 'job:error'])`.
- **Transport**: Configuration loads via `WCHttp.getJson("api/path_ce/config")`. Run submissions call `WCHttp.postJson("tasks/path_cost_effective_run", {sddc_threshold, sdyd_threshold, slope_range, severity_filter, treatments[]})` — the route merges the payload into the persisted config before enqueueing, so Run is also the save path (the pre-v2 `mulch_costs`/`treatment_options` shape is gone; the blueprint passes values through for the NoDb controller's strict normalization, so present-but-invalid fields return errors rather than coercing). Runs are rejected while a PATH-CE job is already queued/running; the HTML report always renders. Results carry `report.html` (served inline by the browse microservice at `report/path_ce/` with a sandbox CSP) plus artifact relpaths for `download/<relpath>?as_csv=1` links.
- **Testing**: Jest coverage in `controllers_js/__tests__/path_ce.test.js` exercises config hydration, treatment table interactions, payload contract, report/download link rendering, precondition messaging, and lifecycle events. Backend assertions live in `tests/weppcloud/routes/test_path_ce_bp.py` and `tests/microservices/test_browse_report_routes.py`. Run `wctl run-npm test -- path_ce`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/routes/test_path_ce_bp.py tests/nodb/mods/path_ce` when iterating on the PATH Cost-Effective domain.

### Batch Runner Controller Reference (2025 helper migration)
- **DOM contract**: The Pure template (`batch_runner_pure.htm`) exposes delegated hooks via `data-action="batch-upload"`, `data-action="batch-validate"`, and `data-action="batch-run"`. Run-directive checkboxes render with `data-run-directive="<slug>"`, while the resource and validation panels rely on the existing `data-role="upload-status"`, `data-role="resource-*"` (meta, schema, samples) and `data-role="validation-*"` nodes. Status, stacktrace, job hint, and the batch-progress summary live under `#batch_runner_form` so `controlBase` plus the controller manage telemetry without inline handlers.
- **Event surface**: `BatchRunner.getInstance().emitter = WCEvents.useEventMap([...])` emits `batch:upload:started`, `batch:upload:completed`, `batch:upload:failed`, `batch:template:validate-started`, `batch:template:validate-completed`, `batch:template:validate-failed`, `batch:run-directives:updated`, `batch:run-directives:update-failed`, `batch:run:started`, `batch:run:failed`, and `batch:run:completed`, alongside the inherited `controlBase` lifecycle events (`job:started`, `job:completed`, `job:error`). Subscribe to these events instead of scraping DOM state when dashboards or admin views need to react.
- **Transport**: uploads stream `FormData` to `/rq-engine/api/batch/_/<name>/upload-geojson` (and `/rq-engine/api/batch/_/<name>/upload-sbs-map`); template checks post JSON to `/batch/_/<name>/validate-template`; directive toggles post JSON to `/batch/_/<name>/run-directives`; batch submissions post JSON to `/rq-engine/api/batch/_/<name>/run-batch`. Flask routes now consume payloads via `parse_request_payload`, and `BatchRunner.update_run_directives` coerces stringy truths (`"true"`, `"false"`, `"on"`, `"off"`) to native booleans so NoDb state stays clean. Batch progress polling reads `/batch/_/<name>/runstate`, rendering the CLI-style runstate report in a responsive 5-column grid and refreshing every 10s (LPT ordering note is displayed inline).
- **Testing**: Jest coverage in `controllers_js/__tests__/batch_runner.test.js` exercises upload/validate flows, directive persistence, run submission, event emission, and runstate polling. Backend expectations live in `tests/weppcloud/test_batch_runner_endpoints.py` (upload, validation, directives) and `tests/weppcloud/routes/test_rq_api_batch_runner.py` (queue wiring and error handling). Run `wctl run-npm test -- batch_runner`, rebuild the bundle (`python wepppy/weppcloud/controllers_js/build_controllers_js.py`), and execute `wctl run-pytest tests/weppcloud/test_batch_runner_endpoints.py tests/weppcloud/routes/test_rq_api_batch_runner.py` before handing off changes.

### AgFields Controller Reference (2026 staged workflow)
- **DOM contract**: `controls/ag_fields_pure.htm` renders four numbered panels under `#ag_fields_form`; controller-addressable elements use the `data-role` hooks specified in `wepppy/nodb/mods/ag_fields/ui_control_layout.md`. Stage 1 hydrates `boundary.filename` into a dedicated current-file display because browsers cannot restore file-input values after reload. The crop mapping dialog is `#agfields_rotation_modal`, and all actions are delegated through `data-action` attributes so dynamic mod insertion remains safe.
- **State and jobs**: `AgFields.bootstrap(context)` resolves `agfields_build_subfields`, `agfields_plantdb`, and `agfields_run_wepp`, attaches the `ag_fields` StatusStream channel, and hydrates every gate from `GET /rq-engine/api/runs/<run>/<config>/agfields/state`. Completion by stream or polling re-fetches that snapshot; HTTP 409 `agfields_job_active` responses retain the server-reported active job id.
- **Transport and map**: reads and mutations use the rq-engine session bearer token helpers. “Show on Map” registers `AgFields Sub-fields` through `MapController.addGeoJsonOverlay` with an authenticated `loadJson` callback and refreshes the registered layer after a rebuild.
- **Testing**: `controllers_js/__tests__/ag_fields.test.js` covers pattern detection, snapshot gating, dynamic bootstrap, uploads, mapping validation, conflicts, and overlay auth. Run `wctl run-npm test -- ag_fields`, the map suite, the full frontend gates, and rebuild `controllers-gl.js` before handoff.

## Config Builder

`config_builder.js` owns the authenticated, non-run-scoped Config Builder page.
It fetches `/rq-engine/api/project-config/builder` through
`WCHttp.getRqEngineToken()` and requires Builder description schema v2. The
selected locale chooses both `capability_graphs_by_locale` and
`components_by_locale`; those server descriptions are the sole source of DEM,
soil, land-cover, climate, and CLIGEN station-database options and defaults.
The controller posts the description version with exact validation and
creation JSON. After description options/defaults settle, and after every user
change, it automatically validates the complete proposal; only that latest
validation response supplies review content or enables Create. A schema `409`
disables selection controls while reloading, preserves compatible choices,
applies registered defaults to invalidated choices, and automatically validates
the refreshed proposal. The controller keeps one cryptographic idempotency key
per validated creation attempt and ignores duplicate clicks while a request is
active. Jest coverage lives in `controllers_js/__tests__/config_builder.test.js`.

## Run-Scoped URL Construction (slug-first, no `pup=` injection)

All API endpoints that operate within a run context **MUST** use `url_for_run()` from `utils.js`.

Key behaviors:
- Derives run slug + config from the current URL path (preferred) or window globals.
- Builds `/runs/<runid>/<config>/...` using that slug (supports grouped slugs like `omni;;…;;…`).
- Does **not** append `?pup=` or any pup query params.

```javascript
// ✅ Correct - run-scoped endpoints (slug-resolved)
http.postJsonWithSessionToken(url_for_run("build-climate", { prefix: "/rq-engine/api" }), payload, { form: formElement })
http.requestWithSessionToken(url_for_run("set-landuse-db", { prefix: "/rq-engine/api" }), { method: "POST", body: params })
http.get(url_for_run("query/delineation_pass"))
http.get(url_for_run("resources/subcatchments.json"))

// ❌ Wrong - missing run context or manual pup params
http.postJson("/rq-engine/api/build-climate", payload)
http.get("resources/subcatchments.json?pup=_pups/omni/scenarios/foo")
```

**Scope:** Applies to ALL endpoints under:
- `rq-engine/api/*` — Background job triggers (build-climate, build-landuse, build-soils, build-treatments, run-wepp, run-wepp-watershed, run-omni, run-ash, run-debris-flow, run-rhem, acquire-rap-ts, acquire-openet-ts, post-dss-export-rq, fetch-dem-and-build-channels, etc.)
- `rq/api/*` — Removed; use `/rq-engine/api` for background job triggers and polling
- `tasks/*` — Task endpoints (set_*, acquire_*, modify_*, etc.)
- `query/*` — Status/data queries (delineation_pass, outlet, wepp/phosphorus_opts, etc.)
- `resources/*` — GeoJSON, legends, static data (subcatchments.json, netful.json, legends/sbs/, etc.)

**Exceptions:** Endpoints that are NOT run-scoped:
- `/batch/` routes (cross-run operations)
- `/api/` global endpoints (user prefs, system status)
- `/auth/` authentication routes
- Root routes (`/`, `/index`)

**Upload endpoints:** RQ-engine run endpoints accept multipart payloads directly under `/rq-engine/api` with session tokens; `/upload` is deprecated/removed.

```javascript
http.requestWithSessionToken(url_for_run("tasks/upload-sbs/", { prefix: "/rq-engine/api" }), { method: "POST", body: formData })
http.requestWithSessionToken(
  url_for_run("run-omni", { prefix: "/rq-engine/api" }),
  { method: "POST", body: formData }
)
```

### Bulk Fix Pattern

When modernizing controllers or migrating to Pure templates, use this regex pattern to wrap unwrapped endpoints:

```python
import re
from pathlib import Path

# Pattern matches unwrapped endpoint strings (not already inside url_for_run())
pattern = r'(?<!url_for_run\()"(tasks/|query/|resources/)([^"]+)"'
replacement = r'url_for_run("\1\2")'

content = path.read_text()
new_content = re.sub(pattern, replacement, content)
path.write_text(new_content)
```

**Verification:**
```bash
# Check for unwrapped endpoints (should be empty)
grep -rh '"tasks/\|"query/\|"resources/' wepppy/weppcloud/controllers_js/*.js | grep -v url_for_run
```


### SBS results and errors

SBS uploads retain the accepted filename and classification table until the new
result arrives. Summary renders the server's classification HTML. Gateway errors
render as inert formatted HTML in Details; JSON diagnostics remain text. Hints
are reserved for job links. `sbs_error.js` tracks summary/map failures separately
so concurrent successful requests do not erase errors. See
[the SBS control contract](../../../docs/ui-docs/contracts/sbs-control-contract.md).

Post-fire debris flow uses the same hidden mod placeholders and dynamic bootstrap
path as RUSLE. Its controller remounts after section replacement; enabling it
also reveals the registry-declared RUSLE/POLARIS dependencies.

### Roads parameterization view

`roads_parameterization.js` boots only on `#roads_parameterization` in the
standalone `roads/parameterization.htm` page. It uses `WCDom` delegation and
`WCHttp` session/CSRF handling; this settings-only view does not enqueue jobs or
replace the Roads run controller. The run page links to the view and provides
Prepare/Run after a successful settings save.
Load the deferred `controllers-gl.js` and shared `controllers_gl_stale_check.js`
in immediate sequence through `static_url`, as on other dedicated views. The
base page supplies the expected build ID; the shared guard reports stale bundles.

The server supplies baseline/resolved groups and actual completed-run readbacks.
The editor submits only `parameterization.overrides` (and explicit invalid-state
`repair: true`) through the existing Roads `set_params` route. Draft state is
local; passive refresh cannot replace dirty inputs, pending Save owns its response,
and Cancel reloads authoritative state. Full source and state semantics are in the
[Roads settings contract](../../../docs/schemas/roads-settings-contract.md).

Coverage: `__tests__/roads_parameterization.test.js` and
`tests/weppcloud/routes/test_roads_bp.py`; rebuild `controllers-gl.js` after edits.

## Authorized status and preflight transport

Use `WCHttp.createStreamConnection({runId, config, service, channel, jobId})` for
status/preflight sockets. `StatusStream` and `controlBase.attach_status_stream`
use it automatically. `jobId` is only for pending run-sync status inspection;
ordinary streams bind to the existing project. Credentials stay in memory,
separate by run/config/service/job, and are never included in URLs or errors.
The helper owns proactive renewal, one fresh retry after a failed upgrade, and
cancellation of a pending mint on disconnect. Consumers must not add another
reconnect loop. Terminal authorization failure must remain visible to the user.
The standalone status bundle includes the guarded HTTP helper for archive and
run-sync pages. See the [canonical contract](../../../docs/schemas/weppcloud-websocket-auth-contract.md).

### Optional Forest Service background

`map_gl.js` keeps Terrain as default and delegates the `forestService` background
to `static/js/forest-service-basemap.js`. Deck remains the input/view/overlay
owner; its render callback synchronizes the passive MapLibre camera. The adapter
lazily loads the locked renderer from `static/vendor/maplibre/`, releases it on
switching away, and owns provider credit/loading/error text. Unknown keys retain
Terrain fallback; existing Terrain/Satellite aliases remain supported.

Follow [FSBASE-01](../../../docs/ui-docs/contracts/forest-service-basemap-contract.md).
Run the normal controller build. The renderer and its license are checked in.
Validate actual served labels/symbols and overlay interactions, including rapid
switching, before claiming conformance. Do not feed vector resources through the
raster tile path or add MapLibre attribution controls/remote HTML.
