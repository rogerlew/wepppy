# Extract fork admission and registration phases

## Purpose and milestones

Maintainers should be able to trace a fork from request to enqueue and inspect the replacement checks individually. In wepppy/microservices/rq_engine/fork_archive_routes.py, extract request target validation, authorization and recovery decisions, exclusive profile claims, and SQL owner registration. Keep early HTTP responses at the same points relative to side effects. Keep the route's ExitStack open through enqueue.

Run the following from the task worktree before and after the edit. Compare ordered pytest outcomes and measure function spans using Python's syntax tree.

    wctl run-pytest --profile python -- tests/microservices/test_rq_engine_fork_archive_routes.py tests/rq/test_vector_archive_recovery.py tests/rq/test_vector_fork_retention.py -q -rA

## Progress

- [x] Inventory route, queue boundary and scoped tests.
- [x] Capture baseline, extract helpers and review side effects.
- [x] Verify scoped tests, measure function lengths and record results.

## Surprises & Discoveries

One copy of the active-work checks follows an unconditional rejection return. The live branch checks NoDb locks and reconciles deferred work.

## Decision Log

Remove the unreachable copy. Keep authorization decisions and live checkpoints in their original order. Preserve existing queue wiring and response bodies.

## Outcomes & Retrospective

All 113 baseline cases and seven added authorization cases passed. The maximum function span fell from 653 to 228 lines. The queue graph check passed after refreshing line references. The tracker records the test image and source checks.
