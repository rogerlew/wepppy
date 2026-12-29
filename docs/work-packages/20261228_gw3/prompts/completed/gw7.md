# Connect the staged groundwater build

## Purpose and scope

A prepared Forest project should regenerate every hillslope pass for recharge, reroute the same water after a change to the regional aquifer and recover its old results. A pass is one hill's binary history. Version 3 carries drainage and version 2 carries withdrawals. A release label alone cannot qualify this change.

## Progress

- [x] Start from merged reader f9c205229 and inspect the installed extension.
- [x] Stage a private executable pair and validate both declarations before execution.
- [x] Exercise the producer, reports, failed generations, reuse and rollback.
- [x] Record reproducible evidence and keep deployment unchanged.

## Implementation and verification

Use the Forest-RS groundwater GW2 schema files and GW6 synthetic fork from the sibling checkout. Add a staged runner beside wepp_runner/forest_recharge.py. Use the existing Forest control renderer, channel preparation and reader. Preserve the old project and write a separate candidate generation. Verify the generated TOML, native reader and reports before changing the selected generation. Test from the WEPPpy worktree with wctl run-pytest --profile python -- tests/wepp_runner -q. Run the Forest GW7 replay with the actual native package, then check all hashes after rollback.

## Surprises & Discoveries

The production 7778 producer inserts an identical horizon at 200 mm. Preserve that split in both preparations.

## Decision Log

Exercise prepared projects explicitly. Leave the approved binary trust anchors, public selectors, jobs and deployments unchanged until operator review.

## Outcomes & Retrospective

All 82 files matched after rollback. The staged profile passed migration, aquifer reuse and rejection checks. See the [tracker](../../tracker.md) for repository validation and remaining limits.
