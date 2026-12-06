# Palouse Agriculture qualification of WEPP-WQ beta 5 revision 4

The 30-year study covers eight rotation and fertilizer treatments at Pullman, 36 regional tillage treatments, and one independently queued repeat. It compares the authorized combined revision 4 build against the archived revision 3 production runs. Both releases used the same 1,710 prepared soil, slope, climate, management and other inputs. The raw evidence includes all 180 executable traces. [Site and job receipts](jobs.csv) · [Revision 3 comparison population](../postvendor/results.md) · [Forest ablation protocol](https://github.com/wepp-in-the-woods/wepp-forest/blob/7967017d3428043784b65fc05e8cf3c3f1d0862e/docs/ablation/protocol.md)

## Verification from the vendored files

After canonical WEPPpy commit `0cd90c86a8` vendored the release, the same 45 projects ran again from a clean checkout containing that commit and the qualified Palouse implementation. The worker resolved both executable files and sidecars from that checkout. All 180 execution traces matched the Git-tracked hashes. Every one of the 1,710 input files, 1,305 raw physical and routing outputs, 45 native daily chemistry files and 44 full-precision nutrient ledgers matched the release candidate. The 88 daily and full-period constituent checks passed again. All six published frequency and regional result tables were byte-identical. [Fresh job IDs and UTC times](postvendor-jobs.csv) · [Vendor commits, hashes, repeated witness and raw archives](postvendor-qualification.json)

## Nitrogen and phosphorus budgets

**All 44 distinct treatments passed the original daily and full-period nitrogen and phosphorus checks.** Revision 4 resolved all 20 regional nitrogen failures on revision 3. The unchanged native checker applied the same daily and 30-year limits (relative tolerances of 2 × 10⁻⁶ and 1 × 10⁻⁵) to 10,957 days per constituent and case. The duplicate witness reproduced its primary's model inputs and accepted outputs across all 30 years. [Every signed residual, pass status and ledger digest](budgets.csv) · [Witness and checker provenance](qualification.json)

| Cohort and constituent | Revision 3 period passes | Revision 4 period passes | Largest absolute residual on revision 3 (kg/ha) | Largest absolute residual on revision 4 (kg/ha) |
| --- | ---: | ---: | ---: | ---: |
| Regional tillage N | 16/36 | 36/36 | 1.251298 | 0.002838 |
| Regional tillage P | 36/36 | 36/36 | 0.096576 | 0.096611 |
| Pullman fallow and fertilizer N | 8/8 | 8/8 | 0.110464 | 0.002048 |
| Pullman fallow and fertilizer P | 8/8 | 8/8 | 0.088515 | 0.088730 |

The eight Pullman cases retained their prescribed crop and fallow years, harvested exports, positive lentil fixation and paired Reference versus Reduced fertilizer rates. The annual applied N totals matched across releases in every study case. The maximum change in an annual phosphorus loss was 0.078 kg/ha for sediment-bound P and 0.007 kg/ha for runoff P at the Agriculture report's precision. All six reported pesticide fields matched. The Palouse study had no applied pesticide treatment. [Annual report measures](annual-impact.csv) · [Maximum daily constituent and budget-term differences](qualification.json)

## Crops, tillage and hydrology

All 900 harvests occurred on their original dates. Of the 900 printed yields, 899 matched. Year 20 spring barley on the conventionally tilled station 106152, soil 68563 case changed from 0.384 to 0.383 kg/m², a decrease of 10 kg/ha at the model's reporting precision. Feeding the earlier nitrogen-stress trace back into the revised crop model restored all 20 printed yields and all seven physical output files on this case. [Independent yield intervention](yield-outlier-control.json) · [Every treatment and harvest comparison](harvest-differences.csv)

Mean delivered runoff and sediment continued to increase from no-till through mulch till to conventional till in all 12 station–soil combinations, scoring years 4–30. Among 324 yearly comparisons, runoff had 301 strict orderings, 12 ties and 11 reversals in both releases. Sediment had 98 strict orderings, 200 ties and 26 reversals on revision 4, compared with 100, 198 and 26 on revision 3. [Tillage means and individual-year comparisons](regional-comparisons.csv)

The largest annual runoff change was −4.3732 mm in year 20 of Reference N, alternating fallow at Pullman (235). The largest annual sediment change was +0.01190 t/ha in year 19 of conventional tillage at station 454338, soil 68497. The largest absolute changes in the 30-year arithmetic means were 0.14731 mm/year for runoff and 0.000602 t/ha/year for sediment. The annual comparison CSV records sediment in kg/ha. [Annual-measure comparison by station, soil and treatment](annual-impact.csv)

## Why physical and phosphorus outputs moved

Revision 4 retains greater precision in stable organic nitrogen. The coupled model uses the resulting nitrogen stress to calculate crop growth and uses nitrogen-dependent rates in organic phosphorus mineralization and residue decay. In the two treatments with the largest annual hydrology changes, and in Reduced N alternating fallow (236), returning only revision 3's daily nitrogen stress to the crop model restored all seven original native hillslope files. Returning revision 3's two organic phosphorus rates as well restored every full-precision phosphorus ledger row. Supplying the old hillslope inflows to the revision 4 watershed executable restored all eight routed files in all three examples. [Paired intervention and routing receipts](qualification.json)

The two untreated hillslopes retained all their original physical file bytes in all 45 studies. These controlled runs test numerical behavior and treatment direction for the sampled climates, soils and managements. Field calibration requires independent observations. [Original study design](../../../../20261205_palouse_tillage_validation/package.md)

The Forest operator archive at `/workdir/palouse-tillage-qualification/` retains all 45 projects, the exact candidate pair, and all 44 full-precision native ledgers. The first queued production job started at 04:35:14 UTC on December 6, 2026, and the last finished at 04:45:03 UTC. Apply the frequency and regional commands in the reproduction procedure to the new prefixes `u4-frequency`, `t4-regional` and `t4-witness`. To regenerate the study-wide daily comparison, run `compare_nutrients.py` with the archived candidate and baseline ledgers, combined project root, paired job CSV and the desired JSON output. [Archive and software identities](qualification.json) · [Daily comparison verifier](compare_nutrients.py) · [Reproduction procedure](../reproduce.md)
