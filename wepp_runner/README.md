# `wepp_runner` a Python wrapper for running WEPP simulations.

**Forest development integration.** The [Forest native contract](../docs/schemas/forest-native-contract.md#installation-and-choices) takes precedence for its scope. For Rust, the approved public release and paired runtime checks replace Fortran build and library requirements. On Forest, choose `wepp_forest_rs_261222` in WEPP Exec or Config Builder. Both Palouse Agriculture presets use this pair. Saved 261221, 261220, 261219 and WQ beta choices remain visible for correction.


============================================================================

This module provides functions for running WEPP simulations for hillslopes, flowpaths, and watersheds
with continuous, single storm (ss), and batch single storm (ss_batch) climates.

### General workflow for running WEPP simulations:
0. assumes you already have p<wepp_id>.sol, p<wepp_id>.cli, p<wepp_id>.slp, and p<wepp_id>.man
   files in the runs_dir

1. generate the hillslope .run files using one of the `make*_hillslope_run` functions
2. run the hillslope simulations using `run_hillslope`, `run_ss_hillslope`, or `run_ss_batch_hillslope`
3. generate the watershed .run file using one of the `make*_watershed_run` functions
4. run the watershed simulation using `run_watershed` or `run_ss_batch_watershed`

### Flowpaths
support for continuous and single storm flowpath simulations
flowpaths are independent from the hillslope/watershed simulations and WEPP does not support watershed 
routing of flowpaths.

### `*_relpath`s for hillslope running functions
wepp.cloud has an Omni functionality that builds scenarios as child projects within a parent.
The `make*_hillslope_run` functions have optional arguments to specify relative paths to the
management, climate, slope, and soil files from the runs_dir. This embeds the relative paths
in the .run files so that wepp can find files from the parent project. This prevents the climates,
and slopes from being copied into each child project.

### `make_watershed_omni_contrasts_run`
This supports mix and matching the hillslope outputs from different sibling and parent projects for
watershed simulations. The `wepp_path_ids` is a list of relative paths to the hillslope pass files
with the wepp_id included (without the .pass.dat). 
  e.g. ['H1', '../../<scenario>/wepp/output/H2', 'H3', 'H4', ...]

### Watershed Prompt Contracts (Legacy vs Modern Binaries)
`wepp_runner` must generate watershed-tail prompts differently for legacy and
modern WEPP binaries across continuous and single-storm watershed runfile
builders.

Legacy contract (default when sidecar is absent):
- includes the legacy mode-2 master-pass prompt line (`../output/pass_pw0.txt`);
- consumes an initial-condition filename slot even when initial-condition output
  is `No`;
- does not prompt for impoundment output;
- does not prompt for impoundment data file (`pw0.imp`).

Modern contract (HBP-capable release sidecar with
`features.hbp_supported=true`):
- may include or skip the legacy mode-2 master-pass prompt line based on
  `features.mode2_master_pass_prompt_required`;
- does not consume an initial-condition filename placeholder;
- prompts for impoundment output;
- prompts for impoundment data file (`pw0.imp`).

Selection rule:
- `wepp_runner` determines prompt contract from the selected watershed binary
  sidecar (`<binary>.json`).
- sidecar absence implies legacy contract by default.
- paired watershed/hillslope sidecars declaring `features.hbp_supported=true`
  are authoritative for hillslope pass prompts: every run-file builder emits
  `H*.hbp` even when a caller supplies a stale `legacy_ascii` setting.

Implementation note:
- this is implemented with one watershed template plus conditional placeholders
  in `wepp_runner.py`; do not split into separate static templates unless a new
  contract divergence requires it.

### WEPP-WQ beta 6

Before the Rust integration both Palouse Agriculture presets used the beta 6 pair. The water-quality inputs use schema 1 TOML. The dated alias `wepp_261210` uses the same executable bytes with chemistry disabled in the sidecars. The HBP 2.1 reader is pinned to the digest in each released sidecar. Rebuild hillslopes, watershed and interchange together when upgrading an existing project. [Input format and migration](../docs/schemas/wepp-wq-contract.md#native-input-format)

### WEPP-WQ beta 5

The previous Palouse Agriculture preset selected the matched `wepp_261204_wqbeta5` Linux executables with crop-table caching, dated management dispatch and corrected pesticide accounting. Since revision 2, the readers reject malformed soil, fertilizer database and pesticide database numbers. Revision 3 corrects cumulative mineral phosphorus drift in long simulations and handles depleted phosphorus pools. Revision 4 corrects ammonium partition just above 5 °C and long-term stable organic nitrogen storage. Revision 5 removes a duplicate nutrient credit when straw is buried. Revision 6 restores dry-soil nitrification timing and corrects hourly capacity and perched flow at a tile drain. Match each executable's SHA-256 to its JSON sidecar to identify the installed revision. To reproduce revision 3, restore both executables and their sidecars from WEPPpy commit `bb8d33dff52803f96f0892993e8e45ce9908f618`. Regenerate hillslope passes, watershed outputs and interchange together when switching revisions. [Forest release and rollback notes](../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-6)

### Palouse Agriculture beta 4

The previous Palouse preset selected the matched `wepp_261202_wqbeta4` pair. Its hillslope files carry the Gregorian calendar identifier. The watershed checks the physical date, and the paired wepppyo3 converter writes one PASS row per physical day. Rebuild the parent, children and their reports together after upgrading from beta 3. [Timing review](../docs/work-packages/20261202_palouse_agriculture/artifacts/20261202_timing_review.md)

### Forest 1.3.3

Stage the [published Linux pair](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222) with its sidecars, [operator notes](bin/wepp_forest_rs_261222_release_notes.md) and notices. Verify the archive against SHA256SUMS. The [1.3.0 operator notes](bin/wepp_forest_rs_261219_release_notes.md) remain available for historical runs.

Routing reads the original HBP files without staging temporary pass files. All WEPPpy deployments pass `--pass-memory-mib 6144` for watershed runs, reruns and Omni contrasts. Allow for [6 GiB per concurrent watershed](../docs/adrs/ADR-0185-forest-pass-memory.md) plus memory for routing and reports. Forest uses pass memory as needed. If a year exceeds the budget, the error reports the estimated minimum. Standalone CLI runs still default to 1,024 MiB.

Select `wepp_forest_rs_261222` in WEPP Exec and run hillslopes and the watershed together after switching. Use a continuous climate and a 600-second routing step. The runner verifies both roles, metadata and operator notes in `bin`. Distribution notices are in `bin/notices/wepp_forest_rs_261222`. NoDb writes `p<ID>.run.toml` and `pw0.run.toml`. Forest publishes HBP and native Parquet. Soil-loss rasters are unavailable. See the [Forest deployment checks](../docs/work-packages/20261217_wepp_forest_rs/artifacts/20261219_forest_development.md).

#### Cite, distribute and recover 1.3.3

Use [version DOI 10.5281/zenodo.25460665](https://doi.org/10.5281/zenodo.25460665) and [Corresponding Source with locked dependencies](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261222/wepp_forest_rs_261222_source.tar.gz). The [shared source notice](bin/wepp_forest_rs_261222_SOURCE.txt) includes the source SHA-256, commit and offline instructions. Keep the original operator notes in the bundle and use [1.3.2 notes revision 1.1](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/a0bfd60047d01c1cbd59eea0e55fb3c4263be058/release/wepp_forest_rs_261221_release_notes.md) for the performance measurements. Keep the license and attribution files under [notices](bin/notices/wepp_forest_rs_261222/). Distribute the complete upstream bundle with the source link visible beside it.

Verify the Linux archive SHA-256 `0056781368cb8083123e27fbd5907025b936d6f6f969b709e936330ddb7165af` before extraction. Verify both roles together with `tools/check_wepp_binary_provenance.sh wepp_runner/bin/wepp_forest_rs_261222 wepp_runner/bin/wepp_forest_rs_261222_hill`. Check `capabilities --json` and exercise a complete run in each intended worker environment. If verification fails, withhold the pair. For local rollback restore the integration and complete 261221 inventory from `93f82140b` together. Use matching passes or regenerate both stages. Preserve current archives and never rewrite a saved selection.

Both sidecars and `capabilities --json` declare daily channel reporting, hillslope tracing version 1 and the event threshold. These fields advertise support. For a completed 1.3.2 run, retain its [original DOI](https://doi.org/10.5281/zenodo.25455425) and original metadata.

Generated runs include daily channel sediment. Only a prepared watershed requesting `trace_hillslope_sediment = true` under `[routing]` adds annual delivery. A zero `hillslope_event_threshold_kg` tracks every source event. Positive cutoffs can obscure small sources. Size concurrent routing using measured peak process memory over a representative history. The 6 GiB pass budget excludes source stocks. See [the publication contract](../docs/schemas/forest-native-contract.md#routed-sediment-files).
