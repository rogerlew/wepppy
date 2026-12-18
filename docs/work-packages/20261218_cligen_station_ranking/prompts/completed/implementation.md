# Preserve station choices and rank with metric elevations

## Purpose and context

A climate page should show a saved station even if a different station now scores better. The CLIGEN station database stores parameter-file elevations in feet. The ranking service compares candidates with the watershed centroid in meters.

## Progress

- [x] 2026-12-18 23:28 UTC. Replayed Mill Creek and drafted the contract.
- [x] 2026-12-18 23:30 UTC. Reviewed and committed the contract as bfeb5f06b.
- [x] 2026-12-18 23:41 UTC. Reproduced both regressions, repaired and validated the candidate for PR integration.

## Surprises & Discoveries

The saved January ranking matched the current mixed-unit scores. A list request persists a choice even without a station change.

## Decision Log

2026-12-18 UTC. The operator required a contract-first repair. Preserve saved IDs and raw elevations. Convert only for comparison.

## Plan of work and milestones

First commit the reviewed decision in artifacts/20261218_contract_decision.md and its linked contract. Then add failing ranking and refresh regressions before editing the three modules named there. Change the elevation resolver and list initialization. Check the rendered list against disk and inspect a generated climate file. Finally commit evidence and confirm merge ancestry.

## Concrete steps and acceptance

From the task checkout run wctl run-pytest tests/climates/test_cligen_station_search.py tests/nodb/test_climate_station_catalog_service.py tests/weppcloud/routes/test_climate_bp.py, then wctl run-pytest tests --maxfail=1. Expect Dayton first by multi-factor and Walla Walla first by distance. A saved second choice must survive a reload. Record results in the tracker.

## Idempotence and recovery

Repeat against temporary runs. No production mutation. Revert implementation by PR if selection or unit tests regress. Existing service, SQLite and NoDb interfaces are sufficient.

## Outcomes & Retrospective

Mill Creek now ranks Dayton first by multi-factor and retains explicit choices. Both implementation reviews passed. See tracker.md for test limits and the PR for integration status. This closes local implementation, with deployment excluded.
