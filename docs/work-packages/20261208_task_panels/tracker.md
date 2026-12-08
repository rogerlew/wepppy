# Pure task submission panels

The contract checkpoint is `6030ed725`. The shared reset lives in `control_base.js`. The controller contract section “Clear before enqueue” documents when to use it. The operator explicitly included Climate and Landuse. The checkpoint and implementation are local.

| Submission paths assessed | Shared behavior and evidence |
| --- | --- |
| WEPP/SWAT, Soils, Landuse build and mapping, Climate build and upload, subcatchments, Roads, PATH, RUSLE and OpenET | Existing panel-reset calls now use the shared feedback reset. Climate and Landuse invalidate earlier report requests. Controller tests cover submission and restoration. |
| Outlet, channels, Ash, Debris Flow, DSS Export, Features Export, Geneva, Omni scenarios and contrasts, RAP, RHEM, Treatments, rangeland and AgFields | Explicit dispatch calls clear only feedback. Form-scoped markers identify multi-part result bodies. A Chromium click on the rendered Debris Flow form cleared both bodies while its intercepted job submission was pending. |
| Post-fire debris flow | Submission uses the existing base reset. State rendering leaves result details empty during processing. The last report link and accepted input map table remain usable. |
| Bootstrap, polling, synchronous SBS uploads and settings writes | Inspection distinguished restoration and non-job requests from queue dispatch. The job-ID setter does not initiate feedback clearing. |

The JavaScript suite passed 1,135 Jest tests and 9 Node tests. Lint passed. All 316 rendered-template tests passed, including checks for all custom Summary layouts. Full pytest stopped on the PRISM temperature-ordering test because the installed native function rejects the `raw_tdmean_c` argument. The same test failed independently on the pre-change source tree.
