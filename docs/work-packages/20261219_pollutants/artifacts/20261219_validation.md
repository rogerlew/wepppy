# Local acceptance of the WEPPcloud pollutants integration

19 December 2026 UTC · [POL-01](../../../schemas/wepp-pollutants-contract.md) · [User guide](../../../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-pollutants.md)

[Rendered Advanced Options](advanced-options.png) · [Outlet report](outlet-report.png)

The screenshots use the application templates and local browser fixtures. The panel shows the overlapping phosphorus examples. The report shows a different two-hill run with the three-year climate from `tests/wepp_runner/fixtures/hillslope_smoke/runs/p1.cli` and a zoom into the first 46 days. The graph displays nitrate as nitrogen. The table retains the whole period, with 4.44441 kg delivered and an annual average of 1.48147 kg. The surrounding application shell and authentication were supplied by the test harness.

## Scope and result

Implemented and locally validated on `feature/wepp-pollutants`. The standalone contract checkpoint `5f78e070233368220cd26e14c178b8a491a20f16` precedes all implementation commits. WEPPpy started at `654815500`. The tests used the installed Forest 261219 pair built from `e4f806c7d790bd99fc71e43e85ade665824242ae`. The local changes do not replace either executable.

| Boundary | Revisions | Direct evidence |
| --- | --- | --- |
| Settings and preparation | `4749a777c`, `f67fe96ac` | [Compiled form, action matrix and real NoDb readback](20261219_qa_review.md#browser-to-project-settings). The enabled list and the hydrology flag are bound to the job. |
| Bootstrap and native runner | `e2d677b8f`, `7f694b7ae`, `f67fe96ac` | Real Git push permits concentration edits and rejects protected controls. A fresh worker reruns a two-hill project from prepared files. Dirty edits, changed references, stale confirmations and changed inputs fail before overwrite. |
| Routing and output identity | `f67fe96ac` | [Correctness review](20261219_correctness_review.md). Each of the three Parquets in a mixed-source contrast matches a fresh run of the selected hills. A reroute gets a new result identity even if hydrology is identical. |
| Report and maps | `a53ff7609`, `132ac09c3`, `a28942058` | [Browser and numerical QA](20261219_qa_review.md). Verified daily zoom, dry gaps, annual measures, signed change and display at narrow widths. [Security review](20261219_security_review.md) covers parent and child invalidation. |
| Catalog | `78942c645`, `d2ba3473d` | Read back all three scoped paths on the parent, scenario and contrast. A failed reroute removes the two retired routing entries. Disabling pollutants or switching to legacy removes the remaining entries. |
| User help | `07652a680` | Workflows and Modules navigation, control link, user-role search entry and cross-links. Regenerated the index with vendor sync disabled and retained generated updates for the five affected documents only. |

## Physical checks

The [replay](evidence.md) used 19 independent examples over 2000 and 2001. There were 13,889 daily outlet rows, 38 annual channel rows and no daily hill or channel product. TP delivered 3.8013433712384295 kg at the outlet, including 0.01858080316012223 kg in water. Nitrate as N delivered 4.337618296281683 kg. The original TP and nitrate rows stayed identical when the other 17 tracers were added.

The native two-hill workflow doubles all four coefficients on the second hill only. The second hill exports twice the mass of the first. A separate three-gauge case has channel IDs 4, 5 and 6. Only reach 6 supplies the 365 outlet rows.

For the WEPP-WQ coexistence check, the two-hill Grand Lake fixture used Forest's `diagnostics/hillslopes/tile/multi` chemistry inputs on hill 1, the zero-event `quiet` schedule and a fixture crop mapping of both Tahoe covers to test crop 1. This exercises the native files and model separation. It makes no claim about agronomic calibration. All 365 daily chemistry records were identical with and without the tracer. The enabled run also had 365 outlet rows.

## Reproduction

Run [the browser and solver exercise](evidence.md#repeat-the-exercise) with the pinned source. The isolated Python profile used a test-only Compose override for an existing image containing Comrak and a disposable Redis socket for the RQ harness. No live job queue or external callback was used. From the checkout root run the following suites.

    wctl run-pytest --checkout "$PWD" --profile python -- \
        tests/microservices/test_wepp_admission_persistence.py \
        tests/microservices/test_rq_engine_wepp_routes.py \
        tests/nodb/test_wepp_binary_policy.py \
        tests/nodb/mods/test_omni_forest.py \
        tests/wepp_runner/test_forest_runner.py \
        tests/microservices/test_wepp_advanced_options_contract.py \
        tests/nodb/test_pollutant_workflow.py \
        tests/nodb/test_pollutant_panel.py \
        tests/nodb/test_wepp_input_parser.py \
        tests/nodb/test_wepp_prep_service.py \
        tests/nodb/test_wepp_run_payload_grouped_updates.py \
        tests/wepp_runner/test_binary_capabilities.py \
        tests/weppcloud/bootstrap/test_pre_receive.py \
        tests/rq/test_bootstrap_autocommit_rq.py \
        tests/rq/test_wepp_rq_pipeline.py \
        tests/rq/test_wepp_rq_stage_helpers.py \
        tests/rq/test_archive_forest_receipts.py \
        tests/weppcloud/routes/test_pollutant_reports.py \
        tests/weppcloud/routes/test_wepp_bp.py \
        tests/weppcloud/routes/test_gl_dashboard_route.py \
        tests/weppcloud/routes/test_pure_controls_render.py \
        tests/weppcloud/routes/test_usersum_bp.py \
        tests/weppcloud/test_usersum_template_wiring.py \
        tests/nodb/test_wepp_clean.py \
        tests/rq/test_wepp_rq_stage_post.py -q
    wctl --project-dir "$PWD" run-npm lint
    wctl --project-dir "$PWD" run-npm test -- --runInBand

The isolated Python profile passed all 1,108 tests with 27 warnings on `d2ba3473dcd4af685b53fd9931ee3d6897af2f64`. Receipt `ba0eff2c1d984103877a641acfca96fd` recorded no source changes. Earlier runs with concurrent changes served as development checks only.

A separate run of the two Usersum suites passed 109 tests with five warnings. Receipt `fc2bbaf825e14b48adaef64b383fe0c2` includes the additional control-to-guide, public navigation and user search regression. These tests overlap the integration run. Both profiles emitted existing dependency warnings, including a NumPy extension size warning during imports.

All 133 Jest suites passed with 1,166 tests, followed by nine passing Node tests. ESLint passed. The main control used the Pure template and the built controller in Chromium. The left edge of the checkbox aligned with the heading at six viewport widths and 13 themes were exercised. The separate report and map checks used real solver data with fixture services and geometry.

The candidate passed the endpoint inventory, route checklist, test stub check and `stubtest wepppy.nodb.core.wepp`. The RQ generator refreshed 156 existing edges. Only source positions changed. The broad exception check uses six refreshed line references to the same handlers. No new exception policy was added. Usersum link lint reported zero warnings. Markdown lint covered 34 files with no errors or warnings. The spelling preview suggested changes only in unrelated existing text.

Code quality observability reported existing large files for WEPP, the run page and the dashboard. The WEPP controller grew by 53 source lines and its highest complexity stayed at 93. The separate pollutant editor scored 23. Keep the field validation, query functions and dashboard logic in their own modules. Radon was unavailable in the host check. The metrics are advisory.

## Limits

Authentication, surrounding services and some project construction used isolated fixtures. The tests exercised synchronous catalog publication. A deployment check should exercise a signed-in editor, read-only access, Bootstrap checkout, asynchronous indexing and download through the deployed application, worker and proxy. The subsequent [Forest deployment check](20261219_forest.md) records the live editor, queue, catalog, report, dashboard and download results separately.

A committed formatting-only change to a prepared pollutant file can prompt for replacement because the guard compares Git blobs. The prompt is conservative. When a historical checkout differs from main, the displayed labels come from the executed files. The local main preparation record cannot establish their example provenance.
