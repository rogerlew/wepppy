# Disturbed annual crop rotation

## Purpose and milestones

Give interfaces backed by disturbed.json three selectable tillages of the wheat-first annual crop rotation. Reuse the existing single-OFE, wheat-first PCW decks. Add only new keys, preserve existing rows and verify the effective map selections through rendered managements and fresh native harvests. Compare thirty-year results across the twelve regional station–soil pairs and retain annual results, receipts and a readable regional report.

## Progress

- [x] Identify the three catalog decks and the reference report.
- [x] Run the standard hillslope executable across the 36 cases.
- [x] Check the field comparisons, validate the catalog and retain the report.

## Decision log

The operator selected all three tillages and a work-package report. Use the established Palouse keys 223, 225 and 227 with the ordinary agriculture crops class. Hold each site's soil fixed across tillages because these interfaces have no Palouse soil-tillage policy.

## Surprises & Discoveries

The repository already contains the three wheat-first single-OFE files and the prior study's donor projects are available on the study host.

## Validation and recovery

Use fresh staging under /workdir. Verify each native run completed, the crop sequence and harvest dates match each file, and the outputs cover 30 years. Compare Pullman wheat and the local spring crops with the documented field observations. Regenerate the evidence in a new directory to repeat a run.

## Outcomes & Retrospective

Completed locally on 2026-12-11 UTC. Two fresh 36-case replays produced the same annual results. The regional report records the excessive cereal yields and the limits on interpreting the no-till pea advantage. See the package tracker for replay commands and native output locations.
