# Forest watershed science review before rebuild

This is the pre-rebuild baseline for the named Forest project `fractious-injustice`. Its logs identify WEPP-WQ beta 4. The 145 hillslopes used 145 distinct weather files covering 1986–2024, driven by the observed gridded series and the Pullman 2 NW station. The 144 farm hillslopes received the original wheat/barley/fallow, mulch till, Reference N management (key 82). The remaining hillslope, WEPP 62 / TOPAZ 312, retained land-cover key 22 and had no chemistry. [Runtime and project state](../before-rebuild.json) · [Verified backup](../backup-receipt.json)

The farm footprint is 764.0092 ha of the 767.9692 ha delineated hillslope area. The annual native loss report prints farm areas totaling 764.010 ha. Multiplying each chemistry OFE's printed length by width gives 764.0112 ha. These differences reflect report precision. The routed watershed outlet reports 769 ha of contributing area. The farm footprint spans nine SSURGO map units, with 402.84 ha in unit 68563 and 186.66 ha in unit 68570. [Per-hillslope inputs and areas](pre-rebuild-hills.csv)

Area-weighted farm precipitation averaged 586.1 mm/year. The driest calendar year was 2023 (409.1 mm) and the wettest was 1996 (901.2 mm). The 39-year means at individual farm hillslopes ranged from 561.8 to 607.6 mm/year. [Annual farm precipitation](pre-rebuild-precipitation.csv)

| Model output, 1986–2024 | Pre-rebuild value |
| --- | ---: |
| Farm hillslope runoff | 26.211 mm/year |
| Farm hillslope sediment yield | 174.861 kg/ha/year |
| Purchased N applied | 46.702 kg N/ha/year |
| N in runoff / sediment / below profile | 0.15289 / 0.45106 / 0.10907 kg N/ha/year |
| P in runoff / sediment / below profile | 0.04273 / 0.45448 / 0.00000 kg P/ha/year |
| Winter wheat / spring barley yield per harvested occurrence | 1.469 / 2.756 t/ha |
| Routed outlet water discharge | 973,501 m³/year |
| Routed outlet sediment discharge | 118.53 t/year |

Each farm hillslope completed 13 winter wheat harvests, 13 spring barley harvests and 13 fallow years. Crop yields are averages weighted by the modeled area of each harvested occurrence. Applied N comes from dated soil applications and the executed product grades. The farm runoff and sediment figures divide summed hillslope exports by the contributing farm area and the 39 years. Chemistry uses the daily surface or deepest modeled layer, as appropriate, and area-weights each complete hillslope series. The 144 farm hillslopes provided 19,914,510 daily layer records, with 6–10 layers over 14,245 days. A below-profile P value of zero is the precision of the daily output. This inventory did not measure the period nutrient-budget residual of the original executable.

The watershed outlet includes channel routing and nonfarm contributions. Its water discharge includes additional flow sources. Agricultural nutrient values in the table are field-edge or below-profile model outputs. Their relationship to measured stream loads requires separate observations and routing.

## Repeat the footprint check

Run the following command from this directory on the rebuilt parent or any completed Agriculture scenario. It verifies IDs, agricultural and chemistry selection, SSURGO unit, geometry area, annual modeled area, climate file bytes and slope file bytes for all 145 hillslopes. It resolves climate and slope from each native driver, including parent inputs referenced by Omni children. A mismatch gives the hillslope ID and field. The original native input fingerprint contains the beta 4 footprint. [Verifier](verify_footprint.py)

```bash
python verify_footprint.py /wc1/runs/fr/fractious-injustice --check pre-rebuild-hills.csv
```

For a fresh extraction from the retained original, run the same verifier with `--write` and a new CSV filename. The full original beta 4 hashes were `360f02bf08413fd0986925cbbe53d6e406b969525f5ee7b47e24d2a6e1611013` for the hillslope and `21f80735a618174ca4bcf5e2722b64ef4158d4fe5a3d7bb0c28811ab7a5d2073` for the watershed. Rebuilt scenario results require their own executable receipts and observed outputs.
