# ADR-0169: Watershed default for Palouse cropland rotation

Date: 2026-12-05

Status: Accepted for next-beta design. Runtime cutover is pending.

## Decision and provenance

In the December 5, 2026 WEPPpy design conversation (Pacific time), the interface owner reported a discussion with Erin Brooks and Mariana Dobre. Brooks suggested fallow frequency and inclusion of winter wheat, spring barley and pea. The owner endorsed the subsequent design and requested documentation and implementation planning. Codex authored this record. Local histories, numeric rates and treatment-specific operations await verification. No specialist sign-off on those values is recorded.

## Decision and rationale

At cutover, supersede the [ADR-0161 class-82 default](ADR-0161-palouse-class-82-rotation.md). The owner amended the earlier manual-selection design on December 5, 2026: classify once from watershed pixels, with annual cropping as the fallback. Aggregate the stable and dynamic dryland codes by family within the cultivated watershed mask. The unique plurality selects the family; a tie or no eligible votes selects annual. Preserve explicit upload treatments and allow subsequent edits. A centroid or separate hillslope vote would change the spatial meaning. Store counts, source identity and the fallback reason for review. The [mapping contract](../schemas/palouse-agriculture-rotations.md) specifies eligibility, boundaries and treatment qualification.

## Risks, evidence and recovery

Insufficient evidence is most likely for occasional fallow and numerical N reductions. Leave incomplete options unpublished and record the gap. Compare generated input calendars, harvests and nutrient results before cutover. Roll back a failed release by reverting the catalog and its matching selection/preparation behavior together. The beta scope excludes backporting or translating old projects. Add the chosen rates, assumptions, sources, native results and responsible decision owner to a parameterization ADR before merging executable defaults.
