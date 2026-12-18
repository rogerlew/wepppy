# Explain read-only storage during forks

## Purpose and context

A fork needs to lock the project before copying it. The affected worker
could read a legacy project but could not open the lock for writing. A
disabled Discord credential also prevented the error filter from rendering
any exception. Owners need the storage location and an action they can take.

## Progress

- [x] Reproduce both conditions and verify the original project migration.
- [x] Review and commit the contracts.
- [x] Test and implement the controlled failure and disabled-token handling.
- [x] Verify publication and browser behavior, review, record remaining gaps.

## Surprises & Discoveries

The catalog lock may reside outside the source directory. A read-only lock
path alone does not prove that every directory on the server is read-only.

## Decision Log

2026-12-18. Identify where the project lives and where the lock failed.
Keep unknown paths private. Preserve the existing failure and queue policy.

## Outcomes & Retrospective

Local implementation and direct checks complete. See the tracker for limits. Keep rollback independent
of the prior project move.

## Plan of Work and milestones

First review the adjacent decision and promote the exact behavior into
the three named contracts. Commit these before source edits. Next reproduce
the failures in tests, update the shared snapshot reader, classify fork
guard failures and preserve the controlled summary through job polling.
Finally run independent correctness and security reviews and record results.

## Concrete Steps and acceptance

At the task checkout root, run wctl run-pytest tests/observability
tests/rq/test_project_rq_fork.py and wctl run-npm test. Require visible
directory guidance in the failed terminal state and unchanged generic
failure handling. Exercise the actual null device, real read-only lock and
job metadata. Run wctl run-npm lint, wctl run-pytest tests --maxfail=1
and wctl doc-lint on edited docs. Retain failures and environment limits.

## Idempotence and Recovery

Use disposable test data. Revert task commits to undo the changes.
No production job replay or stored error rewrite.

## Artifacts and Notes

See ../../artifacts/20261218_contract_decision.md for boundaries and evidence.

## Interfaces and Dependencies

Reuse the controlled RQ error, jobinfo polling and controlBase summary.
Use standard library filesystem metadata. No dependencies added.

Initial plan created December 18 to document two interacting production failures.

December 18 update. Both reviews completed. Fixed SEC-01 by narrowing
the missing-file handler. Validated 319 focused tests and the rendered
browser summary. See the [tracker](../../tracker.md) for suite results.
