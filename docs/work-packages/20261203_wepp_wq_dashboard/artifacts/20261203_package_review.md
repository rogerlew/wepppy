# Work-package review disposition

Two independent agents reviewed the approved specification and implementation plan against the current checkout on 2026-12-03 UTC. This review covers implementation readiness. The later correctness review must exercise the running dashboard.

| Review finding | Disposition | Evidence required from implementation |
| --- | --- | --- |
| Data reviewer observed that scenario requests resolve their own root. A linked file or mismatched catalog could still misidentify its source. | Accepted. Use the existing target resolution and catalog readiness. Inspect the flow-duration source ownership precedent if needed. Keep discovery inside GL. | Exercise a parent with a missing child result, a child-only pair and a directly opened child dashboard. An inherited path or mismatched catalog cannot produce a child value. |
| Data reviewer found that Query Engine builds a grouped SELECT. A query written directly in DuckDB does not demonstrate the dashboard payload can express it. | Accepted. Prove the actual declarative query against the qualified artifacts before wiring the UI. Rely on the producer's validated OFE shape and dates. | Compare all six query measures against an independent native readback. Include a missing deepest row, unequal layers and unequal areas. Record the payload and returned summary. |
| UI reviewer found that chemistry exists only in baseline output scope. | Accepted under the existing output-scope contract. | Switch Baseline → Roads → Baseline. Verify WQ values and controls clear in Roads, no baseline chemistry query runs there, and the baseline view can be used again. |
| UI reviewer found that the graph's fixed one-decimal labels collapse small nutrient fluxes and a log scale clamps zero. | Accepted. Use linear WQ scales and sufficient precision in map and chart text. Keep formatting scoped to WQ. | Distinguish zero, 0.029 and 0.031 kg N/ha and show the actual singleton value. |
| UI reviewer found that ordinary Omni graphs hide the year control, the slider assumes contiguous years, and a graph key alone cannot identify a changed selection. | Accepted. Offer only complete shared years in WQ. Include measure, year and target selection in request identity and cached graph results. | Exercise a gap in valid years, late replies and transitions to an ordinary Omni graph. |

The UI reviewer also distinguished deliberately clearing the scenario selection from a project with no chemistry. Accepted. Keep the chooser visible when the last selected scenario is cleared, prompt the reader to select a scenario, and verify the initial defaults are applied only on first activation.

Both reviewers' findings fit the approved behavior. The first implementation milestone owns the remaining query-feasibility proof. Return for an operator decision if real evidence requires a changed reporting definition, new persisted product or change to project access.
