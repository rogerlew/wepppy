# Restore full-suite qualification

## Purpose and validation

Starting at 238e46e72, run the default broad pytest suite in the disposable test Compose project. Run the opt-in 96-case Disturbed matrix separately with retained artifacts. Compare output bytes to the published provenance and use the documented source-review process only when the effective inputs and rendered report match. Diagnose subsequent failures independently. Completion requires a passing full-suite execution from the final checkout with existing test selection.

## Progress

- The previous broad receipt stopped after 453 passes at the Disturbed report gate.
- Passed native matrix (99 tests), compared all 768 outputs and 486 distinct inputs and regenerated the published report. The review record pins the previous publication.
- Corrected routing assertions to compare actual values for every class using the approved Armored Bare alias. Updated two cleanup fixtures to invoke the mixin with its own workspace and sidecar path methods. The eight targeted tests passed.
- A fresh full broad invocation started after the fixes on an independent disposable database and Redis. A separate diagnostic run exercises later test files while the broad suite works through its slow soil cases.

## Surprises & Discoveries

Commit c36a7ca70 added Armored Bare lookup rows outside the published vegetation classes. Both lookup files are covered by the report's provenance.

## Decision Log

Retain the original report and provenance only if replay confirms byte parity. Keep the completed Omni package historical.

## Outcomes & Retrospective

Pending the native comparison and broad suite.
