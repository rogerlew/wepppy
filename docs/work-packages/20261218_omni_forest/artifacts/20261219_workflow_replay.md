# Omni workflow replay on Forest

December 19, 2026 UTC. All projects below were disposable copies. Field workers used the candidate checkout and the same Forest 1.2.2 pair and extension mount as the [original replay](20261219_qualification.md#reproduction).

## Manual chemistry

On wrs-omni2cda94e128, run Agriculture 82 on the manual-WQ reference with treatment on TOPAZ 21 and manual chemistry on WEPP hill 2. The fixture combined the Palouse landuse mapping with manual WQ. Its locally edited config emitted the expected config digest warning. Submitting Agriculture on the unmodified generic reference was rejected by the preset eligibility check.

Read back the child and baseline p2.wq, both chemistry files, crop and pesticide databases, fertilizer, deposition and crop reference numbers. All eight matched byte for byte and had distinct inodes. Both H.wq.daily.parquet tables matched exactly across all 2,192 rows, 14 columns, six fluxes and only WEPP ID 2. The scenario, hillslope, channel and contrast summaries contained 22, six, two and 11 rows. The contrast leaf 0fb8175a-7da5-4d3b-bc1f-9cb21a29080e routed 61,789.437692 m³/yr compared with 65,455.813573 for the control. Repeat coordinator c3f920f1-1b6b-4ca9-80fe-148f24307735 queued zero leaves.

## Multi-OFE

A legacy single-OFE preset switched to multi-OFE lacked segmented soil files at baseline preparation. The field case used the actual palouse-agriculture-mofe preset and rebuilt a Forest baseline on wrs-omnie5a06ae68f. Over 21 years, 18 hills contained 56 OFEs. Scenario leaf c0c32b8b-1f2f-4417-9976-6d388343a833 ran Agriculture 82. Contrast leaf 3902ecd6-e46f-4506-8273-059537abed54 selected the complete three-OFE H3 from that treatment for TOPAZ 31. All 17 other paths resolved to baseline passes. Discharge changed from 98,513.577193 to 99,315.273654 m³/yr. Unchanged repeat 5f4907aa-8512-4cc0-900d-40496a5fb299 queued zero leaves.

Replay the contrast's pw0.run.toml in its runs directory with the installed watershed executable, an empty scratch output and two threads. All 14 routed tables matched schema and values exactly, including 7,670 outlet timing and 378 annual hillslope rows. All 36 source passes matched their recorded SHA-256 before and after routing. GNU time measured 45.31 s and peak RSS of 203,632 KiB for the two-thread replay.

## Failure after routed loss

On the manual-WQ copy, raise an exception from Omni._post_omni_run after confirming loss_pw0.out.parquet exists. Before repair the parent reported needs_run and zero rows while the child Wepp.has_run returned true. Publication now writes forest-contrast.json after the parent dependency and completed status. The same injection left child readiness false, parent status needs_run and zero report rows. Uninstrumented retry 20b104da-c581-43bd-8ebe-0bda585d754c restored all 11 rows. The first empty report still left an 11-row download on disk. The repaired exporter retired it, and the retry finalizer regenerated the download. A separate regression replaces a completed child's JSON receipt with an empty object while preserving the loss. Both readiness paths reject it.

## Browser

The isolated Flask, RQ API, browse service and Chromium used a private project copy, PostgreSQL and Redis. The test owner logged in with the CI CAPTCHA and password flow. Omni contrasts and the owner's feature membership were enabled on this copy. Real project buttons submitted the scenario, dry run and contrast. Starting the first contrast before its queued source had run once returned HTTP 202 and subsequently failed the worker freshness check. The repaired admission returns HTTP 409 before rebuilding sidecars. The worker rereads the accepted selection at execution.

After the scenario finished, the dry run returned TOPAZ 21 with needs_run. A contrast submission completed and the next dry run returned up_to_date. The unchanged submission queued no watershed leaf. Chromium downloaded all four summary Parquet files through the authenticated browse endpoint and compared their bytes to disk. The scenario report displayed treatment and baseline, and the contrast report displayed contrast 1, TOPAZ 21 and rounded outlet discharge of 63,000 m³/yr. Stream-token requests returned 503 in this fixture without a stream signer. The browser used job polling. The [recovery review](20261219_recovery.md) covers cancellation, replay and archive limitations.
