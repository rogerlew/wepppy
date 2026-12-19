# WEPP-Forest 1.2.2 release notes

**December 19, 2026 UTC · Release 261219 · Revision 1.1** · [Downloads and SHA256SUMS](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.2.2) · [Matching source](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/a6e5f514ef63502ba711d154a00c0fca5aede3aa.tar.gz) · [Scientific report](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.1.pdf)

## Executive summary

Long parallel hillslope batches can finish sooner with identical output. Version 1.2.2 keeps the executable names used by 1.2.1. Verify `--version` and both sidecars before running. Leave space for temporary files on the output filesystem.

## Highlights

The [timing study](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/work-packages/20261218_hillslope_batch_performance/package.md) compared development builds `ed4c477` and `8ca81f8` on Forest with 16 workers. Times include publication. The actual 1.2.2 Linux executable separately reproduced both sets of outputs.

| Hills × years | Earlier wall time | Revised wall time | Speedup | Files identical | Peak sampled temporary disk |
| --- | ---: | ---: | ---: | ---: | ---: |
| 159 × 100 | 885.86 s | 100.36 s | 8.83× | 169 of 169 | 87.10 MB |
| 17 × 1,000 | 1,183.77 s | 204.72 s | 5.78× | 27 of 27 | 923.99 MB |

## Architectural changes

When a later hill fills a buffer before its turn, the worker can save those observations in a private compressed file and keep simulating. The writer consumes the saved rows in numeric hill order. A worker waits at the [storage limit](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/work-packages/20261218_hillslope_batch_performance/package.md#resource-bounds) or its final flush. Simulation and consolidation counters can advance at different times.

## Validation

The [native workflow](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50457721015) ran locked workspace tests and release builds for each target. Each passed 588 Rust tests and ignored four that require external histories. Linux ran 47 Python tests with one tooling skip. Formatting, `cargo package --workspace --locked` and `cargo publish --workspace --locked --dry-run` passed.

Both extracted roles ran on each platform. All compared values agreed across 1,095 hillslope records and 365 days of watershed budgets, events and water. The connected example produced 21 Parquet tables before standalone reporting. The first-day water residual was +0.0001874 m³. The largest absolute daily sediment budget residual was below 10⁻¹¹ kg.

The [Linux replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/work-packages/20261218_release_122/package.md) matched all 28 files from the published 1.2.1 connected storm, including standalone TotalWatSed3. On both long histories, every relative path and SHA-256 matched the earlier and revised study runs. These comparisons test reproducibility. They do not establish accuracy against observations.

## Output schema and downstream compatibility

Run files, model equations, CLI options and output schemas remain unchanged from 1.2.1. HBP stays at 2.2 and interchange at 1.2. The runoff timing, channel exchange and routing grade changes in the report describe the earlier step from 1.2.0 to 1.2.1. When upgrading from 1.2.0 or earlier, [migrate the launcher](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/work-packages/20261218_production_cli/package.md#migration), select chemistry explicitly and regenerate passes from day one for reference and treatment alike.

## Legacy parity and rollback

Keep the complete [1.2.1 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219) at `5caef8c1a6fa13eed8de04fd29de578a890eb79a` in a separate directory. To roll back, restore its pair, sidecars, controls, inputs and outputs together. Regenerate missing products with that version. These batch tests compare Rust builds. Native Forest equivalence remains unverified.

## Known limitations and follow-up work

Temporary storage varies with row content, chemistry, worker count and compression. The observed peaks exclude staged products and are specific to these trials. The millennium run used 2,510 MiB peak resident memory, up from 2,248 MiB. Check free space, memory, progress handling and recovery in the intended worker before deployment.

## Operational guidance

Verify the download checksum. Install `wepp_forest_rs_261219_hill` and `wepp_forest_rs_261219` together with both JSON files. Append `.exe` on Windows. Check `--version` for 1.2.2 and inspect `capabilities --json`. Linux requires glibc through 2.35 and libgcc. Windows uses the x64 MSVC runtime and Universal CRT. Apple Silicon uses CoreFoundation, libiconv and libSystem.

Run the [connected example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/run-files/v1/README.md#run-the-included-storm) before migrating a project. For [batch runs](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/run-files/v1/batch.md), use `hillslopes DIR FILE ...` with optional `--threads 1` through `--threads 16` and `--progress-json` after the controls. Start with fewer workers on constrained storage. Require exit zero and, when requested, a successful final summary with `published` true. On failure retain diagnostics, confirm the process has stopped and retry the complete selection in a fresh directory.

## Provenance and references

Rust 1.92.0 built version 1.2.2 from `build/1.2.2` at [a6e5f514ef63502ba711d154a00c0fca5aede3aa](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/a6e5f514ef63502ba711d154a00c0fca5aede3aa). Git tag `wepp_forest_rs_261219-1.2.2` distinguishes this reissue from 1.2.1. The [candidate archive checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/release-notes/wepp_forest_rs_261219/archive-sha256.txt) identify the original builds. The [report manifest](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/4e0c999147688fb2d73c54c727568201bc194395/docs/release-notes/wepp_forest_rs_261219/publication-manifest.json) lists the executable digests. Both roles on each target use the same executable. No version DOI is recorded.

| Platform | Target | SHA-256 |
| --- | --- | --- |
| Linux x86-64 | `x86_64-unknown-linux-gnu` | `94bda2f8acebe08452c606b0f852c963150622285c75762b3980a4b85704bcf1` |
| Windows x86-64 | `x86_64-pc-windows-msvc` | `81212679bb5b5a4344c3cc42df4d7069e31bc1d544f23aae556327e3f3dc6c91` |
| Apple Silicon | `aarch64-apple-darwin` | `10786d208cc18563e505961fdc28811f30a1da2622ab871e683eb770d23e288b` |
