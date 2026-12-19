# WEPP-Forest on Forest development, December 19 UTC

The operator requested normal WEPP Exec availability, Forest deployment and testing. This supersedes the discovery restriction in the [initial qualification](20261219_qualification.md). The approved R1–R12 decisions and soil-loss raster exclusion apply.

## Installed inventory and access

Use **WEPP Advanced Options → WEPP Exec → wepp_forest_rs_261219**. Run hillslopes and watershed together after changing engines. Builder uses the same provider. A retired saved choice appears disabled until corrected. Both Palouse Agriculture presets use Rust. Keep the existing 261207 and 261210 Fortran pairs, wepp and latest and other project defaults.

Commit 635ec968a installs the published 0755 pair, the two final sidecars and operator notes in wepp_runner/bin, with the eight original notices under bin/notices/wepp_forest_rs_261219. The [signed-off asset identities](20261219_qualification.md#provenance) are unchanged. The only removed pairs and sidecars are wepp_261201_wqbeta, wepp_261201_wqbeta2, wepp_261202_wqbeta3, wepp_261202_wqbeta4, wepp_261204_wqbeta5 and wepp_261210_wqbeta6. Before removal, normal inventory selection and execution passed on both Palouse presets in the [queue replay](20261219_queue_probe.py), parents 68aa4b63 and fc14f127. The replay now uses live discovery without substitution.

The deployment branch is deploy/forest-rs-20261219 at /home/workdir/wepppy. The implementation worktree is /home/workdir/wepppy-forest-rs-integration on task/wepp-forest-rs-integration from 8801193413fe034ec9ee430e3aa456751b39b06b. Commit eeb6f9f05898ee8657069069180ef3e9523db311 contains the final execution changes. The operator authorized only Forest development. No production deployment or remote Git changes.

## Reproduce the live checks

The host record is /home/workdir/forest-deploy-20261219-rs121. Its scripts target disposable projects on this development host. Use a fresh copy for a new replay. Preserve existing projects and receipts. The browser checks use the repository smoke login helper and development account.

1. Verify 15 native mounts with digests.py. The Linux py312 reader from 3a8cd83dad2941ed29f6b175832a7bbd2c74e8be loaded with SHA-256 6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023. Startup preflight passed in weppcloud, rq-engine and rq-worker. All 11 workers returned. HTTP checks cover proxy, RQ engine, landing, interfaces, controller JS and CSS. The proxy briefly returned 502 during service startup. No storage or database recreation.
2. Run node check.mjs builder from the host record. Authenticated Builder selected Rust with multiple OFEs, created alkaline-chipboard (201) and reopened it with the same ID. This checks creation and persistence. The full simulation used the separate prepared watershed below.
3. Copy the public local Palouse fixture palouse-harvest-local-20261202 using copy.sh and a unique wrs- prefixed ID. Exclude prior WEPP results, exports, pups, job data and logs. In the copied project restore source preprocessing timestamps using restore.py. The first request without abstraction receipts returned 409. Its source climate lacked a build timestamp, causing a stale label. Reimporting hangman-2008-2013.cli via Climate.set_user_defined_cli and enabling Bootstrap with prepare.py fixed the missing provenance. The subsequent results page showed current results.
4. In wrs-d342c0cd6e82 the saved beta 3 selection appeared disabled and the normal Rust choice enabled. Live schema included Rust. The signed-in browser submitted the selected value, reloaded and verified persistence. Run node form.mjs for the full form, node check.mjs with the route name for other paths, then bash poll.sh with that name and node results.mjs. Check every child through the final log job. Compare the three hill controls, pw0.run.toml and native products with compare.py using the extracted published Linux pair. The two additional branches tested by test-hook.sh are local to the disposable Bootstrap repository. The hook rejected a p2.run.toml edit and accepted a p2.sol edit on branch physical. The running checkout stayed on main.

| Workflow | RQ parent | Finished children |
| --- | --- | ---: |
| Initial prepared project | 13bab19c-8fc9-4b45-b750-b8f1e9dd88be | 16 |
| Prepared after climate import | b56ec68e-1a47-4110-8d37-a4e0a4c49a7c | 16 |
| Bootstrap full no-prep after fix | 0af0ccbf-67bb-4dcc-a39d-1ebc5fd87678 | 10 |
| Bootstrap watershed no-prep | 0e9418ee-e8e6-49ff-a96e-8438280b43b9 | 5 |
| Run WEPP button after fix | 1cee2f16-6953-45e6-acda-02b4344ead0b | 16 |
| Prepared watershed, vegetation Manning coefficient 0.06 | f5f889c5-703c-442e-ab43-c58e2276a7d3 | 6 |
| Restore coefficient 0.04 | 28ba7a97-c196-4a24-9098-eb784b170497 | 6 |

Direct replay matched 29 files byte for byte, including the diagnostic CSV, on the normal form run and changed route. The form receipt SHA-256 was e88c335dbe4993e43d4b139394053831d3aeee51d1ade5e69eacc62952d3b4f5. Archive and scratch extraction matched all 73 WEPP files. The annual water table had 21 rows and daily WQ and TotalWatSed3 each had 2,192. Summary, loss, yearly and average annual water balance, return periods and results returned HTTP 200. The annual download was a 4,759-byte Parquet file. GeoPackage export completed. The excluded soil-loss raster returned 404.

Rerouting changed ebe_pw0, the 2,192 event rows and the rank table with 7,765 rows as datasets. Restoring the original roughness restored the routed bytes and all sorted report values. The rank table's physical row order differed. TotalWatSed3 retained SHA-256 a2dec4024c2045cb2a6a3b47e71cd23576fe253f48bd3745ccd99960e5788819 throughout.

## Reviews and remaining cases

[Independent reviews](20261219_implementation_reviews.md) confirmed the fixes. The first live no-prep job 8c79e62f failed safely on an extra return_periods.json created by the browser. Commit eeb6f9f05 preserves and ignores legacy JSON, refreshes events and ranks after routing and invalidates prior success before loss retirement. The retry reused the same project without manual file removal. Unrecognized or altered owned products still require investigation before replacement.

The [focused gate](20261219_tests.sh) passed 1,520 tests with one missing pass_pw0 fixture skip on 635ec968a. The submission and AgFields checks passed 302 with one skip. The rerouting update passed 153 runner, RQ and route tests and 10 interruption and return-period tests. User documentation passed 98 route tests. The RQ graph, changed broad exceptions and both executable provenance checks passed. See the earlier record for frontend, stubs and the reproduced base Disturbed publication failure that stopped the broad suite.

Keep the package open for parent and child scenario coverage, specialized exports including DSS and WaTAR, mixed chemistry detail, service archive restoration and further interrupted-stage recovery. The browser project used a continuous six-year climate, hourly balance, three hillslopes and one channel. Do not infer support for storm, weighted AgFields, SWAT recall or simple phosphorus. No soil-loss raster for Rust.

## Development rollback

Preserve runs, local branches and the unrelated UI files. In /home/workdir/wepppy restore the branch in previous-branch at previous-head, restore the controller bundle from prior-assets and atomically point /var/tmp/forest-pr763/py312 back to previous-release. Check for idle workers and use the same development overrides in WCTL_COMPOSE_FILE_EXTRAS, /var/tmp/wepppy-eu-run-recovery-baseline/forest-eobs-verified.compose.yml and /var/tmp/forest-pr763/runtime.compose.json, comma separated. Recreate only the 15 consumers listed in services with wctl up -d --no-deps --no-build --force-recreate. Verify the prior reader and application together before accepting work. Keep saved project choices and output bytes intact.
