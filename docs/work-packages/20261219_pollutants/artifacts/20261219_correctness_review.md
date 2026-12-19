# Correctness and user experience review of WEPPcloud pollutants

## Metadata

Reviewed by the independent correctness agent on 19 December 2026 UTC for [POL-01](../package.md), branch `feature/wepp-pollutants`. The candidate includes the working tree after `7f694b7ae`, measured from the contract checkpoint `5f78e0702`. The [contract](../../../schemas/wepp-pollutants-contract.md) governs Advanced Options, the request and persistence matrix, prepared inputs, Omni scenarios and contrasts, report, maps and failure behavior. See the [security review](20261219_security_review.md) for authorization and the [tracker](../tracker.md) for package QA.

## User outcome

Select independent tracers once on the parent, override concentrations on prepared hills and track mass to the outlet. Success means a completed publication with the executed labels, daily outlet chart, period totals and annual hill and reach layers. Turning the model off restores the existing Forest pass version for the selected water balance. This is feature qualification. No production incident repair or deployment was requested.

## Valid states

| Project state | Required behavior | Evidence |
| --- | --- | --- |
| Never used or empty | Run ordinary hydrology with no required pollutant tables | `test_pollutant_panel.py` and ordinary Forest pair tests |
| Disabled unfinished draft | Retain blanks, zero and unfinished rows without executing them | Panel tests distinguish saved drafts from active inputs |
| Existing phosphorus | Preserve the legacy coefficients for an eligible executable. Bypass them on Forest | Real save and switch in `test_wepp_admission_persistence.py`. Workflow fixture starts with nonzero saved coefficients |
| Configured hourly | Use HBP 2.3 and bind exact hill inputs, publication and calendar | Two-hill replay, three-reach gauge cases and independent WEPP-WQ replay below |
| Committed spatial inputs on a different revision | Run the selected files and avoid attributing a later preset to an older checkout | COR-02 |
| Restored project | Allow changed file identities with identical content. Reject changed mapping content | COR-03 |
| Incomplete or damaged publication | Hide report and layers, withhold stale products and require a fresh run | Workflow tests before completion and after damaging a source table |

## Request combinations and reachable errors

| Request | User-visible outcome | Reason |
| --- | --- | --- |
| Full Run or Prep with active rows and daily water balance | Select hourly seepage or turn off pollutants | HBP 2.3 requires hourly input |
| Missing, negative, duplicate or nonfinite active fields | Reject before a run. Correct the affected field in the list | Prevent invalid native input |
| Dirty Bootstrap inputs or changed confirmation | Commit or restore edits, or review the current replacement again | Prevent silent overwrites |
| Run without prep with explicit rows | Reject the override. Edit the checkout or prepare again | Checkout owns the inputs |
| Watershed-only after changing coefficients | Regenerate hills first | An existing pass still carries the old concentrations |
| Superseded graph request or failed publication | Withhold stale results and refresh after the next successful run | Daily and map values belong to one routed publication |

A rejected request should leave saved settings unchanged. Accepted settings survive a subsequent execution failure. Rerun the affected hills and routing to recover a complete publication. The security review covers control ownership, selected refs and auto-commit.

## Generated artifact evidence chain

| Stage | Semantic readback | Evidence |
| --- | --- | --- |
| Intent | One nested constituent stays a list through request normalization | FastAPI persistence cases in `tests/microservices/test_wepp_admission_persistence.py` |
| Durable settings | Reload the enabled list and a later inactive draft from detached NoDb | Same persistence suite |
| Prepared inputs | Parse the second hill's actual TOML, double all four values and leave hill 1 unchanged | `tests/nodb/test_pollutant_workflow.py` |
| Executor | Read the HBP header and changed annual records from the installed pair | Native tests below |
| Published results | Compare a mixed Omni selection to a fresh equivalent run for all three tables. Reject stale source receipts | `test_mixed_contrast_inherits_spatial_configuration` |
| User-facing values | Read archived results through the report and map query functions. Test authorization separately | Archive replay below and `tests/weppcloud/routes/test_pollutant_reports.py` |

### Independent checks

- **Channel selection.** Adapted the three-reach `tests/parquet.rs::headwaters` deck from the pinned Rust source to the WEPPpy runner fixture. Gauges 6, 4 and 5 produced 1,095 EBE rows. Selecting only 4 produced 365. Both generated exactly 365 outlet rows for 6 and reach IDs 4, 5 and 6 in channel loss. Both passed after COR-01. Repeated the three-gauge case with a literal backslash followed by x in an ID and a nonbreaking space inside the name.
- **WEPP-WQ.** Copied only the inputs referenced by a three-OFE Palouse hill into two temporary workspaces. Ran the installed 261219 hillslope executable through `ForestRunner` over 1980–2020 with the same groundwater and WQ inputs. The second run added the four TP example concentrations. The pass changed from 2.2 to 2.3. Both `H.wq.daily.parquet` files contained 14,976 rows and SHA-256 `2ebaa6d75be22c71a6ce4d191a700591abe7a2003a52eb2fe72d9583635a3f55`. The new 41 annual TP rows summed to 3.814875922969045 kg. This tests independent chemistry accounting on one real hill. It does not qualify whole-project chemistry or calibration.
- **Archive.** Used the two-hill fixture with real Parquet mapping files, a disposable Redis server and the canonical `project.archive_rq` and `project.restore_archive_rq` functions under the archive suite's isolated lifecycle fixture. Compared every file in the project with its ZIP member, deleted the second hill input and verified all 55 original file contents after restore. The restored report reader returned 365 dates and 0.09222684027285624 kg in water, 25.36815915779286 kg on sediment and 25.460385998065718 kg total. Annual map queries returned 16.355602668286082 and 32.711205336572164 kg for TOPAZ 11 and 21, and 25.460385998065718 kg for reach 24. This checked both recovery and the exact consumer values.

