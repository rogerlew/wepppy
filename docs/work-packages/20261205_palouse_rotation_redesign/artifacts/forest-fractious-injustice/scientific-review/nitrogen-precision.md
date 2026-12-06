# Nitrogen mass balance in the 39-year Forest Palouse run

The official 1986–2024 reference-N ledger for WEPP hill 48 gains 0.32613 kg N/ha beyond recorded inputs and outputs. Its period allowance is 0.21060 kg/ha. Both released revisions give the same N residual and totals on the same prepared hillslope. The production daily chemical, water, and element files were reproduced by the separate release audit.

## Cause

In WEPP-WQ at de9392104, `SRC/computeNutrientMineralization.f90` line 94 writes each daily transfer to `sol_orgn`, the single-precision stable organic N stock in each layer. Summing, in double precision, the discrepancy between each stored value and its mathematically requested update attributes +0.326902 kg/ha over 14,245 days to this one assignment on hill 48. The inventory imbalance across the entire mineralization stage is +0.327279 kg/ha. The numerical floor on active organic N never contributed mass in this case.

The diagnostic full native replay, including the production Forest coupling, reproduced the official hill 48 daily ledger byte for byte (SHA-256 `ff6ecdd91ff7084b7d4122e25ff6a7b12092d1890b6d0d719aa9b782368892c6`). Its largest absolute daily N residual was 0.000352 kg/ha. The period failure accumulates from repeated small transfers entering a large stock. The signed discrepancy can reverse with soil and weather.

| Production input or explicit private comparison | Released N residual | Rounding in stable organic N | Residual with 64-bit stable N | Released period limit |
| --- | ---: | ---: | ---: | ---: |
| Actual hill 48, 68563, reference N | +0.326131 | +0.326902 | −0.000332 | 0.210596 |
| Same hill, released reduced-N product rate | +0.371858 | +0.371569 | +0.000218 | 0.200064 |
| Actual hill 143, 68589, reference N | −0.882899 | −0.882977 | −0.000633 | 0.273431 |
| Prior regional 454338 / 68483 / 201 | −1.251298 | −1.247270 | −0.000803 | 0.278789 |
| Prior regional 106152 / 68483 / 82 | +1.072692 | +1.073949 | −0.002838 | 0.281445 |

All columns use kg N/ha over the entire simulation. The temporary precision comparison kept the same equations and inputs, widening the stable N stock and matching the ledger summation and two intrinsic kinds. Those diagnostic binaries ran only in private scratch. The two regional rows are the largest negative and positive period-N discrepancies in the retained 36-case matrix. Twenty of its 36 N budgets exceeded the period criterion. Independently, seven of nine representative baseline Forest hillslopes missed the N criterion, while all nine passed P.

## What this means for the fertilizer comparison

A matched 39-year comparison on hill 48 replaced the reference application with the released key 221 reduced rate on the same 20 seeding dates (34% fertilizer product, 296.69589429 versus 148.34794714 kg product/ha). It is a private counterfactual against actual key 222. It is separate from any user-run scenario.

- Released reference and reduced inputs totaled 2,017.53 and 1,008.77 kg N/ha. Modeled harvest export totals were 1,620.237 and 1,548.830 kg N/ha, a difference of 71.407. With 64-bit storage the difference was 71.432 kg N/ha. Both arithmetic variants produced the same difference in cumulative reported yield, +0.563 kg/m² from reference N.
- Modeled gas losses were 966.827 kg N/ha higher with reference N on the shipped solver and 966.805 kg N/ha higher in the diagnostic. Runoff N increased by 0.151 kg/ha under either precision. Bottom nitrate slightly decreased under reference N, by 0.0176 and 0.0149 kg/ha respectively. These are predictions for this one hill and period. Small differences in transport should not be used as general regional treatment effects.
- The hill-48 imbalance averages 0.00836 kg N/ha/year, versus 51.73 applied and 41.54 harvested each year. Attribution to roundoff explains the missed conservation criterion; the criterion still fails. Treatment comparisons and observed field performance are distinct questions.

Keep the existing acceptance criterion and record the N limitation for this released model. The nitrogen evidence supports a separately qualified shared-solver precision repair. It gives no basis for changing Palouse fertilizer rates, fallow frequency, or tillage conductivity.

The receipt identifies the two released hillslope executables, the private instrumented executable, both private arithmetic variants’ ledger hashes, matched reference and reduced input hashes, and each case’s flux totals. The regional CSV records results for all 36 cases. [Nitrogen precision receipt](nitrogen-precision-receipt.json) · [Regional budgets](../../corrected-qualification/postvendor/regional-budgets.csv)
