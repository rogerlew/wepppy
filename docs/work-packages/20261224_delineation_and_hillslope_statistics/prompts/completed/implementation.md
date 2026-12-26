# Recover delayed delineation layers and report hillslope statistics

This completed ExecPlan follows docs/prompt_templates/codex_exec_plans.md. Work from the repository root on the work/delineation-statistics branch. Update this file and the package tracker at every handoff.

## Purpose and context

A worker can finish before a map file can be opened on the web host. The user should see the map appear automatically when that file becomes visible. The subcatchments summary should also describe individual hillslopes and their overland flow elements (OFEs). The worker writes watershed/hillslopes.parquet and the saved Watershed.mofe_nsegments mapping. Only the report reads these. The existing outlet routes already retry absent snapshots after 100 and 200 milliseconds.

## Progress

- [x] 2026-12-24 16:37 UTC. Traced the incident and the channel, subcatchment and outlet readers. Documented the requested scope.
- [x] 2026-12-24 16:39 UTC. Review and commit the contract ancestor.
- [x] 2026-12-24 16:48 UTC. Reproduced the map gaps and implemented bounded reads in both variants.
- [x] 2026-12-24 16:58 UTC. Rendered the report and checked real hillslope data and optional states.
- [x] 2026-12-24 18:01 UTC. Verified the candidate bundle, completed both reviews and validation, and opened [PR #890](https://github.com/rogerlew/wepppy/pull/890).

## Surprises & Discoveries

The pass number comes from rasters. A successful pass can still precede a readable vector. The previous GL controller repeated the whole map refresh once only when the build event was missed. The existing greater300_n accessor can return zero for a Parquet-only summary.

On Forest 89 polygon features represented 71 hillslopes. Count summary rows, never map polygons. The initial test image lacked two pinned packages and both parsers. A disposable installation, matching parser binaries with provenance and candidate browser dependencies restored preflight.

## Decision Log

2026-12-24 16:37 UTC. Match the channel delay schedule. Retry only the unavailable resource under the current completion. Derive report values from the saved hillslopes, keyed by topaz_id, and their actual segments. This avoids repeated individual file lookups and preserves project settings.

2026-12-24 16:58 UTC. Keep map notices separate from job status and report HTML. Compare retained poll completions at the precision of RQ timestamps. See the correctness review for evidence.

## Plan of work and concrete steps

First review docs/ui-docs/contracts/delineation-results.md and the canonical references in the decision. Record two read-only reviews and dispositions, commit just the checkpoint and record its SHA in tracker.md before tests or implementation.

Next reproduce absent files in tests/weppcloud/routes and delayed reads in wepppy/weppcloud/controllers_js/__tests__. Adapt the authorized GeoJSON reads in wepppy/weppcloud/routes/nodb_api/project_bp.py and watershed_bp.py and the completion paths in both controller pairs listed in DHS-1. Use the existing browser utility in wepppy/weppcloud/controllers_js/utils.js. A resource that succeeds immediately should load once.

Then render the subcatchments fragment from wepppy/weppcloud/routes/nodb_api/watershed_bp.py and wepppy/weppcloud/templates/reports/subcatchments.htm. Match reports/channel.htm. Exercise raw length values 100, 300, 301 and 499 m. Expect mean 300 m, median 300.5 m and two above 300 m. Check slopes 0, 0.099, 0.1 and 0.3 and OFE counts 1, 2, 2 and 4. Expect 50%, 25%, 25% for occupied slope bins and 25%, 50%, 25% for OFE counts.

## Validation and acceptance

Use the installed Forest wrapper, isolated test checkout and candidate Node dependencies. From the worktree run the following commands.

    wctl --project-dir "$PWD" run-npm ci --legacy-peer-deps
    /workdir/wepppy/.venv/bin/python wepppy/weppcloud/controllers_js/build_controllers_js.py
    wctl --project-dir "$PWD" run-npm lint
    wctl --project-dir "$PWD" run-npm test
    wctl run-pytest --checkout "$PWD" --profile python -- tests/weppcloud/routes/test_outlet_read_retry.py tests/weppcloud/routes/test_delineation_results.py -q
    wctl run-pytest --checkout "$PWD" tests/weppcloud --maxfail=1
    wctl run-pytest --checkout "$PWD" tests --maxfail=1

Inspect the actual rendered panel and loaded controller bundle in a browser using disposable data. Confirm waiting, recovery, errors and the original summary. Record the highest supported evidence level in the review. Fix actionable findings and submit the reviewed branch for a PR.

## Idempotence and recovery

Repeat tests with fresh temporary files. Revert the application changes and rebuild the bundle to withdraw. No changes to jobs, run data, installations or production are needed.

## Outcomes & Retrospective

Implemented in `4a17b25ff` after the reviewed `bd1cbcad7` checkpoint. Forest verified the rendered panel, delayed map and error states. All 2,739 selected WEPPcloud cases and the 14,861 passing cases in the repository sample are recorded with skips and environment details in the [tracker](../../tracker.md#validation). Independent review closed the historical polling and report preservation issues. The package concludes at PR submission. Integration and deployment are outside the request.
