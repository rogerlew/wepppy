# WEPP-WQ beta 5 for Linux

Select the matched `wepp_261204_wqbeta5` release for continuous hillslope water-quality runs. Both executables share Forest revision `57b71eb69ac9883ffa7640cfda4f2aec9620b9db` and pinned WEPP-WQ chemistry revision `d9f50977140e1f66618529a193024da3014ca085`. Use the paired watershed executable for routing and regenerate hillslope passes when switching release pairs.

The hillslope now reads its crop reference table once per process and dispatches dated management events from a per-OFE index. Invalid operation dates, unsupported operation codes and malformed required atmospheric fields produce explicit errors. Correct the input named in the diagnostic before retrying. Sparse pesticide identities are tracked from the first summary, including high-count cases that previously exceeded the summary dimensions. The emitted daily chemistry fields and binary Gregorian pass format follow the beta 4 contracts.

Use the ledger for per-OFE mass reconciliation. Soil, fertilizer database and pesticide database numeric-read defects documented in WP1 remain open. Forest continues to use strict handling of invalid profile geometry.

## Rollback

Restore the selection to `wepp_261202_wqbeta4` for both roles. Rerun affected hillslopes, watershed routing and interchange together. Preserve the inputs, diagnostics and candidate outputs used to investigate a discrepancy. Beta 4 has the earlier input-validation and pesticide-accounting behavior. [Qualification results, timing and artifact inventories](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md)

## wepp1 NFS replay

On December 4, 2026 at 22:31 PST, wepp1 replayed the 10-year `neutral-vapor` hillslope 33 deck with the released beta 5 hillslope executable. Each process had its own NFSv4 input and output directory. Elapsed time covers native execution. All 17 runs matched the nine qualified file hashes, including the daily chemistry and hillslope pass files.

| Concurrent processes | Beta 5 elapsed seconds per process, in batch order | Median | Earlier beta 4 median |
| ---: | --- | ---: | ---: |
| 1 | 4.46, 3.68, 3.52, 3.36, 4.07 | 3.68 s | 18.23 s |
| 4 | 5.30 / 5.17 / 5.33 / 5.05, 5.12 / 5.79 / 5.20 / 4.84, 5.04 / 4.32 / 5.22 / 4.47 | 5.15 s | 31.13 s |

Beta 4 medians come from the earlier qualification run on the same deck and host. [Qualification measurements and method](../docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/results.md#supplementary-nfs-and-worker-validation)
