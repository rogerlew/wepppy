# Field-year evidence for Palouse Agriculture rotations

The following is the scientific source review. The operating beta uses simpler management calendars to represent fallow frequency and pair fertilizer treatments. [Operating decision](../../../adrs/ADR-0171-palouse-fallow-frequency-defaults.md)

## Selection

Use winter wheat → spring barley → harvested spring pea for annual cropping and winter wheat → managed summer fallow for alternate-year grain fallow. For occasional fallow, two numbered fields at Washington State University's Wilke Research and Extension Farm near Davenport, Washington, supply ten consecutive observed harvest years. Field 4 represents the diversified, two-fallow example. Field 7 represents the cereal-only, three-fallow example. Both experienced the same ten growing seasons in the inland Pacific Northwest intermediate-rainfall zone. Davenport is a regional analogue for the drier Palouse transition. These are research-farm histories, with no estimate of their frequency among Whitman or Latah County farms. [WSU site and rainfall setting](https://doi.org/10.7273/000006212)

## Observed transition histories

Read down a column to follow one field. Fallow means the report explicitly records no-till fallow during that harvest year. Autumn sowing for the next year's winter crop can occur in the same calendar year. DNS is dark northern spring wheat. WSU labels the first spring wheat on Field 7 HWSW.

| Harvest year | Field 4, four-year system | Field 7, three-year system |
|---|---|---|
| 2013, preceding year only | No-till fallow | Winter wheat |
| 2014 | Winter wheat | Spring wheat (HWSW) |
| 2015 | Spring canola | No-till fallow |
| 2016 | Spring wheat (DNS) | Winter wheat |
| 2017 | No-till fallow | Spring wheat (DNS) |
| 2018 | Winter wheat | No-till fallow |
| 2019 | Spring canola | Winter wheat |
| 2020 | Winter barley | Spring wheat |
| 2021 | No-till fallow | No-till fallow |
| 2022 | Winter wheat | Winter wheat |
| 2023 | Spring canola | Spring wheat |
| **2014–2023 total** | **8 crops, 2 fallows** | **7 crops, 3 fallows** |

