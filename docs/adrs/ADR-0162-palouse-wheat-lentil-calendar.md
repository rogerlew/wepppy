# ADR-0162: Palouse winter wheat and spring lentil calendar

Status: Accepted for the experimental treatment

Date: 2026-12-02

## Context and decision

Use this two-year calendar for the wheat–lentil fertilizer comparison. Both N levels share one physical management. Month and day describe a non-leap year. WEPP uses the day of year shown.

| Rotation year | Operation | Nominal date | Model day |
| --- | --- | --- | ---: |
| 1 | Drill spring lentils | April 25 | 115 |
| 1 | Harvest lentils | August 25 | 237 |
| 1 | Drill winter wheat | October 15 | 288 |
| 2 | Harvest overwintered wheat | August 15 | 227 |

After wheat harvest, carry residue through winter and return to spring lentils in year 3. Keep the autumn seeding in the preceding lentil calendar year when assigning fertilizer to the wheat crop.

## Evidence and alternatives

The Hangman management provides the two drilling dates. Its original wheat harvest collides with autumn planting in WEPP. The earlier diagnostic calendar corrected wheat harvest to day 227, matching the regional intermediate-precipitation WEPP rotation. A WSU trial near Pullman planted winter wheat October 15 and harvested August 12 the next year. The same study at Almota planted October 8 and harvested August 4. These paired observations support the selected wheat season. The study reported drought and marginal stands, so its dates provide a regional example. [WSU field study, table 1](https://wpcdn.web.wsu.edu/cahnrs/uploads/sites/16/Seed-Bank-Management-for-Italian-Ryegrass-in-Eastern-WA.pdf#page=3)

The diagnostic calendar retained the source lentil harvest on September 15 (day 258). For a representative comparison, move that harvest to August 25. Pullman lentil trials document April 20 to August 18 in 2010 and May 6 to August 25 in 2011. A later planting on May 16 in 2018 ran to September 5. The recommended dates retain the Hangman spring drill operation, put harvest after the day-232 surface operation and leave 21 days before the day-258 harrow pass. They are regional modeling assumptions. The Hangman field history supplies crop labels without event dates. [USDA 2010 trial](https://www.ars.usda.gov/ARSUserFiles/20902000/ProgressReport/2010DryPeaLentilChickpeaandWinterLegumeProgressreport.pdf#page=47) · [USDA 2011 trial](https://www.ars.usda.gov/ARSUserFiles/20902000/ProgressReport/2011%20Progress%20report.pdf#page=48) · [WSU 2018 trial](https://wpcdn.web.wsu.edu/cahnrs/uploads/sites/16/Chickpea-and-lentil-seeding-rate-study.pdf)

## Validation and recovery

Expand the [approved physical management](../../wepppy/wepp/management/data/Palouse/spring_lentil_nt_winter_wheat_mt_1.man) through six years using the p962 deck and beta 2 executable from the diagnostic run. The lentil harvest uses day 237 and the harrow retains day 258. The native log repeated the sequence 115 → 237 → 288 → following-year 227 three times. The 2008–2013 harvest outputs in kg/m² were 0.120, 0.113 and 0.129 for the lentil proxy and 1.044, 0.606 and 0.830 for wheat. These results verify that WEPP executes the approved sequence. Field yield calibration and the fertilizer comparison require separate evidence. Revisit the individual dates if field records become available. The earlier calendar is retained for replay. [Diagnostic management and run setup](../work-packages/20261202_palouse_agriculture/artifacts/20261202_wheat_lentil.md)

## Decision provenance

In the Palouse Agriculture implementation conversation on December 2, 2026 (Pacific), the interface owner requested a defensible planting and harvest schedule. Codex selected and tested the candidate dates. The interface owner approved the four dates for both fertilizer levels.

## Fertilizer comparison and beta 2 limitation

On December 2, Codex implemented the requested 45 and 90 lb N/ac comparison as experimental keys 221 (Reduced) and 222 (Reference). Each uses the same physical management, fall seeding day 288 and zero fertilizer on spring lentils. Model surface-broadcast ammonium nitrate at wheat seeding. Broadcast placement is an assumption transferred from the tilled Pullman treatment. The Hangman file records drilling and a prior chisel pass without specifying fertilizer placement. The common residue-burial approximation puts buried material in the first 100 mm even though the chisel reaches 102 mm. These assumptions apply equally to both rates. [Pullman trial and northern Idaho crop budgets](../schemas/palouse-agriculture-mvp.md#fertilizer-programs)

The Palouse fertilizer table uses local row 5 for 34-0-0 ammonium nitrate, 0.34 mineral N by mass and half of that N in ammonium form. The packaged row has its own identity because the original SWAT grade record does not represent both forms. Native crop row 32 contains SWAT2012 LENT (source row 60) for the physical pulse proxy. The native reader indexes records by position and evaluates every preceding row. Loading unrelated intermediate records caused an arithmetic failure during crop initialization. Wheat uses native row 28. [Ammonium nitrate analysis](https://www.manitoba.ca/agriculture/crops/soil-fertility/soil-fertility-guide/nitrogen.html) · [Nitrogen forms](https://cdn.saffire.com/files.ashx?f=ec1423.pdf&rid=OWGL#page=7)

On Hangman p962, both generated physical files had SHA-256 `d12213f7d4a86dc4022de84c80d549410d48ab4dea4162d29292236aee7486a6`. Each native N ledger recorded exactly three day-288 applications and the six-year N and P budget checks passed their numeric tolerances. Both runs produced six positive physical harvests, yet the native N and P ledgers recorded zero nutrient export at harvest. The six previously tested wheat–barley–fallow treatments also recorded zero harvest N. This blocks interpretation of nutrient losses and beta acceptance for both rotation families. [Dated N inputs and period ledger](../work-packages/20261202_palouse_agriculture/artifacts/20261202_wheat_lentil_wq.csv)

The Forest host at revision `c20180723a47efd58194766ac5c2f76365b49c6e` clears the harvested crop's live biomass in `src/ptgra.for` after calculating physical yield. Its later call to chemistry in `src/contin.for` passes that cleared biomass. On day 227 the log also records the switch to the next crop before chemistry reads the active harvest date. Moving a fertilizer event or editing the approved calendar cannot recover exported grain nutrients. Recheck every physical harvest against both nutrient ledgers when a corrected native build is available.

The owner authorized local native validation. Forest candidate `eb6f3db88` passes the physical harvest mass and owning crop phase into chemistry. All eight tested treatments exported both nutrients on every expected harvest date. The packaged beta 2 binary retains the limitation above. [Local candidate results](../work-packages/20261202_palouse_agriculture/artifacts/20261202_candidate_harvest_budget.csv)

The beta 3 mixed-watershed replay reproduced six harvest exports under both fertilizer programs with the approved calendar. At the same hillslope, reduced and reference N produced 566.11 and 616.74 kg harvested N over six years. These are model outputs. The field accuracy of either program remains uncalibrated. [Mixed watershed budgets](../work-packages/20261202_palouse_agriculture/artifacts/20261202_mixed_watershed.csv)
