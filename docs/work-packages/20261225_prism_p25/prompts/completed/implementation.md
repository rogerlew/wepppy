# Verify and protect the hillslope 25 climate revision

This living ExecPlan follows docs/prompt_templates/codex_exec_plans.md.

## Purpose and context

A daily CLIGEN file contains a maximum and minimum temperature in columns 8 and 9. Separate PRISM monthly offsets can reverse these extrema. Reproduce the archived failure and prove new daily climates obey ADR-0092 through the actual model input.

## Progress

- [x] 2026-12-26 03:28 UTC. Matched archived and repository inputs and identified installed native code.
- [x] 2026-12-26 03:30 UTC. Replayed the original 3,652 days. Found six crossings before rounding and four in the archive.
- [x] 2026-12-26 03:32 UTC. Merged the native binding regression and verified the installed release.
- [x] 2026-12-26 03:34 UTC. Repaired map construction. Verified every prepared climate, detached state and a fresh WEPP run.
- [x] 2026-12-26 04:23 UTC. Recorded the timing failure and passing rerun. Verified merged commits in both repositories.

## Surprises & Discoveries

Native main already applies the accepted midpoint before serialization. The failing run dates to January 2026, before the October fix. A second, current issue emerged during immediate preparation. The station file was selected for every hill until integer TOPAZ IDs were normalized at map construction.

## Decision Log

2026-12-26 03:28 UTC, Codex. Keep ADR-0092 and test the shipped implementation first. A redundant Python pass would duplicate native work and lose pre-rounding precision.

2026-12-26 03:32 UTC, Codex. Publish the same string keys the existing readers and persisted maps use. This preserves numeric worker IDs and avoids needing to reload state to get the right climate.

## Milestones and concrete steps

1. Read /wc1/runs/am/amateurish-regimentation/climate/id105708.cli and _143.cli. Compare sha256sum of the latter with wepp/runs/p25.cli and the wepp-forest-rs diagnostics copy. Read watershed.nodb and watershed/hillslopes.parquet for coordinates. Call wepppy/nodb/core/climate_build_helpers.py cli_revision against archived ppt, tmin and tmax GeoTIFFs into fresh scratch. Compare split daily rows after 15 headers.
2. Exercise the public Python binding in wepppyo3/tests/climate and the caller in tests/climates/test_prism_temperature_ordering.py. Run `cargo test --offline -p cli_revision_rust` in the native root. From tests/climate run `mkdir -p out` and `PYTHONPATH=../../release/linux/py312:/workdir/wepppy /workdir/wepppy/.venv/bin/python -m pytest -q`. Publish and check the installed release. From WEPPpy run wctl run-pytest --profile python -- tests/climates and broad preflight.
3. Run `wctl run-pytest --profile python -- docs/work-packages/20261225_prism_p25/artifacts/replay.py -qs` from the WEPPpy worktree on Forest. This will prepare the corrected climate through WeppPrepService in scratch, then run wepp_runner/bin/wepp_dcc52a6 < p25.run from scratch wepp/runs with archived management, slope and soil. Read back fresh outputs. Retain results, review, push and merge through PRs.

## Validation and acceptance

Require four archived inversions, no source or regenerated inversions and preservation of other values after normal spatial adjustment. Check native extension identity, source rejection, model completion and file contents.

## Idempotence and recovery

Use fresh scratch for each replay. Never revise an already adjusted input. Leave the archive and diagnostic fixture untouched. Revert a faulty change through review without changing project state.

## Interfaces and dependencies

Keep wepppyo3.climate.cli_revision and WEPPpy positional arguments unchanged. Use existing GDAL, Python, Rust and WEPP tooling.

## Outcomes & Retrospective

The native repair removed all visible inversions. Preparing files immediately exposed a lookup error that a fresh process could mask. Readback of both live and reloaded maps and the actual model input is essential. The [review](../../artifacts/20261226_correctness_review.md) records the comparisons.

Revision 2026-12-26 03:28 UTC. Created for the reported archived case.

Revision 2026-12-26 03:32 UTC. The first real preparation selected the centroid on all 61 hillslopes before reload. Add a conformance milestone for string TOPAZ keys in climate_build_helpers.py and climate_gridmet_multiple_build_service.py. Exercise both identifier types and verify the prepared bytes and persisted mapping. See the tracker for peer scope.

Revision 2026-12-26 04:23 UTC. Closed after [validation and integration](../../tracker.md#results). The first broad run stopped on catalog latency. Its remaining cases passed on rerun. Production rollout and archive recovery were outside this work.
