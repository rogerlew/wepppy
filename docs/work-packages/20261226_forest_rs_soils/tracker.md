# Forest-RS soils tracker

27 December 2026 UTC · Local implementation for operator review · [Package](package.md)

| Decision | Outcome |
| --- | --- |
| Initial [contract](../../schemas/forest-rs-soil-producer-contract.md) | 755b596ad following two independent reviews |
| Editable specialization amendment | 8393c9b88 following operator direction and two [rechecks](artifacts/20261226_contract_decision.md) |
| wepppyo3 | 3ca7c77 on feat/forest-rs-soils. Four tests and strict Clippy passed. No release artifacts changed. |
| Forest-RS | 962f6446 on feat/forest-rs-soils. The same resolver reads YAML directly and exports V7778. 722 passed and five ignored. |
| Verification | [Source, stack, timing and full-history results](artifacts/evidence.md). All 121 profiles and 1,465 stacks matched. Two complete hill histories matched in both modes. |
| High-impact security review | [All three local findings resolved](artifacts/security.md). Check the actual deployment identity before release. |
| Independent correctness review | [Review](artifacts/correctness.md). Preserve an absent specialization in a stack. Resolve the parent soil path before reading clone metadata. Both issues have regression tests. |

## Validation and limitations

WEPPpy used the checkout's code with the development Python 3.12 environment, a private native import package, isolated scratch and a disposable loopback Redis. The full affected controller run covered Disturbed, soil preparation, single inputs, MOFE, treatments, saved controls and Forest execution. It passed 668 tests with 24 skipped. The final targeted run passed 124 tests after review.

```bash
python -m pytest -q tests/soils/test_forest_rs.py tests/nodb/mods/disturbed/test_modify_soils_mofe.py tests/nodb/mods/test_treatments_build.py tests/wepp_runner/test_forest_runner.py tests/nodb/test_kslast_map.py tests/nodb/test_wepp_multi_ofe_management_propagation.py
python -m pytest -q tests/disturbed --run-disturbed-matrix
```

Use the [private build instructions](artifacts/evidence.md) first. The [96-case legacy Disturbed matrix](artifacts/matrix.md) reproduced all 768 published outputs and the report with the reference runtime. The native candidate has its own archived profile and replay evidence. The isolated wctl domain and broad pytest preflights could not start tests. The container lacked the two verified parser binaries and comrak. The borrowed browser manifest differed. No shared checkout or running service was updated to work around those issues. Run the complete container gates again with a prepared image and matched manifests before release.

During development, an initial local suite needed its LFS database fixtures and Redis. An overlapping run imported an earlier version of the adapter before its caller changed. The subsequent clean runs use the complete code. The exception inventory retains the same three soil pool handlers with corrected line numbers. The worktree stubtest passed from a neutral directory with the candidate on PYTHONPATH.

## PR 897 preset registration

The [first CI baseline](https://github.com/rogerlew/wepppy/actions/runs/52036974039) stopped in a climate route because every named preset requires an explicit snapshot policy. Missing disturbed-rs blocked resolution for all presets. Register it with the same durable overrides as disturbed-mofe. A regression checks that snapshots preserve the producer, management mapping, KSFlag, frost and binary selection.

The isolated development environment passed 140 tests across test_project_config_preset_snapshot.py, test_project_config_serialization.py, test_locale_capability_authority.py and test_forest_rs.py. All 29 tests in tests/microservices/test_rq_engine_climate_routes.py passed with the pinned python-multipart and comrak-ext packages in a private import directory.

## Next decision

Review the candidate without changing production presets or installing artifacts. The implementation requires an approved build of the companion and the API 1 extension before the preset can run outside the isolated development environment. Keep deployment identity, live job and broader test gates open. Leave scientific adoption and additional calibration for a separate decision.
