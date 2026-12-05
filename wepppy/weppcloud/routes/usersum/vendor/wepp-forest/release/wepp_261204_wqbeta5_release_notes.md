# WEPP-WQ beta 5 for Linux

Select the matched `wepp_261204_wqbeta5` release for continuous hillslope water-quality runs. The revision 2 executables share Forest revision `288f15e2bea261950ef022d452faf5dfa23f96bc` and pinned WEPP-WQ chemistry revision `d9f50977140e1f66618529a193024da3014ca085`. Use the paired watershed executable for routing and regenerate hillslope passes when switching release pairs.

The hillslope now reads its crop reference table once per process and dispatches dated management events from a per-OFE index. Invalid operation dates, unsupported operation codes and malformed required atmospheric fields produce explicit errors. Correct the input named in the diagnostic before retrying. Sparse pesticide identities are tracked from the first summary, including high-count cases that previously exceeded the summary dimensions. The emitted daily chemistry fields and binary Gregorian pass format follow the beta 4 contracts.

Use the ledger for per-OFE mass reconciliation. Revision 2 rejects malformed required soil parameters and fertilizer or pesticide database numbers before daily chemistry output. The diagnostic identifies the file, record, field and offending input. Forest continues to use strict handling of invalid profile geometry.

## Revision 2

Both roles retain the existing beta 5 filenames and the Palouse Agriculture preset continues to select the same executable ID. Identify the installed revision by matching the executable SHA-256 to its adjacent JSON sidecar. For a saved run, retain the sidecar or hash alongside the results to distinguish the revisions. [Numeric reader verification](../docs/work-packages/20261204_wq_numeric_readers/evidence/results.md)

| Role | Revision 1 SHA-256 | Revision 2 SHA-256 |
| --- | --- | --- |
| watershed | `52433117ada16dfa206bb6de045f378bcfeaca81fc32f6005b83e157c7d02b1e` | `2645ebea1dd2942575e5fe67a896c11b3be0dc08e13621ac63730b4403b1efa6` |
| hillslope | `274594c6ad182abc4335a7ec4af1011cd4493c3a882a4be5a1585d19050420e2` | `6aa8711fe2fc2f68b822e3327e5d5d4c527221d6824e1b4b1ac8fc7c9183f5e3` |

The revision 2 release build passed 1906 native regression tests, all 31 hillslope watchlist cases, both host smoke checks and the chemistry smoke check. Across 13 valid decks all 117 generated files matched revision 1. Five pesticide identity controls and the one-, four- and twelve-OFE routing and chemistry comparisons also matched. Forest’s worker replayed hillslope 33 with the qualified daily chemistry hash and produced 36,520 parquet rows.

## Rollback

To reproduce the first beta 5 build, restore both executables and their sidecars from Forest commit `900618dea8bc8446d2da0f3a5db316f0d3db62ee`. To roll back to beta 4, restore the selection to `wepp_261202_wqbeta4` for both roles. Rerun affected hillslopes, watershed routing and interchange together. Preserve the inputs, diagnostics and candidate outputs used to investigate a discrepancy. Beta 4 has the earlier input-validation and pesticide-accounting behavior. [Qualification results, timing and artifact inventories](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md)

## wepp1 NFS replay

On December 4, 2026 at 22:31 PST, wepp1 replayed the 10-year `neutral-vapor` hillslope 33 deck with the original beta 5 hillslope executable. Each process had its own NFSv4 input and output directory. Elapsed time covers native execution. All 17 runs matched the nine qualified file hashes, including the daily chemistry and hillslope pass files.

| Concurrent processes | Beta 5 elapsed seconds per process, in batch order | Median | Earlier beta 4 median |
| ---: | --- | ---: | ---: |
| 1 | 4.46, 3.68, 3.52, 3.36, 4.07 | 3.68 s | 18.23 s |
| 4 | 5.30 / 5.17 / 5.33 / 5.05, 5.12 / 5.79 / 5.20 / 4.84, 5.04 / 4.32 / 5.22 / 4.47 | 5.15 s | 31.13 s |

Beta 4 medians come from the earlier qualification run on the same deck and host. [Qualification measurements and method](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md#supplementary-nfs-and-worker-validation)
