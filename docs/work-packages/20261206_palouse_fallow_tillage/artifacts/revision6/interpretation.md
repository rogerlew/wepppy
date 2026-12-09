# Palouse grain–fallow scenarios on WEPP-WQ beta 5 revision 6

The modeled response to tillage is agronomically credible for comparing these scenarios. With crop sequence, climate, soil source and N rate matched, modeled runoff increased from no-till to mulch till to conventional till in **72 of 72** long-term comparisons. Delivered sediment followed that order in **72 of 72**. **Cereal yields are low even at Reference N.** Treat the absolute yield, erosion and nutrient-loss values as uncalibrated for an individual field.

## Choosing an annual rotation

Conventional winter wheat, spring barley and harvested field pea at Reference N is the annual default. The [rotation-set report](regional/report.md) includes the six PCW combinations, with regional means and a Pullman comparison. The retained Hangman system alternates spring lentil and winter wheat. In the earlier revision 5 Pullman controls, 15 wheat harvests averaged 1.21 t/ha at Reference N and 0.93 t/ha at Reduced N. Lentil averaged 1.95 t/ha in both. These controls used a different rotation and solver revision. The [Hangman diagnosis](../../../20261202_palouse_agriculture/artifacts/20261202_wheat_lentil.md) traced its original zero wheat yield to the sowing/harvest calendar. [Revision 5 harvest records](../final/frequency/frequency-annual.csv)

## What a grower is comparing

The 2-in-10 rotation grows winter wheat, barley, lentil and barley before fallow. The 3-in-10 rotation grows wheat and barley with three fallows. The 5-in-10 rotation alternates winter wheat and fallow. In each rotation the two N levels share a management file. Reduced N halves each cereal dose. Lentils receive zero direct fertilizer N, and the barley following lentil receives a smaller dose than barley following wheat. Select the same rotation and N level across the three tillage options to compare field management. The tillage treatments change both the equipment passes and the surface conductivity assumed in the upper 200 mm. [Equipment and treatment keys](../../../../adrs/ADR-0174-palouse-fallow-tillage.md)

## Water, cover and erosion

The averages below weight the 12 climate–soil combinations equally at a fixed fallow frequency and N level. Values in each cell run from **no-till / mulch till / conventional till**. Runoff and sediment are delivered at the bottom of the modeled hillslope. The scoring period is years 11–30.

| Fallow years in 10 | N level | Runoff (mm/year) | Sediment (t/ha/year) |
| ---: | --- | --- | --- |
| 2 | Reference | 29.8 / 42.8 / 55.1 | 0.015 / 0.065 / 0.423 |
| 2 | Reduced | 38.4 / 53.2 / 61.2 | 0.039 / 0.112 / 0.581 |
| 3 | Reference | 28.1 / 41.3 / 59.2 | 0.008 / 0.053 / 0.478 |
| 3 | Reduced | 38.2 / 51.5 / 64.6 | 0.031 / 0.113 / 0.684 |
| 5 | Reference | 34.9 / 47.8 / 70.3 | 0.027 / 0.122 / 0.780 |
| 5 | Reduced | 43.4 / 56.4 / 72.4 | 0.055 / 0.183 / 0.991 |

![Twenty-year runoff and sediment delivery across the twelve climate and soil combinations](regional/tillage-comparisons.png)

