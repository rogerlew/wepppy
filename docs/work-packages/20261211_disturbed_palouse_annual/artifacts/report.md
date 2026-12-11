# Annual winter wheat, spring barley and field pea in Disturbed WEPP

All three PCW tillages produced grain in each of 30 simulated years. **Wheat and barley yields were too high against the Pullman field criteria.** Pea generally fell within the observed Pullman range, although the modeled no-till advantage at Moscow was much larger than the field trial found. These results support running Erin Brooks’s rotations in the Disturbed interfaces and identify limits on interpreting their yields.

## Regional means across twelve climate–soil combinations

Grain yield is reported in market bushels per acre (bu/ac) per harvest, at 13% moisture for winter wheat, 14.5% for spring barley and 16% for field pea. Each crop mean includes 120 harvests per tillage, including the initial wheat crop. Runoff, on-site erosion and outlet sediment are annual means across 360 land-years per tillage. Each site receives equal weight.

| Disturbed key | Tillage | Wheat (bu/ac) | Barley (bu/ac) | Pea (bu/ac) | Runoff (mm/yr) | On-site erosion¹ (t/ha/yr) | Outlet sediment (t/ha/yr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 223 | Conventional | 153.5 | 156.4 | 26.1 | 53.9 | 0.097 | 0.0964 |
| 225 | Mulch till | 155.7 | 157.4 | 26.1 | 43.6 | 0.022 | 0.0219 |
| 227 | No-till | 159.7 | 167.2 | 51.6 | 13.6 | 0.000 | 0.0010 |

¹ WEPP’s on-site measure averages soil loss over the parts of the slope with net detachment. It prints to 0.001 kg/m²/yr, equivalent to 0.01 t/ha/yr per case. All twelve no-till cases printed zero at that precision. The outlet column uses event sediment over the whole contributing area and resolves small deliveries. These two measures have different spatial denominators.

## Pullman on SSURGO map unit 68563

Each crop mean covers ten harvests on Palouse silt loam. All three tillages used identical climate, slope and soil inputs.

| Disturbed key | Tillage | Wheat (bu/ac) | Barley (bu/ac) | Pea (bu/ac) | Runoff (mm/yr) | On-site erosion (t/ha/yr) | Outlet sediment (t/ha/yr) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 223 | Conventional | 172.2 | 155.2 | 15.4 | 64.1 | 0.10 | 0.0969 |
| 225 | Mulch till | 175.9 | 158.4 | 15.4 | 48.8 | 0.02 | 0.0169 |
| 227 | No-till | 177.8 | 168.8 | 34.2 | 14.5 | 0.00 | 0.0010 |

## How the yields compare with field evidence

The Palouse Agriculture study compares Pullman wheat with Erin’s grower bands and spring crops with the WSU rotation trial. Here the comparisons include all four soils and all ten harvests per crop at each station. WEPP prints dry mass. We used 52.2 lb dry grain per market bushel for winter wheat, 41.04 for spring barley and 50.4 for pea. The WSU trials did not specify harvest moisture. Their bushel comparisons below assume the study’s reporting moisture of 14.5% for barley and 16% for pea. [Field evidence and observation ledger](../../20261210_palouse_beta6_integration/artifacts/field-calibration.md)

| Pullman check | Field comparison | Standard WEPP result |
|---|---|---|
| Winter wheat | Productive fields 90–110 bu/ac, clay ridges 40–50 bu/ac | All 120 harvests exceeded 110. Tillage means ranged from 173 to 178 bu/ac. |
| Spring barley | About 73–114 bu/ac at the reporting moisture | All 120 harvests exceeded the upper bound. Tillage means were 159–169 bu/ac. |
| Field pea | About 4–43 bu/ac at the reporting moisture | 116 of 120 harvests fell in range and four exceeded it. Conventional and mulch till each averaged 16 bu/ac, no-till 34. |

At Moscow the modeled pea means were 15.9 bu/ac for conventional and 35.9 bu/ac for no-till, a 125% increase. The published STEEP comparison across two rotations found about 24.0 and 24.2 bu/ac respectively if the trial grain was at 16% moisture, about 1% apart. The PCW no-till calendar sows pea 25 days earlier and harvests five days later. Climate, field history and soil also differ between the experiment and simulation. The modeled difference cannot establish a field response to tillage alone. La Crosse contributes to the regional means and has no local yield target in the Palouse criteria. [Moscow trial and calendar comparison](../../20261210_palouse_beta6_integration/artifacts/field-calibration.md#field-checks-for-barley-and-pulses)

## Study design and verification

The three CLIGEN station climates are La Crosse (454338), Pullman (456789) and Moscow (106152), with seed 26109. Each used Walla Walla silt loam (68497), Palouse silt loam (68563), Thatuna silt loam (68483) and Naff–Palouse complex (2487278). The single overland flow element has a 135.9 m flow path and 12.149 ha of modeled area. For each site we used the reference study’s surveyed-conductivity soil (donor 227) for all three tillages. This isolates the physical management differences under a common soil, as the Disturbed entries do not select Palouse-specific conductivity or fertilizer treatments. The archived revision 6 study also varied surface conductivity and nitrogen program. Its tillage means answer a different question. [Revision 6 regional report](../../20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md)

The run loaded each key through the Disturbed catalog, expanded its calendar to 30 years, applied donor tilled bulk density, and prepared crop names with the agriculture crops evapotranspiration coefficients. The standard executable was wepp_261210_hill revision 2. The standard and WQ executable names in this release share a binary digest. The standard invocation used a fresh directory with no WQ controls, chemistry files, fertilizer schedule or WQ environment settings. This study covers standard hillslope simulations using the catalog and regional fixtures.

The 36 runs produced 1,080 positive harvests in the expected crop order, with October–December live wheat biomass after all 360 pea harvests. We summed event runoff in mm and converted sediment delivered in kg per metre of field width to t/ha using the modeled flow length. Across the 36 cases the event means and independently printed period summaries differed by at most 0.04 mm/yr of runoff and 0.0012 t/ha/yr of delivered sediment. These differences reflect output rounding. The field bands serve as checks on plausibility. The synthetic weather and soils lack a matched observed yield series for calibration.

[Annual harvests, runoff and sediment](annual.csv) · [Case receipts and on-site erosion](receipts.json) · [Replay instructions](../tracker.md#reproduce-the-study)
