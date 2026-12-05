# ADR-0169: Owner-selected Palouse cropland rotation

Date: 2026-12-05

Status: Accepted for next-beta design. Runtime cutover is pending.

## Decision and provenance

In the December 5, 2026 WEPPpy design conversation (Pacific time), the interface owner reported a discussion with Erin Brooks and Mariana Dobre. Brooks suggested fallow frequency and inclusion of winter wheat, spring barley and pea. The owner endorsed the subsequent design and requested documentation and implementation planning. Codex authored this record. Local histories, numeric rates and treatment-specific operations await verification. No specialist sign-off on those values is recorded.

## Decision and rationale

At cutover, supersede the [ADR-0161 class-82 default](ADR-0161-palouse-class-82-rotation.md) with an explicit owner choice for generic cropland. Organize choices by ordered rotations with zero, two or three, and five fallow harvest years per ten. Cultivated cover identifies the area to manage. It provides no evidence of tillage, fertilizer or actual rotation. An automatic assignment from the historical agroecological overlay would have the same field-history problem. Preserve explicit assignments in uploaded rasters. Qualify each physical calendar and paired nutrient program using the [mapping contract and source references](../schemas/palouse-agriculture-rotations.md).

## Risks, evidence and recovery

Insufficient evidence is most likely for occasional fallow and numerical N reductions. Leave incomplete options unpublished and record the gap. Compare generated input calendars, harvests and nutrient results before cutover. Roll back a failed release by reverting the catalog and its matching selection/preparation behavior together. The beta scope excludes backporting or translating old projects. Add the chosen rates, assumptions, sources, native results and responsible decision owner to a parameterization ADR before merging executable defaults.
