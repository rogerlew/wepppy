# ADR-0190: Preserve observed precision with opt-in CLIGEN Rust

Status: Accepted for implementation
Date: 2026-12-23

## Context

PRN quantizes rain and temperatures and cannot carry the humidity series
needed for typed climate output. The installed Fortran also advances
the K10 time-to-peak stream for positive burns.

## Decision

Follow [CLIGEN-01](../schemas/cligen-executable-selection-contract.md).
Pin the release and observed policy at creation. Keep existing defaults.

## Decision Provenance

Operator and Codex in this task conversation, 2026-12-23 around 20:57
Pacific. The operator approved the recommendations and owns the decision.
Codex implements and verifies them.

## Change Summary

Keep PRN quantization (0.01 inch and integer °F), sentinel and automatic
burn rules. Opt-in Rust uses the same burn count on K1–K9. In mapped
mode feed the original daily mm and °C, preserving the producer's existing
radiation, wind and temperature corrections. For GridMET map both RH
extrema and the independent dew point. Daymet and historic PRISM use
daily dew point to derive RH under the pinned CLIGEN equations. Retain
Daymet February 29, marking the supplied December 31 in leap years
unobserved. Exclude incomplete months and years from complete observed
summaries. If MX .5 P adjustment is enabled use complete observed monthly
totals in mm divided by 25.4 for inches, retaining the 0.05 inch skip
threshold, 0.5–2 ratio bounds and current station formatting. Do not
quantize mapped rain before generation. Keep raw PRISM dew point in v2,
floor model text at final Tmin and repeat from raw after revisions.
Use Rust exhaustion for strict failure or the existing authorized warning
path. Fortran warning timing remains unchanged.

## Rationale

The full series supports typed humidity and trace storms while preserving
the text model interface and the ability to reproduce legacy workflows.

## Alternatives Considered

PRN reconstruction loses precision and humidity. Silently switching engines
or zeroing positive burns changes realizations and breaks attribution.

## Consequences

Storm timing, trace occurrence and derived statistics may differ. No
claim of scientific improvement or cross-release positive-seed parity.

## Evidence

[Binary comparison](../work-packages/20261223_cligen_rs_integration/artifacts/comparison.md)
and [mapped readback](../work-packages/20261223_cligen_rs_integration/artifacts/mapped-probe.md).

## Risk and Rollback Notes

On failed verification, withdraw new selections and restore the pinned pair.
Never repoint a release ID or reclassify an existing project.

## Implementation Notes

Require real climate and model readback before rollout.
