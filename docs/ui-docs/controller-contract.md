# Controller Contract

> **See also:** [`controllers_js/README.md`](../../wepppy/weppcloud/controllers_js/README.md) for bundling and architecture.

## What “contract” means
- Controllers are singletons that must stay idempotent across page reloads, mods-menu toggles, and Playwright `playwright_load_all` runs.
- DOM wiring, status streaming, and error surfacing must be resilient when sections are added/removed at runtime.
- Requests must be run-scoped and use the shared helpers so telemetry, CSRF, and error handling stay consistent.

## Required behaviors

### Page availability

Keep every otherwise accessible user-facing page loadable when an optional feature or saved setting is absent, stale or invalid. Keep unaffected controls and results usable. Handle the specific failure at the affected control, explain how to correct it and preserve saved data on read. Reject operations that require invalid inputs until corrected. Never hide unexpected errors, bypass authorization or project integrity checks, or silently substitute modeling inputs to make rendering succeed. Test the actual rendering boundary with persisted state, including supported legacy and malformed values.

### More menu readiness

On project run and report pages, **More** must be visibly and semantically disabled from first render. Prevent pointer and keyboard access to its actions until the Project controller has installed its handlers and applied initial control state. An early selection could otherwise appear saved without sending a request. If Project cannot initialize, keep More disabled and preserve unrelated content and existing diagnostics.

Once ready, expose the existing closed disclosure with normal keyboard and pointer behavior. Preserve each action’s availability and permissions. Leave Mods and unrelated menus unchanged. Do not wait for maps, unrelated controllers or background jobs. Verify delayed startup and a first successful action on a rendered page.

### Optional profile recording

