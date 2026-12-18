# Blackwood tracker

2026-12-18 06:11 UTC — Reproduced 28 joint cells out of 57 for hillslope 381. See [execution plan](prompts/completed/implementation.md) and [proposed ADR](../../adrs/ADR-0180-armored-bare-soil-majority.md). Local correction requested. Two independent reviews supported local verification. See [disposition](artifacts/20261218_contract_reviews.md). Implementation and verification pending at checkpoint.

2026-12-18 06:13 UTC — Standalone contract checkpoint 12c9a8e4a38de06efc263469e9f85f145e9db571 precedes implementation.

2026-12-18 06:21 UTC — Parent regression failed as expected. Candidate rebuilt and replayed. See [validation](artifacts/validation.md). Broad suite stopped at the known PRISM dependency mismatch. Focused gates in progress.

2026-12-18 06:24 UTC — [Correctness review](artifacts/20261218_correctness_review.md) approved local verification. Independent first builds confirmed reversal. All 25 focused Armored Bare checks passed (274268a5f38846bcb50a107c3631e98f), including mixed prepared OFEs, route, worker, rendered control and archive restore.

## Test environment

Use isolated wctl with the existing wepppy-palouse-beta6-validation:local image via a test-only Compose override and private scratch. The default image lacked comrak. Build both parsers with locked Cargo releases and generate adjacent provenance as in docker/Dockerfile.test. The broad command was `wctl run-pytest --runtime-root /home/workdir/hangman-browser-runtime --shape-parser "$bin/shape_parser_cli" --geoparquet-parser "$bin/geoparquet_parser_cli" -- tests --maxfail=1`.

Preflight passed. Run e0564dd6119241dda34be3545e0baf3d stopped with 359 passes, 27 skips and 99 deselections at tests/climates/test_prism_temperature_ordering.py::test_historic_dewpoint_floor_uses_repaired_minimum. The installed wepppyo3.climate.cli_revision rejected raw_tdmean_c. This [previously recorded failure](../20261213_project_rq_workers/artifacts/validation.md#runtime-and-repository-suite) remains outside this change.

## Local checks and limits

2026-12-18 06:28 UTC — Two overlapping runs were stopped during the unrelated treatment grid and consolidated. The Python profile covered tests/nodb/mods/disturbed, gridded soils, archive, soil admission, worker lock, Pure controls and browse routes with `-k 'not treatment_soil_parameters_reach_prepared_inputs or armored'`. Run 1d5a49d981124927b231bfd0be9b381c had 630 passes, 20 skips and 216 deselected. Counts overlap with the focused run. An ESDAC test emitted a logging thread warning about DummyRedis.publish. The focused run had no thread warning.

The native run `wctl run-pytest --profile python -- tests/disturbed --run-disturbed-matrix` (c201ca157883418680c7b07be00ef19d) had 112 passes and three failures, all in static checks. All 96 simulations passed. A detached control at 86e3f20a8301917847218d69521e26218de1c626 reproduced the same three failures and the PRISM failure (ea6a5d0a743441688b2eaf170a6b9348). No changes to preexisting routing, report publication, tests for those interfaces or climate dependencies.

Two tests in test_route_coefficients.py require raw dictionary membership for Armored Bare. Both tables have that class and the existing normalizer maps it to Bare. Directly validated all 108 base and 88 extended rows after enrichment. All eight Armored Bare rows produced Bare routing values (540, 0, 0, 0, 0).

The publication freshness test in test_matrix_contracts.py flags two unreviewed lookup file hashes. Compared the matrix against /home/workdir/wepppy-wq-timing/.wctl-test-runs/palouse-disturbed-parity/disturbed_matrix0. All 768 output data files were byte-identical. All 486 prepared inputs agreed except the generated soil build timestamp comment. Excluded runtime stderr files. Regenerating the report with analyze_matrix.py in scratch reproduced the published SHA-256 `31cbd80b8996db905a9bdb4b20666132af8a124c93abbbeebb75a98ba770b947`. The standard matrix covers vegetation and burn cases. Blackwood supplies the direct Armored Bare model evidence.

ADR date checks, scoped worktree Markdown lint, Usersum link lint, whitespace and changed-file exception enforcement passed. Observe-only code quality ran without radon.
