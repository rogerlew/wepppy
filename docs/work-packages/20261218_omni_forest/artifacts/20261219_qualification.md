# Forest 1.2.1 Omni qualification

December 19, 2026 UTC. WEPPpy task/omni-forest-support from 234166eb1. The [contract decision](20261219_contract_decision.md) preceded implementation. Four reviewers examined the plan. Independent [correctness](20261219_correctness_review.md) and [security](20261219_security_review.md) reviewers rechecked all five implementation findings. The highest verified level is live model and worker integration on disposable Forest projects.

## Reproduction

Use an isolated copy of a completed continuous Palouse Agriculture reference project with management-owned WQ and Omni. The reference was wrs-d342c0cd6e82, six years, three hills, TOPAZ 21, 22 and 23 in WEPP order. Retain the existing HBP files. Use a new run ID and rebind absolute NoDb paths to the copy. The older synthetic fixture needed the current catalog digest. On the copies only, check every other Palouse identity field for equality before updating the catalog identity. Preserve current model settings.

On host Forest run a one-off Compose rq-worker with the candidate source and the running worker's read-only py312 extension mount. The stock one-off mount lacked the Palouse conductivity API during the first soil preparation attempt. The worker entrypoint verified interchange SHA-256 6c12fb0679f34551933e45ef4fcc94258deaad5f2da725f652f6feb7c3e7f023. UID 1000, GID 993, umask 0022. Use a unique disposable queue for the coordinator and its children, suppress external notifications and drain with rq.Worker in burst mode. Inspect get_wepppy_rq_job_info and fetch all jobs recorded in root metadata. Check each leaf and finalizer independently. The first failed run illustrated why checking the coordinator alone is inadequate.

1. Set the copy's scenarios to Agriculture key 82. Enqueue run_omni_scenarios_rq with the run ID. Reload Omni. Check scenario generation and receipt, management, WQ, slope, climate, soils and the three compiled scenario summaries. Before the refactor the child referenced a missing p1.cli. After preparation the deck uses child-local files. Only H1 changed relative to the baseline.
2. Use cumulative mode with outlet timing enabled. Call build_contrasts with the undisturbed control, scenario 82, obj_param="Subrunoff_mm" and select_topaz_ids=[21]. Surface runoff is zero on this hill and correctly excludes it. Enqueue run_omni_contrasts_rq and reload. Repeat the same build and submission.
3. On another fresh copy set use_rq_job_pool_concurrency to false. Run Agriculture keys 82 and 201 sequentially, then compare control 82 to treatment 201 on TOPAZ 21 with timing off. Repeat submission. Check the selected sidecar and generated pw0.run.toml before comparing outputs.
4. From each contrast's wepp/runs directory execute the installed wepp_forest_rs_261219 watershed pw0.run.toml with an absolute, empty scratch output and --threads 2. Compare every routed Parquet schema and value exactly with PyArrow, allowing equal missing values. Compare each source HBP SHA-256 against its generation record before and after replay. These comparisons run during qualification only. The [joint reference](routing-probe.md) separately distinguishes a true mix from either unmixed source.

## Worker results

| Project and mode | Control and treatment | Annual outlet discharge in m³/yr | Direct replay |
| --- | --- | --- | --- |
| wrs-omni7419f79112 pooled | Baseline H2 and H3, Agriculture 82 H1 | 65,455.813573 to 63,453.443182 | 14 of 14 tables exact, including 2,190 timing rows |
| wrs-omni12456fe22e sequential | Agriculture 82 H2 and H3, Agriculture 201 H1 | 63,453.443182 to 63,466.802931 | 13 of 13 tables exact, timing off |

Both contrasts had 2,192 event rows, 18 annual hill rows and 11 outlet comparison rows. Each source triplet matched its generation hashes. The first case changed merged landuse on TOPAZ 21 from 81 to 82. Keys 222 and 81 remained on 22 and 23. Annual hillslope soil loss changed from 0.077899 to 0.120638 tonne/yr. Neither case produces an outlet phosphorus estimate.

