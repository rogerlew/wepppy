# Restore full-suite qualification

## Purpose and validation

Starting at 238e46e72, run the default broad pytest suite in the disposable test Compose project. Run the opt-in 96-case Disturbed matrix separately with retained artifacts. Compare output bytes to the published provenance and use the documented source-review process only when the effective inputs and rendered report match. Diagnose subsequent failures independently. Completion requires a passing full-suite execution from the final checkout with existing test selection.

## Progress

- The previous broad receipt stopped after 453 passes at the Disturbed report gate.
- The isolated database, Redis and browser runtime passed preflight. The full suite and native matrix are running.

## Surprises & Discoveries

Commit c36a7ca70 added Armored Bare lookup rows outside the published vegetation classes. Both lookup files are covered by the report's provenance.

## Decision Log

Retain the original report and provenance only if replay confirms byte parity. Keep the completed Omni package historical.

## Outcomes & Retrospective

Pending the native comparison and broad suite.
