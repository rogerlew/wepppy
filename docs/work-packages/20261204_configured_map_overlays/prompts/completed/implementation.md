# Implement configured project map overlays

## Purpose and context

On a new Palouse project a user can turn on the CAF 2017 layer while drawing a watershed or inspecting model outputs. A second configured source must work without adding controller branches. The [contract](../../../../ui-docs/contracts/configured-map-overlays.md) defines all serialized fields and visible states. Work from the repository root on a task branch.

## Progress

- [x] Specify the design and identify integration points.
- [x] Disposition two independent contract reviews and the security review. Verify the documented preset through canonical serialization and named-preset resolution.
- [x] Ratify the checkpoint and record its ancestor commit before production edits.
- [x] Implement and verify project creation and both page contexts.
- [x] Implement both map adapters and the Palouse config.
- [x] Verify real pages, close review findings, update documentation and close package.

## Architecture and milestones

1. **Resolve at creation.** Inspect effective project config materialization and Ron initialization in `wepppy/nodb/base.py` and `wepppy/nodb/core/ron.py`. Implement one resolver over the trusted, merged preset/default values. Invoke it in or alongside `wepppy/nodb/project_config_snapshot.py::resolve_preset_snapshot`. Carry the same resolved list through the durable and writer-off branches of `wepppy/microservices/rq_engine/project_routes.py` into Ron (including the branch which discards the candidate). Support normal direct Ron creation from a trusted preset using the same resolver, and expose a read-only accessor. Keep ordinary legacy creation functional when no overlay is selected. Verify section ownership in user overrides, DEFAULT inheritance and embedded config-token forms on every ingress. Honor Builder's existing validation and empty overlay state. Verify fork/restore reads the stored snapshot. Preflight invalid definitions before the creation workflow publishes the run. Map overlay errors to HTTP 400 before idempotency reservation/allocation. Test the actual create route in writer-on/off modes, no residual directory or reservation for rejection, and the existing cleanup/retry path if later persistence fails. Round-trip a real Ron through disk and an uncached load. Change the source fixture after creation and verify the old snapshot and a newly created project's different snapshot. Verify absent, empty, single, multiple, duplicate, missing and malformed definitions.
2. **Emit the same array.** Extend `wepppy/weppcloud/routes/run_0/templates/run_page_bootstrap.js.j2` and `routes/gl_dashboard.py` with `templates/gl_dashboard.htm` under `wepppy/weppcloud/`. Preserve existing authorization and map settings. Dashboard discovery and map extent availability are independent of the snapshot. Test rendered JSON at each actual entry point before controller work.
3. **Render public tiles once.** Share a small pure deck.gl TileLayer/BitmapLayer builder between the classic run controller and dashboard ES modules through a common static browser script loaded before both entry points. Inject the deck API and error callback, use a namespaced layer ID, cancelable CORS fetch with the options from `static/js/forest-service-basemap.js` (omit credentials, reject redirects, suppress referrer), decoded bitmaps and per-layer opacity. Reuse the current tile rendering pattern in `controllers_js/map_gl.js`. Keep selection and DOM ownership in each surface. Construct enabled layers in config order on every stack rebuild. Ignore stale callbacks by layer activation so disable/re-enable cannot reattach an old error. Handle coverage responses before image decoding.
4. **Adapt both maps.** On the run page, insert a reference-layer slice in `map_gl.js::applyLayers` and add ID-keyed checkbox and legend rows to the map controls. The existing name-keyed overlay registry cannot own reference identity. On the dashboard, initialize page-local ID-keyed visibility once from bootstrap, insert the slice in `static/js/gl-dashboard/map/layers.js::buildLayerStack`, and extend sidebar rendering and `layers/legends.js`. Keep references outside result radio/exclusivity logic and raster discovery. Test redraw, result changes and individual errors. Account for sidebar and legend rebuilds in `layers/renderer.js` and `layers/legends.js`. Drive the empty-legend message from result and reference visibility together. Preserve the stale Roads scene suppression in `static/js/gl-dashboard.js` and the existing batch UI. Verify repeated run bootstrap, reference-only and mixed legends, a colliding legacy result label and duplicate reference label rejection. Add only the CAF definition to the production preset. Update config author and map user documentation.
5. **Qualify the delivered pages.** Rebuild the served controller bundle with `python wepppy/weppcloud/controllers_js/build_controllers_js.py`. Run scoped pytest and JS tests, then `wctl run-pytest tests --maxfail=1`, `wctl run-npm lint` and `wctl run-npm test`. Use Playwright on both actual routes with deterministic visibly different tiles, and separately check the live CAF tiles near Pullman. Record only overlay-specific config, Ron and context extracts, selected IDs, sanitized request metadata and cropped screenshots from disposable projects. Use asymmetric x/y coordinates, native/overzoom, transparent PNG, 204/404 empty coverage, 5xx, cancellation and delayed failure after reactivation. Verify zero disabled requests, absence of credentials and referrer, and no request to a redirect destination. Confirm the deployed-equivalent browser policy allows the approved origin. Validate empty state, failure isolation and existing map interactions. Keep live provider availability separate from deterministic regression results.

## Decision log

2026-12-05 00:49 UTC — Use a creation-time snapshot and an ordered list to match project-specific configuration and deterministic compositing. Keep only tile sources and categorical legends in the initial implementation.

## Surprises & discoveries

Run overlays are sorted and registered by name. The dashboard independently rebuilds a result-oriented stack. Directly inserting references into either results registry risks collisions or changes to draw order.

## Validation and recovery

Use a disposable new project per creation case. Re-running the checks reads a fresh snapshot and exercises the actual served bundle. If one surface diverges, compare its bootstrap against the reloaded Ron before debugging its layer stack. Disable the selection in future presets to withdraw a source for new projects. A code rollback must tolerate saved projects carrying additive overlay metadata. No migration is planned.

## Outcomes & retrospective

Forest serves the implementation. Verified delivery from the saved Ron record through both page contexts to visible map pixels on two disposable projects. The repository-wide Python run stopped in climate upload validation. The qualification record contains the baseline comparison. See the [qualification record](../../artifacts/implementation_validation.md).
