# Beta 5 revision 4 non-Palouse release regression

All 27 scenarios that passed the published beta 5 revision 3 passed revision 4. Twenty-five simulations enabled chemistry and passed the original daily and full-period checks for N, P and pesticide. Two chemistry-disabled controls completed without chemistry outputs. There were zero parse failures, mixed failures or new numerical failures. The 19 Indiana and Nebraska plot simulations retained the same reported storm runoff, sediment and nutrient-export predictions. All 189 physical output files matched revision 3 byte for byte. [Case metrics](non-palouse-r4-budgets.csv) · [Per-case file and ledger comparisons](non-palouse-r4-comparisons.json)

| Constituent | OFE-day records per binary | Records changed | Maximum absolute period residual, revision 3 (kg/ha) | Maximum absolute period residual, revision 4 (kg/ha) |
| --- | ---: | ---: | ---: | ---: |
| Nitrogen | 45,290 | 45,290 | 0.01242486 | 0.00038118 |
| Phosphorus | 45,290 | 32,914 | 0.00347054 | 0.00347054 |
| Pesticide | 45,290 | 0 | 0.0000000873 | 0.0000000873 |

The largest difference in any daily N inventory was 0.016123 kg/ha. Across all scenarios the largest change in cumulative N output was 0.000002986 kg/ha; gaseous N accounted for nearly all of it. Initialization retained the same P stock on every OFE. The largest daily P inventory difference was 0.0000009415 kg/ha in Oregon, and cumulative external P output changed there by 0.00000000518 kg/ha. Daily P application and sediment-bound P matched across all scenarios.

Independent tests of the two repairs identified stable organic N precision as the cause of the small P changes. The Colorado, Nebraska and Oregon cases used for isolation gave identical full ledgers and daily chemistry files under the combined repair and the stable-organic-N-only binary. The 100 mg/kg enriched-P stress case in both releases still printed an overflow marker in the fixed-width deep-layer stable mineral P field on 1,095 days. The full-precision ledger passed. There were no additional text overflows. The separate, artificial zero-CMN case lies outside these 27 scenarios. [Ablation, organic N–P coupling and inherited zero-CMN boundary](non-palouse-nitrogen-ablation.md)

## Reproduction

Use the frozen historical decks, same binary pair per revision and the original checker with relative tolerances `2e-6` daily and `1e-5` over the complete period. All 692 staged inputs, outputs, ledgers and metrics compared against the archived revision 3 run matched on a fresh replay. The revision 4 run used identical inputs. The CSV reports hillslope totals in kg except for area (ha) and the maximum absolute daily residual (kg/ha). The table above divides the period residual by hillslope area. The JSON lists differing daily fluxes and stocks, their largest absolute differences by constituent, and the date and OFE of each maximum. [Fixture construction and native checker](../../shared-solver-regression.md)

Revision 3 hillslope SHA-256 was `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad`. Revision 4 hillslope SHA-256 was `3a2f358bbc0e2cea794f7e2286824f7848940467fbd7ebb0f2cd8e294af3e0f1` from Forest `5e0e9702e` and WEPP-WQ `316eb7f3a`.
