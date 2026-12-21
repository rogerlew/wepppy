# Can reduced soil evaporation preserve the protection of Armored Bare?

## Purpose and Context

Use the 38 matched outcrop hillslopes from docs/work-packages/20261221_outcrop_neighbors and their Tall Grass controls from 20261221_outcrop_grass_albedo. Examine what happens to runoff, water use and sediment if rock exposes only a fraction of the modeled soil to evaporation. Keep production behavior unchanged.

## Progress

- [x] 2026-12-21 22:17 UTC. Identified the positive soil withdrawal in src/continuous/plant.rs and the bedrock boundary in src/continuous/soil.rs.
- [x] 2026-12-21 22:24 UTC. Checked the main matrix, input screens and instrumented replays.
- [x] 2026-12-21 22:26 UTC. Recorded contrasts and verified the replay patches.

## Decision Log

2026-12-21. Keep the 20% grade, 100-year weather, PMET, cover and erodibility fixed. Screen Kcb 0.25 as an input-only reduction from 0.95. Separately scale positive soil evaporation demand to 10% as a sensitivity inspired by 90% cover, with no physical equivalence assumed. Compare with reduced depth and bounded bottom drainage to see where conserved water goes. Use a scratch copy only.

## Surprises & Discoveries

PMET shares a coefficient across evaporation and plant demand. Shortening a 9002 input to 400 mm gives 600 mm at runtime.

## Plan of Work and Validation

From the WEPPpy branch set PREV to the parent simulation directory, D to new scratch and R to /workdir/wepp-forest-rs. Use the parent executable for standard cases. Apply the research patch to a clean archive in D and compile with Cargo. Check the unscaled path against the parent before interpreting any effects. Run the scripts in artifacts and retain per-site fluxes and sediment. Compare daily pass volumes, annual closure, initial and event cover and sediment export. Retain failed cases explicitly. Rerun in a fresh directory if interrupted. See artifacts/reproduce.md for final commands.

## Outcomes & Retrospective

The pilot had low root uptake. Lowering soil demand decreased runoff at 24 sites. Lowering surface conductivity increased runoff at every site, with increased sediment. Keep production unchanged. The [report](../../package.md#decision) gives the next field comparison. The [replay](../../artifacts/reproduce.md) gives commands and validation evidence.

## Follow-up decision at 22:19 UTC

The Tahoe contact produced less surface runoff with lower evaporation and sent more water laterally. The 9002 conductivity correction increases with saturation. Add paired runs disabling only that correction to test its role, and independently test 100% initial rill and interrill cover to check remaining sediment export. Keep both diagnostics separate from the depth and drainage matrix.

## Follow-up decision at 22:22 UTC

The PMET perturbations sent water into different pathways across sites. Log the storm and return components of surface discharge, canopy loss and root uptake in a second scratch replay with native file equality. The adjustment control reversed the runoff response at the Tahoe contact. Test whether surface conductivity is the limiting input using stock 1 and 0.1 mm/h values, one and two orders below the 10 mm/h baseline, with both Kcb values. These are imposed research scenarios. Preserve the pilot's approved Bare conductivity.

## Follow-up decision at 22:23 UTC

The trace attributed 113.85 mm/year to residue interception under the armored pilot. Add a final structural bound removing residue interception only, with and without reduced soil demand. Hold cover, canopy, soil and roughness inputs fixed. This tests a mechanism without claiming all real rock surfaces lack interception.

## Closeout note

2026-12-21 22:26 UTC. Expanded the initial matrix to partition ET and runoff after observing opposite signs in the runoff response. The mineral bound separated the intercepted residue term from water withdrawn from soil. All changes are research inputs and scratch source patches only.
