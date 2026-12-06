# WEPP-WQ beta 5 for Linux

Select the matched `wepp_261204_wqbeta5` release for continuous hillslope water-quality runs. The revision 3 executables share Forest revision `012b046940bfc80fb3465aa97d5135b56df88df1` and pinned WEPP-WQ chemistry revision `de93921040d4efa812249a35b6cad5f2d34da129`. Use the paired watershed executable for routing and regenerate hillslope passes when switching release pairs.

The hillslope now reads its crop reference table once per process and dispatches dated management events from a per-OFE index. Invalid operation dates, unsupported operation codes and malformed required atmospheric fields produce explicit errors. Correct the input named in the diagnostic before retrying. Sparse pesticide identities are tracked from the first summary, including high-count cases that previously exceeded the summary dimensions. The emitted daily chemistry fields and binary Gregorian pass format follow the beta 4 contracts.

Use the ledger for per-OFE mass reconciliation. Revision 2 rejects malformed required soil parameters and fertilizer or pesticide database numbers before daily chemistry output. The diagnostic identifies the file, record, field and offending input. Forest continues to use strict handling of invalid profile geometry.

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
