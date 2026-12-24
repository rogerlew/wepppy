# gridMET dew point tracker

## Status

**Closed 2026-12-24 UTC.** [PR #889](https://github.com/rogerlew/wepppy/pull/889)
includes PR #887. Local gates passed. No deployment.
[Verification and A4b handoff](artifacts/verification.md) ·
[Review](artifacts/20261224_correctness_review.md) ·
[Completed plan](prompts/completed/implementation.md)

## Decisions

- 14:55 UTC. Preserve unclipped gridMET acquisition and mapped forcing.
  Reserve the adjustment for text postprocessing. PRN carries no dew point.
- 15:06 UTC. Require a Jimf checkbox under Climate advanced options, on by
  default, with seasonal ET guidance. PR #887 covered documentation only.
- 15:07 UTC. Run the broader WEPPpy suite during package execution. The
  superseded implementation proposal was closed without merging. Its
  interrupted broad run and earlier focused checks cannot qualify this design.

## Execution

2026-12-24 UTC. Reviewed PR #887. Standalone checkpoint `e5f633626433dde17043996005a8acacb05595f9`.
Implementation authorized after this ancestor.

15:25 UTC. Red producer, route and persistence cases reproduced on
the starting code. Rendered keyboard interaction and real authorization,
CSRF, reload, worker, revision and archive checks passed during development.
Both reviewers examined the implementation. Added Browse and failed
attempt restoration coverage and received post-fix confirmation.

15:46 UTC. Focused run on `245d6684b` passed 1,166 with 15 skips.
All 14 Redis cases passed separately. First broad run stopped at an exact
argument assertion in the batch climate/RAP contention suite. Require the
new true default there and check the failed single build after a preference
edit. Refresh the task branch with the unrelated master change and rerun.

15:52 UTC. Final correctness review cleared `0b1fece83`. The focused
rerun passed 1,140 with 15 skipped. The 14 optional Redis cases passed
separately. The historical breakpoint fixture was unavailable.

16:29 UTC. The full ordinary broad run finished with exit 0. Receipt
`ee644a9561bd4c369f89fb6812496c1f` records no source or runtime drift.
15,117 passed, 328 skipped and 1,154 deselected. Archive the plan.
The [producer](https://github.com/rogerlew/wepppy/commit/245d6684b6863b32bc85a11fc2d094becd982096)
is ready for separate evaluation. No calibration or remote integration claimed.
