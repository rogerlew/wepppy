# Rosetta tracking

Baseline captured at WEPPpy 0f916a89a and wepppyo3 190f86a.

## 29 December 2026

The [native commit](https://github.com/wepp-in-the-woods/wepppyo3/commit/9a3b669cb6fda8afb36c900f1d3eba4262f4236c) is published on feat/forest-rosetta-rs. Its SHA was read back from the remote. The application, development, CI and publication pins match. The previous interchange digest is unchanged.

- Native tests and strict Clippy passed. Five Rust tests and five release import tests covered the published module.
- The [paired inventory comparison](package.md#measured-results) passed. Separate Docker layers installed the production wheel requirement and fetched the actual pinned package. The full deployment images were not built.
- The focused worktree run passed 447 tests and skipped six. The command below used a private test Redis instance and the local Forest exporter. The broad preflight passed with a wheel-only test image.

~~~sh
wctl run-pytest --runtime-root "$RUNTIME" -- tests/soils tests/wepp/soils \
  tests/nodb/mods/disturbed/test_modify_soils_mofe.py \
  tests/nodb/mods/disturbed/test_modify_soils_single_ofe.py \
  tests/test_0_imports.py tests/wepp/test_seeded_soil_landuse_generators.py \
  tests/wepp/test_single_ofe_stratified_campaign.py tests/docker/test_canary_smoke_contract.py -q
wctl run-pytest --runtime-root "$RUNTIME" --preflight-only -- tests
wctl run-pytest --runtime-root "$RUNTIME" -- tests --maxfail=1
~~~

## Final verification

The first broad run identified a changed writer hash. The [Disturbed review](disturbed.md)
reproduced all 768 output hashes and the published report. The 96-case matrix
and three severity summaries passed. The following independent worktree runs
completed with unchanged source and runtime receipts.

~~~sh
wctl run-pytest --runtime-root "$RUNTIME" -- tests/nodb/mods/disturbed/test_treatment_soil_artifacts.py \
  tests/nodb/test_mofe_scenario_artifacts.py tests/scripts/test_deploy_production_execution.py \
  tests/roads/test_roads_matrix.py -q
wctl run-pytest --runtime-root "$RUNTIME" -- tests/disturbed/test_matrix_contracts.py \
  tests/disturbed/test_route_coefficients.py tests/docker/unit/test_wepppyo3_interchange_startup_contract.py -q
~~~

- Treatment, multi-OFE, deployment and Roads gave 927 passes.
- Publication, route and startup contracts gave 26 passes. A concurrent run regenerated controllers-gl.js during the first check, so the clean receipt is from a separate repeat.
- Final broad run 6af61dcfc3b5404683ec69f340e07919 passed 14,912 tests with 585 skipped and 1,154 deselected in 2,333 seconds. The image could import rosetta_ptf and could not import rosetta.
- Ruff F and E9 reported the same 22 findings as the parent across the changed Python files. The [dependency review](security.md) records the unchanged offline Cargo audit findings.

Review the local WEPPpy branch before publishing. No checkout in service was changed.
