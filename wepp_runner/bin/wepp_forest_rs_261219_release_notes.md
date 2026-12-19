# WEPP-Forest 1.2.1 release notes

**December 19, 2026 UTC · Release 261219 · Approved release notes, revision 1.0.** [Matching source](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/5caef8c1a6fa13eed8de04fd29de578a890eb79a.tar.gz) · [Downloads and SHA256SUMS](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219)

## Executive summary

Recheck flood peaks, sediment yield and bed storage when updating a watershed study. Run both the reference and treatment from day one with newly generated passes. For nutrient studies, explicitly select chemistry in each participating hillslope run file.

## Highlights

- [Runoff timing](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261218_hydrograph_routing/package.md) preserves the modeled pattern within each hour of ordinary rainfall. In the Grand Lake example, the same 3,399 m³ of hillslope runoff produced a ten-minute outlet maximum of 2.00 m³/s, up from 0.97.
- [Channel sediment](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/usersum/channel-parameterization.md) now uses R3 by default in interval runs. Loose deposits can move repeatedly. In the [Blackwood Creek comparison](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/annual.csv), seven-year outlet yield rose from 531 to 605 dry metric tons while the bed also gained mass.
- [Channel grade](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261218_channel_routing_minimum/package.md) has a minimum of 0.0001 m/m for routing. Inspect reaches with less than 1 cm of fall per 100 m.
- [Short storms](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/short-storms.md) can be checked separately at 10 s and with a higher routing cell limit. Production remains at 600 s. The five-minute hillslope estimate remains a separate report.
- [Physical water and daily delivery](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/run-files/v1/reporting.md) now have separate native summaries. Optional [daily chemistry](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/run-files/v1/water-quality.md) supports hillslope, element and layer detail.
- [Batch processing](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/run-files/v1/batch.md) supports bounded workers, progress and multiple failure reports. Require success for the whole selection.

## Scientific basis

The [approved scientific report](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.0.pdf) separates the two release versions from experiments that change one process at a time. Runoff generation provides a timing estimate. R3 increases potential pickup more rapidly at high shear while limiting fresh erosion to the available substrate. The flat-channel convention supplies the slope minimum. Its physical basis is uncertain. Check actual gradients and backwater before interpreting sediment changes.

## Defect repairs

The [paired controls](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261217_defects_100/package.md) found three failures.

- A zero crop height suppressed barley runoff. Reject nonpositive or nonfinite cropland heights before the first day. A valid 1 m crop retained all 365 records and 3.194 mm annual runoff.
- With 0.1 and 1.0 mm liquid supply, a 0.4 mm withdrawal left −0.1 and 0.8 mm. Limiting withdrawals by donor leaves 0 and 0.7 mm. Unfunded requests fail before changing stocks.
- In the 1993 Cedar segment, a positive deposition rate within the old tolerance implied more sediment than available. Bracketing the transition on increasing flow moves the dimensionless exit from 0.20990 to 0.20016. Only nine of 485,379 element-days changed in 187 paired histories. The largest change was 2.44 × 10⁻⁷ kg/m. The separate native Forest defect remains open.

## Validation

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50424352046) ran `cargo test --workspace --locked --no-fail-fast` and `cargo build --release --locked` for each target. Each passed 587 tests and ignored four that need external agricultural and drainage histories. Linux ran 46 Python tests with one release-tooling skip. Formatting, `cargo package --workspace --locked` and `cargo publish --workspace --locked --dry-run` passed. Local locked workspace tests, release build and citation validation passed.

Both extracted roles ran on each platform. `python3 tools/compare_candidates.py` found zero differences from Linux in 1,095 hillslope records and 365 days of watershed budgets, events and water. The connected example produced 21 Parquet tables before standalone reporting. The first-day water residual was +0.0001874 m³. The maximum absolute daily sediment budget residual was below 10⁻¹¹ kg.

The [release pair](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261218_release_121/package.md) also ran two full histories on Linux.

