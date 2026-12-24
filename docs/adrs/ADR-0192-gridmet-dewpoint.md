# ADR-0192: Preserve gridMET dew point for mapped CLIGEN input

Status: Accepted for implementation
Date: 2026-12-24

## Context

The two gridMET acquisition routes replaced dew point below the daily
minimum temperature with that minimum. This removed information before
a mapped build or a calibration study could inspect it.

## Decision

Apply the existing lower bound only when replacing gridMET dew point in
legacy text. Follow [Observed routing and outputs](../schemas/cligen-executable-selection-contract.md#observed-routing-and-outputs)
and retain [ADR-0190](ADR-0190-cligen-observed.md) for the rest of the routing.

## Decision Provenance

The WEPPpy operator and Codex discussed the adjustment in the cligen-rs
task conversation on 2026-12-24 around 14:55 UTC. The operator owns the
decision. Codex implements it.

## Change Summary

Compute TD with MetPy from the arithmetic means of daily temperature
extrema and RH extrema. Previously both gridMET clients returned
max(TD, Tmin). Return TD and keep RHmin and RHmax intact after spatial
selection. Apply max(TD, Tmin) in °C only for the existing PRN and
supplemental text edits. Keep the source minimum before PRN rounding.

## Rationale

A dry day can have dew point below Tmin. The scalar and the supplied RH
endpoints serve different purposes. A4b-STOCH needs both for comparison.

## Alternatives Considered

A PRN flag cannot convey humidity. The format carries only precipitation
and temperatures. Inferring a past floor from equality would also flag
legitimate equalities.

## Consequences

New mapped v2 and mapped text can report lower TD. Existing Parquet may
have lost the original value. No files are rewritten on read.

## Evidence

See the [gridMET package](../work-packages/20261224_gridmet_dewpoint/package.md)
and the [producer regression](../../tests/nodb/test_cligen_observed_producers.py).

## Risk and Rollback Notes

Consumers assuming TD ≥ Tmin must use the appropriate legacy route.
Revert preparation and text edits together if legacy output changes or
mapped data lose source precision. Reacquire affected data for comparison.
