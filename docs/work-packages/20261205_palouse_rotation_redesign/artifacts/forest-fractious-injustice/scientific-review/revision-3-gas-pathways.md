# Where the extra nitrogen went on Forest hillslope 48

The revision 3 annual-crop reference treatment (222) received an additional 1,008.77 kg N/ha over 1986–2024 compared with reduced fertilizer (221) on the same hillslope. The model predicted 966.83 kg N/ha more gaseous loss. Denitrification accounted for 942.01 kg N/ha of the increase, or 97.4%. Absolute reference gas loss averaged 111.04 kg N/ha/year. Field measurements would be needed to establish whether this magnitude is realistic for this site. The model groups denitrification products together, so these results cannot be used as a nitrous oxide emission estimate.

| Native N budget item, kg N/ha over 39 years | Reference | Reduced | Reference minus reduced |
| --- | ---: | ---: | ---: |
| Opening soil and plant stock | 14,920.39 | 14,920.39 | 0.00 |
| Fertilizer added | 2,017.53 | 1,008.77 | +1,008.77 |
| Wet and dry deposition | 56.70 | 56.70 | 0.00 |
| Biological fixation | 1,194.76 | 1,201.32 | −6.56 |
| N added to tracked stock from residue burial | 2,870.20 | 2,819.21 | +50.99 |
| Denitrification | 4,279.67 | 3,337.66 | +942.01 |
| Ammonia volatilization | 50.75 | 25.93 | +24.82 |
| Harvest removal | 1,620.24 | 1,548.83 | +71.41 |
| Runoff, sediment, lateral flow and bottom losses combined | 19.50 | 19.43 | +0.07 |
| Closing soil and plant stock | 15,089.74 | 15,074.90 | +14.85 |
| Closure residual (closing minus opening minus inputs plus outputs) | +0.3261 | +0.3719 | −0.0457 |

Both scenarios drew on a common starting N stock of 14,920 kg/ha and recycled residue N during the simulation. The reference treatment also fixed less N and returned more N via buried residue. The additional gas therefore describes the full modeled response to higher fertilizer on this field. The ledgers cannot identify which nitrogen atoms originated in applied fertilizer. Both individual revision 3 N period residuals exceeded the original allowance. The difference between their residuals explains 0.046 kg N/ha in the treatment contrast. [Revision 3 nitrogen precision investigation](nitrogen-precision.md)

## Verification

The input decks came from the two actual completed Omni scenario children on Forest. A copy of Forest source `012b04694` with the pinned WEPP-WQ revision `de9392104` wrote the two values immediately after `gas = volatilized + total(denitrification(:,ofe))` in `src/wepp_wq/forest_wq_budget.f90`. The instrument printed in 64-bit precision and preserved each treatment’s original daily nutrient ledger, chemistry, water and element file hashes. For each of the 14,245 dates per treatment, the sum of the two printed pathways agreed with ledger gas to within 10⁻¹² kg N/ha. The official printed daily layer chemistry rounds individual fluxes before export. Its rounded denitrification contrast was 941.98 kg N/ha. The table uses the native budget values. [Pathway, input and output receipts](revision-3-gas-pathways.json)

The soil routine permits denitrification when its water threshold is met. It computes removal from the existing nitrate stock with a rate that depends on temperature and soil carbon, caps removal at the available nitrate, and debits that nitrate from the soil. The budget and soil code account for the same transfer. This water-sensitive pathway merits calibration before using the simulated losses to advise on fertilizer rates. [Agronomic assessment](agronomic-interpretation.md)

## Moisture conditions during denitrification

At least one soil layer denitrified on every day of each 39-year simulation. On the reference field, 2,532.85 kg N/ha denitrified in layers holding less than 60% of their field-capacity water. That was 59.2% of the total. Under reduced fertilizer, the corresponding amount was 1,907.55 kg N/ha, or 57.2%. These two water-condition subsets differed by 625.30 kg N/ha, accounting for 66.4% of the extra denitrification. Changing the threshold would also change later nitrate availability, plant growth and water balance. The subset totals therefore describe the existing runs and do not predict the result of a changed threshold.

The source comment describes a 60%-of-field-capacity gate. The implementation compares 0.6 against `0.1 + 0.9 × sqrt(layer water / water at field capacity)`. This starts admitting denitrification at about 30.86% of the layer's field-capacity storage when temperature is above freezing. The lowest water ratio with positive denitrification on this hill was 46.85%. A second observation-only build recorded both native water stores and denitrification immediately after the nitrate debit for each positive layer-day. Its two complete nutrient ledgers were byte-identical to production. This is a consequential inherited wetness assumption for fertilizer interpretation on this site. Testing it against measured soil moisture and gaseous N losses would distinguish the modeled response from field performance. The SWAT theory underlying the rate also describes the threshold in terms of a nutrient-cycling water factor. [Process description](https://swatplus.gitbook.io/io-docs/theoretical-documentation/section-3-nutrients-pesticides/chapter-3-1-nitrogen/3-1.4-denitrification) · [Native layer-day bins](revision-3-gas-pathways.json)
