# gridMET temperature tracker

All times UTC on 2026-12-26.

- 06:05 — Started from master 00d3f8760 after confirming both failure modes.
- 06:07 — Documented the [forcing contract](../../schemas/cligen-executable-selection-contract.md#gridmet-temperature-ordering)
  and the [execution plan](prompts/completed/implementation.md).
- 06:08 — Two independent approvals. Contract ancestor `3f06615f2defd8e32f20745e93f26fcfb2c43e5c`.
- 06:09 — Reproduced eight failures. Wired the same helper into PRN,
  mapped and DEP replacement. The first focused run passed all 31 cases.
- 06:14 — [Correctness review and readback](artifacts/20261226_correctness_review.md).
  Replayed archived files in scratch and checked every affected series.
  The installed Linux Python 3.12 wepppyo3 extension matches upstream
  main 8ed310b13b760da7fd1acdd5850c80e0c2198d61 byte for byte.
  The change belongs in WEPPpy's generator input preparation. Its normal
  source mount supplies the updated code. No native package change.
- 06:22 — Affected suites ran 1,040 passes, 26 skips and one failure
  in the stale-edit test. All 35 CLIGEN project tests passed alone.
  Two facade tests left an instance method shadowing a later class patch.
  Reproduced with the facade file and stale-edit test in sequence.
  Replaced each temporary service reference as a unit. All 17 passed
  in sequence, receipt `a5c3ddb9b34144b99f261c654765389b`.
- 06:23 — All 81 producer, helper, interpolation and replay tests passed
  with the stronger original Tmin test, receipt `964833cfff574927867f561e9c4a21e5`.
  Docs lint, ADR metadata and broad exception gates passed.
- 06:24 — Pushed 2c91d4e08 and opened [PR 894](https://github.com/rogerlew/wepppy/pull/894).
- 06:43 — Repeated all affected suites together. 1,041 passed and 26 skipped. Receipt `650ed797011b4eb28de208caf8c64b35`.
- 07:22 — Sampled broad suite passed with 15,136 passed, 328 skipped and 1,154 deselected. Receipt `41c8d5b9401e41439bc893125e7d067e`.
- 07:22 — All nine PR checks passed. The [verified merge](artifacts/wepppy-receipt.json) at 59190f22e has the same tree as the tested candidate.

## Validation environment

Use the [isolated climate environment](../20261224_gridmet_dewpoint/artifacts/verification.md#environment)
with the existing test image, matching browser dependencies and disposable
Redis. Broad preflight passed under `9338fa0ad3ff49e1b95a0e3f033ded08`.
Use [private scratch](../../../tools/wctl2/docs/worktree-tests.md#broad-tests-on-a-space-constrained-docker-filesystem)
for the filesystem reserve. No shared checkout or service change.

The acquisition stays available for audit. Rebuild to update derived forcing.