On sampled days in May–August of fallow years, mean interrill cover was **51.5 / 27.0 / 19.7%** in the same tillage order. Living aboveground biomass was zero on these observations. Retaining surface residue is consistent with lower sediment delivery. A USDA-ARS study in the inland Northwest also found greater runoff and erosion under disturbance tillage than under no-till, with substantial variation by event and measurement scale. Here, individual years included 211 runoff and 328 sediment reversals out of 1,440 matched annual comparisons. The conductivity assumption, synthetic weather and common 12.15 ha hillslope matter when interpreting the size of the differences. [USDA-ARS field study](https://www.ars.usda.gov/ARSUserFiles/6112/soilAndWaterConservation.pdf) · [Matched annual comparisons](regional/comparisons.csv)

## Fertilizer and crop response

Across the 108 pairs, Reduced N increased modeled sediment delivery in 108 pairs and increased dissolved runoff N in 68. Sediment-associated N increased in 108 pairs. This distinction matters when evaluating fertilizer management. Lower cereal N can reduce plant growth and the cover protecting the soil, and eroded sediment carries nutrients. The detailed report separates dissolved runoff, sediment-associated and deep nitrogen losses. [N and P results](regional/report.md#response-to-halving-cereal-nitrogen)

| Harvested crop | Reference mean (t/ha) | Reduced mean (t/ha) | Observed model harvests per N level |
| --- | ---: | ---: | ---: |
| Winter wheat | 2.12 | 1.22 | 720 |
| Spring barley | 1.42 | 0.74 | 576 |
| Spring lentil | 2.07 | 2.07 | 144 |

Winter wheat averaged 1.80 t/ha under Reference N at Pullman. Pacific Northwest Extension reports regional average winter wheat yields of roughly 3.0–6.1 t/ha for the intermediate rainfall zone and 6.4–7.1 t/ha for the high rainfall zone. There were 419 modeled wheat harvests below 1 t/ha across the scored matrix, including 284 under Reduced N. The study crosses soil profiles and synthetic station weather. These field benchmarks flag potential yield bias. A local fertilizer recommendation requires soil testing and field observations. [PNW Extension, Table 1](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4475-sku-PNW730.pdf#page=6)

Reference barley averaged 1.42 t/ha across the matrix, below the extension guide’s 1.9–4.0 t/ha intermediate-zone and 2.7–4.0 t/ha high-zone benchmarks. The grain–straw partition also deserves a separate check. The earlier paired Palouse study found a relatively low share of dry biomass going into harvested barley grain compared with Pullman field experiments. Excess retained straw at a given yield could exaggerate subsequent soil protection. The lentil scenarios use a chickpea proxy for physical growth and a lentil record for water quality. Local crop yield, postharvest straw and surface cover are the most informative measurements for judging these assumptions. [Crop and residue review](../agronomy-review.md#matched-30-year-no-till-and-conventional-replays) · [Regional field measurements of barley harvest index](https://doi.org/10.1016/j.fcr.2007.06.007)

### A low-yield wheat season

The lowest wheat harvest occurred in simulated year 21 at LaCrosse, on map unit 2487278 in the no-till wheat–fallow rotation. Reference and Reduced N produced 0.32 and 0.30 t/ha, respectively. Their median wheat harvests on this same soil and climate were 1.61 and 0.87 t/ha. From autumn sowing to harvest, 236 mm of precipitation fell, about one third below the 357 mm median for the ten scored wheat seasons. Profile N uptake was low at both doses, 5.08 and 4.71 kg/ha. Extra fertilizer produced little additional grain in this dry modeled season. This comparison supports sensitivity to seasonal conditions. Separating water and nitrogen limitations requires an independent water or nutrient treatment. [Paired season readback](lowest-wheat-pair.csv)

### Sensitivity to the native release

Across all 216 matched cases, the management, prepared soil, fertilizer, climate and slope identities agreed between revisions 5 and 6. Mean Reference barley yield nevertheless fell from 3.08 to 1.42 t/ha and Reference wheat from 2.81 to 2.12 t/ha. Reference lentil averaged 2.07 t/ha on both releases. Across both N levels, mean crop N uptake fell from 26.25 to 17.80 kg/ha/year, while mean delivered sediment rose from 0.190 to 0.264 t/ha/year. Revision 6 changed the soil-moisture response of nitrification. Attributing the combined release effect to a particular equation would require a separate controlled comparison. Local cereal yield, N uptake and residue measurements are priorities before using the size of the modeled tillage benefit at a farm. [Revision 5 case means](../final/regional/cases.csv) · [Revision 6 case means](regional/cases.csv) · [Native release changes](../../../../../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md)

## Scope of verification

The harness regenerated and compared the current management and fertilizer inputs for all 216 treatments across LaCrosse, Pullman and Moscow and four SSURGO soil profiles. The archived RQ projects supplied the forcing, assignment and terrain. Every case ran three hillslopes and a watershed on the matched revision 6 binaries. The physical and chemistry results came from the fresh native outputs. The treated hillslope budgets passed daily and full-period N and P checks. All 4,320 harvests matched the expected dates over 30 years. Autumn wheat established in all 2,160 modeled fallow seasons. A separate duplicate checked repeatability. These checks establish that the calendars and accounting work in the model. Field calibration still depends on measured yields, cover, runoff and sediment at comparable sites. [Detailed report](regional/report.md) · [Case means](regional/cases.csv) · [Annual results](regional/annual.csv) · [Reproduction instructions](../reproduce.md#regenerate-the-regional-release-report)
