# Implement the next Palouse Agriculture rotation catalog

## Purpose and progress

A project owner can choose a representative management history for generic cropland, compare it with alternatives, and inspect the resulting crop and chemistry outputs. Begin with the [mapping contract](../../../../schemas/palouse-agriculture-rotations.md) and [running MVP](../../../../schemas/palouse-agriculture-mvp.md).

- [x] 2026-12-05 UTC — Scoped design and acceptance evidence.
- [ ] Source and qualify treatments.
- [ ] Implement assignment and build native artifacts.
- [ ] Exercise real projects, complete review and record release disposition.

## Milestones

1. **Reconstruct the calendars.** Inventory the entries and physical files in `wepppy/wepp/management/data/palouse_agriculture_map.json`, the beta's class-82 and Hangman ADRs, existing phase lookup and fertilizer reports. Prepare one row per harvest year for each candidate. Verify spring pea is harvested and identify barley and pea proxies explicitly. Confirm fallow management and the following autumn seeding. Request the two local occasional-fallow histories. Continue work on sourced annual and alternate-year rotations while evidence is outstanding.
2. **Parameterize treatments.** Record rotation order, repeat length, fallow count, site applicability and phase-specific operations for each qualified tillage variant. Pair programs with identical physical management. Record product analysis, rate, placement, event date, predecessor credits and units. Check the reduced program changes only cereal N. Keep a matrix of supported, provisional and withheld combinations with reasons. Update the parameterization ADR with numeric decisions and sources before merging executable defaults.
3. **Change the assignment workflow.** Trace Build Landuse, upload materialization, NoDb locking, class replacement, Modify Landuse, Omni cloning and the Agriculture report before editing. Specify the saved owner choice and request field and review the additive project-state change against the NoDb contract. Validate the effective treatment key before committing a build. Keep the original dominant source class alongside the effective assignment. Verify retry, reload and rebuild from corrected landcover. Reject invalid keys and missing required selection without partial assignments. Show the choice wherever generic class 82 needs a treatment; accept an all-noncrop or fully treatment-coded raster without it. Update help alongside the implemented controls at release.
4. **Qualify physical and chemical behavior.** Run fresh native projects long enough to cover a ten-year window and cross a cycle boundary. Decode the prepared management and chemistry actually consumed under `wepp/runs/`. Compare ordered operations, crop identities, seeding/harvest dates, tillage/residue handling, fallow counts and fertilizer product mass against the approved schedule. Catch double applications at year boundaries and missing autumn wheat starts. For paired reference/reduced runs check equal physical inputs and non-N additions, actual differences in applied N and readable daily output, annual nutrient exports and fertilizer-cost reports. Missing output or unexpected yield requires investigation; do not require a predetermined direction of nutrient response.
5. **Exercise user paths.** Use a mixed watershed with generic and explicitly coded cropland plus pasture. Inspect a base run, class-wide override, hillslope override and Omni child. Change a formerly cropped hillslope to grass and verify original-footprint scenario targeting and cleanup of obsolete chemistry. Exercise the no-crop case and rebuild following an invalid choice. Record source, durable state, generated input, native output and visible report for each acceptance claim. Run focused Palouse and agriculture report tests, frontend gates for UI edits, and the repository substantive-change gates. Capture independent findings in the [review](../../artifacts/correctness-review.md) and complete the tracker before handoff.

## Surprises and discoveries

The current catalog uses 82 as both an incoming landcover code and a fully specified treatment. A crop–crop–fallow cycle can contain four fallows in some ten-year windows. Preserve those distinctions in the catalog and fixtures.

## Decision log

2026-12-05 UTC — The owner authorized redesign without beta migration. The original MVP package remains the evidence trail for the running preset. This plan owns the replacement mapping and its user workflow.

## Outcomes and retrospective

Planning checkpoint only. Record implementation commits, verified environment, covered combinations, missing histories and release or rollback disposition here.
