# Implement the next Palouse Agriculture rotation catalog

## Purpose and progress

A project owner can choose a representative management history for generic cropland, compare it with alternatives, and inspect the resulting crop and chemistry outputs. Begin with the [mapping contract](../../../../schemas/palouse-agriculture-rotations.md) and [running MVP](../../../../schemas/palouse-agriculture-mvp.md).

- [x] 2026-12-05 UTC — Scoped design and acceptance evidence.
- [x] 2026-12-05 — Implemented SSURGO surface conductivity by management in staged single-OFE soils and compared the conventional Rust estimate with native zero-input estimation.
- [x] Qualified the current catalog through the [production tillage validation package](../../../20261205_palouse_tillage_validation/package.md). The preliminary direct-deck study supplied candidate fixtures.
- [x] Reconstructed 2014–2023 on Wilke Fields 4 and 7 and verified the 2013 predecessors. [Field-year review](../../artifacts/field-year-sequences.md)
- [x] Implemented watershed classification and four fallow frequencies with paired N programs.
- [x] Verified eight 30-year runs and reviewed the classification path. [Evidence](../../artifacts/correctness-review.md)

- [x] Correct and verify row geometry and the two-fallow calendar, exercise the mixed-upload Omni workflow, verify paired runtime dependencies, and complete independent re-review.

- [x] Correct numerical drift in shared mineral phosphorus transfers, run the native regression suites and independent non-Palouse comparisons, then repeat Palouse qualification with the corrected release.

- [x] Repeat the complete study against the vendored WEPPpy files and deploy the qualified release to Forest. [Post-vendoring study](../../artifacts/corrected-qualification/postvendor/results.md)
- [x] Rebuild `fractious-injustice` through rq-engine with its original weather. Rerun the parent and all 14 agricultural comparisons, preserving both release-specific evidence sets.
- [x] Resolve the hillslope 138 nitrogen crash following the canonical Forest ablation protocol, qualify and vendor beta 5 revision 4, and verify its matched binary pair on Forest.
- [x] Complete final application regression on the qualified release. All 15 failures reproduced on the merge base. [Final broad gate](../../artifacts/final-broad-gate.md)
- [x] Obtain exact candidate approval for the native dependency pin and merge PR #795. The [tracker](../../tracker.md) records both source identities and links the separate post-merge publication check.

## Surprises and discoveries

The current catalog uses 82 as both an incoming landcover code and a fully specified treatment. A crop–crop–fallow cycle can contain four fallows in some ten-year windows. Preserve those distinctions in the catalog and fixtures.

The 2010 Wu/Brooks coauthored study used separate site-calibrated CT and NT fractions. The mulch coefficient remains a beta assumption.

The historical Wilke sequences support the two occasional-fallow frequencies. The operating calendars reuse the beta crop phases.

A diagnostic replay of all eight beta 5 cases found a period phosphorus residual of +0.836324 kg/ha for five fallows with Reduced N. Its 10,957 daily checks passed. The previous deck also failed (+1.070078 kg/ha). Conservative mineral-P transfers accumulated rounding error in native pool storage.

## Decision log

The owner prioritized fallow occurrence and paired fertilizer management. Use three fallows per ten years as the transition starting value and retain two as a selectable treatment. [Parameterization and rationale](../../../../adrs/ADR-0171-palouse-fallow-frequency-defaults.md)

The owner explicitly included the shared solver correction and broader regression testing in this work. Preserve the original acceptance tolerances and historical executable. Check ordinary WQ consumers and phosphorus-fertilized cases, compare physical outputs and qualify both native executables before selecting the new version for fresh Palouse Agriculture projects.

Release the shared solver correction as **beta 5 revision 3** at the owner’s request. Keep the established executable names, publish the checksums for both roles and sync the Forest changelog and release notes into WEPPpy.

## Outcomes and retrospective

Eight native runs qualified the four physical schedules at both N levels. A fresh watershed build and reload verified assignment only to generic cropland. Independent review identified a missing watershed polygon digest in the source identity, now included in freshness checks. Field calibration remains open.

Subsequent independent review found that the numeric crop-row spacings in the three new decks materially exceed documented regional drill spacings and that the two-fallow sequence recrops barley three times consecutively. The native checks establish the fallow years and fertilizer pairing. Review field assumptions, address the UI and test findings, and repeat qualification before release. [Implementation and agronomy review](../../artifacts/implementation-agronomy-review.md)

The re-review accepted the revised drill geometry, spring pulse, post-lentil nitrogen adjustment and limited pre-burndown spring growth in managed fallow. All eight 30-year crop and fertilizer combinations passed the existing N and P checks on beta 5 revision 3. The fresh parent and child used the same released pair and preserved the original cropland footprint. Twenty regional tillage cases exceeded the full-period N tolerance on both revisions. Use the per-constituent results when interpreting those fixtures. [Revision 3 qualification](../../artifacts/corrected-qualification/beta5-revision3/results.md) · [Regional review](../../artifacts/regional-chemistry-review/review.md) · [Non-Palouse regression](../../artifacts/shared-solver-regression.md)

The owner authorized a separate **beta 5 revision 4** and required Forest's established ablation protocol. Incident `20261206_fractious-injustice_p138_wq_nitrogen` records full shared-input staging, the 39-year baseline, gated observation, one behavioral mechanism per lane and the original acceptance thresholds. Qualify the near-freezing nitrogen partition and the separate stable-organic-N storage precision issue independently before considering a combined release. Preserve the earlier artifacts. Qualify the final pair on the regional matrix, non-Palouse examples and the named watershed via rq-engine. [Forest protocol](https://github.com/wepp-in-the-woods/wepp-forest/blob/7967017d3428043784b65fc05e8cf3c3f1d0862e/docs/ablation/protocol.md) · [Hill 138 incident evidence](../../artifacts/forest-fractious-injustice/scientific-review/volatilization-failure.md)

The independent review cleared both isolated nitrogen changes for combined qualification on December 6. A guard that skipped the division lost a representable nitrate transfer. Recomputing the two pathways at the singular boundary preserved that transfer. Widening the stable organic nitrogen stock separately closed the largest baseline imbalance on hill 52, from −1.522196 to −0.001264 kg/ha. Swapping only the nitrogen stress returned to crop growth reproduced all seven physical output files across the two completed trajectories on hill 138. The combined source `316eb7f3a4f74a78b52fd57aac4235ec45945f65` passed the frozen gates.

All 160 original weather inputs matched during the Forest rebuild. All 144 farm hillslopes closed their daily and full-period N and P budgets. The API completed the 14 scenarios, and an independent readback reproduced all 135 values in the 15-target rendered report. Synchronized crop phases and an initialization-season storm materially influence some erosion comparisons. [Full site results and calibration limits](../../artifacts/forest-fractious-injustice/scientific-review/revision-4/site-results.md)
