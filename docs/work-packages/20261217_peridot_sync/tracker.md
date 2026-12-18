# Peridot synchronization

2026-12-18 00:27 UTC — Opened after comparing Peridot main with the WEPPcloud container. The September release covered only three executables. Track all four from one source revision and validate fresh outputs.

2026-12-18 00:31 UTC — Built d99d1bf from the locked dependencies in a fresh target. The Rust Bieger regression and all 29 Peridot Python tests passed. A separate Python slope serialization test fails on the baseline too.

2026-12-18 00:35 UTC — [Peridot PR 3](https://github.com/wepp-in-the-woods/peridot/pull/3) merged. Rebuilt all four binaries from 27f4e19 and verified the published main SHA. The 29 focused tests passed again. See the [correctness review](artifacts/20261217_correctness_review.md) for generated outputs and unrelated test limits. Rerun [WEPPpy sync](https://github.com/wepp-in-the-woods/peridot/actions/runs/50193437914) after consumer integration.
