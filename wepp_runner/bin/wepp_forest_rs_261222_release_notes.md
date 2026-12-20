# WEPP-Forest 1.3.3 release notes

**December 20, 2026 UTC · Release 261222 · Approved revision 1.0** · [Native qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50665514350)

[Downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222) · [Corresponding Source with locked dependencies](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261222/wepp_forest_rs_261222_source.tar.gz) · [Cite version 1.3.3](https://doi.org/10.5281/zenodo.25460665)

## Executive summary

Both executable sidecars now advertise the sediment outputs introduced in 1.3.2. Launchers can discover daily channel reporting, annual hillslope tracing and the optional event cutoff from the JSON metadata. Existing runs need no changes.

## Highlights

- Both roles expose the [same capability fields](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/65990305d76f8aa5065e3ba4a43a6e104ea957c2/docs/run-files/v1/README.md#release-metadata-and-wepppy) in their JSON sidecars and through `capabilities --json`.
- [Packaging checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/65990305d76f8aa5065e3ba4a43a6e104ea957c2/tools/release_sidecars.py) reject an incomplete declaration or an unsupported tracing version before finalizing either role.
- The [connected storm replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/65990305d76f8aa5065e3ba4a43a6e104ea957c2/tools/release_candidate.py) runs with tracing off and on, checks for the annual file on request and compares daily sediment budgets.

## Validation

On Linux, Windows and Apple Silicon, the [native build workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50665514350) ran `cargo test --workspace --locked --no-fail-fast`, built both roles and exercised the extracted programs. Cargo packaging and the publication dry run passed. Each platform passed 612 Rust tests. All 59 Python tests passed locally with the extracted Linux executable. Hosted Linux skipped two optional Python tests. Four Rust tests require external agricultural and tile histories and were skipped.

For the connected storm, the default run produced 22 Parquet tables and no annual hillslope file. Tracing at a 1 kg cutoff produced the annual file with an unchanged daily sediment budget. The Linux replay with a zero cutoff attributed 4,816.457 kg to the source hill. A 20,000 kg cutoff excluded that contribution. The 14 physical watershed tables were byte-identical across the tested cutoffs.

## Output schema and downstream compatibility

Read these values under `features` on both roles. The version is an integer.

```json
{
  "channel_sediment_daily_supported": true,
  "hillslope_sediment_tracing_supported": true,
  "hillslope_sediment_tracing_version": 1,
  "hillslope_sediment_event_threshold_supported": true
}
```

The flags describe what the watershed command supports. Check the run configuration and actual files to see what it produced. Version 1.3.2 implements the same behavior without these declarations. Preserve its original sidecars.

## Legacy parity and rollback

The three-year hillslope example and one-year watershed storm matched [1.3.2](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261221) byte for byte in all four CSV datasets on all three platforms. This patch leaves the numerical model, routing defaults and output schemas unchanged. To roll back, restore the complete 261221 pair, its sidecars, notices and launcher together. Preserve the original controls, passes and results.

## Operational guidance

Keep `wepp_forest_rs_261222` and `wepp_forest_rs_261222_hill` with their JSON sidecars, notices and citation. Windows names include `.exe`. Use Linux x86-64 with glibc 2.35 or newer, Windows x64 with the MSVC runtime, or macOS on Apple Silicon.

Watershed Parquet runs write `sediment.channel.daily.parquet` automatically. To also produce `sediment_delivery.hill.parquet`, enable annual attribution in the watershed TOML.

```toml
[routing]
trace_hillslope_sediment = true
hillslope_event_threshold_kg = 0.0
```

Tracing defaults to off. Zero includes all events. A positive threshold gives lower bounds on delivery because smaller new hill-day exports are excluded. Sediment can remain in storage for years before reaching the outlet. For large networks or long histories, review the [routing and memory measurements](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a0bfd60047d01c1cbd59eea0e55fb3c4263be058/release/wepp_forest_rs_261221_release_notes.md#what-to-expect-from-routing-time-and-memory) before choosing worker counts.

## Provenance and references

All three platforms [rebuilt the vendored source](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50666573689) and replayed the examples. The source archive includes 118 locked dependencies. Its SHA-256 is `d8a19b9433c3d0dd4ef136eee6440e0bbb3a7b83e385da20e8d47946c791a797`.

Rust 1.92.0 built both roles from `build/release-1.3.3` at [65990305d76f8aa5065e3ba4a43a6e104ea957c2](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/65990305d76f8aa5065e3ba4a43a6e104ea957c2). The next available identifier for December 20 was 261222. Each platform uses the same executable hash for its two roles.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `b148cfc7defb2c74573d360687cbb044a57fc1f727230af7b16ccef270c7772c` |
| Windows x64 | `x86_64-pc-windows-msvc` | `fe359ad9e6ada7ad2af0e452c09ec5233a76ebf80425502fb4f8b0663e86e64f` |
| macOS Apple Silicon | `aarch64-apple-darwin` | `6e406ed76db892c0de0c80218ef42b310b1606d86491cdc6e7cfe3239a19eb6e` |
