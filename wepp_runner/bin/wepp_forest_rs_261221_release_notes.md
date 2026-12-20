# WEPP-Forest 1.3.2 release notes

**December 20, 2026 UTC · Release 261221** · [Downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221) · [Corresponding Source with locked dependencies](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261221/wepp_forest_rs_261221_source.tar.gz) · [Cite version 1.3.2](https://doi.org/10.5281/zenodo.25455425)

Source archive SHA-256 `a0e541849a156c8de065d3634d30d095c199cd8469128b7a1f8ab4d93ab3ec93`.

## Executive summary

Watershed Parquet runs now show how much sediment leaves each channel and how its bed changes every day. To identify how much sediment each hillslope delivers to the watershed outlet each year, enable `trace_hillslope_sediment` in the watershed run file. Existing runs receive the daily table automatically.

## Highlights

- [Daily channel sediment](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/requirements/watershed-sediment-outputs.md#daily-channel-sediment) includes every reach, even on days without flow. In R3, a dry bed can retain deposits from earlier storms.
- [Annual delivery](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/requirements/watershed-sediment-outputs.md#annual-hillslope-delivery-at-the-outlet) follows hillslope sediment through storage and pickup across years. The delivery ratios answer different questions depending on whether the denominator is gross detachment or export at the foot of the hill.
- [The event threshold](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/adrs/0001-hillslope-event-attribution-threshold.md) limits which new source events are traced. The default of zero includes every event when tracing is on.
- This is the first release with a Zenodo version DOI and a [vendored source archive](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/source-distribution.md). Use the source link above for offline reconstruction. The Zenodo ZIP preserves the tagged project tree.

## Validation

The [native builds](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641056058) ran `cargo test --workspace --locked --no-fail-fast`, optimized builds and both extracted roles on Linux, Windows and Apple Silicon. Each target passed 612 Rust tests and skipped four tests requiring external agricultural or tile histories. The hosted Linux run skipped two of 57 Python checks. All 57 passed locally with the downloaded Linux executable. Formatting, `cargo package --workspace --locked` and the Cargo publish dry run passed.

All four compared datasets matched across platforms. The [three-year hillslope and connected storm](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/run-files/v1/README.md) supplied 1,095 daily hillslope records and 365 connected days. The connected example produced 22 Parquet tables by default. The first-day water residual was +0.0001874 m³. The maximum absolute daily sediment residual was below 10⁻¹¹ kg.

On Linux the synthetic storm exported 4,816.487 kg through the outlet, including 4,816.457 kg traced to the hill. Across all 365 channel days the maximum absolute error in opening bed plus deposition minus remobilization minus closing bed was 9.10 × 10⁻¹² kg or less. Tracking at 0 and 100 kg gave the same annual delivery. A 20,000 kg threshold excluded the source event and gave zero traced delivery. All 14 physical watershed tables were byte-identical across those settings and the default. A negative threshold stopped the run before output.

The [offline rebuilds](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50641816957) used Rust 1.92.0 with empty Cargo caches. On Linux the extracted source built and passed its workspace tests with networking disabled. The pinned [container](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/Dockerfile) produced the same three-year CSV. The [development studies](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/work-packages/20261219_hillslope_event_threshold/package.md) document larger histories and the cost of tracing. This release check used the bundled examples.

## Output schema and downstream compatibility

Read `sediment.channel.daily.parquet` by `year`, `julian` and `wepp_id`. Export, deposition, remobilization and closing stock use dry kg. Daily routing leaves remobilization and closing stock null because that solver has no persistent loose bed. Sum daily transfers and take the last stock. Summing exports across connected reaches can count material more than once.

Read `sediment_delivery.hill.parquet` by delivery year and hillslope `wepp_id`. Both tables use schema version 1. Ratios are dimensionless and null for a zero denominator. Earlier deposits can make a ratio exceed one. Use field names and allow the additional files. Text output and the HBP pass format are unchanged. WEPPpy integration is separate.

## Legacy parity and rollback

All 12 candidate CSVs matched the [1.3.1 native run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50568867412) byte for byte across the same three platforms. On Linux, all 21 existing Parquet tables, the interchange manifest and the reporting receipt were unchanged in the connected example. The default added only the daily channel table. These comparisons cover the bundled cases.

Keep the [1.3.1 source](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b), corresponding 261220 roles and sidecars, original run files, passes and results together. To roll back, restore both roles and remove the two new routing keys. Regenerate passes with a matching producer when changing versions and route into an empty directory. The earlier version predates Zenodo and lacks the two reports.

## Known limitations and follow-up work

Source attribution can increase memory and routing time on large networks. Positive thresholds give lower bounds for hillslope delivery and both ratios. Previously tagged material continues to move. The synthetic storm checks accounting and portability. It cannot establish field accuracy.

## Operational guidance

Use the two roles `wepp_forest_rs_261221_hill` and `wepp_forest_rs_261221` together. Keep their JSON sidecars, shared `wepp_forest_rs_261221_SOURCE.txt`, these notes, citation and license files. Verify `SHA256SUMS` and `--version` before use. Windows uses the x64 MSVC build with the `.exe` suffix. Use the native Apple Silicon build on macOS. Linux requires x86-64 glibc through GLIBC_2.35.

To request annual delivery, set `trace_hillslope_sediment = true` under `[routing]` in the watershed TOML. Leave `hillslope_event_threshold_kg` at zero for exact tracking. Monitor memory and elapsed time on a representative run. Check the threshold in the annual file metadata. The [watershed guide](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/docs/run-files/v1/watershed.md) covers routing and pass memory.

## Provenance and references

Rust 1.92.0 built both roles from `build/release-1.3.2` at [68f562e33b2a3d85806628cc7fb056eae4a0d7b7](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/68f562e33b2a3d85806628cc7fb056eae4a0d7b7), tagged `wepp_forest_rs_261221`. The digest below covers each executable in its target pair. Preserve the [previous release notes](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/68f562e33b2a3d85806628cc7fb056eae4a0d7b7/release/wepp_forest_rs_261220_release_notes.md) when comparing versions.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `a91be388edbbba1c7a13573a3975da9a6392a6e904f6d6b1e66bbe74e98a6149` |
| Windows x64 | `x86_64-pc-windows-msvc` | `ddebaa17f728a379286e45fc432297fe6761a112057c0e4307e047aa677564b0` |
| macOS Apple Silicon | `aarch64-apple-darwin` | `4c58d3cd9b331e44c45ccc4790c2795bed2546b9c7dd43b0400f06e94f5c59f0` |
