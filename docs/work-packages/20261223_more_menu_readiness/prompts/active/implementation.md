# Prevent lost clicks in More

## Purpose and context

Users must see when More can accept a selection. The browser can open a native disclosure before the deferred Project controller loads. Readonly then changes only in the browser.

## Progress

- [x] 2026-12-23 21:35 UTC. Reproduce before the first request.
- [ ] Review and commit the contract before implementation.
- [ ] Implement, test and review the header behavior.

## Surprises & Discoveries

The legacy report container includes the run header. The Pure report has its own header. Both call Project.getInstance on DOMContentLoaded.

## Decision Log

2026-12-23 21:35 UTC. Use completion of Project setup as readiness so unrelated downloads cannot delay More. Follow the [contract decision](../../artifacts/20261223_contract_decision.md).

## Plan of work and concrete steps

From the repository root, inspect wepppy/weppcloud/templates/header/_run_header_fixed.htm and templates/reports/_base_report.htm under the same application. Test both initial renderings. Lock More in the templates and release it from wepppy/weppcloud/controllers_js/project.js after handlers are installed. Rebuild with python3 wepppy/weppcloud/controllers_js/build_controllers_js.py.

## Validation and acceptance

Run wctl run-npm lint, wctl run-npm test and isolated wctl run-pytest tests/weppcloud/routes/test_pure_controls_render.py before broad pytest. In a disposable Forest project, delay controller download, try mouse and keyboard before and after initialization, then verify one Readonly POST, terminal job and marker. Exercise both Pure and legacy reports with delayed initialization. Check that focus stays put and that only one More control is exposed before and after release. Keep live deployment untouched.

## Idempotence and recovery

Repeated initialization must preserve ready controls. Revert the paired templates and controller together and rebuild to undo. No migration or new service is involved.

## Outcomes & Retrospective

Pending. The initial revision records the reproduced failure and acceptance conditions before editing code.
