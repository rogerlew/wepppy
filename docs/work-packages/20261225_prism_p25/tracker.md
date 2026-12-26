# Hillslope 25 tracker

- 2026-12-26 03:28 UTC. Confirmed the archive and fixture match, the installed module matches native main and ADR-0092 applies. [Completed plan](prompts/completed/implementation.md) opened.
- 2026-12-26 03:36 UTC. Project replay complete. WEPPpy validation and integration pending.

## Conformance and compatibility plan (2026-12-26 03:32 UTC)

The [existing temperature contract](../../schemas/prism-spatialization-temperature-contract.md#required-evidence) requires readback of the revised hillslope input consumed by WEPP. The unchanged [historic Multiple contract](../../schemas/prism-historic-climate-contract.md) also requires per-hillslope offsets. The replay generated the correct file but immediate preparation selected id105708.cli for all 61 hillslopes. Parquet supplies integer TOPAZ IDs. Climate.sub_summary and Climate._ expect the persisted string form. This is a conformance repair. No formula, persisted key, file name, error policy or authority changes.

Normalize keys when building both file maps. Keep worker and geospatial IDs unchanged. Check integer and legacy string input, eager lookup and reloaded state, prepared bytes and fresh daily model output. Cover the same assumption in DEP NEXRAD, mod, Daymet and gridMET builders. EDDE, nearest PRISM and uploaded revisions already stringify IDs. Scaling carries existing keys forward. Absent maps and single-climate defaults remain unchanged.

## Results

- 2026-12-26 03:32 UTC. [Native PR 9](https://github.com/wepp-in-the-woods/wepppyo3/pull/9) merged. Verified the Python wrapper and shared object in WEPPpy's existing Linux py312 installation against merged main. Both already matched. No release refresh or unrelated vendor changes. Rust crate tests passed 24/24 with offline resolution and Python climate tests passed 22/22. The clean native checkout has no tracked Cargo.lock, so an initial locked invocation could not resolve dependencies.
- 2026-12-26 03:33 UTC. Regression before implementation returned the station for the integer ID and the correct revision for a string ID. The peer test also exposed integer map keys.
- 2026-12-26 03:34 UTC. [Project review](artifacts/20261226_correctness_review.md) passed all 61 mapped files and fresh H25 output. Independent decimal readback confirmed the temperatures. Broad exception count unchanged.
- 2026-12-26 03:42 UTC. Affected suites passed with 951 passes and 26 skips. Receipt `9401296e6713419f91dbe637fa45b380`. Covered tests/climate, tests/climates, NoDb climate and preparation, base, race, postfire M3 and Usersum cases.
- 2026-12-26 04:21 UTC. Sampled broad run stopped on test_actual_save_notification_latency_and_database_refusal with 14,922 passed, 328 skipped and 1,154 deselected. The catalog save p95 difference was 154.8 ms against a 50 ms threshold. Receipt `5e09b3a0946b41eab061b9ea07f65d39`.
- 2026-12-26 04:22 UTC. Reran the entire failing file and every remaining file. All 221 tests passed, with 5.3 ms difference for that test. Receipt `1833d2bbf0804cbca434018c4578a275`. Unchanged master also passed in isolation at 2.7 ms, receipt `df5898ebda71422b9073bf545cb196d3`. The timing spike remains unexplained. No catalog code or threshold changed. The two runs together cover the selected suite.
- 2026-12-26 04:23 UTC. All nine PR checks passed, including the GitHub baseline. [WEPPpy PR 892](https://github.com/rogerlew/wepppy/pull/892) merged with the tested tree unchanged. Verified both [native](artifacts/native-receipt.json) and [WEPPpy](artifacts/wepppy-receipt.json) commit ancestry by fresh fetch.

## Environment and handoff

The default preset lacked Comrak and parser provenance. Its installed browser dependencies differed from the lock. The successful isolated wctl preflight used the [existing gridMET validation environment](../20261224_gridmet_dewpoint/artifacts/verification.md#environment), including the test image, donor, disposable Redis socket and test-only volume settings. No shared service changed. The replay and affected suites used candidate source files before the implementation commit. All changed Python file hashes matched the commit and were stable through the runs. The broad suite ran on the committed candidate.

Code delivery is complete. Production rollout and any decision to regenerate existing projects remain with the operator. Preserve original inputs and results before any rebuild. For rollback, revert the caller change through review and verify newly prepared climates against the intended source.
