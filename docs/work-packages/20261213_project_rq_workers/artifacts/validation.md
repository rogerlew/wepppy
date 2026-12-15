# Project RQ worker validation

## Candidate and scope

Measured `59405f01df17f5dbc600eb5124cba4ed21b7c96a` against `861b2a421e3715ba52cde148e5a088d1f81c9e0c` on 2026-12-13 UTC. Focused tests ran on the uncommitted candidate. The worker SHA-256 in the focused and committed broad-run receipts is `b14b1353b57112b0b1c1416848d1da86c5e180a9f27d9e91b581091c52685fa0`. Neither the worker nor its tests changed during focused execution.

## Worker measurements

Lizard reports function length including docstrings, and cyclomatic complexity (CC) per function.

| Function | Lines before | Lines after | CC before | CC after |
| --- | ---: | ---: | ---: | ---: |
| `test_run_rq` | 214 | 37 | 35 | 2 |
| `_enqueue_serial_subcatchment_tree` | 198 | 140 | 21 | 13 |
| `build_channels_rq` | 175 | 127 | 9 | 6 |

New helpers measured at most 66 lines and CC 8. The repository quality report measured 2,729 to 2,686 source lines and 214 to 188 lines for the longest function. The remaining Lizard warnings concern landuse mapping and fork orchestration. The regression modules grew to reuse their existing fixtures and real worker setup, including 11 extra lines in the channel integration case. Their size is a maintenance cost.

Comparing Python syntax trees preserved the signatures and decorators of all 65 original module functions. Only the three named bodies changed. Both changed-file exception checks passed, including `--no-allowlist` at 23 versus 23. The existing allowlist entry for the unchanged `fetch_dem_rq` handler moved from line 1136 to 1090. No new exception exemption was added.

Both revisions report preexisting static graph and catalog drift under `python3 tools/check_rq_dependency_graph.py`. Fresh `extract_dependency_edges` output compared equal on all 154 records after excluding only `source_lineno`, which moved for six records. No job site or dependency changed. The generated files were left alone.

## Worker and artifact checks

The baseline passed 140 cases in receipt `4803aeff91694ae2b1bde971533f6784`. It used the focused command below without the channel boundary module. The first expanded run passed 179 and skipped the uploaded-DEM case because the image lacked redis-server. A private Redis Unix socket marked disposable for the lifecycle fixture enabled all 180 cases to pass in receipt `f235e77caedf46388c3afe8bba19d598`.

    wctl run-pytest --profile python -- tests/rq/test_project_rq_mutation_guards.py tests/rq/test_wbt_controlled_failure_integration.py tests/rq/test_vector_fork_retention.py::test_developer_test_run_replaces_and_accounts_before_pipeline tests/rq/test_job_info.py tests/nodb/test_channel_boundary.py -q -rs

The inline worker copied a temporary project and rewrote the NoDb working directory. Recorded controller calls checked stage order, optional RAP data and timestamp skips. The retention tests verified copied bytes, actor receipts and accounting. WEPP computations in the inline test used doubles.

The real Redis tests inspected build and receipt IDs, forward and reverse dependencies, registries and the current tail through retries. A cyclic canceled tail, a job for another run and an orphaned active job all failed without admitting new jobs or changing parent metadata.

The uploaded-DEM test ran an RQ worker, read a 48 by 48 stream raster with positive cells and a populated channel map, and compared the decoded completion trigger to metadata fetched from Redis. A later rejected extent preserved the map. Missing required diagnostics produced a controlled error without a completion trigger or timestamp in the worker test. These checks cover local execution and message content through the publication call. Browser delivery, deployed workers and production data remain outside scope.

## Runtime and repository suite

The default image lacked comrak. Isolated wctl tests used the existing `wepppy-palouse-beta6-validation:local` image and private test scratch through Compose overrides. Broad preflight passed in `c6e29c2d996d4b7a8d478824499059ec` with the matching browser and parser assets below.

    wctl run-pytest --runtime-root /home/workdir/hangman-browser-runtime --shape-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/shape_parser_cli --geoparquet-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/geoparquet_parser_cli -- tests --maxfail=1

The full run stopped at `tests/climates/test_prism_temperature_ordering.py::test_historic_dewpoint_floor_uses_repaired_minimum` with 359 passes, 27 skips, 99 deselections and one failure. Receipt `7e5ab669fd414976b08b0de1c07a00d2` records the run. The installed `wepppyo3.climate.cli_revision` rejected the keyword `raw_tdmean_c`. The [earlier isolated failure](../../20261213_pure_render_contracts/tracker.md#repository-wide-result) has the same test hash. Its receipt `1f9831d4c9564600b7631ac6d93a29db` identifies `0da735b37`, which differs from this package's base only in Markdown. No climate code or runtime was changed. Full-suite qualification remains open.
