# WEPP-WQ dashboard tracker

2026-12-03 UTC. Draft contract and implementation plan prepared. Operator confirmed project read access governs discovery and viewing. Operator accepted the six measures, annual aggregation and comparison over matched hillslopes.

Direct inspection of retained beta 4 Parquet confirmed the specified columns. Hillslope 1 in Agriculture 221 and 222 has annual surface runoff N of 0.029 and 0.031 kg N/ha respectively in 2009. The parent contains chemistry for hillslope 2 only. Use the two child results to exercise independent scenario selection and preserve missing parent coverage.

Two read-only contract reviews completed and their findings were incorporated. The operator clarified that discovery should reuse the dashboard and project read access. The [package review disposition](artifacts/20261203_package_review.md) guides the first implementation milestone. Remaining work is the query proof, map, Omni graph, and artifact-to-browser verification under existing project access. Record validation receipts and independent implementation correctness review here before closure.

2026-12-03 UTC. Two additional agents reviewed query feasibility, provenance, dashboard wiring, numeric precision and output scope. All findings were accepted and assigned to implementation evidence in the review disposition. No operator decision is open.

The standalone approved contract checkpoint is `3cbd2c68923329a4d3f230f8bbf5405214a81e1a`. Staged documentation lint scanned ten files with zero errors and zero warnings. The root onboarding size gate passed at 160 lines.

## Native references for the query and browser checks

The data reviewer independently decoded the fixed-width daily output for hillslope 1, calendar year 2009, one OFE and ten layers. Values are annual mass per hectare of N or P. The bottom P values are printed zeros.

| Scenario | Runoff N | Sediment N | Bottom N | Runoff P | Sediment P | Bottom P |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Agriculture 221 | 0.029 | 0.294 | 0.028 | 0.044 | 0.183 | 0.000 |
| Agriculture 222 | 0.031 | 0.298 | 0.011 | 0.044 | 0.184 | 0.000 |

Sediment P comprises 0.146 + 0.037 for 221 and 0.148 + 0.036 for 222. Use these numeric references to verify the eventual query and render.


## Implementation evidence, 2026-12-03 UTC

The candidate renders annual chemistry in the Baseline map and Omni Scenarios graph. Source discovery runs inside ordinary project authorization. Catalog queries use the selected child and enforce its physical source. Map and graph share the six definitions. Matched hillslopes, coverage counts, text statistics, keyboard inspection, zero and no-data styling are included.

[Correctness and browser evidence](artifacts/20261203_correctness_review.md) · [Security review](artifacts/20261203_security_review.md) · [Annual reporting ADR](../../adrs/ADR-0163-annual-hillslope-nutrient-flux.md)

To replay the retained numeric cases from the checkout, run `PYTHONPATH=. .venv/bin/python docs/work-packages/20261203_wepp_wq_dashboard/artifacts/verify_annual.py`. The candidate passed all six Agriculture 221 and 222 comparisons, the H11 leap-year case and unequal-area/mixed-layer regressions. The anonymous Chromium smoke compared a parent and two children on fractious-injustice against live Query Engine responses. The native evidence and exact UI values are in the correctness review.
