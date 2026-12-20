# Release integration evidence

## Distribution

The downloaded [Linux archive](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261221/wepp_forest_rs_261221-x86_64-unknown-linux-gnu.tar.gz) matched SHA-256 `7ffea4922a8d03f3c04829d4a36c2f09fb3250f47c7719fa555bd1dd23e0271d` and the retained release copy. Compared all 14 extracted members byte for byte, including the two executable roles at 0755, both JSON files, the original notes, source notice and eight attribution files. Both roles passed `tools/check_wepp_binary_provenance.sh` and native capability checks.

The [approved notes revision 1.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a0bfd60047d01c1cbd59eea0e55fb3c4263be058/release/wepp_forest_rs_261221_release_notes.md) reached wepp-in-the-woods/wepp-forest-rs main at `82bbb2c5fc41cb10baabd12dc972a381f5ede472`. Ancestry verified December 20 at 16:07:02 UTC. The minor release uses Markdown. General release-note and Markdown lint passed. The optional canonical scientific-report check requires a LaTeX report, which this release does not have. The [published release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221) links both editions. The six original asset IDs and digests did not change.

## Integration

The [runner tests](../../../../tests/wepp_runner/test_forest_runner.py) checked 365 and 366 days, hourly and daily routing, nullable storage, 23 default tables including the separate summary, and an external-pass Omni contrast. In the connected storm, the first outlet day exported 4,816.486706 kg. The exact trace attributed 4,816.457 kg to hill 1. A 20,000 kg threshold reduced that attribution to zero. All physical routing hashes stayed identical through off, exact, filtered and off again. The real catalog and interchange README gained and lost the annual file with the admitted control. An unexpected annual file was preserved. Changed, missing and malformed files withheld completion or attribution. The prior inventory test reconstructs the 261220 file set from the unchanged physical products. It does not rerun the retired binary.

A disposable worker-image replay used the release's `diagnostics/hillslopes/tile/multi` chemistry inputs on the two-hill pollutant fixture with a quiet management schedule. It produced 365 chemistry, 365 daily channel sediment and 365 pollutant outlet rows. The chemistry table matched after disabling pollutants. The replay used an isolated Redis server and a read-only candidate mount. No shared project was modified.

Tests exercised actual ZIP creation and restore, parent/child receipts, the rendered summary endpoint, selector template and public Help. Negative cases cover a changed selection, hostile URL, replaced source notice, disabled choice and stale results. Graph regeneration moved two line references only. The dependency graph still contains 156 edges.

## Environment

The installed development preset lacked Comrak, parser provenance and a matching browser tree. An ephemeral Compose override used the existing `wfr130check-weppcloud:latest` image. The read-only runtime from `wepppy-palouse-fallow-till-qa` passed lockfile and Chromium checks. No live service remount. Record qualified test runs separately from preflight. The checks below cover development only.

The runner and UI selection passed an initial 82 tests. The expanded 751-test pass had one skip. The next selection passed 1,014 with three skips (receipt `e363f712618d41d9bf855d8839fb26b2`). These are overlapping runs. A two-case check with disposable Redis passed pytest but the source guard detected regenerated quality telemetry. Discard that receipt and repeat on frozen sources.

Frontend lint and all 1,167 Jest tests and 11 Node tests passed in the isolated image with the matching browser dependencies. Host Jest also passed but Node ESM could not resolve jsdom from the donor path. The image mounted the dependencies at the normal path. Stubtest passed for interchange documentation after declaring the existing companion list. Test stub checks passed. The changed broad-exception gate passed after correcting an existing line reference. The quality report highlighted growth in existing route and test files. Radon was unavailable.

## Final focused run

Pass at `44db2bd51ed550b83f5a7a504fd351e4ff9aff80` on December 20 UTC. Receipt `93d19d8a63a44338b8ef639bdc8ddbab` records 1,015 passes, two skips and unchanged source fingerprints. The two optional vector-upload converter cases lacked their external service and fixture root. The native worker round trip passed both prepared and generated jobs with a private disposable Redis Unix socket. The fixture verifies its disposable marker before use. The installed image override resolved to `sha256:4132dc0cb4ea77d6b43c08b8e750a96cef60b8581f262d5c0750989528200d5b`.

Use the isolated runner described in [worktree testing](../../../../tools/wctl2/docs/worktree-tests.md). With the runtime prerequisites above, the focused selection was

```bash
wctl run-pytest --profile python -- \
  tests/nodb/mods/test_omni_{run_orchestration_service,artifact_export_service,contrast_artifacts,clone,forest}.py \
  tests/rq/test_{omni_rq,wepp_rq_stage_post,wepp_rq_pipeline,archive_forest_receipts,project_rq_archive}.py \
  tests/microservices/test_rq_engine_omni_routes.py \
  tests/wepp/reports/test_hillslope_watbal.py tests/wepp/interchange/test_interchange_documentation.py \
  tests/nodb/test_{wepp_clean,wepp_binary_policy,palouse_project,pollutant_workflow}.py \
  tests/wepp_runner/test_{forest_runner,binary_capabilities,binary_runtime_provenance_guard}.py \
  tests/weppcloud/routes/test_{wepp_bp,usersum_bp,pure_controls_render}.py \
  tests/weppcloud/test_usersum_template_wiring.py --maxfail=4 -q -rs
```

Public link readback returned HTTP 200 for the version DOI, revision 1.1 and vendored source. The source download was 239,256,741 bytes and matched SHA-256 `a0e541849a156c8de065d3634d30d095c199cd8469128b7a1f8ab4d93ab3ec93`. Both Cargo.lock and offline-build/README.txt were present.

The repository-wide run started on the first integration snapshot `427a8e2ba` in a separate worktree with `wctl run-pytest --runtime-root <verified-checkout> -- tests --maxfail=1`. Receipt `e495be76df534aab9f6c3dd7944698ff` belongs to that snapshot. The final focused run above covers the changes after it. Do not infer a full-suite pass or production readiness from the focused run.
