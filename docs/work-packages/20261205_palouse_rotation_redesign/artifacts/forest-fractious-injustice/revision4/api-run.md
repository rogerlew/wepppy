# Forest revision 4 API validation

On December 6, 2026, the Forest project `fractious-injustice` completed a new parent WEPP run and all 14 published Palouse Agriculture treatments on WEPP-WQ beta 5 revision 4. The site's Agriculture report returned the parent and all 14 scenarios. [Open the live report](https://forest.tail305ec9.ts.net/weppcloud/runs/fractious-injustice/palouse-agriculture/report/agriculture_scenarios).

## Inputs and execution

The operator submitted authenticated requests to the public RQ Engine for watershed delineation and abstraction, land use, soils, parent WEPP and Omni. Each stage reached a successful terminal state before the next submission. The operator requested all 14 treatments through one `run-omni` request. RQ recorded 17 completed jobs for that request, including the dispatcher, 14 scenario jobs and two finalizers. The receipt retains every job ID. [Workflow](workflow.json) · [Sanitized HTTP receipts](rq-engine-receipts.json.gz).

The rebuilt project retained the original outlet, topography, map settings and 1986–2024 weather. All 160 climate files matched their original hashes. The watershed contained 8,463 classified pixels, all annual. The parent used treatment 222 on the 144 original farm hillslopes and retained developed land use 22 on the remaining hillslope. Rebuilt delineation rasters have the same cell values, grid and no-data value. Their TIFF description tags changed. [Input comparison](input-preservation.json) · [Geometry comparison](geometry-equivalence.json).

## Native outputs and the repaired case

The parent produced 5,655 hillslope-year records, 19,914,510 daily chemistry records and 11 outlet metrics. For each of the 15 targets, the native run logs identify the revision 4 executable on all 145 hillslopes and at the watershed outlet. [Parent output counts](baseline-output-counts.json) · [Parent executable hashes](role-hashes-base.json) · [All scenario executable hashes](role-hashes-82.json).

In scenario 212, hillslope 138 completed all 39 years. Its revision 3 run had stopped on May 4, 2009. Both runs used the same weather, slope, management, chemical inputs and numerical soil records. The regenerated soil file changed only its build-date comment. The water-quality hillslope selection record advanced from pending to complete. The original failure is retained separately. [Previously failing inputs and outcome](previously-failing-case.json) · [Revision 3 execution](../revision3-api-run.md).

## Report evidence

The complete rendered report includes the parent and all 14 treatments. A separate capture of treatments 233 and 234 retains the matched reference and reduced fertilizer comparison under the same rotation. Both receipts include the requested URL, HTTP response size and digest, and the data embedded in the rendered page. [Complete report](agriculture-report.json.gz) · [233/234 report](agriculture-report-233-234.json.gz).
