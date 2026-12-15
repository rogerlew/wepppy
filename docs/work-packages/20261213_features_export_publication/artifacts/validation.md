# Publication refactor validation

## Candidate and scope

Compared `55ff571e5f43236d0b41849a462eb34c100bc9b6` with `0dc39b516ba032c4423857f3b865e49e8e4bc88f` on 2026-12-14 UTC. The focused runs used isolated wctl containers, private scratch and the existing `wepppy-palouse-beta6-validation:local` image. The source and runtime fingerprints stayed stable within each run. SHA-256 readback matched the baseline service and test files to `7f8bd2100` and all three candidate Python files to `55ff571e5`.

## Regression results

| Scope | Local receipt | Result |
| --- | --- | --- |
| Original service with added characterization cases | `712e9435926248d3813f82348837cb57` | 34 passed |
| Candidate NoDb Features Export modules, RQ worker and rq-engine routes | `c0c112344fa74bfebc0f8f7cce68bf7a` | 250 passed, zero skips |
| Broad runtime preflight | `e2a7f0d7c20b41b3bd04bc2ad1e7db9a` | Browser, parsers, controllers and database ready |

The new cases use the existing `export_source` fixture in `tests/nodb/mods/test_features_export_freshness.py`. It supplies a one-polygon catalog and a Parquet attribute table. The real service plans, materializes, converts and publishes the output. The following evidence supports local acceptance.

- The generated FileGDB opened through GDAL inside its ZIP and yielded the expected feature value of 25. The ZIP member inventory matched the manifest. The bundled README matched its sibling byte for byte, and the parsed manifest matched the persisted copy. The producer manifest remained unchanged. A repeat submission reused the companion and its layer references.
- With two newer matching bindings tied on time, download kept the original key and registry bytes. Republishing through the job manifest selected the lexically greatest tied key. A legacy key could reuse the saved fingerprints on download. Republishing it failed with `stale_publication` and left the registry intact.
- An absent registry or missing artifact returned 404. An empty profile entry returned 409. A path outside the run failed with `path_escape`. None wrote the registry. Existing route tests cover public and private download access and the stale response.
- Invalid verification status, fingerprint, resolved request, producer ID or run context returned `changed_source` before creating a companion directory. The archive, manifest and both indexes retained their bytes. Existing cases exercise source changes during conversion, injected disk exhaustion after native conversion and packaging failure. They check retained prior bindings and failed candidates.

## Maintainability

Lizard measured the following function lengths and cyclomatic complexity (CC).

| Service function | Lines before | Lines after | CC before | CC after |
| --- | ---: | ---: | ---: | ---: |
| `resolve_published_artifact_path` | 122 | 43 | 30 | 6 |
| `co_create_post_wepp_geodatabase_artifact` | 140 | 111 | 28 | 10 |
| `publish_profile_artifact` | 82 | 63 | 18 | 12 |

A syntax tree comparison found all 22 exported names unchanged and no signature or decorator changes among retained definitions. Four private helpers moved or were replaced. Only the three functions above and the registry normalizer changed among retained definitions. The broad-exception check passed with zero net increase.

The repository quality report measured 2,627 to 2,584 source lines in the service and 85 in the new metadata module. The combined code grew by 42 source lines to separate selection, validation and error translation. The test file grew by 104 source lines for the producer and registry scenarios. The 184-line carrier builder and unit conversions remain outside this package.

## Repository suite

The broad invocation used the same local assets as preflight.

    wctl run-pytest --runtime-root /home/workdir/hangman-browser-runtime --shape-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/shape_parser_cli --geoparquet-parser /tmp/wepppy-comrak-parsers.0qeS3pwN/geoparquet_parser_cli -- tests --maxfail=1

Receipt `1708ca5bf7e046409a77b162dff16ed3` records one failure, 359 passes, 27 skips and 99 deselections. The installed native `cli_revision()` rejected the keyword `raw_tdmean_c` in `tests/climates/test_prism_temperature_ordering.py::test_historic_dewpoint_floor_uses_repaired_minimum`. The [prior run](../../20261213_project_rq_workers/artifacts/validation.md#runtime-and-repository-suite) on the base code stopped at the same test. Only the two Features Export modules and their freshness test differed in the two receipts' source inventories. No climate code or runtime changed. The full suite remains unqualified.

The candidate-local test stub inventory passed. Acceptance is limited to local fixture execution and artifact readback. No production runs, remote integration or deployments were performed.
