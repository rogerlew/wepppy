# WEPP-Forest 1.3.1 release notes

**December 20, 2026 UTC · Release 261220** · [Downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261220) · [Matching source](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b.tar.gz)

## Executive summary

WEPP-Forest 1.3.1 routes connected watersheds from the original hillslope binary pass (HBP) files without writing temporary pass files. Use the matching 261220 pair and keep the default memory setting for ordinary watersheds. Large watersheds may need an explicit increase before routing can begin.

## Highlights

- The [routing scheduler](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_extensional_routing/package.md) uses actual channel connections. Downstream channels can process water and completed sediment intervals while other tributaries continue. Each reach keeps its chronological order.
- Bed storage retains the [hillslope and channel origin](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/usersum/channel-parameterization.md) of sediment through deposition and release. Repeated hydraulic states can share coefficients without reusing the changing sediment inventory.
- The [annual reader](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/requirements/hbp-read-ahead.md) checks entire histories before routing. It reads adjacent compressed years together and decodes one year at a time on the routing pool.

## Validation

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50568867412) ran `cargo test --workspace --locked --no-fail-fast` for each target and built the release executables with the lockfile. Each target passed 608 Rust tests with four external-history tests ignored. Linux ran 44 Python tests with two tooling skips. All 44 passed locally with the hosted Linux executable. Formatting, `cargo package --workspace --locked` and `cargo publish --workspace --locked --dry-run` passed.

Both extracted roles ran on each platform. All compared fields agreed across 1,095 daily hillslope records and 365 days of connected water, peak and sediment results. The example produced 21 Parquet tables. The first-day water residual was +0.0001874 m³. The maximum absolute daily sediment residual was below 10⁻¹¹ kg.

On the [three-year fixture](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/annual-scan.md) with 1,000 hillslopes and 400 channels, the Linux 1.3.1 candidate ran with eight workers at 512 MiB and at the default. Both matched the published 1.3.0 Linux executable byte for byte across 14 Parquet files, the manifest and terminal diagnostics. The candidate rejected 511 MiB before creating output.

The operator accepted Forest as the production proxy. The [46-year NFS replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/nominal-target.md#full-46-year-nfs-replay) took 498.49 s on 16 workers for 1,740 hillslopes and 723 channels. All 13 Parquet files and the manifest matched the archived generation. Terminal stocks matched the control. The earlier job took 2,666.32 s including wrapper and publication work. The replay timed the native program alone.

That timing belongs to development revision `c2b01ad`. The subsequent [refill correction](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/routed-trials.md) prevents a failed load from advancing the reader. The later trials covered failure, recovery and complete connected runs. This performance patch retains the scientific baseline of 1.3.0. No new scientific report accompanies the operator notes.

## Output schema and downstream compatibility

TOML v1, pass formats, report fields and units remain unchanged. Keep pollutant panels consistent across all contributing hillslopes. The new option belongs to the watershed command. This release does not change WEPPpy launcher settings or automatically increase a worker's memory allowance.

## Legacy parity and rollback

Keep both [1.3.0 roles](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.3.0) from `e4f806c7d790bd99fc71e43e85ade665824242ae`, their sidecars, inputs, passes and reports together. To roll back, restore the pair, remove the new option and allow disk space for temporary pass files. Regenerate passes from the first day when changing the producer or input histories. Route into a fresh destination.

## Known limitations and follow-up work

The [Windows comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/windows.md) on 1,000 hillslopes showed 4.8% longer median elapsed time and 65% lower median peak working set versus the earlier routing control. The 5,000-hillslope Windows runs showed a larger timing gap in single trials. The [Apple Silicon comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/macos.md) did not reproduce that larger gap. Both platforms matched their own controls. Low-order differences between the two systems already occurred with the controls.

The connected performance studies used selected real and synthetic cases. Cold storage, constrained computers and container memory still need site-specific checks. The separate 240-case scientific campaign was outside this performance comparison.

## Operational guidance

Use `wepp_forest_rs_261220_hill` and `wepp_forest_rs_261220` with their JSON files and these notes from the same archive. On Windows the executables end in `.exe`. Check `--version` for 1.3.1. The Linux build requires x86-64 glibc and references symbols through GLIBC_2.35.

The [pass memory option](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/run-files/v1/watershed.md#pass-memory) defaults to 1,024 MiB and accepts integers of at least 512 MiB. It covers the compressed batch and largest decoded year. Reserve additional memory for the index, routing, reports and process overhead.

If a year will not fit, the command stops before routing and reports a suggested minimum. Choose a worker with enough memory before retrying. For example, run `wepp_forest_rs_261220 watershed runs/pw0.run.toml output --threads 8 --pass-memory-mib 4096`. The [24,218 and 50,000 hillslope trials](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b/docs/work-packages/20261219_hbp_read_ahead/routed-trials.md#full-process-memory-and-elapsed-time) both completed at 4,096 MiB. The highest process peak was 4.95 GiB.

## Provenance and references

Rust 1.92.0 built the two roles from `investigate/extensional-routing` at [47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b). The release tag is `wepp_forest_rs_261220`. Each target uses the same executable digest for its two roles. Check the downloaded archive against `SHA256SUMS` and each role against its JSON file. No version DOI is recorded.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `52fd021e2f495229225ddef0f57132bc2a25279045089a8355992c48d8a03118` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `b43d4db09d1c806173827b65d4d741e705160177f3e92a5de260ad97b27f3317` |
| macOS Apple Silicon | `aarch64-apple-darwin` | `d25eb2b6ddfc12215887ac1797e428f58a2474e0c06aec523312bc45aa2dbc70` |