- [Grand Lake](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/grand.csv), 365 days. Day 1 outlet sediment fell from 6,263.243 to 4,816.487 kg, also the year totals to this precision. The solved peak rose from 0.985 to 2.360 m³/s. The largest daily volume change was −0.220 m³ on day 2. Annual water went from 8,570.038516 to 8,570.038367 m³.
- [Blackwood Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/blackwood.csv), 1980–1986. All seven existing hillslope tables matched across 625 hills. Timing changed in 580 passes. Over 2,557 days, water went from 195,043,529.115 to 195,043,528.854 m³. The largest change was −40.84 m³ on day 269 of 1982. On October 25, 1982, daily export rose from 5,780.158 to 6,324.440 kg, the largest daily change. The largest daily peak difference was +0.165 m³/s on day 300 of 1981.

## Output schema and downstream compatibility

Use [TOML v1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/run-files/v1/README.md) and read fields by name. HBP 2.2 retains 144 intervals per day. Interchange stays at 1.2. Existing files can contain earlier timing. Regenerate them.

- `H.wat.annual.parquet` v1 reports terminal physical Q in mm over the full hill by September-ending water year. Keep partial years separate. `totalwatsed3.parquet` v1 has six date fields then 73 measures. Named Runoff uses pass volume divided by area before channel routing. Keep `H.reporting.json` and all five source tables together.
- `H.wq.daily.parquet` v2 uses Date32 and named measures after eight identity and geometry fields. Read one level at a time. The default fluxes are daily kg/ha. Missing values and zero have different meanings.
- [WEPPpy 854](https://github.com/rogerlew/wepppy/pull/854) selects the [WEPPpyo3 reader](https://github.com/wepp-in-the-woods/wepppyo3/pull/7). Both full and refresh catalog paths recognized all 22 fresh files including standalone TotalWatSed3. This verifies file reading. Production worker integration remains open.

## Legacy parity and rollback

Compare with [1.2.0](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/release/wepp_forest_rs_261218_release_notes.md), `wepp_forest_rs_261218` at `f6724597f9b819397e547bc5b5dbc696094f56ca`. The timing reconstruction, R3 and minimum grade are deliberate Rust changes. Native Forest equivalence remains unverified. To roll back, restore the previous matched binaries, sidecars, launcher, controls, data and passes together. Regenerate outputs in a separate directory if the matching set is unavailable.

## Known limitations and follow-up work

The [wet-plot study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261218_short_storm_peaks/field-and-spacing.md) found better median peak magnitude and worse first-peak timing at finer resolution. Test watershed peaks against synchronized observations. Confirm launcher migration, nutrient selections and failure recovery in the intended worker before deployment.

## Operational guidance

Verify archive and executable hashes. Keep `wepp_forest_rs_261219_hill` and `wepp_forest_rs_261219` with their matching JSON sidecars. Append `.exe` on Windows. Linux needs glibc through 2.35 and libgcc. Windows uses the x64 MSVC runtime and Universal CRT. Apple Silicon uses libSystem.

Check `capabilities --json` and the [migration table](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/work-packages/20261218_production_cli/package.md#migration). Obsolete scientific flags fail. Old chemistry variables are ignored. Set `water_quality.config` explicitly or chemistry stays off. Set `outputs.pass` for each contributing hill. Run `hillslopes DIR FILE ...` with optional `--threads 1` through `--threads 16` and `--progress-json` after the controls. Require exit zero and, when requested, a final successful summary with `published` true. Preserve diagnostic files and retry in a fresh directory after failure. Run the [connected example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/run-files/v1/README.md#run-the-included-storm) before evaluating a project.

## Provenance and references

Rust 1.92.0 built version 1.2.1 from `build/1.2.1` at [5caef8c1a6fa13eed8de04fd29de578a890eb79a](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/5caef8c1a6fa13eed8de04fd29de578a890eb79a). Code 261218 was already assigned. The release uses 261219. See the [original candidate archive checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/archive-sha256.txt), [report manifest](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/publication-manifest.json) and [comparison record](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/ed4c4779eb63c1e8ded61b7debd0d4f094f7741d/docs/release-notes/wepp_forest_rs_261219/README.md). Both role names share the executable digest on a given target.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `fc8bf9b4b3bdd4b60fe52c89c1eeb4f74aae9a545658a862bb60aac8a6908406` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `d83b3ec64af0a3013007a6ff0d0dc574e236b68167689ba7851324f5b9425279` |
| Apple Silicon | `aarch64-apple-darwin` | `a9adda90398f98f40f744b7f554005be3041f756a4b0624b839c05cd413a469d` |
