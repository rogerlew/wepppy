# gridMET dew point tracker

## Status

2026-12-24 UTC. **Scaffolded.** The operator requested two separate work
packages. [A4b-STOCH](https://github.com/rogerlew/cligen-rs/pull/9) covers
calibration. This package covers WEPPpy acquisition, the Jimf option and
verification. The [decision](artifacts/20261224_contract_decision.md)
and [ADR](../../adrs/ADR-0192-gridmet-dewpoint.md) are prepared.

## Decisions

- 14:55 UTC. Preserve unclipped gridMET acquisition and mapped forcing.
  Reserve the adjustment for text postprocessing. PRN carries no dew point.
- 15:06 UTC. Require a Jimf checkbox under Climate advanced options, on by
  default, with seasonal ET guidance. Keep this change documentation-only.
- 15:07 UTC. Run the broader WEPPpy suite during package execution. The
  superseded implementation proposal was closed without merging. Its
  interrupted broad run and earlier focused checks cannot qualify this design.

## Remaining work

1. Obtain two independent read-only reviews of the contract, record the
   disposition and checkpoint revision, then begin the implementation branch.
2. Verify both clients, wire the preference through single and multiple
   builds, and exercise the saved state and generated artifacts.
3. Run the focused and broader gates, record receipts and resolve findings.
   Finish the correctness review and handoff before closing the package.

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
