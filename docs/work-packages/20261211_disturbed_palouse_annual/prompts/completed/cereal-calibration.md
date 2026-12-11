# Tune standard-WEPP cereal yields

## Purpose and validation

Tune the biomass energy ratio (BEINP) in Disturbed-only copies of the wheat-first decks. Use one coefficient per crop shared across tillages. Fit to the Pullman Palouse silt loam (68563) ten-harvest means with the productive wheat band (90–110 bu/ac) and the local barley comparison (73–114 bu/ac). Check transfer to the other three Pullman soils and the other two station climates. Rerun all 36 cases with the catalog replay in the package tracker, check harvested crop/day and update annual grain, runoff, on-site loss and delivery. Compare all changes against the original run at afff39db6.

## Progress

- [x] Select fitting fixture, targets and shared parameters.
- [x] Select and verify coefficients, update report and review.

## Decision Log

Keep the original PCW files available to Palouse Agriculture. Shared coefficients preserve the three tillage calendars and avoid fitting separate cultivar values to differences between management systems. A fit to the productive-field wheat band leaves the clay-ridge case uncalibrated.

## Surprises & Discoveries

The regional decks and initial calibration inputs are available from the original run.

## Outcomes & Retrospective

Completed 2026-12-11 UTC. The 22/22 trial met both crop targets for all three tillages. All 36 effective catalog cases completed and yielded grain in every year. Across four Pullman soils, 111 of 120 wheat harvests and 120 of 120 barley harvests met the respective field comparisons. The tracker links the report, reproducible inputs and ADR.
