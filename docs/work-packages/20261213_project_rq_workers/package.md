# Project RQ worker refactor

**Status** Closed 2026-12-13 23:51 UTC

## Objective and scope

Make three long functions in `wepppy/rq/project_rq.py` easier for RQ maintainers to review. Separate inline smoke-test stages, predecessor selection for serialized subcatchment builds, and WhiteboxTools (WBT) channel diagnostics. This is a faithful refactor. Keep queued function paths, signatures, decorators, lock scope, job dependencies, timings, messages, error semantics and generated payloads stable. Fork and archive behavior stay outside this package.

## Complexity budget and risk

Use private helpers, existing modules and existing test infrastructure. Keep the Redis transaction and job creation in the worker. No new dependencies, infrastructure, parameterization, schemas or deployment changes. Security impact is low because no queue wiring, permissions, file operations, or trust boundaries change. No separate security review or parameterization ADR is required.

## Acceptance

Reduce the size and branching of the longest targeted functions. Exercise the public workers and compare before and after outcomes for task order, skipped work, and failure. Read back actual Redis queue state and decode the completion trigger against saved job metadata. Check signatures, generated queue edges, exception inventory and documentation. Report repository-wide test results separately. This qualifies local orchestration only. It makes no claims about hydrology, deployment or production runs.

See the [tracker](tracker.md) and [execution plan](prompts/completed/implementation.md).

## Outcome

Completed locally in `59405f01d` with seven additional regression cases and stronger channel artifact checks. All 180 focused cases passed. The [validation record](artifacts/validation.md) includes complexity measurements, Redis and map readback, unchanged queue edges, and the preexisting climate binding failure that stopped the full suite. Remote integration and deployment remain separate.
