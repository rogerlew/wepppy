# Rebuilt Forest watershed

WEPP-WQ beta 5 revision 3 completed the 1986–2024 `fractious-injustice` watershed. Every hillslope kept the original climate and slope bytes, SSURGO map unit and area. After comparing all 145 native drivers, we found 144 identical agricultural footprints and one nonagricultural hillslope, WEPP 62 / TOPAZ 312. [Original site and verification command](pre-rebuild.md)

## What actually ran

An independent spatial count found 9,178 native CAF pixel centers inside the watershed. Of these, 8,817 fell on NLCD cultivated-crop code 82. A total of 8,463 eligible centers voted for annual cropping (8,016 of code 11 and 447 of code 111), with zero votes for either fallow group. The other 354 cropland centers had ineligible CAF classes. The saved landuse build assigned all 144 cultivated hillslopes to key 222, annual lentil/winter wheat, Reference N. WEPP 62 retained its original nonfarm land cover, key 22.

The 145 hillslope logs recorded the expected hillslope executable SHA-256 `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad`. The routed watershed recorded `f5fe1e69c488f3074c1d7a5d292dc87cbf5075a22341f9df16015209760f25af`. All 144 farm management files matched the mixed-tillage rotation, and the soil horizons kept their source conductivities. Physical simulation produced 2,880 spring lentil and 2,736 winter wheat harvests, on the scheduled day in every case. The WQ crop table mapped the pulse to LENT. Its physical crop-growth parameters derive from a chickpea proxy. The modeled farm-wide yields per harvested occurrence were 2.10 t/ha for lentil and 2.28 t/ha for winter wheat. Field yield observations were unavailable for this comparison. [Crop proxy and model review](../../implementation-agronomy-review.md)

## Same-weather comparison

| Area-weighted annual model output | Original beta 4, wheat/barley/fallow | Rebuilt beta 5 revision 3, annual lentil/wheat |
| --- | ---: | ---: |
| Farm runoff, mm | 26.21 | 18.06 |
| Farm sediment yield, kg/ha | 174.86 | 434.35 |
| Purchased N applied, kg N/ha | 46.70 | 51.73 |
| N in runoff / sediment / below soil, kg N/ha | 0.153 / 0.451 / 0.109 | 0.146 / 0.859 / 0.175 |
| P in runoff / sediment / below soil, kg P/ha | 0.043 / 0.454 / 0.000 | 0.031 / 0.893 / 0.000 |
| Routed outlet water discharge, m³ | 973,501 | 781,261 |
| Routed outlet sediment discharge, t | 118.53 | 210.93 |

The rebuilt run exported more sediment despite lower mean runoff. The winter-wheat harvest year 1995 contributed 9.82 t/ha, or 58.0% of the rebuilt 39-year agricultural sediment export. Native hillslope event files place 33.2% of the full-period sediment export on January 10 and January 14, 1995 alone. On January 10, the 144 elemental outputs give farm-area-weighted interrill ground cover of 15.47% in the rebuilt run versus 35.81% in the original. This associates the large modeled sediment pulses with less soil cover during the erosive events. Crop sequence, tillage, drill geometry, N program and executable all changed between the two baselines, limiting attribution to any single change. [Largest native hillslope events](baseline-largest-events.csv)

The Agriculture report served by Forest independently reproduced all nine field metrics from the native schedules, farm hillslope LOSS volumes and masses, and daily top-layer or bottom-layer chemistry. All nine metrics covered 144 agricultural hillslopes and every calendar year. The loss table contributed 764.010 ha and the chemistry layer areas totaled 764.0112 ha. The price-independent annual fertilizer value counts applications inside the simulation dates. The report's per-crop rates were zero N for lentil and 100.88 kg N/ha per completed winter-wheat occurrence. The routed outlet includes channels, water from additional sources and the nonfarm hillslope.

## Native nutrient budgets on every farm hillslope

All 144 phosphorus budgets passed the released native checker over every day and the full 39 years. Nitrogen passed its daily checks on all 144. Its full-period check passed on 64 and exceeded tolerance on **80 hillslopes covering 468.64 ha**. The signed local nitrogen residual ranged from −1.522 to +0.901 kg N/ha over 39 years. Summing positive and negative values would conceal individual hillslope failures. The full watershed therefore does not qualify for a 39-year nitrogen mass-balance claim. [All 144 limits, residuals and ledger digests](baseline-nutrient-budgets.csv)

For each farm hillslope, we replayed the staged native deck with the same revision 3 executable in a temporary directory and enabled `WEPP_WQ_BUDGET_FILE`. Each replay matched the actual daily chemistry, water balance and element output byte for byte. The 5,616 positive physical harvests each exported both N and P on their actual harvest dates, and native N application matched the dated fertilizer schedule on every hill. A comparison on the nine soil witnesses gave the same nitrogen period residuals using beta 5 revision 2. Use the Forest verifier at commit `288f15e2b` on each constituent's complete 1986–2024 ledger with one OFE. The check uses the original `2e-6` daily and `1e-5` period relative tolerances. [Verification method](../../regional-chemistry-review/review.md)
