# Map annual hillslope nutrient flux and compare Omni treatments

A project reader can open GL Dashboard, select a nutrient pathway, inspect a hillslope and compare treatments for the same hillslopes and year. This is the implementation plan for the WEPP-WQ dashboard package.

## Progress

- [x] 2026-12-03 UTC. Inspect retained daily artifacts and existing dashboard graph and scenario conventions. Draft contract and record operator direction on project reads.
- [x] 2026-12-03 UTC. Operator approved the measure set and comparison. The contract decision records both independent contract review dispositions. Two further agents reviewed implementation readiness. See the [package review disposition](../../artifacts/20261203_package_review.md).
- [x] 2026-12-03 UTC. Implemented read-only QE summaries. Replayed the six approved measures, unequal/equal areas and incomplete data through the dashboard payload.
- [x] 2026-12-03 UTC. Wired spatial controls, signed map differences, matched Omni boxplots and keyboard inspection.
- [x] 2026-12-03 UTC. Verified public and team read paths, native annual values, map differences, keyboard inspection and graph statistics. See the [validation tracker](../../tracker.md).

## Surprises & Discoveries

The retained mixed parent has no result for hillslope 1. Both wheat–lentil children do. Query Engine scenario catalogs may overlay base paths. Require a scenario's own published dataset before using its chemistry values.

## Decision Log

2026-12-03 UTC. The operator selected a measure list and ordinary project visibility. Reuse the dashboard's current access and optional-layer detection. The approved six nutrient pathways cover surface and below-profile movement with one annual flux convention.

## Outcomes & Retrospective

The approved specification defines the implementation scope. Numeric readbacks establish reference values. The candidate dashboard rendered 144 matched base and Agriculture 201 hillslopes against the live fractious-injustice Query Engine. The [correctness review](../../artifacts/20261203_correctness_review.md) records the direct-child checks, retained fixture replay and keyboard selection race fix.

## Context and orientation

Read the [approved contract](../../../../ui-docs/contracts/gl-dashboard-wepp-wq.md) for the field mapping, aggregation, interaction and coverage rules. An OFE is a modeled part of a hillslope. The Parquet has one row per date, hillslope, OFE and active layer. Refer to docs/schemas/wepp-wq-daily-chemistry.md for native field and unit provenance. Inspect wepppy/weppcloud/static/js/gl-dashboard/AGENTS.md before implementation.

## Plan of work

Start from approved contract checkpoint `3cbd2c689`. Verify native field meanings and annual area weighting using qualified parent and Agriculture child outputs. Record the reporting formula and unit rationale under the parameterization ADR standard before merge. Build the allowlisted per-hillslope aggregation through the existing catalog and query service. Return WEPP ID, year and numeric value or missing status. Test unequal OFE areas, unequal layer counts, a missing component, printed zero, a leap year, invalid geometry and a child without local chemistry.

Prove a supported Query Engine payload through the dashboard's query path before writing the renderer. Inspect wepppy/query_engine/core.py (build_query_plan), wepppy/query_engine/context.py (scenario resolution) and wepppy/wepp/interchange/hill_chemistry.py (validated dates and OFE shape). Compare all six measures against native rows. Reuse publication-time validation where it supplies the needed guarantee. The ordinary query with a child target and a dashboard opened directly on a child must select the same local source. Exercise a missing or linked child file and a mismatched catalog. The existing ownership precedent is wepppy/weppcloud/routes/gl_dashboard_flow_duration.py. Keep this proof within existing read paths.

Wire one optional spatial result into the layer detection, sidebar, map, legend and scenario manager under wepppy/weppcloud/static/js/gl-dashboard/. Reuse the year control and existing polygon identity mapping. Register one Water quality graph in config.js under Omni Scenarios. Extend graphs/graph-loaders.js to compare the selected measure using matched hillslopes. Use graphs/controller.js and ui/graph-mode.js to refresh the active WQ graph when measure, eligible year or targets change. Account for those inputs when identifying cached and in-flight results. Only offer eligible years, including nonconsecutive years. Use linear WQ formatting in graphs/timeseries-graph.js so small nutrient fluxes and true zero remain readable. Preserve scenario-local reads, catalog retries and stale-request handling. Update docs/ui-docs/gl-dashboard.md and user help with verified behavior.

## Concrete steps and acceptance

From the repository root use wctl run-npm lint, wctl run-npm test, and wctl run-pytest tests --maxfail=1. Run the dashboard Playwright smoke tests against a served qualified project using the nearest dashboard AGENTS guide. Cover changing measure, year and child quickly, switching through Roads output scope and back, returning to an ordinary Omni graph, chart and map text values, a non-WQ project and a missing child dataset. With ordinary existing access, confirm team and public readers can see the same controls when chemistry exists. Verify the existing private read boundary. Record commands, actual values and screenshot or DOM evidence in the tracker.

The qualified project at /home/workdir/wq-output-evidence/project has children agriculture_221 and agriculture_222. Check 2009 runoff N in each child against an independent sum of native daily surface values for hillslope 1. The expected values are 0.029 and 0.031 kg N/ha respectively. Verify both on the map. For the graph, compare statistics with an independent calculation on the intersection of covered IDs. Verify that map differences follow base minus scenario using a hillslope covered by both. In the retained layouts-final/multi fixture, three equal-area OFEs give 0.0676667 kg N/ha bottom nitrate-N and zero bottom P for hillslope 11 in 2000. Check these within display precision. Use a separate unequal-area example to catch an unweighted mean. Retain direct numeric evidence before closure.

## Idempotence and recovery

Queries and UI changes are read-only. Retry failed queries through existing readiness handling. Reverting the dashboard change can remove the presentation without touching retained model outputs. Record implementation and acceptance separately in tracker.md.
