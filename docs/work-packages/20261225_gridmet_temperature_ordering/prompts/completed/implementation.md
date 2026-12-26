# Preserve daily temperature order in gridMET forcing

## Purpose and context

Make observed gridMET builds usable on days when the reported maximum
falls below the minimum. Inspect the gridMET client in wepppy/climates
and the gridMET builders in wepppy/nodb/core/climate_build_helpers.py.
A PRN is CLIGEN's rounded observation file. The Rust mapped route takes
a full precision table. Both feed WEPP climate text.

## Progress

- [x] 2026-12-26 06:05 UTC — Confirmed point and interpolation failures.
- [x] 2026-12-26 06:08 UTC — Reviewed and committed the contract in 3f06615f2.
- [x] 2026-12-26 06:10 UTC — Wired forcing preparation, documented and tested consumers.
- [x] 2026-12-26 06:14 UTC — Verified generated and prepared artifacts.
- [x] 2026-12-26 07:22 UTC — Completed domain and broad tests and verified the PR 894 merge.

## Surprises & Discoveries

In the nine-project sample PRN rounding obscured 227 of 358 crossings.
DEP NEXRAD also writes both gridMET temperatures directly to climate text.

## Decision Log

2026-12-26 UTC — Correct derived pairs before either conversion.
Retain original Tmin for dew point selection. Keep generic scalar
interpolation, source records and PRISM source validation unchanged.

## Plan of work and validation

From the task worktree, complete two independent reviews and commit the
contract and ADR first. Prepare finite crossed pairs in a shared gridMET
helper. Exercise point and interpolated PRN and mapped callers plus DEP
NEXRAD. Verify source identity, unchanged ordered rows, missing suffixes,
dew point and counts. Run isolated wctl run-pytest on climate, affected
NoDb and Usersum tests, then on tests --maxfail=1. Replay archived inputs
in fresh scratch space. Inspect actual PRN, mapped input, CLI, PRISM
revision and prepared climate days. Record test failures and disposition.
Obtain correctness review and push a task branch for PR merge.

## Recovery

Repeat in empty scratch directories. Revert the scoped change and rebuild
from retained acquisition if ordering or preservation checks regress.
Leave shared projects untouched.

## Outcomes & Retrospective

Three archive replays passed, including a fresh WEPP hillslope simulation. All nine PR checks passed and the merge preserved the tested tree. The combined tests exposed a test double leaking into the stale-build check. Replacing the temporary service as a unit restored test isolation.