| Job | RQ IDs |
| --- | --- |
| Pooled parent and scenario | bd320392-1c79-4714-bbb7-5770adc5698c and 6c86db83-fee4-4bc8-8376-184afbd598b7 |
| Summary and finalization | 39f952de-6dd4-43e9-837b-3321cbdec64d and dbb73c05-bf6b-4010-880b-b81dfe7dd86f |
| Contrast parent and leaf | 07c51aab-e6ca-4d00-83e9-8a582a518f2e and d0e7d633-7730-41ba-9af1-f9b42de70df4 |
| Contrast finalization and unchanged repeat | ff553839-a304-4d05-ac78-50b80135e221 and 8068daa9-58d9-49b3-ad90-d184c076a039 |
| Sequential scenarios, sibling contrast leaf and unchanged repeat | a1067baa-d41b-4f15-9b4e-49bcf3aa045e, 1e557a3b-2792-48de-be61-9c7c333b294f and d3d39c29-362c-48a6-8558-5e833ce337e3 |

Pooled leaves carried the existing 43,200 second budget. Scenario execution took 19.06 s, contrast 2.41 s, unchanged coordinator 0.13 s. Both repeats queued zero leaves. The first contrast deck and outputs occupied 158,639 and 561,478 apparent bytes respectively, with zero linked files inside its wepp directory and zero HBP copies. This three-hill observation does not predict large watershed performance.

## Failure, visibility and cost

On wrs-omni06ef153d6e replace TOPAZ 21's stem with H2. Observe needs_run, an empty current report and rejection before the prior loss file's inode or modification time changes. Restore the original selection. Failed status still requires execution. Retry leaf 1d8f78f3-8f1f-4768-b036-e35bb38bc596 finished and restored 11 rows and up_to_date.

The isolated Flask test client used a disposable public fixture, om-forest-121, and a verified test session. Both report routes returned HTTP 200 and contained Agriculture. The worker image lacks the web dependency comrak, so the page checks ran in the separate web application environment. No live authentication or project permissions changed.

Runtime checks use the existing installed pair cache, generation identities and per-pass identities. Unchanged status avoids decoding generation records or hashing an unchanged selection. Replacement sidecars compare by content. Forest owns HBP semantics. Contrast jobs never run a hillslope batch, copy a source output tree, construct TotalWatSed3 or wait for return-period inputs.

## Regression checks and limits

Run the isolated wctl run-pytest Python profile with tests/nodb/mods/test_omni*.py, tests/rq/test_omni_rq.py, tests/microservices/test_rq_engine_omni_routes.py, tests/weppcloud/test_omni_report_templates.py, tests/weppcloud/routes/test_omni_bp*.py, tests/wepp_runner/test_forest_runner.py and tests/nodb/test_wepp_has_run_interchange.py. Result was 415 passed, two skipped for missing exact converter integration configuration. RQ graph, stub completeness, broad exception and root size checks passed.

The broad wctl run-pytest tests --maxfail=1 gate passed preflight with private Redis and PostgreSQL, the application schema and matching read-only browser assets. It stopped at tests/disturbed/test_matrix_contracts.py::test_published_report_sources_and_content_are_current_or_reviewed after 453 passes, 29 skips and 99 deselections. This matches the [prior integration result](../../20261217_wepp_forest_rs/artifacts/20261219_qualification.md). No Disturbed evidence or baselines were changed.

Remaining cases include dependent burns and SBS, alternate selection modes on live projects, multi-OFE and manual WQ comparisons, cancellation under concurrent load, a full browser submission and download, archive restoration and a fresh Fortran field control. Soil version 9005 revegetation remains unsupported for native Omni. Retain normal access restrictions and selection rules. No upstream patch, new production queue, deployment or release change.
