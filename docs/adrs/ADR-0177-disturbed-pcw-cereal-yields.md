# ADR-0177: Standard WEPP cereal yields for the Disturbed PCW rotation

Status: Accepted for local qualification

Date: 2026-12-11

## Decision and provenance

In the December 11 workspace discussion (Pacific time), the project operator requested tuning winter wheat and spring barley for all three Disturbed PCW tillages. The operator and Codex participated. Codex selected the fitting fixture and coefficients and implemented the change. Erin Brooks supplied the source managements and productive-field wheat comparison. The barley comparison comes from the local WSU rotation trial. [Field evidence](../work-packages/20261210_palouse_beta6_integration/artifacts/field-calibration.md)

## Parameter change

For Disturbed keys 223, 225 and 227, set the biomass energy ratio (BEINP) in the physical wheat plant from 35.00196 to 22 and in the barley plant from 35 to 22. Each key points to a derived single-OFE management alongside its original source. The change is specific to the US Disturbed catalog. The native model uses these values during crop growth, so the replay also measures changes in runoff, soil loss, sediment delivery and the subsequent pea crop.

## Fit and alternatives

We used the same 30-year Pullman climate and Palouse silt loam (68563) as the reference table. We aimed near the midpoint of Erin’s productive-field wheat band (100 bu/ac) and the midpoint of the local barley comparison (about 94 bu/ac). There is no landscape position assignment for the separate clay-ridge wheat band. A shared value per crop allows the tillage calendars to explain differences between treatments. The existing Palouse guidance identifies BEINP for biomass tuning. Changing harvest index would also change grain allocation, for which these fixtures provide no matched observations. Changing the shared PCW sources would also alter the Palouse Agriculture preset. [Crop parameter precedent](ADR-0176-palouse-soil-crop-calibration.md)

| Pullman 68563, ten harvests per crop and tillage | Conventional WW / SB | Mulch WW / SB | No-till WW / SB |
|---|---:|---:|---:|
| Original, bu/ac | 172.2 / 155.2 | 175.9 / 158.4 | 177.8 / 168.8 |
| BEINP 20 for both, bu/ac | 87.4 / 80.7 | 88.8 / 82.1 | 89.8 / 86.4 |
| BEINP 22 for both, bu/ac | 98.9 / 91.0 | 100.5 / 92.6 | 101.5 / 97.8 |

## Evidence, limits and rollback

The report compares individual harvests with the field bands and summarizes the fresh 36-case standard-WEPP replay. Repeated synthetic years across treatments and soils do not constitute matched field observations. This is a fit to cereal yields on a productive-field basis. Its predictive accuracy for clay ridges, residue, runoff and sediment requires other measurements. To recover the original study, restore the three source-file paths and matching CSV entries from afff39db6, rebuild landuse and WEPP inputs, then rerun. Preserve existing run outputs when comparing revisions. [Regional report and native receipts](../work-packages/20261211_disturbed_palouse_annual/artifacts/report.md)
