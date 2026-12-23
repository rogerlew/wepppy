# Reuse ranked station lists within a project tab

## Purpose and context

A person switching from Distance to Multi-factor ranking and back should wait for each list once. In wepppy/weppcloud/controllers_js/climate.js, refreshStationSelection gets HTML options via WCHttp, the shared browser request helper. A station mode POST records the chosen method. The GET can initialize the station. The server marks the saved station selected.

## Progress

- [x] 2026-12-23 01:41 UTC. Traced ranking, selection, browser events and server behavior.
- [x] 2026-12-23 01:43 UTC. Review and commit the station contract before changing implementation.
- [x] 2026-12-23 01:49 UTC. Exercise both methods, invalidation and request races on Forest. Record results and update the tuning guide.

## Surprises & Discoveries

The server returns the saved choice even outside the shortlist. Replaying a list after a station edit would risk displaying a stale choice.

## Decision Log

2026-12-23 UTC. Use the current Climate controller lifetime. Persistent reuse would require separate evidence about external climate data and elevation availability. Keep the same server requests for all mutations. No shared helper changes or new dependencies.

## Plan of work and acceptance

First record two independent contract reviews and commit the accepted domain amendment. Then add failing Jest cases in wepppy/weppcloud/controllers_js/__tests__/climate.test.js. Implement bounded reuse and invalidation in the controller. From the checkout root run wctl run-npm lint, wctl run-npm test, python3 wepppy/weppcloud/controllers_js/build_controllers_js.py and wctl run-pytest tests/weppcloud/routes/test_climate_bp.py tests/weppcloud/routes/test_pure_controls_render.py. In Chromium use the generated bundle and rendered form to verify one list GET per method, a POST per method edit, current selection and fresh reads after changes. A page reload empties the cache. Revert the controller change and rebuild to recover. No data migration.

## Outcomes & Retrospective

Regression tests and Chromium confirmed one GET per eligible method across eight switches, with all eight writes preserved. The tracker records test counts. The cache is confined to the open page. Production deployment and measurement are separate.
