# Reduce time spent on unrelated validation

Maintain this plan according to `docs/prompt_templates/codex_exec_plans.md`.

## Purpose and context

An ordinary `wctl run-pytest tests --maxfail=1` should take half as long. Pytest discovers tests before running them. The plugin in `tests/pytest_selection.py` already removes native Disturbed simulations from ordinary discovery. Extend this decision point and align its two file-based callers. Preserve the original meaning of explicit validation commands.

## Progress

- [x] 2026-12-20 21:29 UTC. Analyze current CI and local baselines and run the proposed six main examples.
- [x] 2026-12-20 21:39 UTC. Implement broad selection, test real subprocesses and preserve comprehensive coverage, sharded and isolation inventories.
- [x] 2026-12-20 21:45 UTC. Exercise the focused suite, including M3 selection and mixed shard handling. Obtain 62 passing checks.
- [x] 2026-12-20 21:46 UTC. Compare ordinary, full and explicit domain inventories.
- [x] 2026-12-20 22:13 UTC. Verify the broad run and record the measured reduction and review findings.

## Surprises & Discoveries

A second soil build detects a known Omni bug outside the 220-row grid. The gateway timing case simply sleeps 35 seconds. The CI host skipped 68 native postfire cases. The local host runs them. Keep three actual runtime examples, including an unchanged hard link and a changed legacy input. Expensive unit tests and inexpensive integration tests make a marker-only exclusion unreliable.

## Decision Log

Use deterministic examples during broad discovery. Explicit paths, filters and coverage remain comprehensive. Keep the native switch separate. Limit scope to selection, the two inventory callers, tests and guidance.

## Plan of Work and concrete steps

From the WEPPpy checkout edit the plugin, leaving scientific producers unchanged. Add subprocess cases to `tests/tools/test_pytest_selection.py` and run that path with `wctl run-pytest --profile python -- tests/tools/test_pytest_selection.py`. Compare ordinary `tests --collect-only -q` with `tests --collect-only -q --full-suite` and check that removed nodes come from the approved files. Run the ordinary command above, then record durations and review findings in artifacts. Update contributor guidance.

## Validation and acceptance

Require the targeted tests to pass, the full option to restore the baseline collection plus new tests, and a successful ordinary run at most half the local baseline elapsed time. Report whether the 45% stretch time was reached. Check publication and critical ownership tests remain selected.

## Idempotence and recovery

Use a fresh wctl run for each measurement. No data migration. Use full selection for ambiguous dependencies. Revert the selection change and guidance together to restore prior behavior.

## Interfaces and dependencies

Use pytest's existing collection hook and deselection report. Use the installed wctl runtime described in `tools/wctl2/docs/worktree-tests.md`. No additional service or workflow.

## Outcomes & Retrospective

The [measured local result](../../artifacts/validation.md) was 1,621.39 seconds with no failures. The selector deferred 1,055 examples while preserving all observed first failures. Full domain checks remain the responsibility of the change owner. Use only complete matrix output for scientific work.

Revision 2026-12-20 22:13 UTC. Included the native postfire cost missed by CI and aligned the isolation and sharding consumers after review. Closed after the verified run.
