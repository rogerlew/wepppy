# Make catalog maintenance independent of scientific completion

## Progress

2026-11-30 UTC. Traced managed producers and immediate readers. Remove duplicate watershed activation, record TotWatSed and report invalidations, and move batch indexing to the existing request API. Exercise a competing publisher between collection and guarded publication.

## Surprises & Discoveries

Return-period calculations use direct filesystem paths. Crossing the catalog barrier solely to obtain the run directory introduces a hidden dependency. Interchange already records its directory. Its README extension is outside the catalog.

## Decision Log

Retain scoped query access, readonly checks, item validation and the synchronous Roads and Culvert completion contracts. Handle only a changed publication revision as contention. Preserve all lifecycle and validation errors.

## Outcomes & Retrospective

Record focused tests, full-suite results and remaining rollout work in the tracker. This package covers source changes and local validation.

## Validation procedure

Run the RQ stage-post, batch retry selection, catalog RQ, catalog refresh, return-period dataset, Culvert orchestration, Culvert guards and Roads inspection suites with wctl in the candidate worktree. The race case requires a disposable Redis executable, and must execute. Then run the broad pytest gate with validated browser and parser dependencies. Check Markdown links, stub consistency, broad-exception rules and the final diff. Record the precise highest passing gate and any unrelated baseline failure.

2026-11-30 UTC. Completed local implementation. The RQ integration replay verifies producer completion, stale-write rejection and eventual index convergence. The tracker records scoped acceptance and the separate baseline blocker for the full suite.
