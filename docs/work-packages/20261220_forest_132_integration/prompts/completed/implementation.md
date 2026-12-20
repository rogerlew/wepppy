# Install, attribute and qualify Forest 1.3.2 in WEPPpy

Maintain this plan and tracker together under docs/prompt_templates/codex_exec_plans.md.

## Purpose / Big Picture

A user can run the new version and reopen the results later to locate the exact model, citation and source. Only the two verified roles are eligible. Old results remain readable.

## Progress

- [x] 2026-12-20 15:43 UTC. Located the approved Linux release and inventoried current selection, receipts and downstream data.
- [x] Reviewed and committed contracts at 5511e8658.
- [x] Verified all Linux bundle members and both roles. First 82 checks passed.
- [x] Bound the sediment inventory and model to generation and contrast receipts. Both reviews closed.
- [x] Render source and citation details and verify historical behavior.
- [x] Exercise real artifacts, recovery, security and regression gates.

## Surprises & Discoveries

The existing runner requires an exact routed set. A new mandatory daily table and an optional annual table must participate in verification and cleanup.

The reviewer found that changing the selector can leave a retired baseline underneath it. Protect Omni children before reset and preserve historical reads. Use a separate frozen worktree for longer regression runs. Quality telemetry rewrites a tracked JSON report, so generate it outside test windows.

## Decision Log

On December 20 the operator chose the verified release, historical provenance and explicit correction of retired choices. Preserve default tracing behavior. Use the current receipt and render trusted release information locally to keep network outages out of the request path.

## Outcomes & Retrospective

Locally qualified on December 20 with 1,015 focused passes and two optional converter skips. See the [evidence](../../artifacts/20261220_validation.md). No production rollout.

## Context and Orientation

From the WEPPpy repository root, wepp_runner/forest_release.py owns the immutable Linux release identity. wepp_runner/wepp_rs_runner.py validates native output. wepppy/nodb/core/forest.py records each execution under wepp/forest-generation.json. Omni contrasts have their own publication path in wepppy/nodb/mods/omni/omni_forest.py. WEPP Exec is the model selector. A DOI identifies one archived software version.

## Plan of Work

First amend docs/schemas/forest-native-contract.md and the selection and UI contracts. Obtain two independent reviews and commit that checkpoint. Install both binaries and original notices together. Change the exact hashes and presets. Extend receipt writes and validation, including reroutes. Update the existing help, execution and reporting surfaces and make the same source information portable in downloads. Add regression cases at each boundary.

## Concrete Steps

From the task checkout download the wepp_forest_rs_261221 x86_64-unknown-linux-gnu archive from the approved GitHub release. Verify its SHA-256 against the upstream release record before extraction. Copy executables with mode 0755, keep metadata readable, verify the pair and exercise the committed fixtures.

    tools/check_wepp_binary_provenance.sh wepp_runner/bin/wepp_forest_rs_261221 wepp_runner/bin/wepp_forest_rs_261221_hill
    wctl run-pytest tests/wepp_runner tests/nodb/test_wepp_binary_policy.py tests/nodb/test_palouse_project.py --maxfail=1
    wctl run-pytest tests --maxfail=1

## Validation and Acceptance

Check real daily and hourly runs, optional tables, receipt and archive contents, preserved historical selections, failure before destructive changes, unchanged legacy reports and both public links. Exercise WQ, prepared runs, Omni and both presets. Verify restored files and rendered HTML. Compare to approved release hashes and check failure on tampering. Capture command outcomes in the tracker.

## Idempotence and Recovery

Use fresh extraction and output directories. Withhold an incomplete pair. Restore both roles, metadata and the corresponding integration from the prior revision together. Preserve saved selections and evidence. Rerun both stages explicitly for a changed model.

## Artifacts and Notes

Track the contract decision, reviews and gate results under this package. Never commit bulk run outputs or account data.

## Interfaces and Dependencies

Keep the existing selector and call signatures compatible. Preserve JSON sidecars as supplied. Extend only version-specific output and provenance contracts. Use the established file and Parquet readers and existing authorized report and archive paths.
