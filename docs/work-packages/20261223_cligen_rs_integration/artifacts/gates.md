# Validation record

Implementation commit `68957e0031e446f71fe33067a6f3fc3d2595c4f9`.
Verified ancestor `6c206371a449264fb144209873ec084b2bdb1999`.
The final focused run and first full verification used an isolated worktree with
the identical Git tree `a6546254602b15f4c8c5723e3e5accd925286999`.
The integration worktree used that commit for the final broad check.
Only Markdown documentation was in progress during that run. Use the counts below independently.
Suites overlap.

## Runtime and reproducibility

Local Linux x86-64, Python 3.12.13, pytest 9.0.3. Invoked `wctl run-pytest`
from the candidate with the Python profile for focused runs. The Compose
test override selected the same prebuilt worker base as the
[image experiment](runtime-check.md), with the physical WhiteboxTools
mount described in [verification](verification.md). The preset image
lacked Comrak. The broad profile used matching Chromium and JS tooling
from the local `wepppy-palouse-fallow-till-qa` runtime donor via
`--runtime-root`. Both isolated projects used their own disposable
Redis socket for the RQ lifecycle tests. Neither socket exposed TCP.
No running service was replaced.

`wctl run-pytest --preflight-only -- tests` reported the controllers,
browser, shape and GeoParquet parsers and database ready
(`75a7f6d091974c80b2b6f57a0a032004`). Earlier overlapping runs with
`source_changed` were superseded by clean receipts. A preliminary broad
run was interrupted to rerun against the final tree after the EDDE and
historic PRISM regression fix.

## Python suites

The final broad run returned exit 0 after 36 minutes 26 seconds.
**15,095 passed, 328 skipped, 1,154 deselected, 27,074 warnings.**
Receipt `a8ece280e131463285932bd3bd18accb` reported no runtime or
source changes. This is ordinary broad discovery with the repository's
sampling and opt-in rules. Skipped and deselected tests give no coverage.
See the isolated archive settings and separate Compose results below.

| Check | Outcome | Isolated receipt |
| --- | --- | --- |
| Focused integration, configuration, routes, reports and WEPP | 1,493 passed, 4 skipped | `a911f93d92ed409b898d3c937ac5cd44` |
| Complete affected files including terrain, deployment and locking | 175 passed | `1372bd19a9164c87ba347e58f0a095f7` |
| Additional fork, archive, clone, batch and Browse authorization | 418 passed | `48409fef71e14ff3b278887a1d230cbb` |
| Project flow with two observed policies, legacy and Rust continuous | 25 passed before extending the model matrix | `e9a07e440a0d4788a1405031292207ba` |
| Modified stations and two vintage project controllers after correction | 5 passed, also in the final focused run | `f577899c954949eba0dc0d6e27483498` |

The dedicated complete-domain and additional runs preceded the final
optional year read and extra project tests. They used the same code in
their affected feature paths. The focused run includes the full climate
race file. The near-concurrent gateway timeout test lost a lock once
when other runs used the same temporary basename. The clean receipts
above include the 35-second test.

Run these commands in Bash with the isolated profile prerequisites above.
The last command uses the broad profile.

```bash
wctl run-pytest --profile python -- tests/climate/test_cligen*.py tests/nodb/test_climate*.py tests/nodb/test_build_climate_race_conditions.py tests/microservices/test_rq_engine_climate_routes.py tests/rq/test_climate_{attempt,rehydration}.py tests/rq/test_batch_rq_retry_selection.py tests/nodb/test_wepp_prep_service.py tests/weppcloud/routes/test_pure_controls_render.py tests/nodb/test_cligen*.py tests/nodb/test_batch_daymet_multiple_contention.py tests/climates/test_maca_artifacts.py tests/climates/test_edde_cligen.py tests/nodb/test_project_config*.py tests/nodb/test_reference_overlays.py tests/microservices/test_rq_engine_{builder,project,project_config_update,setup_discovery}_routes.py tests/weppcloud/routes/test_config_builder_ui.py tests/docker/unit/test_project_config_rollout_contract.py tests/weppcloud/routes/test_climate_report_template.py tests/wepp/reports/test_return_periods_dataset.py --tb=short -rs
wctl run-pytest --profile python -- tests/nodb/mods/test_postfire_debris_flow_runtime_m3.py tests/rq/test_optional_discord_imports.py tests/rq/test_declarative_dem_integration.py tests/scripts/test_deploy_production_execution.py tests/nodb/test_build_climate_race_conditions.py --tb=short -rs
wctl run-pytest --profile python -- tests/rq/test_project_rq_fork.py tests/rq/test_project_rq_archive.py tests/nodb/mods/test_omni_clone.py tests/nodb/test_batch_runner*.py tests/microservices/test_browse_auth_routes.py tests/microservices/test_browse_routes.py --tb=short -rs
wctl run-pytest -- tests --maxfail=1
```

