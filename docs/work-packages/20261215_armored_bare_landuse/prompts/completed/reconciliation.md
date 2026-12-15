# Separate soil evidence from the selected land use

## Purpose and context

A soil map unit (MUKEY) can contain a rock outcrop component (COKEY) even where the survey reports shrubs. The operator wants Disturbed to decide application from the selected land use. This follow-up changes the proposed contract and study interpretation only.

## Progress

- [x] 2026-12-15 19:11 UTC. Locate the previous national comparison, build records and Disturbed class lookup.
- [x] 2026-12-15 19:13 UTC. Measure the cover-independent group and check component identity.
- [x] 2026-12-15 19:14 UTC. Check the locale resolver and inventory the 16 built-in maps.
- [x] 2026-12-15 19:16 UTC. Revise the contract, verify evidence and close the study.

## Surprises & Discoveries

The earlier survey check combined surface evidence with a vegetation label. The earlier builder check already covers all four shrub examples.

## Decision Log

2026-12-15 UTC. Per the operator, omit SSURGO earth cover from both decisions. Disturbed uses the current selected land use to apply or remove an automatic assignment. Keep the earlier closed studies intact.

2026-12-15 19:14 UTC. The operator requested management availability in every map with detection, assignment and the Soils option limited to the Continental United States. Use the resolved continental-us base profile and active Disturbed mod.

## Work and acceptance

From the study worktree at f14127b88, use the retained DuckDB tables and build checks under the reproduction instructions in docs/work-packages/20261215_armored_bare_validation/package.md. Check the qualifying major component itself exceeds half the unit, exclude extraction names and compare the selected base key. Record a reproducible SQL query and its results in this package. All four previously flagged shrub units must pass detection. Confirm that arbitrary or absent survey cover gives identical results.

Revise docs/ui-docs/contracts/armored-bare.md to distinguish soil evidence, build compatibility and selected land use for each hillslope or overland flow element. Check both directions of a land-use edit, the disabled case and different selections on one soil. Verify documentation with wctl --project-dir "$PWD" doc-lint and git diff --check. Use only scratch analysis and existing tools. Retry in a fresh directory on any inconsistent input. No project or production edits.

## Outcomes & Retrospective

The 193 national pairs survived every survey cover substitution. The 182 continental state records include 151 matching builds. Verified 16 map identities and nine locale compositions. The proposed contract now separates catalog availability, soil detection and selection. Production qualification remains outside scope.

Created 2026-12-15 19:11 UTC to follow docs/prompt_templates/codex_exec_plans.md.

Revision 2026-12-15 19:16 UTC. Added map and locale checks at the operator’s request. Reproduce with the commands in package.md. The inventory and candidate results are in artifacts/maps.csv and artifacts/outcrops.csv. Closed after readback.
