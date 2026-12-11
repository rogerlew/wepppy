# Palouse beta 6 integration tracker

| Work | Disposition | Verification |
|---|---|---|
| Treatment inventory | 32 crop keys, 16 templates, all selectable fertilizer and tillage programs | [Inventory](artifacts/management-inventory.csv) |
| Executable defaults, schema and HBP routing | Qualified both Palouse presets, all seven replacement aliases and the paired reader under web and worker service identities | [Native results](artifacts/native-runtime.md) |
| Soil and crop injection | Project-local snapshot, independent scenario preparation, lookup by prepared soil and management, private crop/soil inputs and measured layer allocation | [ADR-0176](../../adrs/ADR-0176-palouse-soil-crop-calibration.md), [correctness review](artifacts/20261210_correctness_review.md) |
| Field calibration | Washington reference decks reproduced; barley and pea trials discriminated calendar from gas-rate effects. All 32 catalog treatments have provisional field dispositions | [Site evidence, fit tables and limits](artifacts/field-calibration.md) |
| Regional experiment | 1,152 native simulations, 34,560 land-years and 1,152 passing daily and period N/P checks. Matched 288 historical combinations, with 96 new combinations per setting | [Report](artifacts/regional/report.md), [commands and receipts](artifacts/regional-replay.md) |
| Usersum edition | Source report, full data and figures committed at 76fa8ba8a. Release eb471b8f9 vendors the identical report, retains the filter-strip study and serves both original figure files. Two Usersum route checks passed | [Release comparison](artifacts/regional/report.md#comparison-with-the-previous-regional-study) |

The runtime is qualified for internal beta studies. The package does not establish field-validated seasonal nitrate and yield for every crop. The largest unresolved field discrepancy is the simulated Moscow pea response to the no-till management calendar. Scientific follow-up should pair harvest yield with dated soil profiles and recorded crop calendars on the same field.

The [active plan](prompts/active/implementation.md) records the scientific decisions and the [review](artifacts/implementation-readiness-review.md) identifies the ten original findings. Incremental qualification passed 107 targeted Python tests, 1,132 Jest tests, nine Node checks, frontend lint and the ADR metadata check. Two Usersum regression tests verified navigation and rendering. The [integration pull request](https://github.com/rogerlew/wepppy/pull/826) records remote checks and merge status. Updating the published image’s WEPPpyo3 pin requires the repository owner’s explicit approval against the final SHA and policy digest under the [integration standard](../../standards/integration-history-governance.md#trusted-baseline-and-release).

Nine full-suite failures reproduced on master. Two exposed a project lock file created while rejecting an archive containing retained uploads. Seven dashboard route tests used a Ron fixture missing the reference-overlay list. PR 826 includes both repairs. A green full suite is required before merge.

All 122 archive and dashboard tests passed after those repairs. CI then reached an Omni malformed-request test that depended on the host having a project named run-123. Its fixture now supplies the canonical project layout and disables the shared path cache. All 18 Omni and agriculture price route tests passed together.
