# Omni workflow replay on Forest

December 19, 2026 UTC. All projects below were disposable copies. Field workers used the candidate checkout and the same Forest 1.2.2 pair and extension mount as the [original replay](20261219_qualification.md#reproduction).

## Manual chemistry

On wrs-omni2cda94e128, run Agriculture 82 on the manual-WQ reference with treatment on TOPAZ 21 and manual chemistry on WEPP hill 2. The fixture combined the Palouse landuse mapping with manual WQ. Its locally edited config emitted the expected config digest warning. Submitting Agriculture on the unmodified generic reference was rejected by the preset eligibility check.

Read back the child and baseline p2.wq, both chemistry files, crop and pesticide databases, fertilizer, deposition and crop reference numbers. All eight matched byte for byte and had distinct inodes. Both H.wq.daily.parquet tables matched exactly across all 2,192 rows, 14 columns, six fluxes and only WEPP ID 2. The scenario, hillslope, channel and contrast summaries contained 22, six, two and 11 rows. The contrast leaf 0fb8175a-7da5-4d3b-bc1f-9cb21a29080e routed 61,789.437692 m³/yr compared with 65,455.813573 for the control. Repeat coordinator c3f920f1-1b6b-4ca9-80fe-148f24307735 queued zero leaves.

## Daily balance and cleanup

On wrs-omnibcea57748f, prepare a fresh daily Forest baseline before submitting Agriculture 82. Both parent and child p1.run.toml declare daily water balance. The single selected hill changed outlet discharge from 53,784.424542 to 52,902.697854 m³/yr. Coordinator d1d57c98-8d59-4a3f-9d92-e42fb76c5dcf dispatched one watershed leaf. Repeat c6933fa1-d76e-41f4-a7c4-48494f6a28fb dispatched none. The Palouse runs retained delete_after_interchange=false. The Disturbed stream-order and SBS runs exercised true.

## Multi-OFE

A legacy single-OFE preset switched to multi-OFE lacked segmented soil files at baseline preparation. The field case used the actual palouse-agriculture-mofe preset and rebuilt a Forest baseline on wrs-omnie5a06ae68f. Over 21 years, 18 hills contained 56 OFEs. Scenario leaf c0c32b8b-1f2f-4417-9976-6d388343a833 ran Agriculture 82. Contrast leaf 3902ecd6-e46f-4506-8273-059537abed54 selected the complete three-OFE H3 from that treatment for TOPAZ 31. All 17 other paths resolved to baseline passes. Discharge changed from 98,513.577193 to 99,315.273654 m³/yr. Unchanged repeat 5f4907aa-8512-4cc0-900d-40496a5fb299 queued zero leaves.

Replay the contrast's pw0.run.toml in its runs directory with the installed watershed executable, an empty scratch output and two threads. All 14 routed tables matched schema and values exactly, including 7,670 outlet timing and 378 annual hillslope rows. All 36 source passes matched their recorded SHA-256 before and after routing. GNU time measured 45.31 s and peak RSS of 203,632 KiB for the two-thread replay.

## Failure after routed loss

On the manual-WQ copy, raise an exception from Omni._post_omni_run after confirming loss_pw0.out.parquet exists. Before repair the parent reported needs_run and zero rows while the child Wepp.has_run returned true. Publication now writes forest-contrast.json after the parent dependency and completed status. The same injection left child readiness false, parent status needs_run and zero report rows. Uninstrumented retry 20b104da-c581-43bd-8ebe-0bda585d754c restored all 11 rows. The first empty report still left an 11-row download on disk. The repaired exporter retired it, and the retry finalizer regenerated the download. A separate regression replaces a completed child's JSON receipt with an empty object while preserving the loss. Both readiness paths reject it.

## Browser

The isolated Flask, RQ API, browse service and Chromium used a private project copy, PostgreSQL and Redis. The test owner logged in with the CI CAPTCHA and password flow. Omni contrasts and the owner's feature membership were enabled on this copy. Real project buttons submitted the scenario, dry run and contrast. Starting the first contrast before its queued source had run once returned HTTP 202 and subsequently failed the worker freshness check. The repaired admission returns HTTP 409 before rebuilding sidecars. The worker rereads the accepted selection at execution.

After the scenario finished, the dry run returned TOPAZ 21 with needs_run. A contrast submission completed and the next dry run returned up_to_date. The unchanged submission queued no watershed leaf. Chromium downloaded all four summary Parquet files through the authenticated browse endpoint and compared their bytes to disk. The scenario report displayed treatment and baseline, and the contrast report displayed contrast 1, TOPAZ 21 and rounded outlet discharge of 63,000 m³/yr. Stream-token requests returned 503 in this fixture without a stream signer. The browser used job polling. The [recovery review](20261219_recovery.md) covers cancellation, replay and archive limitations.


Chromium also opened the return-period report with Agriculture 82 selected and downloaded the runoff CSV using its Download CSV button. The parent appears automatically. The two- and five-year rows matched the date, event ID and runoff depth in each source's own event and rank tables using the configured inch conversion. The five-year values were 0.353972389 inches for the baseline and 0.384411148 for Agriculture 82. Both dates were December 16, 2009.

## Repository gates

The isolated Omni, Forest, admission, recovery and reporting suites passed 692 tests. Two exact-converter integration cases skipped because their environment was unconfigured. Receipt 5ad0a6d300ff45b7a81a99ab125e98b0 reported worktree validation passed. The catalog and refresh suite passed 109 tests in receipt 3a34617e9f674b0095e8ec7baad25109. RQ graph, test-stub completeness and changed broad-exception checks passed. The catalog module stubtest reported seven existing CatalogEntry dataclass mismatches.

The full suite stopped at tests/disturbed/test_matrix_contracts.py::test_published_report_sources_and_content_are_current_or_reviewed with unreviewed Disturbed publication source drift after 453 passes, 29 skips and 99 deselections (receipt 6aff903e6490424c846474c316ec8db2). The same failure was recorded in the earlier vendoring replay.
