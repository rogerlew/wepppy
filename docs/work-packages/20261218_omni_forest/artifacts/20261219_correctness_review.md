# Omni Forest correctness and user experience review

## Metadata

Independent correctness reviewer, 2026-12-19 06:18 UTC. Rechecked COR-01 through COR-03 at 06:26 UTC. Reviewed the working changes to the runner, NoDb, Omni, RQ and HTTP routes on task/omni-forest-support over cb08513af, including untracked omni_forest.py. Scope follows the [Omni execution contract](../../../schemas/forest-native-contract.md#omni-scenarios-and-contrasts), [baseline eligibility](../../../schemas/omni-baseline-contract.md), [SBS freshness](../../../schemas/omni-sbs-freshness-contract.md), WRT-02 in [WEPP run inputs](../../../schemas/wepp-run-input-contract.md), [checkpoint](20261219_contract_decision.md) and [security review](20261219_security_review.md). This is a refactor. Incident repair and historical data migration are outside this review.

## User outcome

A modeler runs a treatment once, then compares selected hills with the baseline through existing Omni reports. A contrast routes the selected passes directly. Changed or failed inputs must be visible as requiring a rerun. Opening the report must preserve usable historical results. Neither a successful coordinator nor a loss file alone establishes child success.

## Valid-state matrix

| Stored state | Required result | Evidence |
| --- | --- | --- |
| No selection or all skipped | No model work. Preserve historical data. | Empty coordinator exits in omni_rq.py. Empty report returns without deleting the prior aggregate. |
| Completed native parent, treatment and selection | Report correct source assignment and reuse unchanged work. | Isolated worker and artifact checks below. |
| Superseded baseline or incomplete child | Reject admission before replacing a contrast and omit stale metrics. | COR-01. |
| Legacy results after an executable switch | Keep historical reads available. | COR-02. |
| Malformed, redirected or unrelated source | Bounded rejection before writes outside the child. | Sidecar parser and derived HBP paths reviewed. See SEC-01. |

## User-reachable error policy

| Request or event | Expected response | Review |
| --- | --- | --- |
| Plot text or pollutant objective | Actionable validation before run or dry-run mutation | Normalized aliases and plot text covered by the route helper regression. |
| Replacement while a tracked contrast runs | Conflict before changing sidecars | Both route guards inspected. Concurrent service exercise pending. |
| Incomplete source or failed model | Failed child, unchanged sources, no current comparison until retry | Receipt invalidation tested. See COR-01. |
| Optional outlet timing | Preserve request and accept a valid dry run without a timing table | Wet output verified. Dry case remains to test. |

## Generated artifact evidence chain

I inspected the disposable om-forest-121 run in the isolated omniforest121-weppcloud-1 container. Readback used streamed copies, JSON and TOML parsing and PyArrow on the produced Parquet. File content comparisons below are one-time review evidence. They add no work to the runtime path.

| Stage | Direct evidence | Result |
| --- | --- | --- |
| Intent | The harness selected Agriculture treatment 82 and supplied contrast 1, TOPAZ 21, with outlet timing. The harness wrote the sidecar directly. | Direct and queued execution exercised. Browser selection pending. |
| Reloaded state | omni.nodb recorded the selected scenario, name None,21__to__agriculture_82, sidecar digest, source identities and timing flag. The source generation records both mapped hills 1, 2, 3 to 21, 22, 23. | Pass |
| Intermediate | Child p1.run.toml selected local climate, slope, soil, management and p1.wq. H1 and p1.man changed. H2 and H3, all slopes and all climates matched the baseline bytes. The merged landuse table contained keys 82, 222, 81 at TOPAZ 21, 22, 23. | Pass |
| Consumed input | Contrast wepp/runs/pw0.run.toml declared six years and referenced the Agriculture H1 and parent H2 and H3. The pre-change attempt in /tmp/of121/before3 failed on the missing child p1.cli. | Pass |
| Execution | /tmp/of121/scjob.log recorded scenario leaf facbd005-6bc5-4fef-9179-b9d58077c9db. /tmp/of121/cjob.log recorded contrast leaf 8ba6bab7-67b7-415d-9393-8d90f1edd46b. Each had a 43,200 second allowance. Repeat coordinator 03feb225-8cac-45ef-9991-aec5215f25c7 emitted no leaves. Event output had 2,192 rows, timing 2,190 and annual hill loss 18. | Pass |
| Report | Water discharge fell from 65,455.813573 to 63,453.443182 m³/yr. Hillslope soil loss rose from 0.077899 to 0.120638 tonne/yr. Source and routed losses matched the direct comparison. Scenario outlet, hill and channel summaries had 22, 6 and 2 rows. The contrast report contained 11 rows. | Data verified. Real page and download pending. |

Only H1 changed in this treatment, so its routed values equal the complete treatment. The [separate CLI probe](routing-probe.md) distinguishes mixed routing from either full source. The first live Forest replay in /tmp/of121/forest.log failed during soil preparation because the loaded extension lacked the required Palouse conductivity API. The subsequent disposable Forest worker run recorded in /tmp/of121/live3.log loaded the pinned extension 6c12fb06…f023. On wrs-omnif08d9cf3d1, scenario leaf 2e616fa3-2795-4c15-9144-eda2496a28d5 and contrast leaf ac5876bc-d320-4b65-bf42-a46c127eddaa finished. The report reproduced the discharge and loss values above. Repeated coordinator ef8393e3-0312-47b7-8f91-9e394e48fa45 dispatched no leaves. This worker evidence exercises one disposable project and its private queue.

The focused worktree run in /tmp/of121/test2 recorded 394 passed, 2 skipped and 7 warnings. Receipt 57cfb1f4b5b44adcb374476f3e325f3d included the Omni, RQ, route, report, runner and readiness suites. This recheck used the existing logs, test definitions and updated code.

## Findings and dispositions

| ID | Severity | Original risk and disposition | Status |
| --- | --- | --- | --- |
| COR-01 | High | An old treatment could be compared with a new baseline, or a loss file accepted after failed scenario admission. omni_forest.binding now calls current_child before routing and again at completion. scenario_current compares the baseline, dependency and child receipts. visible_scenario gates native metrics and lists. tests/nodb/mods/test_omni_forest.py exercises absent receipts, valid state and baseline replacement with loss retained. See SEC-02. | Resolved |
| COR-02 | High | Switching executables could hide legacy results, unlink a prior aggregate on GET or accept failed native work. contrasts_report in omni_artifact_export_service.py now calls native_contrast on each producing directory, checks native completion and returns on empty results without deleting the aggregate. Reviewed both branches by inspection. The browser switch case was not run. | Resolved |
| COR-03 | Medium | Cumulative aliases and lowercase phosphorus objectives could reach persistence. omni_routes.py now normalizes mode and objective in the shared run and dry-run guard before mutation. tests/microservices/test_rq_engine_omni_routes.py covers the objective alias with lowercase pollutant and the explicit plot request. | Resolved |

## Review checks and artifact observability

The native path uses recorded identities for selected passes, avoids rebuilding hills and omits a return-period wait on routed-only results. The selected-pass test fails on an unchanged-file rehash and rejects wrong order, incomplete coverage and changed content. The three dispositions require no daily pass readback or full-generation scan.

The artifact inventory includes child controls, source passes, merged landuse and soils, scenario and contrast receipts, job failure state and routed tables. Authorized browser, download, archive/restore and complete production rollout claims remain outside this recheck. No visibility exception is requested.

## Verdict

**Pass for the three reviewed corrections.** Zero unresolved high, medium or low findings in this review. The evidence supports the exercised isolated workflow and a disposable live Forest worker replay. Independent correctness sign-off on these findings was recorded on 2026-12-19 at 06:26 UTC. Security review and release decisions remain separate. No deployment or live project repair is implied.
