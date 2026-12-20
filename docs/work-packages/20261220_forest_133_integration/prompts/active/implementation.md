# Carry verified sediment capabilities through WEPPpy

Maintain this ExecPlan per [the plan guide](../../../../prompt_templates/codex_exec_plans.md).

## Purpose / Big Picture

Both roles of the current Forest engine should advertise the three sediment capabilities and integer tracing version. A completed run should still cite the engine that produced it after a model upgrade.

## Progress

- [x] 2026-12-20 19:01 UTC. Confirmed native qualification and mapped historical readers.
- [ ] Publish source, verify the archived version and qualify final downloads.
- [ ] Review the contract, install and verify both roles and test receipt compatibility.
- [ ] Validate, review and integrate the change. Keep deployment separate.

## Surprises & Discoveries

261220 precedes run citations. 261221 already records a model and sediment tables. Treating both as one legacy format would discard provenance.

## Decision Log

2026-12-20 UTC. Pin both DOI identities locally so historical displays require no network or untrusted URL. Only the currently installed release may execute.

## Context and Orientation

The public Linux archive supplies the complete wepp_runner/bin pair. wepp_runner/forest_release.py binds executable, notices and trusted models. wepppy/nodb/core/forest.py and wepppy/nodb/mods/omni/omni_forest.py read generation and contrast receipts.

## Plan of Work

Follow release/source-distribution.md in wepp-forest-rs. Verify the three native downloads and index the DOI. In WEPPpy review the checkpoint first, replace the installed inventory and trust anchors, retain both historical read paths, update Palouse presets and Help, and exercise the affected surfaces.

## Concrete Steps

From the task checkout run tools/check_wepp_binary_provenance.sh on each installed role, wctl run-pytest for runner, NoDb, Omni, archive, and rendered route coverage, then the default collection. Use the isolated runtime in tools/wctl2/docs/worktree-tests.md. Review the Roads publication guard before updating any evidence.

## Validation and Acceptance

Inspect generated daily and annual files, both live capability responses and retired project handling. Require both trusted citations and rejection of forged receipt links. Verify offline source, final digests, rendered Help and the previous published assets. Record tests, skips, review dispositions and remote ancestry.

## Idempotence and Recovery

Resume against the same source tag and deposit. Never overwrite public files. On failure keep the last verified pair and restore the matching application revision. Preserve historical receipts.

## Artifacts and Notes

See the package tracker and artifacts for review and verification evidence.

## Interfaces and Dependencies

No additional services or dependencies. Keep exchange schemas, controls and permissions stable.

## Outcomes & Retrospective

Qualification underway. No live deployment.

Initial plan records the version-specific receipt difference and release sequence.
