# Do Armored Bare outcrops shed more water than neighboring soils?

**The survey supports the concern. The current WEPP representation often reverses the expected contrast.** Of 38 adjacent pairs, 24 produced more surface runoff from the outcrop under ordinary Bare on both sides. Applying Armored Bare to the outcrop reduced runoff there in every pair. Only 12 outcrops still shed more than their Bare neighbors.

Roger Lew requested this assessment after a discussion with Erin Brooks. Completed on 2026-12-21 UTC. This is a controlled sensitivity experiment. No soil, management or model defaults changed. Security impact is low. Local read-only public survey data, CLIGEN and offline model runs require no dedicated security review.

[Site coordinates, stations and results](artifacts/sites.csv) · [Map points](artifacts/sites.geojson) · [Component evidence](artifacts/survey.csv) · [100-year comparisons](artifacts/contrasts.csv) · [Replay](artifacts/reproduce.md)

## What SSURGO says

All 38 outcrop components report lithic bedrock at **0 cm**. The pilot screens for surface rock, so this is partly a selection effect. Of the neighboring components, 16 report bedrock at 28–178 cm, median 76.5 cm. The remaining 22 have no reported bedrock restriction depth. No depth was imputed for those comparisons. The survey [defines Rock outcrop as exposed bedrock](https://directives.nrcs.usda.gov/sites/default/files2/1719847021/National%20Soil%20Survey%20Handbook%20%28entire%20handbook%29.pdf#page=650). Inclusions can contain soil. The mapped outcrop component share ranged from 70% to 100%.

Only 13 pairs had runoff classes on both sides. The outcrop ranked higher in 11 and lower in two. All 19 outcrop components with a hydrologic soil group were D. Runoff classes are ordinal interpretations that include terrain. They do not measure discharge. [Rainfall simulation in Mediterranean karst](https://pure.psu.edu/en/publications/controls-of-infiltration-runoff-processes-in-mediterranean-karst-/) found runoff from exposed rock and increased infiltration through fractures. A rock patch can shed water that subsequently infiltrates downslope. This study compares separate hillslopes and cannot estimate that transfer.

## Matched surface runoff

Each pair shares **100 years of daily CLIGEN weather** at the nearest station to its boundary. Each row gives equal weight to each site. Values are mean annual hillslope surface outflow in mm/year. Differences are outcrop minus neighbor. The control uses 20% grade on both sides.

| Outcrop / neighbor | Outcrop | Neighbor | Mean difference | Median difference | Outcrop higher |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bare / Bare | 472.9 | 386.3 | +86.5 | +61.9 | 24/38 |
| Armored Bare / Bare | 291.2 | 386.3 | −95.2 | −59.0 | 12/38 |
| Armored Bare / Armored Bare | 291.2 | 276.8 | +14.4 | +33.7 | 26/38 |

The last row tests soil properties under the same management. Applying the pilot to a neighboring soil is experimental. Removing years 1–2 left all three counts unchanged. Weighting the 35 unique stations equally gave +87.0 and −81.3 mm/year for the first two comparisons. Among the 19 pairs with the same generated sand loam texture on both sides, Bare differed by only +3.9 mm/year on average, and only one armored outcrop exceeded its Bare neighbor. Different soil textures and precipitation regimes matter. These sample means do not estimate national runoff.

![Site-paired runoff differences. The Armored Bare symbol lies below the Bare contrast in every pair.](artifacts/runoff.png)

**Slope sensitivity.** Both components reported representative grades for 27 pairs. Outcrop and neighbor medians were 45% and 15%. On exactly these pairs, changing from fixed grades to reported grades raised the Bare contrast from +82.9 to +117.5 mm/year (18 to 23 outcrops higher). The pilot contrast rose from −35.0 to −2.6 mm/year (10 to 13 higher). The survey slopes describe components across the unit. Actual grades at a specific contact can differ.

## Where the contrast changes

1. **The generated soil can be deep despite a zero-depth restriction.** In 34 of 38 outcrops, the model represented 1,800 mm of soil. Four reached 600 mm. Outcrops were shallower than neighbors in four pairs, equal in 21 and deeper in 13. Plant-available storage capacity was lower in 28 pairs. SSURGO reported surface sand in none of the 38 rock components. WEPPpy assigned sand loam and 10 mm/h surface conductivity to all of them. The generator [rounds the last included horizon bottom](../../../wepppy/soils/ssurgo/ssurgo.py#L1599) and the study engine extends and caps the modeled profile. An R horizon's recorded thickness can thus become modeled soil. The [200 mm boundary](../../schemas/soil-horizon-boundary-contract.md) alone does not explain this.
2. **Low plant water use can coexist with high total evaporation.** On identical outcrop soils, moving from Bare to Armored Bare cut the plant-side ET term from 168.6 to 19.4 mm/year but raised total ET from 231.1 to 349.2. The soil and residue terms increased from 62.5 to 329.8. Lateral flow increased by 36.5 and deep drainage by 26.4 mm/year. The engine partitions demand using leaf area and permits evaporation from the modeled surface layer. The plant term includes canopy interception. There is no measured rock evaporation in this comparison.
3. **Restoring the two management inputs reproduced Bare runoff.** From the pilot, restoring only maximum leaf area index from 0.1 to 9 raised runoff by 109.3 mm/year on average. Restoring only initial rill and interrill cover from 90% to 40% raised it by 25.1. Restoring both while retaining the lower rill erodibility raised runoff by 181.7 and reproduced Bare annual means in all 38 pairs at output precision. These effects interact.
4. **Shortening alone was inconsistent.** In the 34 deep outcrop profiles, shortening only the last input depth to 400 mm gave 600 mm runtime depth. The median runoff change was near zero, mean +9.4, range −128.5 to +309.5 mm/year. Nine sites changed by more than 1 mm/year. This checks the shallowest generated outcrop profile in this sample. Actual exposed bedrock could store much less water.

## Blackwood map unit 1652136

Its sampled Lake Tahoe survey contact with 1652042 is at 38.92427411° N, 120.16183433° W. The shared edge is 43 m. The nearest station is Glenbrook NV, 26.5 km away, with 416.4 mm/year simulated precipitation. These coordinates identify the sampled contact, not a Blackwood gauge or hillslope. SSURGO rates runoff Very high versus Low, and bedrock depth is 0 versus 125 cm. Runtime depth is 600 versus 1,600 mm. At matched grade, Bare runoff was 201.6 versus 200.0 mm/year. Armored Bare reduced the outcrop to 118.4. At survey grades of 43% and 50% respectively, the pilot comparison was 122.0 versus 205.9.

## Decision

Keep the erosion protection question separate from runoff calibration. The current pilot cannot reliably represent a high-runoff rock surface in this sample. Before changing defaults, test a restricted storage and evaporating area for exposed rock with an independently specified fracture pathway. Use local event runoff or plot observations to distinguish infiltration from connected runoff. The survey alone cannot prescribe those fractions. This assessment does not qualify a replacement parameterization or validate sediment response.
