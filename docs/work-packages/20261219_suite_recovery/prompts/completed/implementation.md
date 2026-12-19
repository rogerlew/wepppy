# Restore full-suite qualification

## Purpose and validation

Starting at 238e46e72, run the default broad pytest suite in the disposable test Compose project. Run the opt-in 96-case Disturbed matrix separately with retained artifacts. Compare output bytes to the published provenance and use the documented source-review process only when the effective inputs and rendered report match. Diagnose subsequent failures independently. Completion requires a passing full-suite execution from the final checkout with existing test selection.

## Progress

- The previous broad receipt stopped after 453 passes at the Disturbed report gate.
- Passed native matrix (99 tests), compared all 768 outputs and 486 distinct inputs and regenerated the published report. The review record pins the previous publication.
- Corrected routing assertions to compare actual values for every class using the approved Armored Bare alias. Updated two cleanup fixtures to invoke the mixin with its own workspace and sidecar path methods. The eight targeted tests passed.
- Repaired I-CREWS, contrast cleanup, worker, builder and management catalog fixtures. Replayed the 516 Roads profiles and checked native outputs and summaries before recording the source review.

## Surprises & Discoveries

Commit c36a7ca70 added Armored Bare lookup rows outside the published vegetation classes. Both lookup files are covered by the report's provenance.

## Decision Log

Retain the original report and provenance only if replay confirms byte parity. Keep the completed Omni package historical.

## Outcomes & Retrospective

Closed on 2026-12-19. The isolated broad suite at a6c68d4d7 passed with 15,401 passes, 764 skips, 99 deselections and 17 passing subtests in 58m20s. Worktree validation passed (receipt d178e746e8e84696ac864da0a18b8e07). The 99 default deselections passed separately with the native Disturbed matrix enabled. See the [tracker](../../tracker.md) for both scientific comparisons.
