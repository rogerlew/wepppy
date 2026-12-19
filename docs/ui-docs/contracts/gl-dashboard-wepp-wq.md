# WEPP-WQ hillslope results in GL Dashboard

**Conformance pending.** The [Forest native contract](../../schemas/forest-native-contract.md#reporting) takes precedence for its scope. Apply the native schema, generation and coverage rules to Rust. Historical layouts remain specific to their original producers.


Operator approved the six measures, annual aggregation and matched scenario comparison on 2026-12-03. Implemented on the dashboard work-package branch.

## Discovery and access

Use the dashboard's existing project read access. A team member or public project visitor who can view the project can view its chemistry. Detect the optional WEPP-WQ controls inside GL Dashboard from available run-local `wepp/output/interchange/H.wq.daily.parquet` results, including a child with chemistry when the parent has none. Chemistry belongs to Baseline output scope. Reuse existing catalog readiness and retry behavior. No separate beta check or discovery endpoint is needed.

## Measures for the first release

A project reader should be able to ask where nutrients move with runoff, eroded sediment or drainage below the modeled soil profile. Offer one labeled native **Measure** select, grouped by Nitrogen and Phosphorus, wherever a water quality view is active. Use the same six choices, order, initial choice and definitions on the map and in Omni Scenarios.

| Select option | Field or expression per OFE and day | Layer |
| --- | --- | --- |
| Nitrate-N in surface runoff (default) | `runoff_n` | Surface |
| Organic N carried by sediment | `sediment_n` | Surface |
| Nitrate-N below the soil profile | `vertical_n` | Deepest |
| Labile P in surface runoff | `runoff_p` | Surface |
| P carried by sediment | `sediment_mineral_p + sediment_organic_p` | Surface |
| Labile P below the soil profile | `vertical_p` | Deepest |

Report annual flux in kg N/ha or kg P/ha for the displayed calendar year. These are modeled hillslope processes. Outlet loads, stream concentrations and treatment effectiveness at the watershed outlet require other evidence. The six measures give each nutrient the same three transport pathways. Soil and plant stocks need a snapshot or time-average convention. Lateral flow can move between OFEs. Tile fluxes need drainage context. Pesticide slots need verified compound identity across scenarios. Keep those measures available in the underlying data for later views.

## Annual hillslope value

Default the map and Omni year selectors to **All Years**. Use all complete physical calendar years common to the displayed targets. Offer the standard WEPP Statistic controls in All Years mode with Mean (Annual Average) selected initially. Compute the selected temporal statistic per hillslope before mapping or forming scenario distributions. Require valid annual values for every included year. Use discrete P90, sample standard deviation and CV in percent, consistent with WEPP. A single year has no sample deviation and zero mean has no CV. Single-year mode shows annual flux and hides Statistic. Offer only the other complete years, including when eligible years have gaps. If targets have no common year, explain the mismatch. Changing year updates the active view and its accessible text.

An overland flow element (OFE) represents part of a hillslope. For each WEPP hillslope ID, date and OFE, take layer 1 for a surface measure or the expected deepest layer from the validated OFE shape for a bottom flux. Sum the daily mass per hectare times modeled OFE area in hectares (length × width / 10,000), then divide by the total modeled hillslope area in hectares. Count each OFE once by ID, even when two OFEs have equal areas. Use each OFE's own dimensions and require stable positive dimensions. The sum over a complete year gives one value per hillslope. Both sediment P components must be present. Keep full precision until display. This area-weighted measure describes the modeled flux per hillslope hectare.

Expect all dates including leap day and each modeled OFE. Missing required inputs, invalid areas and incomplete periods have no value. Printed zero is a valid observation. Validate against run coordinates and coverage before aggregation so a partial year or an omitted OFE cannot silently yield a smaller load. Read only required fields and aggregate through the existing query service. Deliver hillslope summaries to the browser.

## Spatial results

Place **WEPP-WQ** in the standard collapsible Subcatchment Overlays layer group list immediately after **WEPP Event**, before WATAR. Use the shared layer radio row for the annual flux map and keep its six measures in the Measure select. The group name identifies the model and the shared ordering keeps related WEPP outputs together. Activating WEPP-WQ paints the selected scenario's existing hillslope polygons using the WEPP ID to polygon mapping. Show nutrient, pathway, year and units in the legend and show hillslope ID and value on hover in the standard map tooltip. Keep the layer controls consistent with the other overlays by omitting a separate hillslope picker and value field. A separate no-data swatch and readable label identify unmodeled hillslopes. Use a linear scale and enough display precision to distinguish zero, 0.029 and 0.031 kg N/ha on the map and in the comparison graph. Zero gets a numeric tooltip. Use the dashboard's base-minus-scenario convention in map comparison mode, a zero-centered diverging scale, and matched hillslopes for the same measure and year. Show both input values and the signed difference. A positive difference means the scenario has less of the selected flux.

## Omni Scenarios

Add one WEPP-WQ graph entry in the existing Omni Scenarios section. Choose a measure with the select and compare absolute annual values side by side. Include any completed Omni scenario with its own valid chemistry, including legacy manual runs. Two Agriculture children can be compared when the base lacks data. Initially compare the base and the current child when both have results. Otherwise start with the first two available targets in dashboard order. Let the reader select or remove the base just like a child. With one available target, show its distribution and keep the map usable. If no target has chemistry, omit the optional WQ entry. If the reader clears the last selection, clear the plot and keep the chooser visible with “Select a scenario.” Label each category with its scenario name. Use the existing boxplot convention (min, quartiles, median, max) over the same intersection of valid WEPP hillslope IDs in the selected year. Every hillslope contributes one observation per scenario. Show only a brief matched-hillslope count beside the chart. Keep per-scenario statistics in the boxplots. One matched hillslope displays its actual value. Explain an empty intersection and identify unavailable targets. A missing target cannot silently borrow a parent's Parquet through scenario overlay resolution.

Provide keyboard access to the controls, visible labels, and announced loading and empty states. Keep the measure selected when moving between water quality views where possible. Clear stale colors, units and chart values during changes of target, year or measure. Use existing project and scenario labels and leave unrelated layer and graph selections usable.

[Daily chemistry and native units](../../schemas/wepp-wq-daily-chemistry.md) · [GL catalog readiness](gl-catalog-readiness-contract.md)
