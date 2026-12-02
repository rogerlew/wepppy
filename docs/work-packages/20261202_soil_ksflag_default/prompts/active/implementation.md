# Generated soil ksflag default

## Progress

- [x] Trace gridded SSURGO, single-map-unit SSURGO and Disturbed conversion.
- [ ] Review and commit the contract checkpoint.
- [ ] Resolve the initial setting, correct explicit single-map-unit handling, update the Soils help and verify artifact tests.

## Surprises & Discoveries

Single-map-unit builds currently replace an explicit boolean with None. Disturbed 7778 retains the source flag while 9002 uses the class lookup.

## Decision Log

On December 2, 2026 the operator approved applying the non-Disturbed default to noncropland sharing the same soil. Preserve saved settings and explicit overrides.

## Outcomes & Retrospective

Pending execution. Follow the checkpoint and outcome in the package tracker.
