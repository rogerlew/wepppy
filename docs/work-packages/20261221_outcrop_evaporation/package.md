# Armored Bare runoff, evaporation and sediment

**Lowering the surface conductivity input from 10 to 1 mm/h raised surface runoff at all 38 outcrops.** Mean sediment delivery increased from 0.116 to 0.159 t/ha/year. That is 37% more than the pilot and 89% less than ordinary Bare. Limiting soil evaporation alone increased mean runoff, yet **24 of 38 sites produced less runoff**.

Completed 2026-12-21 UTC. This builds on the [matched outcrop study](../20261221_outcrop_neighbors/package.md) and the [Tall Grass and albedo comparison](../20261221_outcrop_grass_albedo/package.md). All treatments use the same 38 outcrop soils, 20% grade and 100 years of weather from each pair's nearest CLIGEN station. Each site gets one vote. No production parameters changed. Offline research using public data has low security impact and requires no dedicated security review.

[All treatments](artifacts/summary.csv) · [Main runs](artifacts/metrics.csv) · [ET and runoff components](artifacts/partition.csv) · [Surface conductivity](artifacts/surface.csv) · [Mineral cover](artifacts/mineral.csv) · [Replay](artifacts/reproduce.md)

## How much water and sediment leave the hillslope?

Runoff and actual evapotranspiration (ET) are means in mm/year. The median change and count compare each site with the current Armored Bare pilot. Sediment is mean annual delivery at the hillslope outlet. Bare and the pilot use their existing management settings. Each other row changes only the inputs or processes named, starting from the pilot.

| Case | Runoff | ET | Median runoff change | Higher runoff | Sediment (t/ha/year) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary Bare | 472.9 | 231.1 | +119.3 | 38/38 | 1.397 |
| Armored Bare pilot | 291.2 | 349.2 | — | — | 0.116 |
| Basal crop coefficient (Kcb) 0.25 | 378.6 | 201.1 | −9.9 | 14/38 | 0.138 |
| Soil evaporation demand at 10% | 388.7 | 198.0 | −6.9 | 14/38 | 0.145 |
| 10% demand, 600 mm profile, sealed bottom | 443.6 | 208.6 | +34.8 | 21/38 | 0.146 |
| No residue interception | 317.8 | 307.2 | +21.3 | 35/38 | 0.129 |
| No residue interception and 10% demand | 451.3 | 105.5 | +7.8 | 26/38 | 0.165 |
| Initial rill and interrill cover at 100% | 299.3 | 334.6 | −7.4 | 13/38 | 0.109 |
| Surface conductivity 1 mm/h | 462.9 | 244.7 | +129.1 | 38/38 | 0.159 |
| Surface conductivity 0.1 mm/h | 567.8 | 177.1 | +218.6 | 38/38 | 0.171 |

![Changes at individual outcrops. The two reduced surface conductivity cases raised runoff everywhere and increased mean sediment delivery.](artifacts/effects.png)

The 1 mm/h case added 37–429 mm/year of runoff per site. It also increased sediment delivery at **every** site relative to the pilot. The range of climates makes the mean a poor guide to any single outcrop. Dropping the first two years retained the runoff counts. Weighting the 35 stations equally gave +165.7 mm/year versus +171.7 with equal site weights. Standard Tall Grass neighbors averaged 42.7 mm/year. Both the pilot and the 1 mm/h case exceeded their matched Tall Grass neighbors at every site.

## Is the pilot transpiring too much?

The pilot already has low modeled root uptake. Separating the daily terms in the Rust engine gave **9.1 mm/year from roots**, 10.4 from canopy interception, 215.9 from the soil and 113.9 from intercepted water attributed to surface residue. Rounding accounts for the small difference from total ET. The usual Ep field combines uptake and canopy loss. The PMET Es field combines soil withdrawal and evaporation of intercepted residue water.

The model uses residue mass and cover to calculate interception. Treating mineral armor as protective cover can therefore carry a water cost. In a scratch experiment we removed just the residue interception demand. Soil evaporation rose by 71.1 mm/year, offsetting much of the 113.9 removed. ET fell by 42.0 and surface runoff rose by 26.7 mm/year. This bound assumes zero residue interception and leaves canopy and roughness intact. Actual rock can hold water in depressions.

Kcb affects both plant and soil demand. Reducing it from 0.95 to 0.25 lowered root uptake to 1.3 mm/year and canopy loss to 4.7. Applying a separate 10% multiplier to positive soil evaporation demand instead left uptake near 9.1 and reduced soil withdrawal to 64.7. The 10% multiplier is an experiment motivated by the pilot's 90% cover. Erosion cover alone cannot establish the fraction of area supplying evaporation.

## Why runoff can fall as ET falls

The 9002 saturation adjustment allows a wetter surface to increase effective conductivity. In all 24 cases where limiting soil evaporation reduced runoff, mean effective conductivity and lateral flow rose. With the adjustment disabled, limiting evaporation increased runoff at all 38 sites compared with the corresponding unadjusted controls. Disabling the adjustment itself reduced mean pilot runoff to 177.3 mm/year. It changes the starting condition substantially.

The sealed, shorter profile also illustrates why total surface discharge can mislead. With reduced soil evaporation demand, shortening and sealing raised mean surface discharge from 388.7 to 443.6 mm/year. The storm component **fell** from 344.6 to 316.5, while water returned from the soil rose from 44.1 to 127.1. The experiment did not create an equivalent increase in direct shedding from exposed rock. The shortened profile still contains 600 mm of modeled soil. Changing bottom conductivity is a drainage sensitivity only. It cannot represent fracture location or connectivity.

## Blackwood MUKEY 1652136

At the sampled Lake Tahoe contact with 1652042 (38.92427411° N, 120.16183433° W), Glenbrook NV weather supplied 416.4 mm/year. The pilot produced 118.4 mm/year of runoff. Limiting soil evaporation reduced it to 86.1 while lateral flow increased from 85.6 to 165.6 and effective conductivity rose from 0.30 to 0.54 mm/h. Removing residue interception alone raised runoff to 142.6.

The stock 1 mm/h case produced 246.7 mm/year of runoff and 0.0147 t/ha/year of sediment, compared with 0.0116 for the pilot and 0.2065 for ordinary Bare. The same conductivity with Kcb 0.25 gave 197.9 mm/year of runoff. These are separate single-plane simulations at a mapped contact. They do not predict Blackwood gauge discharge.

## Decision

Retain the approved conductivity and erosion settings in production. For field evaluation, compare the current pilot with the **1 mm/h surface input at unchanged Kcb and 90% cover**. It is the less restrictive of the two reduced inputs tested and consistently raised runoff. The 0.1 mm/h case nearly eliminated lateral flow, averaging 1.8 mm/year. Neither input was estimated from field observations.

Prioritize paired event runoff, sediment and evidence of connected fractures or downslope reinfiltration. Resolve how mineral cover should intercept water separately from its protection against erosion. The SSURGO designation, high runoff relative to grass and percentage reduction against Bare cannot establish an acceptable absolute sediment rate.
