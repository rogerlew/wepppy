# ADR-0193: Preserve the midpoint for inverted gridMET temperatures

Status: Accepted for implementation
Date: 2026-12-25

## Context and evidence

A read-only sample of 11,527 interpolated series across nine projects
found 358 inverted pairs in 95,390,442 days. PRN rounding left 131
inverted in climate text. Two of 243,161 days in 19 point files were
inverted. These counts describe the sample only. See the
[incident record](../work-packages/20261225_gridmet_temperature_ordering/artifacts/20261226_contract_decision.md).

## Decision and rationale

Previously gridMET extrema passed straight through to PRN conversion,
mapped forcing and DEP NEXRAD temperature replacement. For finite
Tmax < Tmin, set both derived values to Tmax/2 + Tmin/2 in °C before
conversion. This keeps the arithmetic mean of the extrema and minimizes the sum of squared
changes subject to an ordered pair. Follow the
[forcing contract](../schemas/cligen-executable-selection-contract.md#gridmet-temperature-ordering).
Preserve the [dew point decision](ADR-0192-gridmet-dewpoint.md).

## Decision provenance

In the Codex session on 2026-12-25 around 22:03 Pacific, the WEPPpy
operator requested implementation after reviewing the midpoint proposal.
The operator owns the decision. Codex proposed the correction and
implements it. Both participated in the session.

## Alternatives considered

Swapping creates a positive range unsupported by the observations.
Changing one endpoint shifts the mean. Rounding loses precision and
does not reliably restore ordering. Changing the interpolation method
would affect valid days and leave point failures unresolved.

## Consequences and rollback

Affected days have zero range before conversion. Text rounding can
shift the represented midpoint. Rebuilds may change simulation results.
Original observations remain available, including the original minimum
for historical dew point clipping. If valid days or acquisition values
change unexpectedly, revert the forcing change and regenerate from
retained data. Existing published runs remain unchanged.
