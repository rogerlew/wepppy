# ADR-0196: Separate fractional rock exposure from canopy in private Disturbed OSS projects

Status: Accepted for private evaluation
Date: 2026-12-29

## Context

A dominant mineral profile can hide a mapped rock component. Filling an exposed bedrock horizon with estimated soil properties can create storage where there is no mineral soil. Forest canopy also occurs over rocky map units.

## Decision

Keep management and hydraulic exposure separate in the private Builder recipe. Use the pinned survey, Forest and observed CLIGEN contracts. Keep ordinary Builder selections and historical projects unchanged.

## Decision provenance

The project operator and Codex worked through the Forest campaign on 29 December 2026 and the continental coverage amendment on 30 December (PST, exact decision times unavailable). The operator retained canopy and required continental coverage where survey detail is sparse. Codex implemented the paired adapters and recorded the R11 policy. The 31 December integration retains private evaluation.

## Change summary

- Resolve material before mineral estimates. Use native Rosetta H2 or H3 for missing mineral properties. Preserve the [survey conductivity decision](ADR-0194-forest-survey-bottom-conductivity.md).
- Replace the single dominant profile assumption in this recipe with fractional exposure. Under the R11 continental policy count surface bedrock fully and rubble at half share for effective armor. Retain the source fractions. Lateral arrivals enter available soil under D0. A fully exposed OFE has no mineral profile. Keep canopy independent of exposure.
- Replace R10 incomplete-material holds with the frozen continental catalog and auditable donors. Use the largest contributing mineral area with numeric map-unit ties. Retain excluded components and unidentified shares. Use the national center for unmapped area. Failed requests still stop the build.
- Default the private recipe to daily v2. The hourly v3 choice adds prepared ERA5-Land temperature. Both require daily humidity extrema for MELODIST H4. Supply Daymet vapor pressure, gridMET relative humidity extrema or PRISM deficits converted to relative humidity. Use mean dew point for impossible PRISM endpoint pairs and record the substitution.

## Rationale

This preserves mapped evidence, makes missing data visible and permits comparisons across basins without converting forest to bare land.

## Alternatives considered

Automatic Armored Bare would remove observed canopy. A universal local soil proxy would hide regional differences. Dew point alone would discard available daily humidity information.

## Consequences

Component percentages do not locate individual outcrops. Half weighting for rubble is provisional. Complete coverage does not imply accurate storage or erosion. Cedar and Blackwood showed different runoff and sediment effects.

## Evidence

See [soil provenance](../schemas/forest-rs-soil-producer-contract.md#continental-inventory), [recipe controls](../schemas/disturbed-oss.md), [R11 qualification](../work-packages/20261226_forest_rs_soils/artifacts/r11.md) and the [R15 comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a963e9ba/docs/work-packages/20261229_rock_outcrop/r15/README.md).

## Risk and rollback notes

Withhold admission on stale inventory, missing provenance or invalid climate. Withdraw the private descriptor and restore the previous matched image, inventory and project generation together. Wider use requires separate review of the recorded regressions.

## Implementation notes

Keep the two observed choices bound to the recipe revision and preserve the installed binaries, data and generation identities in receipts.
