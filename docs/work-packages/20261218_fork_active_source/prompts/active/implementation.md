# Reject forks while source tasks are active

## Purpose and milestones

A fork can hold the project lock that a running simulation needs at completion. Users should see an actionable conflict and be able to retry once the source is idle. First checkpoint the reviewed rule. Then test and implement the admission check. Finally exercise the route, review security and valid cases, and record local results. Follow docs/prompt_templates/codex_exec_plans.md.

## Progress

- [x] 2026-12-18 21:09 UTC. Traced the failure and mapped admission.
- [ ] Review and commit the contract before implementation.
- [ ] Test, implement, validate and record the outcome.

## Surprises & Discoveries

Project receipts identify parent jobs that can finish before their children. Existing single-input forks already acquire both submission leases. Ordinary projects only acquire the destination lease.

## Decision Log

On 2026-12-18 Codex chose to extend the source submission check at the shared fork endpoint. Waiting inside the worker would leave users with accepted jobs and destination changes.

## Context and plan of work

From the repository root, inspect fork_project in wepppy/microservices/rq_engine/fork_archive_routes.py and require_idle in wepppy/rq/single_input_admission.py. A lease serializes submissions for one project. A receipt is a stored RQ job ID. Hold both project leases in sorted order and check source receipts, descendants and running work before destination recovery. Preserve stricter single-input checks. Use the existing RQ and Redis dependencies.

## Concrete steps and validation

Run wctl run-pytest tests/microservices/test_rq_engine_fork_archive_routes.py tests/rq/test_vector_archive_recovery.py tests/rq/test_vector_fork_retention.py from the task checkout. Test real RQ records in disposable Redis. A finished parent with a running child must return HTTP 409 without creating a destination or canceling work. An idle project must still fork. Run wctl run-pytest tests --maxfail=1 and wctl doc-lint on changed documents. Record commands, results and review findings in the tracker.

## Idempotence and recovery

Repeat tests with fresh temporary projects. No migration is needed. Revert the implementation commit to restore old admission behavior. Do not touch production jobs.

## Outcomes & Retrospective

Pending. The tracker holds evidence and links to review artifacts.

Created 2026-12-18 for the active-source incident.
