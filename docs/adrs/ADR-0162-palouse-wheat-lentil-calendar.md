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
