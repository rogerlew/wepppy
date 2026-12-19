# WEPP-Forest 1.3.0 release notes

**December 19, 2026 UTC · Release 261219 · Revision 1.2** · [Downloads and SHA256SUMS](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.3.0) · [Matching source](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/e4f806c7d790bd99fc71e43e85ade665824242ae.tar.gz) · [Scientific report](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.2.pdf)

## Executive summary

Version 1.3.0 corrects a sediment supply error on hillslopes and adds optional estimates of hillslope pollutant delivery. All three 261219 releases use the same filenames. Check the version and sidecars. Rebuild passes from the first day for every treatment.

## Highlights

On [hill 77](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/work-packages/20261213_hillslope_support/p77.md), deposition ended before the next slope break. Extending it to the break produced 4.075% more sediment than was available and stopped the run. The corrected solver finds the end of deposition within the segment. The five-class supply check remains in place.

To follow pollutants from hillslopes, [set the panel path](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/run-files/v1/README.md#add-a-pollutant-panel) in each hillslope control. Specify concentrations in surface water, lateral flow including tiles, baseflow and exported dry sediment. Fresh channel erosion and channel runoff supply no pollutant.

## Architectural changes

When transport capacity recovers, the solver updates particle fractions at the exit from deposition and resumes the shear calculation. For configured hourly passes, HBP 2.3 stores the constituent panel once per hill and preserves the 2.2 interval layout. Dissolved loads follow water. Particulate loads follow hillslope sediment through deposition and remobilization.

## Validation

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50515603744) ran locked workspace tests and release builds for each target. Each passed 595 Rust tests and ignored four that require external histories. Linux ran 43 Python tests with one tooling skip. Formatting, `cargo package --workspace --locked` and `cargo publish --workspace --locked --dry-run` passed.

Both extracted roles ran on each platform. All compared values agreed across 1,095 hillslope records and 365 days of watershed budgets, events and water. The connected example produced 21 Parquet tables before standalone reporting. The first-day water residual was +0.0001874 m³. The largest absolute daily sediment budget residual was below 10⁻¹¹ kg.

The [Linux replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/work-packages/20261219_release_130/package.md) completed all 179 hillslopes from 1980 through 2020. The connected example matched 1.2.2 byte for byte with the panel off. Panels of 1, 2, 50 and 100 constituents passed the delivery checks.

## Output schema and downstream compatibility

Daily passes remain HBP 2.0 and ordinary hourly passes remain 2.2. Pair the 2.3 writer and reader for configured runs. Check both sidecars for `pollutants_supported`, `pollutants_version` 1, `pollutants_hbp_schema` 2.3 and `phosphorus_txt_supported` false. Rust ignores `phosphorus.txt`. WEPP-WQ remains separate.

[Pollutant tables](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/requirements/pollutants.md#interchange-reports) are annual for hillslopes and channels and daily at the outlet. Read channel bed stock, its signed change and discharge once per reach and year. These fields repeat for each constituent.

## Legacy parity and rollback

Keep the complete [1.2.2 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.2.2) at `a6e5f514ef63502ba711d154a00c0fca5aede3aa` separately. Restore both roles, JSON files, previous controls and their matching data together. Regenerate passes without the panel. Earlier releases can still stop on the affected slopes.

## Known limitations and follow-up work

The native Forest routine still exceeds supply in the matched segment. The pollutant model uses fixed concentrations and omits channel sources, reactions and depletion. The trials test accounting and reproducibility. Local observations are needed to assess predictive accuracy. WEPPpy pollutant selection and reporting remain separate work.

## Operational guidance

Verify the download checksum. Install `wepp_forest_rs_261219_hill` and `wepp_forest_rs_261219` together with both JSON files. Append `.exe` on Windows. Check `--version` for 1.3.0 and inspect `capabilities --json`. Linux requires glibc through 2.35 and libgcc. Windows uses the x64 MSVC runtime and Universal CRT. Apple Silicon uses CoreFoundation, libiconv and libSystem.

Run the [connected example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/run-files/v1/README.md#run-the-included-storm) before migrating a project. For [batch runs](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/run-files/v1/batch.md), use `hillslopes DIR FILE ...` with optional `--threads 1` through `--threads 16` and `--progress-json` after the controls. Start with fewer workers on constrained storage. Require exit zero and, when requested, a successful final summary with `published` true. On failure retain diagnostics, confirm the process has stopped and retry the complete selection in a fresh directory.

## Provenance and references

Rust 1.92.0 built version 1.3.0 from `build/1.3.0` at [e4f806c7d790bd99fc71e43e85ade665824242ae](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/e4f806c7d790bd99fc71e43e85ade665824242ae). Git tag `wepp_forest_rs_261219-1.3.0` distinguishes this reissue from 1.2.1 and 1.2.2. The [candidate archive checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/release-notes/wepp_forest_rs_261219/archive-sha256.txt) identify the original builds. The [report manifest](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/5f16458019b0eeb30edb9ef350983605e39105ea/docs/release-notes/wepp_forest_rs_261219/publication-manifest.json) lists the executable digests. Both roles on each target use the same executable. No version DOI is recorded.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `36764f9f0452fd85b1ad6186403796376d946cf711c0fd04f1a7e58ee6d75389` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `def814fbc1c5cac8352e448662c48ec051a829847eb123c1c026ba19de04fb4d` |
| Apple Silicon | `aarch64-apple-darwin` | `0d51c81650a849f9780f371750eca387f3f48cb666619723a8a6d7bcf4ab7226` |
