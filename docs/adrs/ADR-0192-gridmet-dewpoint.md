# ADR-0192: Preserve gridMET humidity and make Jimf text clipping optional

Status: Accepted, locally verified
Date: 2026-12-24

## Context

WEPPpy derives daily dew point (TD) from gridMET temperatures and relative
humidity (RH). Both point retrieval and interpolation currently replace
values below daily minimum temperature (Tmin) with Tmin before saving
Parquet. That discards information needed to evaluate humidity in
[cligen-rs A4b-STOCH](https://github.com/rogerlew/cligen-rs/pull/9).
The PRN format carries only precipitation and temperature.

## Decision

Keep the derived TD and the original RH pair through acquisition and
mapped generation. Offer **Clip dew point to Tmin** in **Climate → Advanced
options** for Jimf CLIGEN 5.3.2 gridMET builds. Default to checked.
The [gridMET contract](../schemas/cligen-executable-selection-contract.md#gridmet-dew-point)
defines the control, its hint and the route boundaries.

## Decision Provenance

The WEPPpy operator and Codex discussed the boundary on 2026-12-24 at
approximately 14:55 UTC. The operator requested the default-on control
and seasonal evapotranspiration (ET) hint around 15:06 UTC. The operator
owns the decision. Codex prepared the design. The implementing agent for
[the gridMET package](../work-packages/20261224_gridmet_dewpoint/package.md)
owns delivery and validation.

## Change Summary

Keep MetPy's dew point calculation from (Tmin + Tmax)/2 in °C and
(RHmin + RHmax)/2 in percent. Remove max(TD, Tmin) from both clients.
Checked Jimf builds apply that lower bound only when replacing dew point
in generated text. Unchecked builds use TD directly. Both use original
gridMET °C values before PRN rounding. Retain existing text behavior for
other PRN consumers. Mapped cligen-rs receives unfloored TD with both RH
extrema, regardless of any stored Jimf preference.

## Rationale

A dry day's TD can fall below Tmin. The operator reports that clipping
generally improves seasonal ET and wants existing projects to keep that
choice. The hint conveys modeling guidance. No new ET validation or
universal improvement is claimed. Preserving the full source series lets
users compare the two text treatments without changing the data.

## Alternatives Considered

Clipping on acquisition loses the dry-day signal. A switch in
`df_to_prn` cannot control dew point because the file omits it.
Changing the default would change historical Jimf results on rebuild.

## Consequences

Old acquisitions remain readable and may already be floored. Equality at
Tmin alone cannot diagnose clipping. Use newly prepared inputs for A4b
and for comparisons with clipping off.

## Evidence

See the [contract decision and verification plan](../work-packages/20261224_gridmet_dewpoint/artifacts/20261224_contract_decision.md).
The [verification record](../work-packages/20261224_gridmet_dewpoint/artifacts/verification.md) covers generated files and the broader test run.

## Risk and Rollback Notes

A misplaced floor changes the mapped weather. A late unit conversion can
silently use rounded Fahrenheit. Compare output with the original Celsius
minimum. Roll back the clients, postprocessing, persistence and UI together.
Keep project files intact and identify affected builds before regenerating.
