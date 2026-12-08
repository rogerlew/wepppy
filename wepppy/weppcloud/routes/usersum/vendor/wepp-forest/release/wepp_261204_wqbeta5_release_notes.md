# WEPP-WQ beta 5 for Linux

Select the matched `wepp_261204_wqbeta5` release for continuous hillslope water-quality runs. The revision 6 executables share Forest default-branch revision `cb4984d8a0d6fcf962e8d97efb3b36ca9886bc2a` and WEPP-WQ revision `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Use the paired watershed executable for routing and regenerate hillslope passes when switching release pairs.

The hillslope now reads its crop reference table once per process and dispatches dated management events from a per-OFE index. Invalid operation dates, unsupported operation codes and malformed required atmospheric fields produce explicit errors. Correct the input named in the diagnostic before retrying. Sparse pesticide identities are tracked from the first summary, including high-count cases that previously exceeded the summary dimensions. The emitted daily chemistry fields and binary Gregorian pass format follow the beta 4 contracts.

Use the ledger for per-OFE mass reconciliation. Revision 2 rejects malformed required soil parameters and fertilizer or pesticide database numbers before daily chemistry output. The diagnostic identifies the file, record, field and offending input. Forest continues to use strict handling of invalid profile geometry.

## Revision 6

[WEPP-WQ beta 5 scientific and engineering release report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/wepp_261204_wqbeta5_release-notes-r1.0.pdf) covers revisions 1–6, including the Indiana before-and-after calibration and the regional field comparisons.

Dry soil could convert ammonium to nitrate at the full wet-soil rate, even at the wilting point. Revision 6 restores a gradual increase from zero at wilting to full activity one quarter of the way to field capacity. In the Cook Farm conventional-tillage simulation, modeled gaseous N loss during ten rain-free days fell from 84.29 to 14.35 kg N/ha. Across the full 56 days the totals were 178.86 and 176.66 kg N/ha. This comparison isolates the change in timing. Cook has no measured gas series for those dates.

Tile drainage now respects the installed daily capacity on an hourly step. A continuous wet band reaching the pipe can also feed a free outlet above a deeper water table. The fix uses the active management drainage system and limits pipe flow to the available liquid water. In a controlled test with installed capacity of 1 mm/day, the old hourly calculation drained 0.272 mm in one hour. The corrected calculation limited that step to 0.0417 mm. Controlled profiles also verified activation and water removal. The magnitude of perched drainage in a particular field still requires site observations. This release uses the qualified nitrification and drainage equations. The exploratory carbon and denitrification formulations failed their acceptance criteria.

The final Linux pair was rebuilt from the merged sources with system GNU Fortran 13.3.0. Release binaries have their own hashes, recorded in their JSON sidecars. The build embeds source paths in diagnostic strings. The release reproduced all 54 plot predictions, 20 regional evapotranspiration comparisons and both Cook loss windows from the qualified build. The five-year tile water files matched the qualified build byte for byte in both daily and hourly modes. [Moisture equation and regression test](https://github.com/rogerlew/WEPP-WQ/blob/f2a99bf7906db066763f27a8f0bbb65ce84750c3/docs/decisions/nitrification-moisture.md)

The native suite finished with 1910 passed, 2 warnings. Both the standard and WQ builds passed all 34 watchlist cases. The pinned Python 3.12 interchange reader recovered all 25,570 unique Cook daily layer records for 2010–2016.

Regenerate hillslope passes and routed outputs together. To reproduce Forest revision 5, restore the executable pair and both sidecars from `6560e6aee`. [Moisture and field qualification](https://github.com/wepp-in-the-woods/wepp-forest/blob/cb4984d8a0d6fcf962e8d97efb3b36ca9886bc2a/docs/work-packages/20261206_weppwq_measured_fields/residue-carbon/results.md) · [Tile hydraulic controls](https://github.com/wepp-in-the-woods/wepp-forest/blob/cb4984d8a0d6fcf962e8d97efb3b36ca9886bc2a/docs/ablation/20261207_tile_drain_hydraulics/incident.md)

## Revision 5

Revision 5 corrects the handling of crop nutrients after harvest. In one 30-year Palouse run an autumn chisel buried about 6.7 metric tons of existing barley residue per hectare. The preceding harvest had already returned the straw's nutrients. The model then credited another 403.25 kg N/ha and 35.62 kg P/ha when the chisel buried it. It used the nutrient requirements of a young crop for harvested straw. The earlier budget could close because it recorded the artificial addition as an external source.

The corrected model still buries dry residue. It returns plant nutrients at harvest and adds zero external N and P during tillage. Holding soil, weather, crop calendar and fertilizer fixed, daily and full-period nutrient budgets closed, the artificial nutrient input disappeared, and the simulated year-19 barley harvest changed from 4.91 to 3.06 t/ha. A separate change to the daily output lets users read buried soil residue above 9,999.999 kg/ha. That field is the current stock in one soil layer, in kg/ha.

Affected runs can include direct drilling as well as mulch and conventional tillage. Rerun hillslopes and watershed routing before interpreting nutrient loss, erosion, crop yield or fertilizer comparisons. The correction establishes the source of the nutrients. Independent regional observations are still needed for calibration of grain and straw yields, particularly when fixed harvest dates differ from local crop maturity. [Palouse regional comparison and agronomy review](https://github.com/rogerlew/wepppy/blob/bc3385412a12ea842e07be56e5836463450923b6/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/study-report.md)

All 216 regional cases passed daily and 30-year nitrogen and phosphorus checks. Both default-branch executables are byte-identical to the study pair. To reproduce revision 4, restore both executables and their JSON sidecars from Forest commit `533174884`.


## Revision 4

[Scientific and engineering release report, revision 2.6 (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.6.pdf) covers the nitrogen investigation and the earlier beta field comparisons.

In spring soil just above 5 °C, two small nitrogen transformation weights could both round to zero. A hillslope could then stop while dividing ammonium loss between nitrate and gaseous nitrogen. Revision 4 evaluates that singular partition at higher precision. Positive rates retain both pathways, and invalid signed rates identify the OFE and layer. Stable organic nitrogen storage and its ledger readback also use double precision, preserving small daily changes over multi-decade runs.

More accurate nitrogen stocks can change crop nitrogen stress and, through crop growth, runoff, sediment and yield. Organic phosphorus mineralization and residue decay also use nitrogen. On the original hillslope, all 39 years completed with daily and period nitrogen and phosphorus budgets passing. Relative to a completed partition-only control, cumulative runoff increased by 0.205 mm and sediment by 0.142 kg. The 26 reported harvest yields matched. Independently exchanging only the nitrogen stress reproduced the physical output changes. [Incident evidence](https://github.com/wepp-in-the-woods/wepp-forest/blob/wepp_260430_negmeltfix_comparator/docs/ablation/20261206_fractious-injustice_p138_wq_nitrogen/incident.md)

| Role | Revision 4 SHA-256 |
| --- | --- |
| watershed | `0ddc851517c0a2f1ba8e8f39c7e344599c46a9ffabee1947e99eb7236e9f62d7` |
| hillslope | `3a2f358bbc0e2cea794f7e2286824f7848940467fbd7ebb0f2cd8e294af3e0f1` |

Across 27 independent controls outside the Palouse, the 25 chemistry cases passed the existing budgets and both disabled controls completed. All 189 paired physical files, pesticide ledgers and 19 reported storm predictions matched revision 3. Across the 135,870 ledger records, the largest absolute period nitrogen residual fell from 0.012425 to 0.000381 kg/ha. The largest period phosphorus residual remained 0.003471 kg/ha. The 100 mg/kg enriched soil control retains its previously reported fixed-width daily phosphorus field limit.

In the 45 production Palouse scenarios, all 1,710 prepared input files matched revision 3. All 36 regional tillage scenarios passed the daily and 30-year N and P budgets. Revision 3 had passed N in 16 and P in all 36. The largest absolute period residual in kg/ha fell from 1.251298 to 0.002838 for N and changed from 0.096576 to 0.096611 for P. All eight fallow-frequency scenarios passed both budgets in both revisions. Mean runoff and sediment retained the no-till, mulch-till, conventional-till ordering at each of the 12 station–soil combinations. Individual simulation years included ties and reversals in both revisions. The largest paired annual runoff difference was −4.3732 mm and the largest paired sediment difference was +0.011902 t/ha. Replaying the original nitrogen stress at both extremes restored the original hillslope physical files.

The complete native suite passed 1,909 tests. Both WQ and standard builds passed the 32-case permanent hillslope watchlist and role smokes. The chemistry smoke checked 3,285 finite dated layer outputs. The 13 input-reader controls matched all 117 output files and four routed controls matched all 83 files.

For reproduction with revision 3, recover both executables and their JSON sidecars from Forest commit `7967017d3428043784b65fc05e8cf3c3f1d0862e`. Verify the revision 3 hashes below and regenerate the hillslope passes and watershed outputs together. Saved runs select beta 5 by name, so retain the exact executable identity with simulation results.

## Revision 3

Revision 3 corrects phosphorus mass drift that accumulated during small daily exchanges between active and stable mineral stores. The stocks and exchanges use double precision. When two transfers draw from the same pool, their combined withdrawal is limited to the available phosphorus. Residue with no phosphorus now follows the limiting carbon-to-phosphorus response. The same solver runs for every hillslope with chemistry enabled. Phosphorus uptake, storage and export may differ from earlier revisions. Existing fertilizer inputs, output units, file formats and mass-balance acceptance tolerances carry forward. [Model decision and regression cases](https://github.com/rogerlew/WEPP-WQ/blob/de93921040d4efa812249a35b6cad5f2d34da129/docs/decisions/mineral-phosphorus-inventory.md)

| Role | Revision 3 SHA-256 |
| --- | --- |
| watershed | `f5fe1e69c488f3074c1d7a5d292dc87cbf5075a22341f9df16015209760f25af` |
| hillslope | `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad` |

Across 36 regional Palouse tillage cases, 36 passed the period phosphorus budget with revision 3, compared with 32 for revision 2. The largest absolute phosphorus residual fell from 0.821900 to 0.096576 kg/ha. Twenty of those 36 cases exceeded the period nitrogen tolerance on both revisions, with identical nitrogen residuals. These cases qualify the phosphorus repair and retain a nitrogen limitation for regional tillage validation.

In separate fertilizer controls, the three-year single-OFE Colorado and six-year 15-OFE Oregon fertilizer controls applied 9.269036 and 1.514961 kg P, respectively. Oregon also transported 12.3323 kg P between OFEs. The field-scale residuals improved from −0.007009 to −0.0000582 kg in Colorado and from +0.002712 to +0.000241 kg in Oregon. Nitrogen and pesticide residuals and all ordinary physical output files matched across revisions.

A broader comparison ran 25 non-Palouse chemistry scenarios and two controls with chemistry disabled. All 25 chemistry budgets passed, including a zero-P deck that stopped in revision 2. Indiana and Nebraska runoff, sediment and phosphorus event predictions matched at the published precision. All 182 paired physical files matched. In the enriched 100 mg/kg stress case, the fixed-width daily stable P field overflowed on both revisions. Its full-precision ledger remained finite. [Scenario inventory, units and reproduction](https://github.com/rogerlew/wepppy/blob/a376892be73b78a474d9c3f19eceb7748eaa9a20/docs/work-packages/20261205_palouse_rotation_redesign/artifacts/shared-solver-regression.md)

The three-layer depletion regression on a committed Colorado hillslope reproduces the floating-point exception with revision 2. Revision 3 completes all three years and passes the daily and period checks for every constituent. [Native regression](../tests/test_wepp_wq_phosphorus.py)

On the 13 valid input-reader decks, all 104 outputs outside the daily chemistry tables matched the prior release. All 13 daily chemistry files changed. On the three-year chemistry-disabled control, both executables matched all seven ordinary files, including the binary pass, from revision 2. Four chemistry-disabled routed watershed comparisons produced 83 byte-identical files across two- and three-hillslope watersheds, including year-2000 leap-day and year-2100 common-year cases.

The full Forest regression suite passed 1,906 tests. The additional three-layer depletion regression passed separately. The WQ and standard builds each passed all 31 hillslope watchlist cases and both host smokes. The chemistry smoke checked 3,285 finite dated layer records. The artifact policy and Linux ELF provenance checks passed for the release.

## Revision 2

Both roles retain the existing beta 5 filenames and the Palouse Agriculture preset continues to select the same executable ID. Identify the installed revision by matching the executable SHA-256 to its adjacent JSON sidecar. For a saved run, retain the sidecar or hash alongside the results to distinguish the revisions. [Numeric reader verification](../docs/work-packages/20261204_wq_numeric_readers/evidence/results.md)

| Role | Revision 1 SHA-256 | Revision 2 SHA-256 |
| --- | --- | --- |
| watershed | `52433117ada16dfa206bb6de045f378bcfeaca81fc32f6005b83e157c7d02b1e` | `2645ebea1dd2942575e5fe67a896c11b3be0dc08e13621ac63730b4403b1efa6` |
| hillslope | `274594c6ad182abc4335a7ec4af1011cd4493c3a882a4be5a1585d19050420e2` | `6aa8711fe2fc2f68b822e3327e5d5d4c527221d6824e1b4b1ac8fc7c9183f5e3` |

The revision 2 release build passed 1906 native regression tests, all 31 hillslope watchlist cases, both host smoke checks and the chemistry smoke check. Across 13 valid decks all 117 generated files matched revision 1. Five pesticide identity controls and the one-, four- and twelve-OFE routing and chemistry comparisons also matched. Forest’s worker replayed hillslope 33 with the qualified daily chemistry hash and produced 36,520 parquet rows.

## Rollback

To reproduce revision 2, restore both beta 5 executables and both JSON sidecars from Forest commit `8a0ff0b3d90f46b7d34b3019d4077cafde8c2ae5`. To reproduce the first beta 5 build, restore both executables and their sidecars from Forest commit `900618dea8bc8446d2da0f3a5db316f0d3db62ee`. To roll back to beta 4, restore the selection to `wepp_261202_wqbeta4` for both roles. Rerun affected hillslopes, watershed routing and interchange together. Preserve the inputs, diagnostics and candidate outputs used to investigate a discrepancy. Beta 4 has the earlier input-validation and pesticide-accounting behavior. [Qualification results, timing and artifact inventories](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md)

## wepp1 NFS replay

On December 4, 2026 at 22:31 PST, wepp1 replayed the 10-year `neutral-vapor` hillslope 33 deck with the original beta 5 hillslope executable. Each process had its own NFSv4 input and output directory. Elapsed time covers native execution. All 17 runs matched the nine qualified file hashes, including the daily chemistry and hillslope pass files.

| Concurrent processes | Beta 5 elapsed seconds per process, in batch order | Median | Earlier beta 4 median |
| ---: | --- | ---: | ---: |
| 1 | 4.46, 3.68, 3.52, 3.36, 4.07 | 3.68 s | 18.23 s |
| 4 | 5.30 / 5.17 / 5.33 / 5.05, 5.12 / 5.79 / 5.20 / 4.84, 5.04 / 4.32 / 5.22 / 4.47 | 5.15 s | 31.13 s |

Beta 4 medians come from the earlier qualification run on the same deck and host. [Qualification measurements and method](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md#supplementary-nfs-and-worker-validation)
