# ADR-0173: Nutrient accounting when tillage incorporates residue

Date: 2026-12-06

## Decision and provenance

The project owner authorized native release qualification in the Palouse Agriculture implementation discussion on December 6 (Pacific time) and questioned whether more than 10 t/ha could be incorporated in one event. Codex implemented the candidate. A separate agronomy reviewer checked the consumed management, native crop and residue stocks, unrounded nutrient ledger and response to the correction. This is a Forest WEPP-WQ host decision.

Count the nutrients taken up by a crop once. At grain harvest, the coupled model exports grain N and P and returns the remainder to fresh organic soil pools. A later drill or chisel pass moves existing dry matter into the soil. It contributes zero new N or P from outside the modeled field. Keep the existing buried dry-mass transfer and its allocation by soil depth. Retain the external-input column in the budget for compatibility and report zero for this internal operation. Existing fertilizer, deposition, fixation, grain export and initial soil pools keep their respective accounting rules.

## Evidence and alternatives

On Pullman climate and Walla Walla silt loam, the conventional three-fallow Reference case raised modeled buried dry residue in the top 100 mm from 4,149.899 to 10,753.269 kg/ha. A native daily plant replay accounted for about 6.7 t/ha moved out of standing and flat residue. In the same event, the model multiplied the dry transfer by early-season living crop N/P demand fractions (0.0600 and 0.00530). It booked 403.248 kg N/ha and 35.620 kg P/ha as external inputs although no nutrients were imported. The earlier barley harvest had already returned approximately 41.37 kg N/ha and 20.40 kg P/ha after grain export. Both the soil pool and external ledger received the second credit. Historical budget closure alone therefore missed the defect. [Agronomy review](../work-packages/20261206_palouse_fallow_tillage/artifacts/agronomy-review.md)

Widening the two numeric display fields recovers the buried stock after large passes, but leaves the erroneous nutrient credit. Substituting mature straw concentrations still credits an internal transfer twice. Artificially capping residue changes physically accounted dry matter. A model that tracks nutrients in separate standing, flat and buried residue pools could defer return until decomposition. It would require new states and additional validation.

## Scope and verification

The correction applies to physical residue incorporation under the Forest chemistry host, including the seed slot under no-till. Adding physical mulch through management alone does not specify the N/P content of an imported amendment. Use the validated nutrient input paths to represent external nutrient loads. The modeled timing of nutrient return, transfer of nutrients from perennial forage, and residue chemistry under grazing have separate limitations. Interpretation of absolute crop yields, biomass and N rates still requires field observations.

Compare the 30-year daily and full-period N/P budgets, all source terms, native harvests, residue transfers, crop phases, and runoff and sediment response under the same weather and inputs in the [regional study](../work-packages/20261206_palouse_fallow_tillage/package.md).
