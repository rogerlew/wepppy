# Palouse Agriculture crop rotation study

## December 2026 regional study using WEPP-WQ beta 6

How much grain does a crop rotation produce, and how much nitrogen remains for the next crop? We simulated 32 Palouse management treatments with weather generated for LaCrosse and Pullman, Washington, and Moscow, Idaho. Each weather sequence was crossed with four surveyed soils on the same modeled hillslope. Each case ran for 30 years. These are simulations of management choices; the 12 combinations are scenarios and have no matching series of measured yields or soil tests.

Across scored winter wheat harvests the project default yielded 26.2 bu/acre. Changing the stock gas-loss coefficient gave 64.1 bu/acre; the alternative SoilN equation yielded 65.0 bu/acre. Across scored land-years the August nitrate nitrogen in the upper soil averaged 0.3, 7.0 and 7.7 lb/acre, respectively. The two comparisons measure different outcomes. Grain removed at harvest cannot tell us whether the model placed the remaining nitrate at the right depth.

### What changed between runs

Each of the 384 site–treatment combinations ran under three settings, giving 1,152 runs. The default uses the stock equation with coefficient 0.8. In wet soil, microbes can convert nitrate to gas that escapes from the soil. This process, denitrification, reduces the nitrate available to roots. Two experimental gas rates were transferred from an earlier Pullman wheat calibration, with stock at 0.0055 and linear SoilN at 0.0096. Each coefficient belongs to its own equation. The stock rate in this experiment differs from the general project default of 0.8. The gas comparisons therefore apply to the indicated rates. Local soil and crop records are needed to judge the credibility of either prediction. [Field calibration evidence](https://github.com/rogerlew/wepppy/tree/master/docs/work-packages/20261210_palouse_beta6_integration/artifacts/field-calibration.md)

Each phase called summer fallow rests the field for a season. In rotations containing fallow, we report years 11–30 after ten warm-up years. For the two annual cropping systems we include years 1–30. A grain yield averages the actual harvests of that crop; each scheduled harvest contributes even when its reported yield is zero. Water, sediment and nutrient fluxes average land-years, including fallow. These denominators matter when comparing a rotation with annual crops to one with fewer harvests.

## Yield and soil nitrate by management

Barley averaged 20.1 bu/acre under the project default, 51.5 under stock transfer, and 52.8 under SoilN transfer. Separate trials at Pullman found that an earlier modeled barley maturity shifted more biomass into grain than increasing biomass production did. For field peas, the modeled Moscow no-till yield advantage was much larger than the tillage difference measured in a local field trial. An earlier pea sowing date explains part of the simulated advantage. These calendars and soil treatments should be interpreted as whole management systems. A result for one crop and soil does not establish field accuracy for another. [Barley maturity and Moscow pea comparisons](https://github.com/rogerlew/wepppy/tree/master/docs/work-packages/20261210_palouse_beta6_integration/artifacts/field-calibration.md)

Numbers are ordered **default / stock transfer / SoilN transfer**. The four crop columns show bu/acre per harvest. A dash indicates that the rotation had no harvest of that crop. The last column shows nitrate-N remaining on August 31 in the upper 23.6 inches of soil, in lb/acre. Reference and Reduced identify paired fertilizer schedules within a rotation. The assigned rates vary with the crop and preceding phase.

### Wheat/barley/fallow

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 82 | Mulch | Reference | 17.1 / 54.3 / 56.9 | 22.5 / 56.1 / 58.0 | — | — | 0.1 / 3.5 / 4.2 |
| 201 | Conventional | Reference | 16.9 / 54.0 / 55.1 | 22.5 / 55.7 / 56.3 | — | — | 0.1 / 3.1 / 3.5 |
| 203 | No-till | Reference | 17.1 / 51.1 / 53.7 | 22.4 / 57.3 / 59.2 | — | — | 0.1 / 3.8 / 4.7 |
| 211 | Conventional | Reduced | 10.3 / 33.9 / 34.9 | 13.1 / 33.8 / 34.4 | — | — | 0.1 / 2.4 / 2.8 |
| 212 | Mulch | Reduced | 10.4 / 32.6 / 34.8 | 12.8 / 33.2 / 34.7 | — | — | 0.1 / 2.7 / 3.2 |
| 213 | No-till | Reduced | 10.3 / 31.0 / 33.4 | 12.8 / 33.6 / 35.1 | — | — | 0.1 / 2.8 / 3.5 |

### Spring legume/wheat

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 221 | Mixed | Reduced | 23.0 / 55.4 / 55.9 | — | 34.6 / 35.1 / 35.1 | — | 0.2 / 2.7 / 2.8 |
| 222 | Mixed | Reference | 37.1 / 89.4 / 89.5 | — | 34.8 / 35.5 / 35.5 | — | 0.2 / 3.6 / 3.8 |

### Wheat/barley/field pea

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 223 | Conventional | Reference | 47.8 / 107.3 / 104.1 | 23.4 / 65.9 / 66.3 | — | 26.0 / 25.7 / 25.7 | 0.9 / 20.4 / 21.5 |
| 224 | Conventional | Reduced | 35.5 / 90.9 / 88.6 | 14.7 / 44.3 / 44.3 | — | 26.8 / 25.7 / 25.7 | 0.9 / 19.3 / 20.2 |
| 225 | Mulch | Reference | 49.3 / 115.8 / 116.2 | 22.6 / 68.2 / 70.9 | — | 26.2 / 26.0 / 26.0 | 0.9 / 21.0 / 22.4 |
| 226 | Mulch | Reduced | 36.4 / 100.7 / 102.1 | 13.7 / 46.3 / 48.6 | — | 26.9 / 26.0 / 26.0 | 0.9 / 19.8 / 20.9 |
| 227 | No-till | Reference | 49.6 / 109.5 / 109.6 | 22.1 / 74.7 / 75.4 | — | 47.7 / 49.1 / 49.3 | 0.9 / 15.4 / 16.0 |
| 228 | No-till | Reduced | 35.4 / 91.7 / 92.5 | 14.1 / 51.0 / 51.5 | — | 48.5 / 48.4 / 48.4 | 0.9 / 14.5 / 15.1 |

### 2 fallows in 10

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 231 | No-till | Reference | 29.2 / 60.9 / 63.4 | 27.8 / 64.1 / 65.7 | 35.8 / 36.6 / 36.7 | — | 0.1 / 3.3 / 3.9 |
| 232 | No-till | Reduced | 17.8 / 37.6 / 40.0 | 16.0 / 39.9 / 41.4 | 35.7 / 36.1 / 36.1 | — | 0.1 / 2.5 / 3.0 |
| 241 | Mulch | Reference | 28.4 / 63.5 / 66.1 | 27.7 / 62.4 / 64.3 | 35.6 / 35.8 / 35.8 | — | 0.1 / 3.4 / 4.0 |
| 242 | Mulch | Reduced | 16.9 / 39.2 / 41.6 | 15.9 / 38.6 / 40.4 | 35.7 / 35.7 / 35.7 | — | 0.1 / 2.7 / 3.1 |
| 243 | Conventional | Reference | 25.6 / 61.9 / 63.0 | 28.1 / 62.1 / 63.0 | 35.4 / 35.5 / 35.5 | — | 0.1 / 3.3 / 3.6 |
| 244 | Conventional | Reduced | 16.9 / 39.8 / 41.3 | 16.3 / 38.9 / 39.7 | 35.6 / 35.5 / 35.5 | — | 0.1 / 2.6 / 2.9 |

### 3 fallows in 10

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 233 | No-till | Reference | 30.5 / 61.0 / 63.4 | 28.4 / 63.5 / 65.2 | — | — | 0.1 / 3.8 / 4.7 |
| 234 | No-till | Reduced | 18.2 / 37.3 / 39.6 | 16.2 / 37.1 / 38.6 | — | — | 0.1 / 2.8 / 3.5 |
| 245 | Mulch | Reference | 29.7 / 63.1 / 65.3 | 28.4 / 61.6 / 63.4 | — | — | 0.1 / 3.5 / 4.1 |
| 246 | Mulch | Reduced | 17.5 / 38.4 / 40.5 | 16.3 / 36.3 / 37.7 | — | — | 0.1 / 2.6 / 3.1 |
| 247 | Conventional | Reference | 26.0 / 63.8 / 63.2 | 28.3 / 60.4 / 61.1 | — | — | 0.1 / 3.4 / 3.8 |
| 248 | Conventional | Reduced | 16.7 / 39.4 / 40.2 | 16.3 / 36.0 / 36.8 | — | — | 0.1 / 2.5 / 2.9 |

### 5 fallows in 10

| Key | Tillage | Applied N program | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 235 | No-till | Reference | 24.8 / 57.0 / 59.6 | — | — | — | 0.1 / 4.9 / 6.4 |
| 236 | No-till | Reduced | 15.7 / 35.4 / 38.0 | — | — | — | 0.1 / 3.7 / 4.9 |
| 249 | Mulch | Reference | 23.8 / 59.1 / 61.0 | — | — | — | 0.1 / 4.1 / 5.0 |
| 250 | Mulch | Reduced | 14.6 / 36.8 / 38.7 | — | — | — | 0.1 / 3.3 / 4.1 |
| 251 | Conventional | Reference | 21.6 / 60.0 / 58.5 | — | — | — | 0.1 / 3.8 / 4.3 |
| 252 | Conventional | Reduced | 14.6 / 38.2 / 38.2 | — | — | — | 0.1 / 3.2 / 3.7 |

![Winter wheat yield and late-summer nitrate by crop rotation and gas equation](/weppcloud/static/reports/wepppy/palouse-agriculture/261210/yield-and-nitrate.png)

Dots are means of the twelve station–soil means, with the line spanning the smallest and largest site mean within each rotation. Wheat yield uses wheat harvests only. August nitrate includes all scored land-years, including fallow. The upper profile is the first 23.6 inches.

### Climate variation

The same four soils and all catalog treatments are represented at each station. Crop columns average each crop's harvests (bu/acre); August nitrate-N is lb/acre in the upper 23.6 inches. Each cell gives default / stock transfer / SoilN transfer.

| Weather station | Wheat | Barley | Spring legume | Field pea | August nitrate-N |
| --- | --- | --- | --- | --- | --- |
| LaCrosse | 23.1 / 62.8 / 68.5 | 16.7 / 48.4 / 52.3 | 33.9 / 34.9 / 35.0 | 56.8 / 56.2 / 56.3 | 0.1 / 5.8 / 7.1 |
| Pullman | 28.6 / 70.5 / 70.0 | 20.5 / 50.6 / 51.3 | 35.2 / 35.3 / 35.3 | 21.6 / 21.7 / 21.7 | 0.4 / 7.8 / 8.3 |
| Moscow | 27.0 / 58.9 / 56.6 | 23.1 / 55.4 / 54.7 | 36.2 / 36.4 / 36.4 | 22.6 / 22.6 / 22.6 | 0.4 / 7.4 / 7.7 |

## What happens to nitrogen between crops?

The model follows fertilizer added, nitrogen fixed from the atmosphere by legumes, and nitrogen removed from the field. These averages are lb N/acre/year, including fallow years. Gas is the nitrogen leaving by gaseous pathways in the budget. Surface export combines nitrogen in runoff and on sediment. Bottom loss is nitrogen crossing the deepest modeled layer. The table shows selected fluxes; deposition, other flow paths and changes in the soil inventory also enter the nitrogen balance. Each entry gives default / stock transfer / SoilN transfer.

| Rotation | N program | Fertilizer | Fixation | Harvest | Gas | Surface export | Bottom loss |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 fallows in 10 | Reduced | 17.9 / 17.9 / 17.9 | 11.6 / 10.6 / 10.5 | 15.7 / 24.7 / 25.4 | 22.0 / 8.1 / 9.5 | 0.6 / 1.5 / 1.6 | 0.1 / 2.5 / 0.3 |
| 2 fallows in 10 | Reference | 35.8 / 35.8 / 35.8 | 11.6 / 10.5 / 10.4 | 20.0 / 34.7 / 35.6 | 35.4 / 13.7 / 15.8 | 0.5 / 2.2 / 2.3 | 0.1 / 3.3 / 0.3 |
| 3 fallows in 10 | Reduced | 21.7 / 21.7 / 21.7 | 0.0 / 0.0 / 0.0 | 7.6 / 17.2 / 18.0 | 22.7 / 9.2 / 10.6 | 0.8 / 1.5 / 1.6 | 0.1 / 2.4 / 0.3 |
| 3 fallows in 10 | Reference | 43.5 / 43.5 / 43.5 | 0.0 / 0.0 / 0.0 | 12.9 / 29.6 / 30.4 | 38.9 / 16.0 / 18.7 | 0.5 / 2.1 / 2.2 | 0.1 / 3.8 / 0.4 |
| 5 fallows in 10 | Reduced | 16.2 / 16.2 / 16.2 | 0.0 / 0.0 / 0.0 | 5.4 / 13.1 / 13.7 | 19.6 / 5.8 / 8.6 | 1.3 / 2.5 / 2.6 | 0.1 / 3.9 / 0.4 |
| 5 fallows in 10 | Reference | 32.5 / 32.5 / 32.5 | 0.0 / 0.0 / 0.0 | 8.2 / 21.1 / 21.7 | 32.9 / 9.5 / 14.6 | 1.0 / 4.1 / 4.2 | 0.1 / 5.9 / 0.5 |
| Spring legume/wheat | Reduced | 22.5 / 22.5 / 22.5 | 27.6 / 24.2 / 23.8 | 30.1 / 42.3 / 42.6 | 29.9 / 6.0 / 10.9 | 0.3 / 1.6 / 1.6 | 0.3 / 6.0 / 0.6 |
| Spring legume/wheat | Reference | 45.0 / 45.0 / 45.0 | 27.8 / 23.5 / 22.9 | 35.0 / 55.5 / 55.7 | 47.4 / 10.0 / 17.4 | 0.2 / 2.5 / 2.6 | 0.3 / 8.8 / 0.8 |
| Wheat/barley/fallow | Reduced | 21.9 / 21.9 / 21.9 | 0.0 / 0.0 / 0.0 | 4.9 / 14.0 / 14.7 | 25.3 / 10.2 / 11.7 | 1.1 / 2.5 / 2.6 | 0.2 / 2.7 / 0.3 |
| Wheat/barley/fallow | Reference | 43.7 / 43.7 / 43.7 | 0.0 / 0.0 / 0.0 | 8.3 / 24.1 / 25.1 | 43.0 / 17.8 / 20.1 | 0.9 / 3.7 / 3.8 | 0.1 / 3.7 / 0.4 |
| Wheat/barley/field pea | Reduced | 25.0 / 25.0 / 25.0 | 59.5 / 56.7 / 56.6 | 29.0 / 53.2 / 53.6 | 57.0 / 14.1 / 17.2 | 1.1 / 7.8 / 8.2 | 0.3 / 4.3 / 0.4 |
| Wheat/barley/field pea | Reference | 50.0 / 50.0 / 50.0 | 59.0 / 56.5 / 56.3 | 33.8 / 66.3 / 66.5 | 75.8 / 21.4 / 25.2 | 0.9 / 9.3 / 9.9 | 0.3 / 5.0 / 0.5 |

Across all scored land-years the mean gaseous N loss was 39.8 lb N/acre/year under the project default, 12.6 with the lower stock coefficient and 15.6 with SoilN. Field yield alone cannot determine which gas-loss estimate is closer to the field value.

The next table compares spring and late-summer nitrate stocks in lb N/acre. Upper means surface to 23.6 inches, lower means 23.6 to 47.2 inches. We count the share of each modeled soil layer within the interval and stop at the actual soil bottom. Values are snapshots on March 1 and August 31 of the same calendar year. A late-August inventory supplies a potential source for future crops; overwinter losses and root depth affect how much the next crop can use. Each cell gives default / stock transfer / SoilN transfer.

| Season | Land-years per equation | March, upper | March, lower | August, upper | August, lower |
| --- | --- | --- | --- | --- | --- |
| Field pea | 720 | 0.2 / 4.3 / 4.4 | 0.1 / 1.6 / 1.5 | 2.5 / 46.5 / 48.8 | 0.1 / 1.5 / 1.5 |
| Barley | 2376 | 0.2 / 8.0 / 8.5 | 0.1 / 2.4 / 2.3 | 0.1 / 1.5 / 1.6 | 0.0 / 0.1 / 0.1 |
| Spring legume | 648 | 0.2 / 7.2 / 7.6 | 0.1 / 2.2 / 2.1 | 0.3 / 2.0 / 2.1 | 0.1 / 2.7 / 2.8 |
| Fallow | 1944 | 0.1 / 4.7 / 5.0 | 0.1 / 1.6 / 1.6 | 0.1 / 5.1 / 6.7 | 0.1 / 2.9 / 2.9 |
| Wheat | 2952 | 0.1 / 27.6 / 28.9 | 0.1 / 6.3 / 6.0 | 0.1 / 4.1 / 4.4 | 0.0 / 0.1 / 0.1 |

### What changes under Reduced nitrogen?

Each of the 192 pairs shares its crop sequence, tillage, soil and weather. The first two columns give the equal-weight mean of case means under the default program settings. Each change is Reduced minus Reference at that gas setting. A negative change means that the reduced fertilizer program produced a smaller modeled amount. Surface phosphorus includes dissolved and sediment-associated exports. Bottom phosphorus crosses the lowest soil layer.

| Metric | Default Reference | Default Reduced | Default change | Stock transfer change | SoilN transfer change |
| --- | --- | --- | --- | --- | --- |
| Runoff (mm/year) | 48.13 | 54.62 | +6.50 | +5.08 | +4.94 |
| Delivered sediment (US ton/acre/year) | 0.12 | 0.16 | +0.04 | +0.02 | +0.02 |
| Applied N (lb/acre/year) | 41.35 | 20.68 | -20.68 | -20.68 | -20.68 |
| Harvested N (lb/acre/year) | 17.80 | 13.61 | -4.20 | -10.89 | -10.93 |
| Bottom N (lb/acre/year) | 0.16 | 0.19 | +0.03 | -1.28 | -0.10 |
| Surface P (lb/acre/year) | 0.67 | 0.88 | +0.21 | +0.09 | +0.09 |
| Bottom P (lb/acre/year) | 0.01 | 0.01 | +0.00 | +0.00 | +0.00 |
| August upper nitrate-N (lb/acre) | 0.26 | 0.24 | -0.02 | -0.89 | -1.01 |

## Tillage, runoff and erosion

The following comparisons isolate management contrasts within the rotations with two, three or five fallow years per decade. Each comparison uses the same weather, surveyed soil, crop rotation, gas equation and fertilizer level. Modeled tillage treatments also change surface conductivity where the project specifies it. The comparisons include the joint response of soil and crop cover.

![Runoff and sediment under no-till, mulch and conventional tillage](/weppcloud/static/reports/wepppy/palouse-agriculture/261210/tillage-comparisons.png)

The figure shows mean annual runoff leaving the hillslope (mm/year) and sediment delivered (US short ton/acre/year) over years 11–30. Each line averages twelve station–soil combinations at the indicated fertilizer level. This is hillslope delivery before watershed routing.

For strict ordering, no-till loses less than mulch till, and mulch till loses less than conventional till. Ordered ties allow equal losses, including zero. The last column counts comparisons that reverse at least one step.

| Equation | Measure | Window | Matched trios | Strict order | Ordered tie | Reversal |
| --- | --- | --- | --- | --- | --- | --- |
| Default | Runoff | Site mean | 72 | 72 | 0 | 0 |
| Default | Runoff | Individual year | 1440 | 1194 | 27 | 219 |
| Default | Sediment | Site mean | 72 | 72 | 0 | 0 |
| Default | Sediment | Individual year | 1440 | 528 | 607 | 305 |
| Stock transfer | Runoff | Site mean | 72 | 72 | 0 | 0 |
| Stock transfer | Runoff | Individual year | 1440 | 1304 | 63 | 73 |
| Stock transfer | Sediment | Site mean | 72 | 72 | 0 | 0 |
| Stock transfer | Sediment | Individual year | 1440 | 392 | 775 | 273 |
| SoilN transfer | Runoff | Site mean | 72 | 72 | 0 | 0 |
| SoilN transfer | Runoff | Individual year | 1440 | 1315 | 63 | 62 |
| SoilN transfer | Sediment | Site mean | 72 | 72 | 0 | 0 |
| SoilN transfer | Sediment | Individual year | 1440 | 400 | 774 | 266 |

### Soil cover during summer fallow

Eroded sediment also depends on straw and other surface cover between rows. Here each reported value is the mean percentage of interrill surface covered during May–August, averaged over sampled days within each fallow year, then equally over years and managed-fallow cases. The native element records showed zero live aboveground biomass on those sample days.

| Tillage | Beta 5 rev. 6 (%) | Beta 6 default (%) | Stock transfer (%) | SoilN transfer (%) |
| --- | --- | --- | --- | --- |
| No-till | 51.5 | 49.6 | 76.6 | 77.6 |
| Mulch | 27.0 | 25.8 | 41.5 | 42.1 |
| Conventional | 19.7 | 19.2 | 31.4 | 31.5 |

### Wheat establishment after field pea

In the wheat/barley/field pea rotation, wheat showed live aboveground biomass in October–December after pea harvest in 720 of 720 seasons with the default, 720 of 720 with stock transfer and 720 of 720 with SoilN transfer. Revision 6 reported 720 of 720. This check tests whether the crop emerged before winter; a positive biomass value alone does not establish its yield the following summer.

## Comparison with the previous regional study

The beta 5 revision 6 study supports a matched historical comparison at **288 site–treatment combinations**: 216 managed-fallow cases and 72 wheat/barley/field pea cases. Each comparison matches the same station, surveyed soil, treatment, simulation year and crop. The other **96** regional cases (wheat/barley/fallow and mixed spring legume/wheat) are new regional coverage. The older mixed-tillage Pullman example alone cannot supply twelve regional matches.

The 288 matched cases have identical climate, prepared management and fertilizer schedule file hashes across editions. For 108 of the prepared soil files the bytes also match exactly; for 180 the physical records match after removing comment lines. The previous study used its original chemistry, including its original gas-loss setting; the beta 6 default comparison keeps the native reference stock coefficient (0.8). Default minus beta 5 therefore measures the change in the model and its prepared inputs at the reference rate. Stock transfer minus default isolates the coefficient change in beta 6. Comparing SoilN transfer with stock transfer changes both equation and calibrated coefficient. The revision 6 values come from the archived annual results. The PCW wheat/barley/pea erosion and runoff comparison uses the event summary from both releases; the managed-fallow comparison uses delivery through the hillslope outlet. The area unit for sediment is the US short ton per land acre.

| Historical group | Measure | Matched harvests or land-years | Beta 5 rev. 6 | Beta 6 default | Stock transfer | SoilN transfer |
| --- | --- | --- | --- | --- | --- | --- |
| Managed fallow | Wheat (bu/acre) | 1440 | 28.5 | 21.0 | 49.1 | 50.6 |
| Managed fallow | Barley (bu/acre) | 1152 | 23.6 | 22.1 | 50.1 | 51.5 |
| Managed fallow | Spring legume (bu/acre) | 288 | 35.7 | 35.6 | 35.9 | 35.9 |
| Managed fallow | Runoff (mm/year) | 4320 | 49.37 | 51.83 | 40.74 | 40.61 |
| Managed fallow | Sediment (ton/acre/year) | 4320 | 0.1180 | 0.1254 | 0.0735 | 0.0746 |
| Wheat/barley/pea | Wheat (bu/acre) | 720 | 60.4 | 42.3 | 102.7 | 102.2 |
| Wheat/barley/pea | Barley (bu/acre) | 720 | 20.8 | 18.4 | 58.4 | 59.5 |
| Wheat/barley/pea | Field pea (bu/acre) | 720 | 34.4 | 33.7 | 33.5 | 33.5 |
| Wheat/barley/pea | Runoff (mm/year) | 2160 | 50.49 | 52.99 | 43.69 | 43.81 |
| Wheat/barley/pea | Sediment (ton/acre/year) | 2160 | 0.1524 | 0.1636 | 0.0853 | 0.0853 |

## Measurement and reproduction notes

WEPP reports dry grain mass. We convert pounds of dry grain per acre to market bushels using a crop-specific dry weight per bushel. For wheat we use the local reporting convention of 60 lb at 13% moisture, or 52.2 lb dry. For barley the reference is 48 lb at 14.5% (41.04 lb dry); for field pea it is 60 lb at 16% (50.4 lb dry); for the modeled spring legume it is 60 lb at 14% (51.6 lb dry). This last value is used for the species represented in the catalog. Changing the public crop label does not change the grain conversion. These are reference masses per bushel and do not predict measured test weight. A US short ton is 2,000 lb. [USDA barley convention](https://www.nass.usda.gov/Surveys/Guide_to_NASS_Surveys/Prices/Chapter%20Two%20Prices%20Received%20v10.pdf#page=113) · [Dry pea moisture convention](https://methods.fieldtomarket.org/yield.html) · [Montana Extension pulse mass and bushel yields](https://extension-store.montana.edu/montguides/water-productivity-of-montana-crops) · [USDA pulse inspection handbook](https://www.ams.usda.gov/sites/default/files/media/PeaLentil.pdf#page=147)

The annual archive includes all 30 simulation years. The receipt for each calculation identifies the executed program, input files, outputs, and nutrient balance check. Of 384 runs per setting the 30-year checker flagged 0 with default, 0 with stock transfer and 0 with SoilN transfer. See the receipts for case-specific diagnostics. [Download annual values and run receipts](https://github.com/rogerlew/wepppy/tree/master/docs/work-packages/20261210_palouse_beta6_integration/artifacts/regional) · [Revision 6 study](https://github.com/rogerlew/wepppy/blob/9bb36e5771e2f63bce66ab76f52f0c1120a159ab/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md)