## Findings

| ID | Severity | Surface and reproduction | Resolution | Status |
| --- | --- | --- | --- | --- |
| COR-01 | High | A valid multi-gauge run completed routing but failed publication because EBE was treated as a unique terminal selection | Use the terminal element of the full reach inventory as in `channel_pollutants.rs`. Verified multi-gauge and upstream-only selections | Resolved |
| COR-02 | Medium | Commit TP, commit a replacement list, then select the first commit. Admission accepted the checkout but execution used metadata from the later preparation | The worker falls back to physical names and values on a divergent ref. Check `test_selected_history_and_restored_mapping` | Resolved |
| COR-03 | Medium | A byte-identical copy lost the report when the mapping inode changed | Check the mapping digest on identity change. Verified canonical restore and the changed-content negative test | Resolved |
| COR-04 | Medium | A pasted nonbreaking space or literal backslash-x survived request validation but failed TOML serialization | Use lossless basic string escapes. Verified the native reader and outlet publication with both characters | Resolved |

## Review checks and verdict

The initial focused run exposed an unimportable test worker path. After using the fully qualified module, all 97 tests passed in 58.54 s with worktree validation, receipt `1cbbe1ba13aa40539940126c9cbfb888`. The command used the isolated validation image and disposable Redis described in the tracker.

```bash
wctl run-pytest --checkout "$PWD" --profile python -- \
    tests/nodb/test_pollutant_panel.py tests/nodb/test_pollutant_workflow.py \
    tests/nodb/mods/test_omni_forest.py tests/wepp_runner/test_forest_runner.py \
    tests/rq/test_archive_forest_receipts.py tests/weppcloud/routes/test_pollutant_reports.py -q
```

- [x] Reviewed canonical behavior, valid stored states, request combinations, absence, recovery and explicit errors independently.
- [x] Checked real native inputs, generated contents, fresh worker dispatch, restore and numerical readback. The tests use isolated project and authorization fixtures. The Omni test substitutes the project lookup and runs the actual selection, native routing, completion and readback.
- [x] Separated local code qualification from rollout. No claim of exhaustive combinations or live project mutation.
- [ ] Complete live authenticated browser, download, permission and orchestration checks in the target environment before release.

**Correctness gate passes for local code delivery.** Zero unresolved high, medium or low correctness findings. The highest verified status is locally validated. Hold deployment pending the remaining observability, security and environment checks. Signed by the independent correctness reviewer on 19 December 2026 UTC.

## Artifact observability gate

The comparable Forest inventory is the prepared controls, HBP passes, application receipts and interchange Parquets. Additional project records include the per-hill pollutant inputs, preparation record, expanded generation record, contrast metadata and the three pollutant tables. Preserve normal authorized project visibility.

- [x] Parsed the actual prepared files, successful outputs and restored records. Tested incomplete and changed publications separately.
- [x] Verified canonical archive members and restoration for the two-hill project. Existing Omni receipt rebinding tests passed.
- [ ] Verify live authorized visibility, retrieval and failure evidence under production identities before rollout. No exception requested.

## Post-review of catalog publication and retirement

Reviewed `78942c645` and `d2ba3473d` after the original local gate. The scoped interchange refresh covers the parent, scenario and contrast outputs and retires tracer entries when the next full run disables pollutants. The workflow, cleanup and Omni suites returned 42 passes. Concurrent edits marked receipt `0fd0013c1b454011a638e0b02fbc314f` as source changed.

**COR-05, medium, resolved.** A failed reroute initially left removed channel and outlet files in the catalog. Cleanup also missed the remaining entry if the hill file disappeared. Replayed the two-hill case with malformed `chan.inp` on the installed executable. After `d2ba3473d`, the catalog went from three entries to the single valid annual hill table on failure CHN-E-002. The report was unavailable. Removing the hill file and switching to legacy cleanup then left zero tracer entries. The new `test_switch_to_legacy_clears_pollutant_catalog` passed independently.

Rechecked the canonical archive with catalog refresh active. All 55 original project data files restored byte for byte and returned the same outlet and annual map values. Restore deliberately renews the derived query catalog incarnation. The local verdict stands. Managed asynchronous refresh under deployment identities remains part of environment validation.
