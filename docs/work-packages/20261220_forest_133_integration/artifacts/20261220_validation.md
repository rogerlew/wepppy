# Forest 1.3.3 integration evidence

## Publication and installation

[Release 261222](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222) and [version DOI 10.5281/zenodo.25460665](https://doi.org/10.5281/zenodo.25460665) identify commit `65990305d76f8aa5065e3ba4a43a6e104ea957c2`. [Upstream PR 35](https://github.com/wepp-in-the-woods/wepp-forest-rs/pull/35) merged the [release record](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ad09aa34e09f3df5c6c1cb675f0bd583e4100a53/release/records/wepp_forest_rs_261222.json) and DOI index. The archived snapshot matched the tested tree. Rebuilding offline with the 118 locked dependencies reproduced the Linux example. [All public native downloads](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50668106847) matched the four reference datasets. The 1.3.2 asset IDs and digests remain unchanged.

The downloaded Linux archive SHA-256 was `0056781368cb8083123e27fbd5907025b936d6f6f969b709e936330ddb7165af`. Compared all 14 installed files byte for byte and checked 0755 program and 0644 data modes. Both roles passed `tools/check_wepp_binary_provenance.sh`, identified version 1.3.3 and matched their entire JSON feature objects. Both declare daily channel sediment, hillslope tracing and event threshold support as true booleans and tracing version as integer 1. This patch makes existing output discoverable. Tracing remains opt-in.

## Reproduction and readback

At the previous integration `93f82140b`, used the connected storm from [the runner tests](../../../../tests/wepp_runner/test_forest_runner.py) to run both stages with tracing enabled and zero cutoff. Created a real project archive with `archive_rq` in disposable scratch. Receipt `70c6a31f6e8e4111a3d02057b0b24a68`. Restored the ZIP under the new integration. The complete generation verified, the original DOI remained, and hill 1 contributed 4,816.457 kg. Current execution rejected the old receipt. Replacing the annual file suppressed attribution and invalidated completion. The disposable test scripts and project data stay outside the repository. Committed tests reconstruct both old inventory formats, exercise actual archive creation and restore for generation and contrast receipts, inspect the summary endpoint and render Help and the selector.

The current pair produced the daily table automatically. Off, zero, 20,000 kg and off again left the physical hashes unchanged. The annual table appeared only for the two traced runs. The filtered result was zero. The catalog and interchange README matched the files.

## Local validation

Used `wctl run-pytest` with the [isolated runtime](../../../../tools/wctl2/docs/worktree-tests.md), locked browser dependencies and the existing development test image. These runs overlap.

| Check | Result | Receipt |
| --- | --- | --- |
| Runner, archives, reports, Help, Omni, policy, Palouse, WQ and historical replay | 1,020 passed, three skipped | `c8d41eff31984ff7acfca3813a091bd7` |
| Worker retry with a private disposable Redis socket, generated and prepared jobs | One passed | `47c15c8962f44312a5b6da41b365bc2a` |
| Final prep, execution, AgFields, SWAT, Omni, batch and culvert regression selection | 352 passed, three optional converter skips | `18ce89e651104551a4f5b22344c96c25` |
| Fixed Roads profiles with the updated Forest module | 516 passed | `412f656f1cc34d4ba25c31b5f2fc99f4` |

The optional converter service and fixture root were unavailable. The first run also skipped the worker case, subsequently passed separately. The RQ graph still has 156 edges. Regeneration moved four line references. The broad exception guard passed after realigning the existing project worker reference.

The separate Roads replay kept the fixed `wepp_260409` pair. All 516 summaries, 3,612 native output hashes and 1,032 template hashes matched. Of 2,580 input hashes, 372 soil files differed as before. The sole new source delta was `wepp_runner/forest_release.py`. Preserve the full-project staleness warning and original analysis. See [source reviews](../../../../tests/roads/analysis_staleness_current.json).

The pull request retains final repository checks and remote integration evidence. No production deployment or production parity claim.
