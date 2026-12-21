# Does soil albedo change ET on Armored Bare outcrops?

**In the Disturbed runs tested here, changing soil albedo had zero effect on daily ET or runoff.** With the standard Tall Grass comparison, the armored outcrop produced more surface runoff at every site. The neighbor's soil settings explain most of that change in the comparison.

Completed 2026-12-21 UTC. This follows the [matched outcrop study](../20261221_outcrop_neighbors/package.md) using the same 38 adjacent SSURGO pairs, 35 nearest stations and 100-year CLIGEN sequences. These are model sensitivities. No production settings changed. Security impact is low for offline simulations of public data. No dedicated security review was required.

[Paired site results and coordinates](artifacts/sites.csv) · [Albedo tests](artifacts/albedo.csv) · [Runoff comparisons](artifacts/contrasts.csv) · [Run metrics](artifacts/metrics.csv) · [Replay and checks](artifacts/reproduce.md)

## Soil albedo and ET

At matched 20% grades we changed only soil albedo (`salb`) from 0.05 to 0.35 within each ET method and cover. These are deliberately broad sensitivity endpoints. Neither is a site estimate. Each site has equal weight. Values are mean annual differences, bright minus dark, in mm/year. ET sums the daily plant, soil and residue terms. The plant term includes intercepted water.

| ET calculation | Surface | ET change | Sites with lower ET | Runoff change |
| --- | --- | ---: | ---: | ---: |
| Penman–Monteith (PMET) | Armored Bare outcrop | 0 | 0/38 | 0 |
| PMET | Tall Grass neighbor | 0 | 0/38 | 0 |
| Without PMET | Armored Bare outcrop | −17.71 | 36/38 | +8.61 |
| Without PMET | Tall Grass neighbor | −39.95 | 38/38 | +5.60 |

With PMET, **every daily water-balance field matched** at both endpoints and at original soil albedo across 76 site and cover combinations. In WEPP Forest Rust 1.2.2, PMET uses a fixed shortwave multiplier of 0.77, equivalent to a reference albedo of 0.23. Soil albedo never enters this reference ET calculation. These 9002 files also have `ksflag=0`, which disables the soil frost calculation even with snow enabled.

Without the PMET file the model uses a different evaporation routine. It directly weights soil albedo with a vegetation value of 0.23 when leaf area is positive. Higher albedo reduces absorbed shortwave energy. Actual ET also depends on water availability and its history. Two outcrops had higher annual ET at the brighter endpoint (55683 and 56555). Median runoff change on Armored Bare was −2.14 mm/year despite the positive mean. Switching ET methods changes several processes and would require its own evaluation.

**Conditional frost effect.** At the Lake Tahoe Tall Grass neighbor, a separate PMET test with `ksflag=1` allowed albedo to affect the soil thermal balance. Increasing albedo raised days with frozen water from 6,184 to 6,346 over the century. Annual ET changed by +0.033 mm and runoff by +0.00012 mm. This single-site check cannot bound the effect elsewhere. The engine rejected enabling this flag alongside the Armored Bare saturation conductivity adjustment.

## Which neighbor represents the comparison?

At 20% grade, the armored outcrop averaged **291.2 mm/year** of surface runoff and **349.2 mm/year** of ET. The table changes only how the adjacent soil is represented. Differences are outcrop minus neighbor, in mm/year.

| Neighbor treatment | Neighbor runoff | Neighbor ET | Mean runoff difference | Median difference | Outcrop higher |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bare | 386.3 | 288.6 | −95.2 | −59.0 | 12/38 |
| Tall Grass management on Bare soil settings | 325.8 | 354.7 | −34.6 | −11.4 | 16/38 |
| Standard Disturbed Tall Grass | 42.7 | 529.9 | +248.5 | +189.4 | 38/38 |

Changing management first lowered neighbor runoff by 60.6 mm/year. Applying the Tall Grass soil lookup then lowered it by another 283.1 mm/year. That second step reduced runoff in all 38 pairs. The lookup changes surface conductivity and how it responds to saturation. Mean daily effective conductivity in the model rose from 0.58 to 27.02 mm/h between the last two rows. This sequence measures the combined soil settings under grass. It cannot isolate individual parameters or assign independent shares to vegetation and soil.

For the 27 pairs with reported grades on both sides, the mean Armored Bare minus Tall Grass difference was +182.1 mm/year at fixed grades and +170.1 at representative grades (207.9 versus 37.8). All 27 remained positive. Excluding the first two years preserved the counts. Putting Tall Grass on both soils as a diagnostic gave a median difference of just +0.05 mm/year at fixed grades and −0.01 at reported grades.

**Blackwood MUKEY 1652136.** At the sampled contact with 1652042 (38.92427411° N, 120.16183433° W), fixed-grade runoff was 118.4 mm/year on Armored Bare. The neighbor produced 200.0 under Bare, 160.2 with Tall Grass management alone and 1.1 under standard Tall Grass. The contact uses Glenbrook NV weather. These values describe simulated hillslopes, separate from observed Blackwood discharge.

![Site comparisons. Every standard Tall Grass neighbor produced less runoff than the armored outcrop. Only the alternative ET calculation responded to soil albedo at standard settings.](artifacts/comparison.png)

## Decision

Use standard Tall Grass as a vegetated reference where grass is plausible. Retain the control with the neighbor’s Bare soil settings to expose how much the lookup contributes. Land cover was assumed for this sensitivity test. The positive runoff contrast cannot establish that the model represents exposed rock correctly. The earlier finding that 34 outcrops reached 1,800 mm of modeled soil despite bedrock at the surface still applies.

Leave soil albedo alone for PMET calibration. To investigate excessive rock evaporation, prioritize the fraction of surface that can supply water to evaporation, shallow storage and fracture drainage. Test against local runoff and ET observations before changing defaults. Evaluate erosion protection separately.
