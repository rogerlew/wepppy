# Remove remote elevation dependencies

## Purpose and context

Complete the operator’s permanent removal of two web paths while keeping cursor coordinates, station selection and generated digital elevation models (DEMs) usable. Work on perf/retire-elevation-proxies. See the package contract decision for authority.

## Progress

- [x] 2026-12-23 05:06 UTC. Identify both paths and non-HTTP consumers.
- [x] 2026-12-23 05:08 UTC. Approved contract checkpoint committed before code.
- [x] 2026-12-23 05:17 UTC. Cursor regression reproduced. Removed clients, service, legacy module and transport. Verified frontend, focused Python and configuration.
- [x] 2026-12-23 06:08 UTC. Completed the broad sample in parts. Three Redis cancellation cases timed out across those runs.
- [x] 2026-12-23 06:10 UTC. All three passed in isolation. Completed review and validation records.

## Surprises & Discoveries

Declarative finalization imports the map server’s path locator. Simply deleting it would break completed builds. A dormant Flask module also remained outside active routes. Production Compose recreation can leave removed containers running.

## Decision Log

2026-12-23 UTC. Use the existing missing-height scoring and local-only cursor. The operator excluded optional restoration. Keep the declarative TIFF digest, path and competing VRT checks.

## Plan of work

At repository root update ranking tests and wepppy/climates/cligen/cligen.py plus the NoDb climate station service to remove network elevation and accept only current terrain cache hits. In wepppy/declarative/adapter.py verify canonical output directly. In wepppy/weppcloud/controllers_js/map_gl.js retain only coordinate updates on hover. Delete service, client, exports and special cases across Compose, Caddy, templates and playback. Update active guidance and validate generated JS. Preserve unrelated data and existing authorization.

## Validation and recovery

Run wctl run-npm lint and test, wctl run-pytest for the affected climate, declarative, recorder and web suites, and the broad sample. Check projected raster readback, preserved selection and generated CLI, cursor events without requests, merged service lists, proxy syntax and stale names. Use isolated Forest worktree and disposable data for repeats. Record gaps and review results. No deployment. Fix failures in source with review.

## Outcomes & Retrospective

Completed on Forest. See the [tracker](../../tracker.md) for receipts and limits. Both request paths were deleted. Coordinate updates issued no requests in Chromium. Station selection and canonical raster checks passed. No opt-in. An authorized rollout must verify the absence of orphan containers and serve current assets. No deployment performed.
