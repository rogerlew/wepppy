# Annual winter wheat, spring barley and field pea in Disturbed WEPP

This study covers the agricultural managements available in the **(Un)Disturbed interfaces** through the US Disturbed management map. It uses **standard WEPP without WEPP-WQ** and reports grain yield, runoff, on-site erosion and sediment delivery. For the Palouse Agriculture interface and its fertilizer and nutrient-loss comparisons, see the [Palouse Agriculture regional study](../../20261210_palouse_beta6_integration/artifacts/regional/report.md).

All three PCW tillages produced grain in each of 30 simulated years. **At the Pullman reference site, ten-harvest mean yields fell within the wheat and barley field ranges under all three tillages.** Pea generally fell within the observed Pullman range, although the modeled no-till advantage at Moscow was much larger than the field trial found. These results support running Erin Brooks’s rotations in the Disturbed interfaces and identify limits on interpreting their yields.

## Regional means across twelve climate–soil combinations

Grain yield is reported in market bushels per acre (bu/ac) per harvest, at 13% moisture for winter wheat, 14.5% for spring barley and 16% for field pea. Each crop mean includes 120 harvests per tillage, including the initial wheat crop. Runoff, on-site erosion and outlet sediment are annual means across 360 land-years per tillage. Each site receives equal weight.

