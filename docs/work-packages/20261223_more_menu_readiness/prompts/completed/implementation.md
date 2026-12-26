# Prevent lost clicks in More

## Purpose and context

Users must see when More can accept a selection. The browser can open a native disclosure before the deferred Project controller loads. Readonly then changes only in the browser.

## Progress

- [x] 2026-12-23 21:35 UTC. Reproduce before the first request.
- [x] 2026-12-23 21:36 UTC. Review and commit the contract before implementation.
- [x] 2026-12-23 21:40 UTC. Implement, test and review the header behavior.
- [x] 2026-12-23 21:56 UTC. Two independent usability agents accepted the revised [14-theme comparison](../../artifacts/more-by-theme.png).
- [x] 2026-12-23 21:59 UTC. Run Theme Lab measurements across all bundled themes.
- [x] 2026-12-23 22:01 UTC. Record targeted results and the interrupted broad run. The Redis cancellation case passed separately.

## Surprises & Discoveries

The legacy report container includes the run header. The Pure report has its own header. Both call Project.getInstance on DOMContentLoaded.

The first disabled style looked actionable. Both reviewers then found faint loading text in two light themes, which raw RGB values missed. Picker initialization also reset the hidden theme to Default.

## Decision Log

2026-12-23 21:35 UTC. Use completion of Project setup as readiness so unrelated downloads cannot delay More. Follow the [contract decision](../../artifacts/20261223_contract_decision.md).

2026-12-23 21:53 UTC. Use an hourglass, visible Loading message and dashed border. Share both states with Theme Lab and verify the applied theme. Measure translucent More foregrounds over their opaque fill. Record unrelated color findings separately.

## Plan of work and concrete steps

From the repository root, inspect wepppy/weppcloud/templates/header/_run_header_fixed.htm and templates/reports/_base_report.htm under the same application. Test both initial renderings. Lock More in the templates and release it from wepppy/weppcloud/controllers_js/project.js after handlers are installed. Rebuild with python3 wepppy/weppcloud/controllers_js/build_controllers_js.py.

## Validation and acceptance

Run wctl run-npm lint, wctl run-npm test and isolated wctl run-pytest tests/weppcloud/routes/test_pure_controls_render.py before broad pytest. In a disposable Forest project, delay controller download, try mouse and keyboard before and after initialization, then verify one Readonly POST, terminal job and marker. Exercise both Pure and legacy reports with delayed initialization. Check that focus stays put and that only one More control is exposed before and after release. Keep live deployment untouched.

## Idempotence and recovery

Repeated initialization must preserve ready controls. Revert the paired templates and controller together and rebuild to undo. No migration or new service is involved.

## Outcomes & Retrospective

The shared initialization releases both report layouts and run pages. Forest reproduced the missing event and verified the readiness change. All 70 More measurements and both visual reviews passed after the color correction. The [tracker](../../tracker.md) records test results and the broad suite limitation.
