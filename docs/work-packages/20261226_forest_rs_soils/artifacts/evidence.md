# Development evidence

26 December 2026 · [Package](../package.md) · [Replay](replay.py) · [Stack reconstruction](stacks.py)

## Offline reproduction

Use WEPPpy c2a61084b plus this work package, wepppyo3 3ca7c77 and Forest-RS 962f6446 on the isolated feat/forest-rs-soils branches. The Python environment needs WEPPpy's normal development dependencies, including Rosetta and the matching py312 extension package. Make a private test import directory. Never replace a shared release.

```bash
cd /workdir/wepppy-forest-soils
o=/workdir/wepppyo3-forest-soils
f=/workdir/wepp-forest-rs-soils
py=/workdir/wepppy/.venv/bin/python
scratch=$(mktemp -d)
d=docs/work-packages/20261226_forest_rs_soils/artifacts
(cd "$o" && cargo test --offline -p forest_soils && cargo clippy --offline -p forest_soils --all-targets -- -D warnings && cargo build --offline --release -p forest_soils --features extension-module)
(cd "$f" && cargo test --workspace --locked && cargo build --locked --release --bin wepp-forest-rs)
cp -a "$o/release/linux/py312/wepppyo3" "$scratch/"
install -m 755 "$o/target/release/libforest_soils.so" "$scratch/wepppyo3/forest_soils.so"
export PYTHONPATH="$PWD:$scratch"
export TEST_FOREST_SOIL_EXPORTER="$f/target/release/wepp-forest-rs"
"$py" -m pytest -q tests/soils/test_forest_rs.py tests/nodb/mods/disturbed/test_modify_soils_mofe.py
cedar=/wc1/runs/wa/warming-championship
blackwood=/wc1/runs/gr/graceful-ratification
n5=/home/workdir/blackwood.snowpack.1000/n5
"$py" "$d/stacks.py" "$TEST_FOREST_SOIL_EXPORTER" "$cedar" "$blackwood"
"$py" "$d/replay.py" "$TEST_FOREST_SOIL_EXPORTER" "$n5" "$cedar" "$blackwood" --legacy
```

Only the tests and offline scripts select a private build. Normal WEPPpy resolves the application-owned wepp_runner/soil_tools/wepp_forest_rs_soil_v1 companion and requires API 1 from wepppyo3. Direct Forest users can run `wepp-forest-rs export-soil hill.soil.yaml > hill.sol`. The ordered batch interface takes pairs of opaque ID and document on stdin, returns ID and text, and has no filesystem authority over the project.

## Results

| Project | Source map units | Active treatment keys | Stacks | OFEs | Stack mismatches |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cedar | 27 | 14 | 864 | 1,904 | 0 |
| Blackwood | 94 | 69 | 601 | 2,335 | 0 |

The source check reads scratch copies of the project SQLite cache and WAL. Compare the Python builder and native adapter with identical defaults and source order. Check urban/water cases, selected component, horizon mask, restriction and every formatted V7778 data row. All 121 matched. Single local timed observations for native derivation including cache read, serialization and inspection were 0.146 and 0.369 seconds. The sequential Python reference took 11.978 and 44.916 seconds respectively on the same in-memory views. These measurements exclude process-pool parallelism, network acquisition, reporting and model execution. They do not estimate overall run speedup.

The stack check reads the actual ordered source filenames and historical replacements from the archived headers. It reconstructs every used treatment and stack in scratch, holding the archived KSFlag. Compare every parsed OFE field and flag. This isolates transformation from current lookup choices. One local pass through generation and publication took 1.532 s and 1.737 s respectively. The separate controller test checks lookup routing and rollback.

Full-history checks use hill 1 of each N5 D-both and S-both deck. Keep all forcing, snow settings, bottom condition and management unchanged. The program asserts agreement across archived .sol, newly resolved .sol and direct YAML. All 12 runs produced identical H1.hbp bytes within their comparison. The distributed hill water balance drift was −2.95 × 10⁻¹⁰ m³ for Cedar and −2.37 × 10⁻⁹ m³ for Blackwood.

| Deck | Days | H1.hbp SHA-256 |
| --- | ---: | --- |
| Cedar distributed | 8,766 | 792751c5cac743f1ce1327437be45d238178db711bf5bdbb3a4c6e31ac5d2bd3 |
| Cedar standard | 8,766 | 749571023e7093fb501f14cd8953753f50a51b81de704c25babde090e66e1790 |
| Blackwood distributed | 16,802 | f5dc3152a699eb657f3a9e67a2e5c664e52796571f7fa07f0830d4ed3e41c053 |
| Blackwood standard | 16,802 | 91925bb1862b545f969fe24836746d41666f062b93eee9c9b11303621750b982 |

The site data and N5 decks are local archives. No watershed simulation, calibration, release or scientific change follows from these comparisons.
