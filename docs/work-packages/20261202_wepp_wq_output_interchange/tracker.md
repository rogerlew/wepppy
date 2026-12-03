# WEPP-WQ output interchange tracker

The mixed Palouse parent and eight Agriculture children ran in an isolated copy of the beta 4 qualification project. The parent selected p2, and each child selected p1 and p2. The native selection came from each run's own management assignments. The operator can also select individual hillslopes with manual controls.

| Milestone | Result | Evidence |
| --- | --- | --- |
| Freeze source and schema contract | Complete | [Schema, units, compatibility and SQL](../../schemas/wepp-wq-daily-chemistry.md) |
| Implement native decoder | Complete | Published wepppyo3 `44dbe7e7204a626cfacbda6f427d4b8f71e0410e`, 135 Rust and 189 release-tree Python tests |
| Wire parent, Omni and catalog | Complete | WEPPpy `b8e4db1a4`. Parent RQ hillslope finalizer, all eight Omni RQ scenario jobs, compilation and finalization exercised |
| Qualify scientific use and retries | Complete | [All-cell comparison](artifacts/qualify.py), [native layout probes](artifacts/qualify_native_layouts.py), [publication and retry probe](artifacts/qualify_retry.py) |

## Revisions and environment

`gh pr view 760 --repo rogerlew/wepppy --json state,headRefOid,mergedAt` returned OPEN, head `bcca468b10a158a33ddf0617ed4a5d4572d4cd80`, mergedAt null. Created the WEPPpy task worktree from that head and the wepppyo3 worktree from `4b2828d4649bcbb048f167384ffbeff6e19b1e39`. Forest source `eb48e97e1` patches WEPP-WQ `d9f509771`. The matched beta 4 binary SHA-256 values are `21f80735a618174ca4bcf5e2722b64ef4158d4fe5a3d7bb0c28811ab7a5d2073` (watershed) and `360f02bf08413fd0986925cbbe53d6e406b969525f5ee7b47e24d2a6e1611013` (hillslope). The startup preflight loaded the Linux CPython 3.12 extension with SHA-256 `94da623c1a9747a73606f1cccd05de2ab5cc41dffca50327ecd63bbe86833164`.

The replay used the qualification image `wepppy-roads-beta-validation:local`, candidate checkout and native release mounts, UID 1000, primary GID 993, a private Redis on port 6386, writable scratch coordination locks and the existing model orchestration. The original project stayed at `/home/workdir/palouse-beta4-qualification/project`. The retained generated project, probes and execution logs are in `/home/workdir/wq-output-evidence`. In the isolated worker the copied project occupied its original logical path `/wc1/runs/pa/palouse-harvest-local-20261202`.

## Commands and readback

In the native worktree use `PYO3_PYTHON=/usr/bin/python3.12 cargo build --locked --offline --release -p wepp_interchange_rust` with the beta 4 workspace lock and `cargo test --locked --offline -p wepp_interchange_rust`. Copy the built extension into `release/linux/py312/wepppyo3/wepp_interchange/wepp_interchange_rust.so` and run `PYTHONPATH=$PWD/release/linux/py312 python3.12 -m pytest -q tests/wepp_interchange`.

With the paired Python environment and the package's artifacts directory as the working directory:

```bash
python qualify_native_layouts.py "$FOREST" "$WEPP_HILL_BINARY" "$FRESH_SCRATCH"
python qualify_retry.py "$FRESH_SCRATCH/single"
WEPP_WQ_VALIDATION_BINARY="$WEPP_HILL_BINARY" python -m pytest -q "$FOREST/tests/test_wepp_wq_annual_harvest.py"
python qualify.py /home/workdir/wq-output-evidence/project /home/workdir/palouse-beta4-qualification/project
```

From the evidence directory, `./run-check.sh python /probe/parent.py` ran parent preparation/execution and both hillslope and watershed finalization. `./run-check.sh python /probe/pooled.py` ran the normal Omni coordinator and workers. `./run-check.sh python /probe/parent_rq.py` exercised the parent RQ interchange job. `./run-check.sh python /probe/query.py` read the application catalog through QueryRequest. Parent p2 returned 42.575 kg/ha nitrate-N and scenario p1 returned 23.066 and 42.575 kg/ha for 221 and 222 on October 14, 2008.

| Scope | Selected hillslopes | Rows | Physical coverage per selected hillslope |
| --- | --- | ---: | --- |
| Parent | 2 | 21,920 | 2,192 dates × 10 layers |
| Each of 82, 201, 203, 211, 212, 213, 221, 222 | 1, 2 | 43,840 | 2,192 dates × 10 layers |
| All nine datasets | 17 hillslope series | 372,640 | 2008-01-01 through 2013-12-31, including both February 29 dates |

All keys were unique. All raw daily files matched the qualified reference bytes. Every printed number, blank and unit matched an independent whitespace decode. The first parent surface/deep nitrate-N pair was 6.171/6.127 kg/ha. On the surface, runoff-P was reported as zero. In layer 2 it was null. All pasture hillslopes contributed zero rows. Each selected companion graph was empty. The optional budget ledger from the annual-harvest fixture remained a separate diagnostic.

## Matched fertilizer response

