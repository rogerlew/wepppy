# ADR-0186: Fixed snow albedo for shortwave melt

Status: Accepted
Date: 2026-12-21

## Context and evidence

The operator wants a controlled way to test early spring depletion. [Forest melt.for](https://github.com/wepp-in-the-woods/wepp-forest/blob/b03b7b644b81e961e775778fec672f6aa5e6e8e7/src/melt.for#L146-L150) documents 0.0607 as the coefficient including 50% absorption. The [control package](../work-packages/20261221_snow_albedo_control/package.md) follows a local sensitivity study (WEPPpy study commit 5deaf7410). At five openWEPP SNOTEL fixtures, setting 0.70 delayed sustained half-depletion by a median two days across 173 paired seasons. Timing improved at four sites and worsened at CSS Lab. At Blackwood the March–June half-flow date moved 4.18 days later and agreement with the gauge worsened.

## Decision and change summary

Allow a constant reflected fraction from 0 through 1. Multiply the existing solar melt term by (1 − albedo) / (1 − 0.50). Preserve its operation order at the default. Apply to hillslopes and channels. Keep frost, soil albedo, evapotranspiration, precipitation partition and other energy terms unchanged. Preserve the effective default of 0.50 by omitting the optional key in generated controls at that value.

## Decision provenance

The WEPPpy operator and Codex discussed snow albedo in the project conversation on December 21, 2026 around 16:06 PST. The operator owns the decision. Codex implements it.

## Rationale and alternatives

This isolates a single sensitivity without adopting an aging curve or fitting a new default. Simply multiplying the legacy term by the absorbed fraction again would halve solar melt at 0.50. A higher universal default would make already late sites worse.

## Consequences, risks and rollback

A constant fraction cannot represent fresh snowfall and subsequent aging. Calibrate against snow storage and timing together. Unsupported executables cannot apply a custom fraction. For a consistent return to the default, reset to 0.50 and rerun both stages. Watershed-only runs intentionally reuse the existing hillslope passes. The operator accepts the possibility of different settings in those passes to keep expert rerouting simple. Retain historical inputs with their outputs.
