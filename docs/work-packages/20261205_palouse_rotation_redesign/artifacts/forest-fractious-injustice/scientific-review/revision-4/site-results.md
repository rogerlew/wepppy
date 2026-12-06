# Forest production results on the matched revision 4 release

All **14 supported management scenarios** and the rebuilt base watershed completed 1986–2024 on Forest. This includes reduced-N mulch-till treatment 212, which previously stopped on hillslope 138. The successful treatment produced all eight expected files on that hillslope, including its routing pass and complete daily soil chemistry. Each matched the independently qualified incident replay byte for byte. [Incident input and output hashes](incident-212-hill-138.json) · [Original numerical failure](../volatilization-failure.md)

Every scenario used the same 145 slopes and climate drivers, preserved the noncrop hill and applied its assigned crop, operations, fertilizer and mapped soil treatment to 144 agricultural hillslopes covering 764.010 ha. The independent audit verified all 2,175 native hillslope roles, all 15 watershed roles and 19,914,510 soil-layer days per target. Repeating the parent as child 222 reproduced all 432 farm chemistry, water and element files. [All scenario and outlet totals](scenario-results.csv) · [Audit receipts](render-and-repeat.json)

## What changed with reduced nitrogen

Each reduced treatment used exactly half its corresponding reference N application on the same dates. Within each pair the physical management and soil inputs matched. The table gives reference → reduced values. Sediment is material exported at agricultural hillslope outlets before channel routing. [Pairwise changes including N and P pathways](fertilizer-pairs.csv)

| Management (reference / reduced key) | Applied N, kg/ha/year | Wheat yield, t/ha per harvest | Field runoff, mm/year | Field sediment, kg/ha/year |
| --- | ---: | ---: | ---: | ---: |
| Wheat/barley/fallow, conventional tillage (201/211) | 46.7 → 23.4 | 1.58 → 1.15 | 41.29 → 44.29 | 1,892.40 → 2,347.04 |
| Wheat/barley/fallow, mulch tillage (82/212) | 46.7 → 23.4 | 1.47 → 1.06 | 27.97 → 32.50 | 185.60 → 455.29 |
| Wheat/barley/fallow, no-till (203/213) | 46.7 → 23.4 | 1.61 → 1.14 | 19.32 → 23.49 | 16.18 → 46.07 |
| Annual wheat/lentil, no-till (222/221) | 51.7 → 25.9 | 2.28 → 1.99 | 18.06 → 18.88 | 434.41 → 441.10 |
| Grain/lentil, 2 fallow in 10, no-till (231/232) | 39.3 → 19.6 | 1.79 → 1.45 | 15.56 → 17.95 | 9.63 → 11.31 |
| Grain, 3 fallow in 10, no-till (233/234) | 48.1 → 24.1 | 1.48 → 1.09 | 18.47 → 23.40 | 12.41 → 29.92 |
| Wheat, 5 fallow in 10, no-till (235/236) | 35.5 → 17.7 | 1.48 → 1.00 | 31.18 → 37.07 | 321.27 → 531.58 |

Reduced N lowered mean wheat yield and raised runoff and sediment in all seven pairs on this watershed. The existing nitrogen-stress feedback changes crop growth, crop residue and hence the physical water and sediment response. These simulations compare prescribed schedules under a common 39-year climate. On hill 48, denitrification accounted for 941.99 of the 966.81 kg N/ha increase in total gas under reference fertilizer over 39 years. More than half of simulated denitrification occurred when an affected layer held less than 60% of its field-capacity water. Using these magnitudes to advise on fertilizer efficiency or gaseous emissions needs field validation. [Nitrogen-stress control](native-ablation-review.md) · [Measured model pathways and moisture conditions](candidate-site-review.md)

## Why the sediment ranking needs context

The same February 24, 1986 storm supplied 46.1% of the 39-year field sediment under the no-till three-year cycle (203), and 77.4% under the no-till two-fallow-in-ten cycle (231). The climate starts in 1986. Removing the initial calendar year from the reported means gives 8.96 and 2.23 kg/ha/year, respectively. This calculation reaggregates the existing output. [First-year contributions and full-period means](initial-year-sediment.csv)

On January 10, 1995, winter wheat after lentil (222) had 15.5% interrill cover and exported 2,828.2 kg/ha. Winter wheat after fallow (203) had 52.9% cover and exported 29.8 kg/ha. The two-in-ten treatment (231) was in its fallow year, with 97.0% cover and 1.9 kg/ha sediment. These area-weighted observations cover the same 144 hills. Starting all agricultural hillslopes in the same rotation phase aligns cover with particular storms. Treat the rankings as site and period results when reviewing management. [Storm-level runoff, cover and sediment](sediment-events.csv)

Across the 14 targets that also completed on revision 3 (base and 13 scenarios), the largest changes in 39-year agricultural means between releases were 0.00865 mm/year of runoff, 0.588 kg/ha/year of sediment and 0.050 kg/ha per wheat harvest. The larger treatment contrasts in the table persist after correcting the numerical defects. [Per-target release differences](site-release-differences.csv)

## Conservation and the public comparison report

The live parent matched the independent N and P closure replays for all 144 agricultural hills. Across the fourteen scenario children, one complete ledger was explicitly replayed per treatment on common hillslope 48. All fourteen passed both original daily and full-period N and P limits. The nine baseline soil witnesses and every scenario witness also reproduced their predeployment candidate ledger and output hashes. [All parent hillslopes](production-baseline.md) · [Individual scenario ledgers](paired-nutrient-ledgers.csv) · [Changes from the corresponding revision 3 outputs](site-release-differences.csv)

The final Forest comparison showed the parent and all 14 children. All 135 reported aggregate cells agreed with the independent calculation within 1.42 × 10⁻¹⁴ in their reported units. The shared phase coverage over the full comparison was 3 barley years, 4 lentil years, 1 fallow year and 0 wheat years. The separate 233/234 report aligned 11 fully observed wheat, 16 barley and 11 fallow years over 144 hills. This shows how selecting comparable rotations recovers the wheat phase. The autumn seeding dose for the first simulated wheat harvest falls before the start of the weather period. [Report and native artifact verification](render-and-repeat.json)