Apply the [recording policy](../../wepppy/profile_recorder/PROFILE_TEST_ENGINE_SPEC.md#recording-policy) before loading the shared controller bundle. Disabled pages leave WCHttp unwrapped and send no recorder events. Normal requests, errors, job polling, streams and session renewal must remain usable without a recorder. This prevents routine polling from generating additional web requests and filesystem writes.

### Singleton + bootstrap
- Export `getInstance()`; never allow `new`.
- Implement `bootstrap(context)` and make it safe to call multiple times: re-query DOM nodes, rebind delegates only when missing, and no-op if the section is absent.
- Context contains `run`, `mods`, `jobIds` (RQ job_id map), and `flags.playwrightLoadAll` when Playwright forces all controllers on.

### DOM + panels
- Pure templates must render:
  - form with stable id (e.g., `#landuse_form`)
  - status panel: `data-status-panel` with `data-status-log`
  - stacktrace panel: `data-stacktrace-panel` and inner `data-stacktrace-body`
  - job hint: `data-job-hint` element near the command button
- Controllers must store panel references (`statusPanelEl`, `stacktracePanelEl`, `hint`) and pass them into `attach_status_stream` so status, job info, and stacktraces render correctly.

### Established presentation conventions

- Before implementing a view or component, inspect the [UI style guide](ui-style-guide.md), shared macros in `templates/controls/_pure_macros.html`, and a comparable current controller. Record the reused pattern in change notes.
- Reuse established macros and presentation conventions for fields, uploaded filenames, buttons, summary tables, status, and Details. Match their hierarchy, spacing, widths, typography, and placement; use terminology familiar to land managers and hydrologists.
- For example, uploaded filenames use `ui.text_display`: a field label above a `wc-text-display` containing the filename in `<code>`, as in the SBS control. Populate filenames as text. Use the established summary panel/table for map metadata and Details for error diagnostics; hints are field guidance.
- Do not introduce a one-off view, component, inline style, or prose substitute when an established pattern serves the same purpose. A new domain model does not justify a new visual language. Consistency makes controls predictable and avoids forcing users to relearn familiar actions.
- If existing patterns cannot express a concrete requirement, document the gap and rationale in the applicable contract, then extend a shared pattern where practical.
- Verify the rendered page against the reference controller, including uploaded and error states when affected. DOM assertions alone do not establish visual consistency.

### Status stream + stacktrace

The Climate panel uses the [climate operation selection contract](../schemas/rq-controller-state-contract.md#climate-operation-selection-on-reload). Its run-scoped status stream accepts tagged events only for the selected job. A message filter runs before display, details, or trigger effects and again before asynchronous detail enrichment. These options are opt-in for other controllers.

Traceback content follows the [safe traceback contract](../schemas/safe-traceback-contract.md) (implementation pending). Existing fields and panel behavior stay unchanged; credential material is filtered before publication.
- Always call `attach_status_stream` with `channel`, `runId`, `spinner`, and `stacktrace: { element, body? }`.
- StatusStream will enrich stacktraces via `/rq-engine/api/jobinfo/<jobid>` when the channel message includes an RQ job id (`rq:<uuid> ...`). Keep the `data-stacktrace-*` hooks intact or enrichment will fail silently.
- Prefer `pushResponseStacktrace`/`pushErrorStacktrace` for synchronous failures; rely on StatusStream for RQ errors.

### Polling completion + failure (redundant trigger path)
- **Required for RQ controllers**: completion must be driven by **both** StatusStream triggers and polling (`set_rq_job_id` fallback). This redundancy is intentional; completion handlers must be idempotent.
- On successful queue:
  - Set `poll_completion_event` before calling `set_rq_job_id`.
  - Reset `_completion_seen = false` to allow the next completion to fire once.
- `controlBase` dispatches:
  - `poll_completion_event` + `job:completed` once on `finished` (guarded by `_job_completion_dispatched`).
  - `job:error` once on `failed`/`stopped`/`canceled`/`not_found` (guarded by `_job_failure_dispatched`), after fetching `/rq-engine/api/jobinfo/<job_id>` to push stacktraces (child `exc_info` preferred). A controller with `on_job_details_unavailable` uses that handler for `not_found`.
- Custom `onTrigger` handlers must **not** call `triggerEvent` again; `attach_status_stream` already does this. Use guarded handlers for CustomEvents to avoid recursion.
- **See also:** [trigger-refactor.md](../mini-work-packages/completed/trigger-refactor.md) for the per-controller trigger inventory and completion event names.

### Requests
- Use `WCHttp` and `url_for_run()` for every in-run endpoint (`rq-engine/api/*`, `tasks/*`, `query/*`, `resources/*`). Never hardcode `/weppcloud/...` or bare paths.
- Include `form` when posting FormData so CSRF tokens are attached automatically.

### Project-config run authority and refresh

- Landuse, soil, and climate controls MUST render the resolved run authority
  supplied by the server. Their controller payloads MUST submit the same stable
  IDs; frontend catalogs MUST NOT broaden the server graph.
- When Climate Options shows Spatial mode, explain below its radios which
  displayed choices are unavailable with the selected dataset in this project.
  Refresh the hint with the dataset, using the visible mode and dataset names.
  Omit it when all displayed choices are available. Read-only state alone
  does not imply a dataset restriction. Keep the selected mode help separate.
  A fixed list would incorrectly rule out ordinary Multiple climates for some
  Vanilla CLIGEN projects.
- A Builder Land-cover dataset selection is the project default, not a
  singleton allowlist. The landuse control MUST receive the complete selected-
  locale envelope from the server and MUST NOT narrow it to the default.
- A projection-eligible flattened schema-v1 named preset (exact config digest,
  active filename-congruent preset identity, canonical two-entry parent chain
  with current source hashes, byte-exact canonical rematerialization, and one
  congruent recognized Builder base without locale overlay) uses current
  locale authority for only climate and land cover. Europe
  therefore renders exactly Vanilla CLIGEN, E-OBS Modified (Europe), and User-
  Defined Climate. Frontend code MUST NOT re-add catalog-wide modes; all other
  schema-v1 axes retain compatibility behavior.
- A persisted current value outside authority renders once as disabled current
  state while every authorized recovery choice remains operable. An exact-
  current rebuild may proceed; selecting a different unsupported value must
  surface the server's diagnostic refusal.
- The project-config update panel supports additive, capability-refresh, and
  combined previews. It MUST render every delta row and preserved project
  selection supplied by preview; availability alone MUST NOT expose or invent
  the delta.
- Capability refresh MUST show the server-provided exact versioned warning next
  to a programmatically labeled, initially unchecked checkbox. Apply stays
  disabled until checked. The checkbox resets on preview load, stale/error,
  modal close, and success, and MUST NOT persist in local/session storage.
- Apply payload shape follows preview: always `preview_id`; additive trigger
  only when additions exist; acknowledgment only when a capability delta
  exists. The controller MUST NOT retain an acknowledgment across a new
  preview ID.
- After terminal job failure, the controller rechecks availability and compares
  preview prior/resulting digests with `current_digest` and `last_update`. It
  announces exactly `not applied`, `committed/recovered`, or an explicit
  indeterminate diagnostic instead of hiding a recovered commit behind a
  generic failure.
- An exact latest-preview idempotent HTTP 200 result is terminal success and
  MUST NOT start polling for a nonexistent new job. HTTP 202 continues through
  the normal redundant StatusStream/poll path.

### Field identity and round trip

- DOM `id`, submitted `name`, option token, parser key, persisted attribute, and
  reload value are distinct contract values. Never assume that matching one
  proves the others.
- Tests for template- or macro-defined controls must inspect actual rendered
  HTML. Hand-authored Jest DOM is useful for controller logic but cannot prove
  the production submitted name or selected/default state.
- A field or action is risk-bearing when its rendered value or use can change a
  submitted payload, persisted or reloaded state, queued work, or visible
  workflow state. Record any reviewed field/action excluded from that set and
  the reason in the controller package or field matrix.
- For each risk-bearing field, test only the downstream seams it reaches:
  serialization, route parsing, persistence/reload, and RQ input/lifecycle where
  applicable.
- When a mismatch is found, retain a failing regression before the production
  repair when practical, then make the smallest backward-compatible patch.
- Do not combine mismatch repair with refactoring, redesign, new defaults,
  compatibility changes, or unrelated shared-helper cleanup.

### Events
- Expose `controller.events = WCEvents.useEventMap([...])` for internal listeners and tests.
- Still call `controlBase.triggerEvent(...)` when legacy consumers require it, but keep new logic on the event map.

### Dynamic mods handling
- A selectable mod MUST have persistent `data-mod-nav` and `data-mod-section`
  placeholders in the initial run-page DOM while disabled. Hide the wrappers;
  conditionally render their contents. Registry metadata alone creates neither
  these placeholders nor the controller's bootstrap hooks.
- Wire both full-page bootstrap and `MOD_BOOTSTRAP_MAP` in `project.js` for
  dynamic bootstrap. Insert the fragment before initializing its
  controller. Preserve server-authoritative visibility and declared dependencies.
- Controllers must bind the current form after section replacement, through
  bootstrap re-query or an explicit remount. A non-null reference to a detached
  form is stale. Release old listeners, timers and streams and invalidate pending
  callbacks; repeated bootstrap must not duplicate handlers. Guard absent forms.
- Navigation and sections follow the agreed workflow order, with prerequisite
  controls before consumers. Dynamic enable must keep that same order.
- Validate first enable from a never-used/off state through the actual Mods
  checkbox without reload, then disable/re-enable with a working action and
  reload with persisted state. Test placeholder rendering and Project insertion/
  bootstrap separately from controller-only fixtures that preinsert the form.
- Follow the [new-mod integration checklist](../dev-notes/dynamic-mod-loading-patterns.md#required-integration-checklist)
  for exact files and the [validation matrix](../dev-notes/dynamic-mod-loading-patterns.md#required-validation).
### Job hints
- `controlBase.set_rq_job_id` will set and render hints if `hint` points at a `data-job-hint` element. Do not clear hints in `reset_panel_state` when `rq_job_id` is set—rely on the control_base guard instead.
- **Hydrate on load:** In `bootstrap(context)` always look up the last job id from (in order) `WCControllerBootstrap.resolveJobId(ctx, "<rq_key>")`, `controllerContext.job_id`, and `ctx.jobIds.<rq_key>`, then pass it to `set_rq_job_id`. This keeps the job link visible after page reloads or mod toggles.
- Route bootstrap payloads should serialize persisted controller job hints into `context.controllers.<name>.job_id` and `context.controllers.<name>.job_key` when available (for example, `controllers.wepp.job_id` / `controllers.wepp.job_key` sourced from NoDb state) so reload hydration still works if Redis job-id hints are absent and completion semantics remain correct.
- **Bootstrap IDs are not active locks:** `context.jobIds` and controller `job_id` hints are last-known metadata only. Do not set domain-specific active-task latches (or disable queue buttons) from bootstrap hints alone.
- **Authority order for "is active":**
  - queue/post response contract (`202 Accepted` + new `job_id`, or conflict status from server),
  - domain status endpoint (for controllers that expose one),
  - `/rq-engine/api/jobstatus/<job_id>` polling state.
- **Stale-lock reconciliation:** if a local active-task latch exists when the user queues work, reconcile once with the authoritative status endpoint before rejecting the action. If status is terminal/non-running (`finished`, `failed`, `stopped`, `canceled`, `not_found`, `idle`), clear the stale local latch and retry queueing once.
- **Deferred is replaceable:** `deferred` must never disable a controller command
  or require the user to find a separate cancellation action. Display the old
  job status/link, stop indefinite polling, and permit an ordinary submission.
  The server owns cancellation and dependency detachment of the superseded
  deferred job before it records the replacement. `queued`, `started`, and
  `scheduled` retain their existing active/disabled behavior.
- **Split hint vs. status:** Reserve the job hint element for the RQ dashboard link only. Use a separate `<p>` in the status panel meta (e.g., `#<control>_message`) for human-readable status/errors so the link is never overwritten by `"py/state"` or other payloads.
- **Clear before enqueue:** When a Pure run control submits a new RQ task, clear the submitting control’s Summary and Exceptions bodies before dispatch. Continue clearing prior task status text. Use the shared controlBase reset so a pending or rejected request cannot leave the previous result or error on display. Preserve panel structure, controls, saved inputs and sibling panels. Job restoration, polling and settings-only actions do not initiate this reset. Do not clear the job hint if a job id is present—`set_rq_job_id` will refresh it.

## Minimal template skeleton
```html
<form id="foo_form">
  <!-- inputs/buttons -->

  <div id="foo_status_panel" data-status-panel>
    <div data-status-log></div>
  </div>

  <div id="foo_stacktrace_panel" data-stacktrace-panel hidden>
    <div data-stacktrace-body></div>
  </div>

  <p id="hint_build_foo" data-job-hint class="wc-job-hint wc-text-muted"></p>
</form>
```

## Testing notes
- Jest: stub `controlBase` with `reset_panel_state`, `set_rq_job_id`, `pushResponseStacktrace`, and `attach_status_stream`.
- Playwright: `controller-regression` assumes stacktrace bodies exist and job hints are populated (or deliberately empty for controllers that don’t surface hints). Ensure selectors in templates match the cases listed in `static-src/tests/smoke/controller-cases.js`.
- Work through one controller at a time. Begin with direct actual-render and
  focused downstream assertions.
- Extract a test helper only after at least two tests repeat the same logic. A
  helper must be stateless, smaller than the tests using it, and make the exact
  field mapping visible in failures.
- Run cheap render, syntax, lint, and focused tests before existing broad
  frontend, Python, or RQ suites.
- Do not create a registry, manifest, change classifier, dependency engine, or
  CI workflow merely because the controller inventory is large.

Keep this contract lean—controllers and templates should stay predictable so status streaming, stacktraces, and job hints behave the same everywhere.

**Status panels MUST use `aria-live="polite"` for screen reader announcements.**

## Migration Checklist

When modernizing a controller:

- [ ] Replace jQuery with `WCDom`, `WCHttp`, `WCForms`
- [ ] Use delegated events on data attributes
- [ ] Implement re-query pattern in `bootstrap()`
- [ ] Treat bootstrap `jobIds` as hints only; do not infer active jobs from them
- [ ] Reconcile custom active-task latches against server status before blocking queue actions
- [ ] Test dynamic loading scenario
- [ ] Add Jest unit tests
- [ ] Add Playwright regression test
- [ ] Document DOM contract in controller README
- [ ] Update `controllers_js/README.md` reference section

## Anti-Patterns

### ❌ Don't

**Query DOM only in createInstance():**
```javascript
function createInstance() {
    var form = dom.qs("#form"); // May be null!
    return { form: form };
}
```

**Use inline event handlers:**
```html
<button onclick="controller.submit()">Submit</button>
```

**Make multiple XMLHttpRequest without WCHttp:**
```javascript
var xhr = new XMLHttpRequest();
xhr.open('POST', '/tasks/something');
```

**Skip bootstrap re-query:**
```javascript
controller.bootstrap = function(context) {
    // Assumes elements exist - fails for dynamic loading!
    controller.form.addEventListener(...);
};
```

### ✅ Do

**Query lazily or re-query in bootstrap:**
```javascript
controller.bootstrap = function(context) {
    if (!controller.form) {
        controller.form = dom.qs("#form");
    }
};
```

**Use delegated events:**
```javascript
dom.delegate(container, "click", "[data-action='submit']", handleSubmit);
```

**Route through WCHttp:**
```javascript
WCHttp.postJson(url_for_run("tasks/something"), payload);
```

**Always check element existence:**
```javascript
if (controller.form) {
    controller.form.reset();
}
```

## Further Reading

- [`controllers_js/README.md`](../../wepppy/weppcloud/controllers_js/README.md) - Architecture and bundling
- [`dynamic-mod-loading-patterns.md`](../dev-notes/dynamic-mod-loading-patterns.md) - Deep dive on dynamic loading
- [`ui-style-guide.md`](ui-style-guide.md) - UI patterns and templates
- [AGENTS.md](../../AGENTS.md#front-end-development) - Front-end development section

### SBS HTML error details

The [SBS control contract](contracts/sbs-control-contract.md) permits inert,
allowlisted HTML gateway-error rendering in Details only. SBS Summary remains
result HTML and hints remain job metadata; other controllers retain the shared
escaped-text error renderer.

## Single User-Defined Builder exception (2026-09-25)

SUDI-01, [Single User-Defined inputs](../schemas/single-user-defined-inputs-contract.md), defines the bounded creation-time exception to ordinary
Builder Disturbed support and adds independent mode5 landuse/soil uploads.
Checked projects exclude Disturbed/SBS and their dependent features across UI,
activation and direct execution, and disable buffer geometry and management
overrides. Unchecked/legacy behavior remains unchanged. The checkbox does not
select an input mode. Preserve the option through capability refresh and preserve
accepted sources across rebuilds/mode switches. Compatible cover/soil modifiers
retain their existing precedence on generated copies; all non-buffer OFEs receive
the selected single source. Existing authorization, response, persistence and
controller invariants remain in force. This explicit exception governs where
earlier unconditional Disturbed statements conflict; no other defaults change.
Implementation conformance is pending the SUDI-01 checkpoint and validation.

## Report pages and optional Outlet controls

Project readonly presentation on a report page must not initialize Outlet when
the Outlet form is absent. Reset Outlet mode only on pages hosting its control;
report unit preferences still initialize normally. This avoids requiring map
libraries merely to render a report (2026-10-10 observed deck.gl warning).

The map queries the outlet marker and its report together after the worker
finishes. If the first read finds no outlet, each route must briefly wait and
retry against fresh watershed state. Return available data immediately.
If the outlet is still absent, the query returns HTTP 200 with JSON `null`
(the controller displays “Outlet location unavailable.”), and the report
returns an empty fragment. This accounts for delayed visibility after a save
and for runs where the user has yet to select an outlet.

The saved Deck.gl outlet pin uses hot pink (`#FF69B4`) to stand out against
blue channels. Keep its tip anchored at the same position and its 360 m
height subject to a 32 CSS pixel minimum so it stays visible when zoomed out.
This applies on placement, reload and overlay rebuild.

## Declarative DEM v1 (conformance pending)

See the [bounded DEM contract](../schemas/declarative-dem-v1-contract.md).
Declarative DEM projects show origin and build/protection outcome with a normal
browse link to provenance. Editing, unlocking and Bootstrap are unavailable;
read-only browsing and downloads remain available.
Presentation does not replace backend mutation enforcement.

## Run map cursor

Verified locally on Forest. Deployment pending. The [map cursor](map-specification-and-behavior.md#phase-6-cursor-coordinates)
shows longitude and latitude locally and clears two seconds after leaving unless
the cursor returns. No HTTP request, elevation readout, adapter, event or replay
exception is supported for cursor sampling. This eliminates repeated requests on
pointer movement without affecting overlay interactions or outlet selection.

## Optional Forest Service basemap

The [Forest Service basemap contract](contracts/forest-service-basemap-contract.md)
governs the additive run-map/dashboard choice, retained Google Terrain default,
provider credit, and failure behavior. Implementation is locally validated;
production deployment is not claimed.

## Delineation results

The [delineation results contract](contracts/delineation-results.md) governs current-build retries for missing map files and the supplementary subcatchments report. The existing outlet behavior stays in force.

## Disturbed OSS qualification exception

The isolated [Disturbed OSS recipe](../schemas/disturbed-oss.md) governs
the optional creation-only selection and paired project artifacts. Keep
ordinary choices, jobs and stored projects unchanged. Implemented for local qualification.