**Source audit.** Join on the public plot/field number and harvest year. The 2013 report supplies the preceding crop or fallow. Use the retrospective and current-season entries in the 2018 bulletin for 2014–2018 and the 2023 bulletin for 2019–2023. The 2020 bulletin independently covers the overlap and identifies the September 2019 seeding of winter barley on Field 4. The next-season entries in each bulletin can be intentions. Only completed seasons enter the count. [2013 bulletin, Tables 9 and 11](https://rex.libraries.wsu.edu/esploro/outputs/report/WSU-Wilke-Research-and-Extension-Farm/99900502177301842) · [2018 bulletin, Tables 10 and 12](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4467-sku-TB64E.pdf) · [2020 bulletin, Tables 3, 11 and 13](https://wpcdn.web.wsu.edu/wp-extension/uploads/sites/2075/2021/07/TB76E-WSU-Wilke-Research-and-Extension-Farm-2020.pdf) · [2023 bulletin, Tables 24 and 26](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4774-sku-TB100E.pdf)

**Why preserve the exact crops?** Every managed fallow inside either decade was followed by winter wheat. Field 4 also had a spring oilseed and a winter barley phase. Substituting spring barley for winter barley would remove the autumn establishment and change cover through the wet season. Substituting pea for canola would introduce a legume predecessor and change the nutrient budget. The annual-cropping trial supplies independent local evidence for both spring barley and pea. [Field 4 operations](https://wpcdn.web.wsu.edu/wp-extension/uploads/sites/2075/2021/07/TB76E-WSU-Wilke-Research-and-Extension-Farm-2020.pdf) · [USDA Palouse field trial](https://www.ars.usda.gov/research/publications/publication/?seqNo115=67530)

## Evidence for the end members

| Family | Repeat unit by harvest year | Scientific basis |
|---|---|---|
| Annual, 0 fallow years per decade | Winter wheat → spring barley → harvested spring pea | Young and colleagues tested the three-year sequence over nine years in the Palouse. Carry the cycle through year 10 and into year 11. Autumn wheat follows harvested pea. [USDA field trial](https://www.ars.usda.gov/research/publications/publication/?seqNo115=67530) |
| Alternate-year grain fallow, 5 per decade | Winter wheat → summer fallow | The two-year sequence is well documented in low-precipitation inland Pacific Northwest dryland farming. Each wheat harvest follows a fallow year. Fallow weed control and seedbed preparation still need a treatment-specific operations record. [Schillinger, regional synthesis](https://doi.org/10.1002/agj2.20354) · [Two- and three-year field comparisons](https://doi.org/10.1002/agg2.20251) |

## Applying the sequences in WEPP

For an observed ten-year replay, initialize each field using its 2013 predecessor. Field 4 enters the window with winter wheat already seeded after fallow. Starting that crop in spring would change its exposure to winter runoff and erosion.

The records establish exact frequencies **within 2014–2023**. A four-year rotation with one fallow averages 2.5 fallows per decade. A three-year rotation with one fallow averages 3⅓. Moving the starting year can therefore change the ten-year counts. WSU's rotation labels alone cannot reproduce these two examples.

Repeating either decade indefinitely creates a new boundary. Field 4 would start its next winter wheat after spring canola, whereas the observed first wheat followed fallow. Field 7 would place spring wheat immediately after spring wheat, whereas its observed first spring wheat followed winter wheat. For a 30-year management, distinguish a repeated representative scenario from the observed decade. Explicitly review autumn seeding windows, residue carryover, predecessor-dependent N and the year-10 to year-11 operations before qualifying such a repeat. The CAF class supplies the transition family; the choice of a particular example as the interface default remains a modeling decision.

## Ten-year calendars for repeating simulations

Use different windows on the same two fields for a repeating scenario. Keep the common 2014–2023 window above for historical comparison. The repeating calendars below each have ten consecutive observed harvest years. Their final crop matches the actual crop species and planting season immediately before year 1. Both begin with a spring-sown crop, so the last harvest and the next planting have an intervening winter. The alignment of the two columns is model phase, not common historical weather.

| Model year | Two fallows — Field 4 (2015–2024) | Three fallows — Field 7 (2011–2020) |
|---|---|---|
| 1 | Spring canola | Spring wheat |
| 2 | Spring wheat | No-till fallow |
| 3 | No-till fallow | Winter wheat |
| 4 | Winter wheat | Spring wheat |
| 5 | Spring canola | No-till fallow |
| 6 | Winter barley | Winter wheat |
| 7 | No-till fallow | Spring wheat |
| 8 | Winter wheat | No-till fallow |
| 9 | Spring canola | Winter wheat |
| 10 | Winter wheat | Spring wheat |

**Field 4 closes on winter wheat → spring canola.** Winter wheat preceded the 2015 canola, and the 2024 harvest was also winter wheat. The 2024 report confirms the harvest at 54.3 bu/acre in both the four-year rotation history and production tables. This matters because the 2023 report listed 2024 as a future season, and a heading in the 2024 report also labels a spring-cereal entry “Field 4.” Use the numbered four-year field tables for attribution. Wheat stubble remains over winter before the spring canola planting. Within the decade, preserve both the autumn winter-barley planting after canola (years 5–6) and the autumn winter-wheat planting after canola (years 9–10). [2018 report, Table 12](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4467-sku-TB64E.pdf) · [2020 field operations, Table 3](https://wpcdn.web.wsu.edu/wp-extension/uploads/sites/2075/2021/07/TB76E-WSU-Wilke-Research-and-Extension-Farm-2020.pdf) · [2023 report, Table 26](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4774-sku-TB100E.pdf) · [2024 report, Tables 14, 17 and 18](https://pubs.extension.wsu.edu/product/wsu-wilke-research-and-extension-farm-operation-production-and-economic-performance-for-2024/)

**Field 7 closes on spring wheat → spring wheat.** The farm harvested soft white spring wheat in 2010, dark northern spring wheat in 2011, and spring wheat again in 2020. This makes the consecutive spring cereals across years 10–1 an observed kind of recrop; the 2013 report identifies the 2010 cropping change as part of cereal rye management. Model year 1 as spring wheat on spring-wheat stubble, with the recrop planting window and N budget. Every designated fallow in both schedules still leads into autumn-seeded winter wheat for the following harvest. [2013 report, Table 9 and footnote](https://rex.libraries.wsu.edu/esploro/outputs/report/WSU-Wilke-Research-and-Extension-Farm/99900502177301842) · [2018 report, Table 10](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4467-sku-TB64E.pdf) · [2020 report, Table 11](https://wpcdn.web.wsu.edu/wp-extension/uploads/sites/2075/2021/07/TB76E-WSU-Wilke-Research-and-Extension-Farm-2020.pdf)

**Carry field state through the join.** Matching the predecessor preserves the kind of residue and allows the observed planting season. Straw mass, stored water and mineral N still depend on weather, yield and earlier management. In both examples the historical predecessor to year 1 was wheat grown after fallow; the year-10 wheat in the loop follows a harvested crop. Use the actual year-10 harvest/residue management and carry the resulting residue, soil water and modeled N pools continuously into year 11. Use a predecessor-specific reference N budget supported by soil tests or regional guidance; avoid reapplying a fallow or legume credit at the join. These histories contain no legume phase. [WSU regional soil fertility guidance](https://files.extension.wsu.edu/em108-ch6.pdf#page=12)

**Acceptance before release.** Inspect a continuous 30-year prepared management and its native output. Verify six or nine fallow harvest years respectively; one dated harvest per cropped year; autumn seeding for the following winter harvest; and one application per scheduled fertilizer event, charged to its receiving crop. At both joins (10→11 and 20→21), inspect residue/cover, soil water and available mineral N across the last harvest, the intervening winter and the first spring planting, alongside any physical operations that change them. Verify that a new decade introduces no reset to first-year initial conditions. Inspect the first cycle separately for initialization effects. Keep annual wheat–barley–pea on its native three-year cycle and alternate wheat–fallow on its two-year cycle.

**Qualification still needed.** The two primary histories resolve crop identity, order and fallow years. WSU also publishes field-specific operations and production tables that can supply dates, implements and fertilizer inputs season by season. Trace those records before assigning a complete tillage label, reference-N program or reduced-N alternative. The earlier matrix assessed the existing wheat/barley/fallow catalog treatment; these field histories need their own generated-calendar and native-output checks.