### Skips and separate baseline check

One historical breakpoint fixture under `/wc1/runs` was unavailable.
Three Compose rendering tests skipped because the test image lacks the
CLI. Mounted a local standalone Compose executable read-only and ran
`tests/docker/unit/test_project_config_rollout_contract.py` separately.
Both v2.32.4 and v5.7.0 returned 10 passes and two failures in unrelated
shape-converter checks. The rendered `mem_limit` is the string
`"1610612736"` while the test expects an integer. The same test on
unchanged `origin/master` at `cfa40f838` reproduced both failures under
v5.7.0 (receipt `c4162a3eab4d41ce865cb275438dc748`). The production
Compose files and these tests are unchanged. The project configuration
flag checks passed. This separate compatibility check remains red.

### Archive fixture isolation

An initial full run stopped after 6,836 passes in the RedisPrep archive
round trip (receipt `539a82993d184f1da2c8e920f59837f1`). Compose exported
a vector evidence filesystem ID and `/wc1` root even though pytest projects
lived under `/tmp`. An archive tried the configured filesystem lease
through the recording Redis double, which has no `eval`. Other restores
correctly rejected projects outside the configured root. Running the
snapshot file unchanged at `cfa40f838` reproduced four failures including
that round trip, with 58 passes (receipt `34ae939997cc466e91a104bb4f93ef25`).

For isolated tests only, set `VECTOR_UPLOAD_RUN_FILESYSTEM_ID` and
`VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT` to empty strings in the disposable
service override. This mirrors `tests/rq/test_project_rq_archive.py` for
ordinary projects. Vector retention tests supply their own filesystem
and ledger. Keep the disposable Redis server. No production settings,
test code, lock checks or test discovery changed. A dedicated rerun of
`tests/nodb/test_redis_prep_snapshots.py`, `tests/rq/test_project_rq_archive.py`
and `tests/microservices/test_vector_retention_lifecycle.py` passed all
163 tests (receipt `bea403de2aad4b9b952c3d476e6f5d73`).

## Additional gates

* `wctl run-npm lint` and `wctl run-npm test` passed after rebuilding the
  controller bundle. 133 Jest suites, 1,197 Jest tests and 12 Node tests.
  [Chromium](browser.md) exercised desktop and mobile interactions.
* Ran the stub checks via `wctl run` with the actual task tree mounted
  read-only, using the commands behind `check-test-stubs` and `run-stubtest`.
  All shared stubs passed `tools/check_stubs.py`. Stubtest passed for
  `wepppy.nodb.core.climate`, `wepppy.nodb.project_config_snapshot`,
  `wepppy.nodb.project_config_reader` and `wepppy.nodb.config_builder.schema`.
* Refreshed the two managed RQ graph files with
  `python3 tools/check_rq_dependency_graph.py --write`. The graph remains
  at 156 edges. The wrapper and direct candidate graph checks passed.
  Endpoint inventory and route contract checklist passed. The admitted
  job test reads live job details and verifies a finished leaf.
* `python3 tools/check_broad_exceptions.py --enforce-changed --base-ref origin/master`
  passed. The source contains no new broad exception boundary.
  `python3 tools/code_quality_observability.py --base-ref origin/master`
  ran in observe-only mode. The 50 changed Python and JS files include
  15 red and 13 yellow files. Radon was unavailable. Additions at long
  project creation and Builder resolution boundaries validate new options
  before side effects. Generator routing adds small branches to existing
  long methods. Keep any follow-up decomposition separate from numerical
  changes. Dedicated selection, launch and receipt modules own the new logic.
* `python3 tools/verify_lfs_materialized.py --tracked` passed for 683 files.
  The Rust release is tracked as ten original files, including executable
  mode, final JSON, licensing, notices, credits and citation. No LFS stub
  or build-time download. See [security](20261223_security_review.md).
* `python3 tools/check_adr_dates.py` passed for 193 ADRs.
  `tools/check_agents_size.sh AGENTS.md` passed at 160 lines.
  Reviewed `uk2us` previews, preserving historical text, the `chile`
  directory spelling and upstream names. Ran scoped `wctl doc-lint --path`
  once per changed Markdown document. All authored documents passed.
  The unchanged flattened distribution has 11 source-relative link
  errors in three documents. Verified each byte-identical file against
  `git archive v6.0.0` at `92f7df115ce51232965d32b979edc354c723a3b5`.
  All three passed lint in their original directory structure.
  See [source links](../../../binary-lifecycle.md#source-links-in-the-upstream-archive).
  Do not rewrite the imported bundle to change its source paths.
