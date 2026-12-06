# Implement Multiple Scaling Reference Location


## Purpose and context


Allow modelers uploading a station record to choose its location as the PRISM reference. The default uses the watershed centroid. Follow docs/prompt_templates/codex_exec_plans.md and the repository contract-first standard. The package decision draft defines the proposed field, scope, defaults and failure behavior.


## Progress


- [x] 2026-12-04 UTC. Drafted scope, help and decision record and ran the initial daily probe.
- [x] Complete canonical checkpoint.
- [x] Validate monthly acquisition, writer behavior and diagnostic policy.
- [x] Wire and exercise the complete upload and report workflow.


## Surprises & Discoveries


The existing get_monthlies helper can retry against a clamped pixel. The upload coordinate may be outside the map tiles. The daily Rust writer floors precipitation normals and the Python breakpoint path divides directly. The package probe produced merged year and depth fields with both a dry centroid and a dry station. The SNOTEL validation script demonstrates two-point acquisition, but converts Celsius normals to Fahrenheit before applying offsets to a Celsius daily record.


The observed-station comparison in build_snotelf2.py uses gridMET as the numeric source and SNOTEL as the destination. WEPPpy passes Celsius normals directly for uploaded records. The standalone upload path does not invoke the build router’s separate scalar adjustment.

## Decision Log


2026-12-04 UTC. Use the two labels requested by the operator. Keep WEPPpy responsible for source selection and both sets of monthly normals. A kernel mode flag would introduce two numeric interfaces for the same equations. Use the uploaded user-defined Multiple path as the initial applicability boundary.


## Milestones and validation


First promote the decision draft to the canonical contracts. Enumerate new, legacy missing, empty, malformed, populated, previously failed and re-upload states against both choices, omitted or invalid values, and ineligible modes. Specify the multipart request, precedence, persisted state, errors, warning destination and restoration after failure. Check actual upload queue handoff before selecting persistence timing. Obtain two independent checkpoint reviews, disposition findings and retain the checkpoint commit in tracker.md.


Next exercise WEPPpy sampling with a small georeferenced twelve-band fixture containing distinct centroid, station and target values. Include equal points, interior, outside watershed but covered, outside dataset, reversed coordinates, missing month and nodata. Compare with the existing valid centroid baseline. Use the same product, units and resampling for an exterior station and verify the sampled cell independently. Test month transitions, positive and zero targets, dry denominators, wet and dry days, temperatures around freezing, independent offsets, dewpoint and breakpoint cumulative depths/timing. Compare expected daily rows, monthly totals, ratio and offset extrema, rounding loss, peak event depths and repair counts. Challenge routine gradients as negative controls. Use the initial probe for direct reproduction and extend through ClimateFile and the input consumed by WEPP. Record diagnostic sensitivity and false alarms. Escalate a writer change only for a reproduced defect with a readback regression. Adopt thresholds only with evidence and an ADR.


Then implement the approved contract using wepppy/weppcloud/templates/controls/climate_pure.htm, controllers_js/climate.js, the existing rq-engine upload handler, NoDb Climate.set_user_defined_cli and climate_build_helpers.py. Test controller serialization before wiring it. Stage and validate revised files and retry a failed upload against a previously successful run. Trace separate scalar settings and preserve established upload behavior. Render the adjacent help with the existing section-aware helper. Update the guide's availability wording on delivery.


From repository root run wctl run-pytest tests/microservices/test_rq_engine_upload_climate_routes.py tests/weppcloud/routes/test_pure_controls_render.py, the added NoDb/CLI tests, wctl run-npm lint, wctl run-npm test and wctl run-pytest tests --maxfail=1. In a representative project submit each choice, reopen the form, inspect the linked help section, compare staged and published hillslope files to independently computed values, and read the actual WEPP climate input, fresh execution output and visible report. Record the observed source location, month and hill for every warning. Record residual scientific uncertainty separately from file correctness.


## Outcomes & Retrospective


The contract checkpoint at `186221e54` preceded the runtime implementation at `80673c94d`. The Colorado upload, re-upload, failure recovery, report and WEPP readback passed. See the [correctness review](../../artifacts/20261204_correctness_review.md) for the scoped scientific conclusion and validation gates.
