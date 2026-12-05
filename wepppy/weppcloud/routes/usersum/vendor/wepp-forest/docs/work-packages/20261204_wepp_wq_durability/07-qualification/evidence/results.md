# Integrated Linux qualification

The candidate was built from Forest default commit `57b71eb69ac9883ffa7640cfda4f2aec9620b9db` with WEPP-WQ pinned to `d9f50977140e1f66618529a193024da3014ca085`. The shipped beta 4 binaries matched the WEPPpy copies by SHA-256. Forest source, fpm-src and the two WQ build scripts compared clean between beta 4 source `eb48e97e1` and the pre-program default `64c47db3b`, so the released pair supplies the native model baseline for both comparisons.

## Build and reproduction

System GNU Fortran 13.3.0 built both roles in an isolated directory using the pinned [pair builder](../../../../../tools/build_wepp_wq_pair.sh). Chemistry used -O2, debug symbols, backtraces, bounds checking, unrestricted free-form line length, local zero initialization and invalid/zero/overflow traps. The host used the release makefile with medium memory model, static role capacities and per-source math flags. Both ELF interpreters and dependencies passed the WEPPpy system-runtime provenance check. Debug build paths can change binary hashes on recompilation. The release sidecars identify the exact bytes tested.

From the WP7 checkout, use a fresh scratch directory:

```sh
bash docs/work-packages/20261204_wepp_wq_durability/07-qualification/evidence/replay.sh \
  /var/tmp/wp7-replay /home/workdir/WEPP-WQ /home/workdir/wepppy/.venv/bin/python \
  /home/workdir/wq-output-rust/release/linux/py312
```

WEPPpy checkout `be8ba77ca` supplied the consumer and five passing chemistry tests. The Linux Python 3.12 Rust interchange binary came from `44dbe7e7204a626cfacbda6f427d4b8f71e0410e`. Its SHA-256 matches the release sidecars and the Forest worker readback.

## Native and consumer results

| Cases | Outcome and disposition |
| --- | --- |
| WP1 valid inputs | Ten valid decks each produced nine byte-identical native files. Sentinel handling, legitimate zero deposition, supported modes and date handling retain the control results. [Input and output inventory](wp1.json) |
| WP1 invalid inputs | Beta 4 silently aliased February 30, an unknown operation and a malformed atmospheric value to different valid inputs. The candidate rejects them before daily output. Invalid-input tests check nonzero status and record-specific diagnostics. |
| WP2 pesticide identity | Five matched controls preserved native and ledger bytes and parsed table values, schemas, slots and nulls. At the first summary of the ID-4-only case the initial stock changed from 0 to 20.0408897 kg/ha. The 27-ID control reproduced beta 4's bounds failure and completed on the candidate. These are expected corrections. [Inventory](wp2.json) · [Debugger and watchlist observations](native.json) |
| WP5 management | Empty, four-year and sixteen-year schedules produced matching inventories including the ledger. This release preserves WP5's dated dispatch. [Checksums, runtime and peak RSS](wp56.jsonl) |
| WP6 routing | One, four and twelve OFEs produced byte-identical native chemistry, ledgers, hillslope and downstream watershed outputs. Parquet schema and all 55,845 rows matched. Native yields and ledgers confirmed harvest, burial and lateral transfer where applicable. Every OFE-day budget passed the committed checks. [Routed and consumer inventory](wp56.jsonl) |
| Native release watchlist | All 31 cases completed with the expected year progression. Both host roles, the chemistry on/off smoke, and the ablation artifact policy passed. [Case inventory](native.json) |

The existing writer, default runtime buffer and WP5 bridge implementation are the qualified configuration. WP3's repair is upstream only. Three malformed numeric fields identified in WP1 remain open in the soil, fertilizer database and pesticide database readers. WP2's legacy percentage mixes per-OFE stocks with cumulative fluxes. The per-OFE ledger supplied the qualification mass-balance check.

## Supplementary NFS and worker validation

Private copies of neutral-vapor p33 were executed on wepp1 NFS in alternating order. Each lane used its own directory and a copy of the same inputs. Three batches were run per build and concurrency. Elapsed values measure the executable; batch timing also includes staging, hash readback and cleanup. All 30 processes finished on their first attempt and generated the same nine output checksums. Local strace on the same deck counted 3,652 crop-file opens on beta 4 and one on the candidate. This four-process replay characterizes a smaller load than the original 49-hillslope incident. [Samples](nfs.jsonl) · [Replay driver](nfs_replay.py)

| Concurrent processes | Beta 4 process median [min, max], s | Beta 5 process median [min, max], s | Peak RSS beta 4 / beta 5, KiB |
| ---: | ---: | ---: | ---: |
| 1 | 18.23 [16.27, 31.01] | 3.36 [3.14, 4.34] | 81,088 / 80,456 |
| 4 | 31.13 [26.34, 36.38] | 4.16 [3.44, 4.50] | 81,088 / 80,456 |

The actual Forest rq-worker container executed its runner and converter at UID 1000 and GID 993 using isolated NFS scratch, a copy of its installed runner package and the staged beta 5 pair in that package's bin directory. The runner requires an installed release ID and correctly rejected the initial absolute-path invocation. The staged-ID invocation completed p33 in a single attempt. Published parquet contained 36,520 rows from 2006-01-01 through 2015-12-31 and the daily chemistry SHA-256 matched the beta 4 replay. The worker container also passed the standard three-year smoke for both roles with their HBP sidecars. This was a scratch worker execution, outside the live project and job queue. [Worker receipt](worker.json) · [Worker probe](worker.py)

## Review and rollback

The qualification comparison reviewed all native output names and bytes on equivalence decks, including 20 files from each routed watershed case. Invalid inputs may have already opened seven ordinary host output files before chemistry validation fails. Successful completion, chemistry selection and valid daily output are the publication conditions. File presence alone cannot establish completion. The three invalid controls all exited 1 before the daily chemistry file appeared.

Rollback selects the previous matched beta 4 executables and regenerates the affected hillslopes, watershed and interchange from retained inputs. The prior pair remains available under its original IDs. Existing Palouse preset selections remain on beta 4. Production activation is a separate operator decision. [Release notes and rollback](../../../../../release/wepp_261204_wqbeta5_release_notes.md)

The full Forest suite passed 1,870 tests with two warnings and zero skips in 840.96 seconds, with the candidate binaries selected for WQ and HBP validation. Historical regression tests use their own comparison binaries. Release review verified that the packaged bytes and sidecar hashes match the native gate binaries, the source commit is on the remote default branch, and the installed worker converter matches the recorded converter hash. Both role binaries and both sidecars are included in the release.