The two p1 management decks schedule 148.34794714 and 296.69589429 kg product/ha at seeding. Both p2 decks use the reference rate, so the comparison uses p1. Join the two scenario tables on all four keys. Surface nitrate-N is a stock and the last column converts its difference to kg using p1's 2.88 ha modeled OFE area.

| Date | Reduced kg/ha | Reference kg/ha | Reference minus reduced kg |
| --- | ---: | ---: | ---: |
| 2008-10-13 | 3.508 | 3.508 | 0 |
| 2008-10-14 | 23.066 | 42.575 | 56.186 |
| 2008-10-15 | 18.677 | 33.773 | 43.476 |

## Layout, failure and rerun probes

The manual control produced 3,285 rows over three physical years with one OFE and three layers. The disabled native run produced no daily file. Forest's committed three-OFE H11 geometry and management, a common three-layer soil profile, and two active pesticides produced 3,294 rows in leap year 2000. The first surface SOC pesticide slots read 1.153 and 1.904 kg/ha. The two deep slots remained distinct. The Rust release fixture additionally covers OFEs with two and one active layers and a second hillslope missing slot two. Beta 4 requires common layer counts during model execution.

The native decoder rejected a bad header, bad units, nonfinite and overflow values, duplicate keys, missing layers and a missing final date. In the manual project, a missing selected file reported p1 record 1, overflow reported record 3 and a whole missing final date reported record 3,285. Every failure withdrew the prior catalog entry and dataset. Repairing the native input restored identical rows and schema. An empty selection retained the manual raw file while withdrawing the dataset.

`./run-check.sh python /probe/to_pasture.py` changed TOPAZ 22 from 222 to pasture 81 using Landuse.modify, prepared and ran all three hillslopes, finalized, and verified an empty selection, absent parent dataset and catalog entry, and an intact Agriculture child dataset. The probe restored the assignment. The subsequent parent preparation, execution, finalization and readback reproduced the qualified data.

With catalog refresh enabled on an isolated managed run, both successful publication and failed-source withdrawal left durable requests. The strict refresh consumer acknowledged both, removed the deleted entry and left no pending request (`./run-check.sh python /probe/async_catalog.py`). With source cleanup enabled, the regular aggregate removed H1.wat.dat while preserving the manual control, daily chemistry and graph byte for byte (`./run-check.sh python /probe/delete_after.py`).

## Performance and gates

`PYTHONPATH=/home/workdir/wq-output-rust/release/linux/py312 python bench.py` converted the nine qualified datasets in one otherwise fresh process. One timed local pass took 2.451 seconds with peak process RSS 34,340 KiB. This measures the native conversion including Parquet writes. The timing excludes simulation, catalog refresh and the independent comparison.

The final WEPPpy source is `cbab7b5c8`, which includes `b8e4db1a4` and physical start-year checks for Forest's two CLIGEN header layouts. The native SHA was verified by the real service startup preflight. Candidate-container stubtest passed for `wepppy.wepp.interchange.hill_chemistry`, the test stub inventory passed and changed-file broad exception delta was zero. The held-out annual-harvest fixture passed with the vendored hillslope binary. [Correctness review](artifacts/20261203_correctness_review.md) · [File and scope review](artifacts/20261203_security_review.md)

The focused gate, run from the clean `cbab7b5c8` validation checkout with `WCTL_COMPOSE_FILE_EXTRAS=/home/workdir/wq-output-evidence/test.yml wctl run-pytest --profile python -- tests/wepp/interchange tests/docker/unit/test_wepppyo3_interchange_startup_contract.py tests/nodb/test_palouse_project.py tests/nodb/test_wepp_run_service.py --maxfail=1`, passed 178 tests with one skipped. Receipt `051f44d969f34cbe99f56d57a195bc24`. All 12 changed Markdown files passed scoped doc-lint. The final parent RQ job ID was `87f9b83a-10a6-4c63-ad46-61bd9f5529d2`. The release replay and field-for-field audit are retained in `pooled-release.log`, `immutable-replay.log`, `immutable-audit.log`, `query-release.log` and `bench-release.log` under the evidence directory.

The repository-wide gate stopped at the first failure after 6,129 passes, 161 skips and 99 deselections (receipt `967d79fc88094835bf3265f5b5f6fe21`). From the clean application validation checkout:

```bash
WCTL_COMPOSE_FILE_EXTRAS=/home/workdir/wq-output-evidence/test.yml wctl run-pytest --checkout "$PWD" --runtime-root /home/workdir/wepppy-osm-roads-download --shape-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/shape_parser_cli --geoparquet-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/geoparquet_parser_cli -- tests --maxfail=1
```

The locale-capability inventory assertion at `tests/nodb/test_locale_capability_authority.py:331` observed the preset module `weppwq` outside `SHIPPED_MOD_IDS`. From unchanged PR #760 revision `bcca468b1`, `WCTL_COMPOSE_FILE_EXTRAS=/home/workdir/palouse-beta4-qualification/postvendor.yml wctl run-pytest --profile python -- tests/nodb/test_locale_capability_authority.py::test_shipped_config_data_and_dependency_boundaries_are_closed` reproduced the identical failure (receipt `35055a66ad9a413e883a8139723a1e3a`). This inherited inventory discrepancy remains open. The broad gate left later tests unexecuted.
