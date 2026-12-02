# ADR-0161: Palouse Agriculture class-82 rotation

Status: Accepted for rotation selection

Date: 2026-12-02

## Context and decision

For a new Palouse Agriculture build, map cultivated cropland (code 82) to winter wheat → spring barley → summer fallow. This applies to NLCD and corrected uploads. A tester can replace the initial treatment using the existing landuse controls. Class 82 supplies no field-specific crop history.

## Decision provenance

The Palouse interface owner approved the rotation in the implementation conversation with Codex on December 2, 2026 (Pacific time). Codex recorded the decision and inspected the checked-in management calendars.

## Rationale and alternatives

Native simulations of the intermediate-precipitation conventional, mulch-till and no-till rotations each produced both cereal harvests. Both stacking orders tested for the Hangman wheat–lentil candidate produced zero wheat yield. That family remains a candidate after calendar correction. The legacy map assigns corn/soybean to code 82 and cannot supply the Palouse Agriculture default. [Native trial results](../work-packages/20261202_palouse_agriculture/artifacts/20261202_catalog_preflight.md)

## Implementation, risk and rollback

In the three-year management files the barley seeding date is model day 115. Autumn wheat seeding occurs on day 274 at the end of fallow for the following wheat harvest. The first modeled wheat harvest can therefore depend on the initial condition. Check the emitted chemistry schedule across this rotation boundary before enabling the preset. If the receiving crop, application date or dose fails validation, withhold the affected catalog treatment and preserve saved project assignments. [Management catalog](../schemas/palouse-agriculture-mvp.md#management-catalog)
