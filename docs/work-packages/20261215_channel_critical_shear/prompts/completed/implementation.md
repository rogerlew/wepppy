# Compare variable channel critical shear in WEPPcloud

Maintain this ExecPlan under docs/prompt_templates/codex_exec_plans.md.

## Purpose / Big Picture

Let users open a calculator from Channel Parameters and compare three curves in their browser while the project stays open. The calculator reproduces the existing workbook and lets users download the results.

## Progress

- [x] 2026-12-15 16:51 UTC — Compare the workbook and WEPP-Forest source and draft the specification.
- [x] 2026-12-15 16:53 UTC — Both reviews passed and the checkpoint is ready.
- [x] 2026-12-15 17:01 UTC — Observed missing link, implemented and wired the utility.
- [x] 2026-12-15 17:05 UTC — Verified downloads and presentation and recorded both reviews.

## Surprises & Discoveries

The Storm Event Analyzer draws directly on Canvas 2D. Its chart assumes storm data and a linear time axis. Use the same drawing approach for logarithmic slope. The existing standalone tools use two editor panes.

## Decision Log

On 2026-12-15 the operator approved a browser-only Utilities page and retained spreadsheet. Keep the existing layout as the default and override its content for the calculator. This preserves navigation without requiring a run.

## Outcomes & Retrospective

Both links work locally. Workbook and CSV readback passed. Scoped checks passed. See the tracker for the repository-wide result.

## Context and Orientation

The registry in wepppy/weppcloud/routes/utilities.py supplies the menu and selects a template by slug. The template wepppy/weppcloud/templates/utilities/layout.htm loads a JavaScript module with the same name. Slope is vertical drop divided by horizontal distance. The workbook in wepppy/wepp/soils/resources/ChannelCriticalShear_Vs_ChannelSlope.xlsx gives the 21 sample slopes and examples.

## Plan of Work

First review and commit docs/ui-docs/contracts/interfaces-utilities.md and ADR-0178 with the checkpoint. Next write failing tests and register channel-critical-shear, extend the utility layout and add static/js/utilities/channel-critical-shear.js under wepppy/weppcloud. Use one calculation for plot, table and export. Replace the link in templates/controls/wepp_pure_advanced_options/channels.htm. Finally exercise the page and downloaded files and record the results in artifacts.

## Concrete Steps

From the task checkout run wctl run-pytest --profile python -- tests/weppcloud/test_public_utilities.py tests/weppcloud/routes/test_pure_controls_render.py and wctl run-npm lint and wctl run-npm test. Run wctl run-pytest --preflight-only -- tests before wctl run-pytest tests --maxfail=1. Use the candidate Flask application and Chromium to open /weppcloud/utilities/channel-critical-shear/ at desktop and phone widths. Record any unavailable runtime prerequisites.

## Validation and Acceptance

At slope 0.01 the examples must give 52.5, 45.0 and 28.0 N/m². Change an exponent, clear it and reset. Observe updated curves, blocked invalid export and restored examples. Read the download back and check all 21 rows. Exercise public navigation and project link and retain screenshots in the package.

## Idempotence and Recovery

Reload or reset to restore examples. Remove the registration and restore the previous prompt by reverting the implementation if validation fails. No migration or project cleanup is necessary.

## Artifacts and Notes

See the tracker and artifacts/20261215_contract_decision.md in this package. Record local and deployed status separately.

## Interfaces and Dependencies

Use the existing utilities.page endpoint, browser numeric inputs, Canvas 2D and Blob downloads. Use the fixed workbook copy under static/resources. Editing needs no server call.

Initial revision 2026-12-15 established the scope and evidence before implementation.

Revision 2026-12-15 recorded the implementation milestone following checkpoint 30744b3cb.

Final revision 2026-12-15 17:05 UTC closed local implementation after validation. See the tracker for receipts and limits.
