# Dashboard correctness and UX review

2026-12-03 UTC. The independent correctness reviewer examined the implementation against the [accepted contract](../../../ui-docs/contracts/gl-dashboard-wepp-wq.md), replayed the submitted query payload with DuckDB and reviewed fixes. All identified high and medium findings were closed.

| State or finding | Disposition and evidence |
| --- | --- |
| Older or all-disabled run; child-only output | An absent optional file yields no target. A completed child with its own file remains selectable. Scoped discovery tests cover both cases. |
| Public reader; ordinary private team member; outsider | Anonymous Chromium exercised the public project. The HTTP access suite exercised the private parent team cookie on a child chemistry query and private denial. Access-boundary details are in the security review. |
| Nonidentical modeled populations; no shared IDs or dates | The graph intersects valid IDs after selecting a common complete year. It identifies missing targets, reports available and matched counts, and explains empty populations. A singleton yields the measured value. The chooser stays available after clearing all selections. |
| Missing layer, dates, component, unstable or nonpositive dimensions | The annual query checks counts and geometry before combining OFEs. A missing value remains unavailable. The replay covers a missing bottom row, a missing sediment P component and invalid geometry. |
| Diverging colors and legend | Fixed the signed-to-normalized mapping, color bar wrapper, collapse and empty-state behavior. The signed-color regression checks both endpoints, zero and no data. |
| Layer priority and inspection | Chemistry participates in exclusive hillslope fill selection and the shared Subcatchments switch. Channel and label overlays retain priority. Keyboard inspection retains the selected WEPP ID across changes. |
| Late query completion | Measure, year and scenario switches clear current values. Superseded requests cannot repaint the new selection. Re-entering the active graph after a scenario transition refreshes queries canceled by catalog target changes. |

The executable replay produced the six native reference values for Agriculture 221 and 222. Three equal-area OFEs gave 0.0676666667 kg N/ha below the profile for H11. Unequal-area and unequal-depth OFEs gave 640.5 kg N/ha in the synthetic leap-year case. [Replay](verify_annual.py)

## Supplied project

The candidate Flask application rendered a fresh public dashboard document for fractious-injustice in the development container. Chromium consumed that document on the supplied project origin, the actual checkout's static files, live catalog readiness and live Query Engine. The smoke test traversed the map, scenario selector, base comparison, graph and deliberately empty selection. This evidence covers the candidate with real project outputs. Deployment is a separate operation.

Read the native p1 fixed-width rows for 2024, using the native header positions, the surface row and the deepest layer declared in each control. Each had 366 dates. The map reproduced all six values.

| Target | Runoff N | Sediment N | Bottom N | Runoff P | Sediment P | Bottom P |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 0 | 0 | 0.029 | 0 | 0 | 0 |
| Agriculture 201 | 0.017 | 0 | 0.029 | 0.007 | 0 | 0 |

Hillslope 1 showed −0.017 kg N/ha in base-minus-201 mode. The 2024 runoff N graph matched 144 hillslopes. The base minimum, quartiles, median and maximum were 0, 0, 0, 0 and 0.008 kg N/ha. Agriculture 201 gave 0, 0.014, 0.017, 0.019 and 0.052 kg N/ha. Switching the graph to 201 and 203 removed the base and retained 144 matched hillslopes. The final candidate browser replay passed in 52.5 seconds. An earlier run experienced a transient fetch failure. Repeating the requests succeeded, and a Retry control now lets readers recover from ordinary query errors. [Browser test](../../../../wepppy/weppcloud/static-src/tests/smoke/gl-dashboard-water-quality.spec.js)

Both supported direct-child URL forms returned 0.017 kg N/ha for hillslope 1 in Agriculture 201 and a 144-hillslope single-scenario graph. Independently scanning the 2024 Parquet reproduced the five-number summaries above. Agriculture 203 had zero for all five summary statistics.

In a separate Chromium component replay with retained geometry and the actual Query Engine executor, hillslope 1 showed 0.029 and 0.031 kg N/ha for Agriculture 221 and 222 in 2009. Its parent showed no data. Both children shared two hillslopes, with median runoff N values of 0.0305 and 0.0315 kg N/ha.

A keyboard replay exposed a late landuse response selecting a second fill. Commit `d8364d4ed` preserves the selected chemistry fill when landuse discovery finishes. A delayed-response regression and Chromium replay verified that the landuse legend stays hidden. Keyboard selection of sediment N, 2023 and hillslope 2 displayed 0.103 kg N/ha.
