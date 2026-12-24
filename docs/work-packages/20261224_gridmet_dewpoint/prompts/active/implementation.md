# Keep gridMET dew point intact for mapped climate generation

## Purpose

A user should be able to inspect a dry day below Tmin in both the acquired
table and the generated v2 table. Preserve the older text processing for
projects using rounded precipitation and temperatures (PRN).

## Progress

- [x] 2026-12-24 14:56 UTC. Located both adjustments and the text consumers.
- [x] 2026-12-24 15:05 UTC. Implemented and verified generated outputs.
- [ ] Run broad checks and record the handoff.

## Surprises & Discoveries

The PRN serializer changes Tmin to rounded Fahrenheit in place and carries
no humidity. The text replacement routine writes whatever it receives.

## Decision Log

On 2026-12-24 the operator chose to retain the floor at legacy replacement.
Codex follows the PRN editing contract for both executables. A mapped build
must return before this adjustment.

## Context and Orientation

In wepppy/climates/gridmet, gridmet_singlelocation_client.py retrieves a
point and client.py interpolates daily values. Both compute a scalar dew
point using MetPy. In wepppy/nodb/core/climate_build_helpers.py, mapped
forcing sends columns directly to Rust. The PRN path applies other fields
after generation via ClimateFile.replace_var.

## Plan of Work

First extend test_gridmet_precision in tests/nodb/test_cligen_observed_producers.py
to compare independently computed dew point and RH with saved data. Remove
both upstream floors. Use a local helper for text-only gridMET replacements,
preserving Celsius during point serialization. Exercise the suffix test in
tests/nodb/test_climate_build_helpers.py with actual Tmin values.

## Concrete Steps

From the WEPPpy root run the following before and after implementation.

    wctl run-pytest --profile python -- tests/nodb/test_cligen_observed_producers.py -k gridmet_precision -q

## Validation and Acceptance

Expect the previous dry case to fail at the acquisition boundary, then
inspect both mapped and PRN output. The installed CLIGEN executables must
produce real files. Verify that dry weather survives in mapped forcing and
output and legacy text retains the original minimum. Run affected climate
suites and broad preflight. Record any test environment constraints.

## Idempotence and Recovery

Tests use temporary directories. Revert the paired client and consumer
edits together to restore old preparation. No in-place data repair.

## Outcomes & Retrospective

The focused run passed 638 tests. See the tracker for receipts.
