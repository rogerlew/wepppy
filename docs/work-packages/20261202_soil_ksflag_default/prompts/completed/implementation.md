# Generated soil ksflag default

## Progress

- [x] Trace gridded SSURGO, single-map-unit SSURGO and Disturbed conversion.
- [x] Review and commit the contract checkpoint at `c0ede5741`.
- [x] Resolve the initial setting, correct explicit single-map-unit handling, update the Soils help and verify artifact tests.

## Surprises & Discoveries

Single-map-unit builds previously replaced an explicit boolean with None. Disturbed 7778 retains the source flag while 9002 uses the class lookup.

## Decision Log

On December 2, 2026 the operator approved applying the non-Disturbed default to noncropland sharing the same soil. Preserve saved settings and explicit overrides.

## Outcomes & Retrospective

The implementation and targeted acceptance are complete. The broad-suite climate dependency limitation and successful isolated retest are recorded in the [tracker](../../tracker.md).
