# Extract signed-in run-header render setup

## Purpose and milestones

In `tests/weppcloud/routes/test_pure_controls_render.py`, collect a passing baseline and extract the repeated fixed-header lookup, user creation and request construction. Pass each case’s role and template inputs to the helper. Repeat the same command and compare the ordered PASSED records and the assertion and decorator syntax trees.

    wctl run-pytest --profile python -- tests/weppcloud/routes/test_pure_controls_render.py -q -rA

## Progress

- [x] Identify matching header cases and start baseline validation.
- [x] Extract shared setup and compare scoped results.

## Surprises & Discoveries

The earlier Pure controls packages addressed environment isolation and climate setup. Several other header cases use a different request, identity, or template environment.

## Decision Log

Limit extraction to cases with the standard signed-in render setup. Preserve their role arguments and leave case-specific inputs beside their assertions.

## Outcomes & Retrospective

The module shrank by 40 lines. The clean baseline and candidate each passed the same 303 cases in order with four dependency deprecation warnings. All 161 test functions retained their assertion and decorator syntax trees.