| Disturbed key | Tillage | Wheat (bu/ac) | Barley (bu/ac) | Pea (bu/ac) | Runoff (mm/yr) | On-site erosion¹ (t/ha/yr) | Outlet sediment (t/ha/yr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 223 | Conventional | 88.2 | 90.1 | 26.1 | 53.4 | 0.115 | 0.1138 |
| 225 | Mulch till | 89.6 | 90.5 | 26.1 | 43.4 | 0.024 | 0.0243 |
| 227 | No-till | 91.7 | 95.3 | 49.6 | 16.1 | 0.000 | 0.0014 |

¹ WEPP’s on-site measure averages soil loss over the parts of the slope with net detachment. It prints to 0.001 kg/m²/yr, equivalent to 0.01 t/ha/yr per case. All twelve no-till cases printed zero at that precision. The outlet column uses event sediment over the whole contributing area and resolves small deliveries. These two measures have different spatial denominators.

The original regional cereal means were 153.5–159.7 bu/ac for wheat and 156.4–167.2 for barley. We tuned the biomass energy ratio in the Disturbed crop definitions and reran WEPP to capture the resulting crop, runoff and erosion responses. [Calibration decision and comparison runs](https://github.com/rogerlew/wepppy/blob/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/adrs/ADR-0177-disturbed-pcw-cereal-yields.md)

## Pullman on SSURGO map unit 68563

Each crop mean covers ten harvests on Palouse silt loam. All three tillages used identical climate, slope and soil inputs.

| Disturbed key | Tillage | Wheat (bu/ac) | Barley (bu/ac) | Pea (bu/ac) | Runoff (mm/yr) | On-site erosion (t/ha/yr) | Outlet sediment (t/ha/yr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 223 | Conventional | 98.9 | 91.0 | 15.4 | 63.2 | 0.120 | 0.1155 |
| 225 | Mulch till | 100.5 | 92.6 | 15.3 | 47.9 | 0.020 | 0.0208 |
| 227 | No-till | 101.5 | 97.8 | 34.2 | 16.8 | 0.000 | 0.0012 |

On the other three Pullman soils, which were held out of fitting, the tillage means ranged from 99.0 to 101.5 bu/ac for wheat and 93.4 to 98.1 bu/ac for barley. These cases share the same synthetic weather.

## How the yields compare with field evidence

The Palouse Agriculture study compares Pullman wheat with Erin’s grower bands and spring crops with the WSU rotation trial. Here the comparisons include all four soils and all ten harvests per crop at each station. WEPP prints dry mass. We used 52.2 lb dry grain per market bushel for winter wheat, 41.04 for spring barley and 50.4 for pea. The WSU trials did not specify harvest moisture. Their bushel comparisons below assume the study’s reporting moisture of 14.5% for barley and 16% for pea. [Field evidence and observation ledger](https://github.com/rogerlew/wepppy/blob/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261210_palouse_beta6_integration/artifacts/field-calibration.md)

| Pullman check | Field comparison | Standard WEPP result |
|---|---|---|
| Winter wheat | Productive fields 90–110 bu/ac, clay ridges 40–50 bu/ac | 111 of 120 harvests in range, 1 below and 8 above. Tillage means 98.9–101.5 bu/ac. 0 in the clay-ridge band. |
| Spring barley | About 73–114 bu/ac at the reporting moisture | 120 of 120 harvests in range, 0 below and 0 above. Tillage means 92.8–98.0 bu/ac. |
| Field pea | About 4–43 bu/ac at the reporting moisture | 116 of 120 harvests in range, 0 below and 4 above. Tillage means 15.6–34.1 bu/ac. |

At Moscow the modeled pea means were 15.9 bu/ac for conventional and 35.7 bu/ac for no-till, a 124% increase. The published STEEP comparison across two rotations found about 24.0 and 24.2 bu/ac respectively if the trial grain was at 16% moisture, about 1% apart. The PCW no-till calendar sows pea 25 days earlier and harvests five days later. Climate, field history and soil also differ between the experiment and simulation. The modeled difference cannot establish a field response to tillage alone. La Crosse contributes to the regional means and has no local yield target in the Palouse criteria. [Moscow trial and calendar comparison](https://github.com/rogerlew/wepppy/blob/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261210_palouse_beta6_integration/artifacts/field-calibration.md#field-checks-for-barley-and-pulses)

## Study design and verification

The three CLIGEN station climates are La Crosse (454338), Pullman (456789) and Moscow (106152), with seed 26109. Each used Walla Walla silt loam (68497), Palouse silt loam (68563), Thatuna silt loam (68483) and Naff–Palouse complex (2487278). The single overland flow element has a 135.9 m flow path and 12.149 ha of modeled area. For each site we used the reference study’s surveyed-conductivity soil (donor 227) for all three tillages. This isolates the physical management differences under a common soil, as the Disturbed entries do not select Palouse-specific conductivity or fertilizer treatments. The archived revision 6 study also varied surface conductivity and nitrogen program. Its tillage means answer a different question. [Revision 6 regional report](https://github.com/rogerlew/wepppy/blob/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md)

The run loaded each key through the Disturbed catalog, expanded its calendar to 30 years, applied donor tilled bulk density, and prepared crop names with the agriculture crops evapotranspiration coefficients. The standard executable was wepp_261210_hill revision 2. The standard and WQ executable names in this release share a binary digest. The standard invocation used a fresh directory with no WQ controls, chemistry files, fertilizer schedule or WQ environment settings. This study covers standard hillslope simulations using the catalog and regional fixtures.

The 36 runs produced 1,080 positive harvests in the expected crop order, with October–December live wheat biomass after all 360 pea harvests. We summed event runoff in mm and converted sediment delivered in kg per metre of field width to t/ha using the modeled flow length. Across the 36 cases the event means and independently printed period summaries differed by at most 0.03 mm/yr of runoff and 0.0017 t/ha/yr of delivered sediment. These differences reflect output rounding. The field bands serve as checks on plausibility. The synthetic weather and soils lack a matched observed yield series for calibration.

[Annual harvests, runoff and sediment](https://raw.githubusercontent.com/rogerlew/wepppy/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261211_disturbed_palouse_annual/artifacts/annual.csv) · [Case receipts and on-site erosion](https://raw.githubusercontent.com/rogerlew/wepppy/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261211_disturbed_palouse_annual/artifacts/receipts.json) · [Replay instructions](https://github.com/rogerlew/wepppy/blob/a85501e4c5ad1f90043356c97569306f7fdd0056/docs/work-packages/20261211_disturbed_palouse_annual/tracker.md#reproduce-the-study)
