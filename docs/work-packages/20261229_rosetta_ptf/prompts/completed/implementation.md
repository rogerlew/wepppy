# Run Rosetta inside the Forest-RS survey kernel

## Purpose and scope

Use the same published Rosetta3 networks for missing soil hydraulic values throughout WEPPpy. Wire a rebuilt native extension into the existing writer. Preserve component ranking, geological classification, texture defaults, measured values, retention receipts, restrictive layers, specialization, NoDb and generated files. No new soil parameterization.

## Progress

- [x] 2026-12-29 16:53 UTC. Checked package availability and recorded the original two-pass Blackwood and Cedar results.
- [x] 2026-12-29 16:57 UTC. Build and verify native H2 and H3 in wepppyo3.
- [x] 2026-12-29 18:04 UTC. Update consumers and packaging. Replay cached inventories and run domain and broad tests.

## Surprises & Discoveries

The Rust kernel already estimates bulk density for display. Only a density supplied by the survey selects H3. Using the derived density would change the model.

## Decision Log

Use rosetta-ptf 0.1.0 in Cargo and Python. The owned kernel can run the embedded networks directly. Other callers need the wheel for their existing Python API. An additive capability allows the previous WEPPpy consumer to keep reading API 1. A new consumer must reject an old binary before generation.

## Steps and acceptance

In wepppyo3 run cargo test -p forest_soils, strict Clippy and a release extension-module build. Verify the Python package against independent reference values. In WEPPpy remove the callback and install the wheel from docker/requirements-uv.txt. Run tests/soils, tests/wepp/soils and the affected serialization, fuzzing and image contracts with wctl run-pytest, then the broad suite. Use the 20261226_forest_rs_soils replay on scratch copies of both SSURGO caches. Compare derived fields and prepared profiles with the baseline. Report timing, peak memory and block I/O. Keep the deployment checkout untouched. Roll back by restoring the paired pins and adapter.

## Outcomes & Retrospective

Published wepppyo3 9a3b669 and verified all four image pins. The [paired replay](../../package.md) preserved the profile bodies. The [Disturbed review](../../disturbed.md) was added after its source hash gate caught the migration. The [tracker](../../tracker.md) records successful focused and broad checks. WEPPpy remains local for operator review.
