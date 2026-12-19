# WEPP-Forest release for WEPPpy

**Planning only.** Wait for the operator’s pending Forest worktree to merge to `main`. Build the native release first. WEPPpy integration, WQ beta removal and changes to Palouse presets follow a verified release. The [decisions](20261217_contract_decision.md) and [baseline probes](readiness.md) define the handoff.

## Start from the merged source

At planning time the remote Forest default was `main` at `6abb51b8be64890f926a40ea4f39a27cc4310973`. The existing planning checkout points there. Multiple worktrees are active. Confirm the intended merge by its actual result on remote `main` before starting a Forest task branch. Record its SHA, reread the Forest instructions, roadmap, work-package index and release checklist, then compare the merged behavior with the gaps below. Keep the other worktrees intact.

The operator qualified Forest 1.2.0 as the Fortran WQ replacement. Use the [released pair](readiness.md#identities) as the comparison baseline. Its current interface lacks the requested batch and WQ features. Give the enhanced build its own source identity, role hashes and release metadata. Do not replace the contents of an issued release.

## Native work in dependency order

| Step | Deliverable | Acceptance evidence |
| --- | --- | --- |
| 1. Authoritative controls | Extend the hillslope TOML schema in `src/runfile.rs` and WQ manifest in `src/continuous/wq/input.rs`. Document run-relative references, omitted inputs, output selection and capabilities. | A copied deck uses the same files with stale markers, extra manifests and inherited settings. A missing declared input identifies its hill. Exercise daily and hourly balance and let Forest reject unsupported soils. |
| 2. WQ execution | Pass each hill’s manifest into `src/continuous/wq`. Use the same semantics for one hill and a batch. Preserve the existing physical model. | Compare individual and mixed WQ runs including a disabled hill. Check species, units, surface and bottom boundaries, runon and unequal OFE areas against independent native budgets. |
| 3. Batch execution | Extend `hillslopes` in `src/main.rs` and `src/continuous/parquet.rs` with bounded `--threads N`, progress and deterministic per-hill results. | One and multiple threads attempt all independent controls after parse, input or simulation errors. Repeat the [four-hill case](readiness.md#run-file-chemistry-and-batch-failures). Require both failures, both successes, nonzero exit and no published generation. Test interruption separately. |
| 4. Consolidation | Consolidate native hillslope reports and WQ in `src/interchange`. Allow inline TotalWatSed3 to be skipped so routing and standalone aggregation can start independently. Preserve `H<ID>.hbp` and the existing interchange directory through watershed routing. | Compare schemas and ordered values across thread counts. Verify passes, physical dates, leap days, event timing, peak eligibility, measured memory and failure before publication. Confirm a fresh retry never mixes attempts. |
| 5. Hillslope runoff timing | Deliver the [resolved outlet hydrograph](#hillslope-to-watershed-timing) to watershed routing for ordinary CLIGEN and preserve timed arrivals. | Require decoded pass intervals, water and sediment budgets and routed outlet comparisons before qualifying the release for WEPPpy. |
| 6. Release verification | Update the run-file documentation, `capabilities --json`, `tools/release_sidecars.py` and packaging tests together. Include exact role names, source, features, hashes and repeatable fixtures. | Extract the candidate into a fresh directory. Run both roles from that bundle, verify metadata against the programs and compare actual artifacts to the expected inventory. |

## Output contracts

- **[Embedded schemas](20261217_contract_decision.md#r9--parquet-schemas-and-catalog-compatibility).** Complete the field definitions in `src/interchange/schema.rs` and `src/interchange/loss.rs` and use the same metadata conventions for new outputs. Read back each emitted Parquet schema, including empty tables and alternative WQ selections. Verify field order, types, descriptions and applicable units. Retain original files for the separate wepppyo3 scanner check.
- **WQ.** The run file selects the optional `.wq` manifest. The manifest selects the measures and detail. Use a fixture matching [WeppWq NoDb](20261217_contract_decision.md#wq-output-selection) with six nutrient fluxes, daily hillslope rows, OFEs off and layers off. Also test explicit subsets, OFE detail, layer detail and mixed selections. Consolidate every emitted measure and requested row in `H.wq.daily.parquet`. Distinguish the reporting levels and verify keys against actual selections. Do not count surface losses on every layer or confuse internal vertical movement with bottom export.
- **[Hillslope water balance](20261217_contract_decision.md#r9--native-hillslope-water-balance).** Accumulate annual water depths and area by WEPP ID and water year from the daily WAT observations during hillslope consolidation. Publish the compact table alongside the daily data, including partial years. Verify the [reference case](readiness.md#water-year-summary-reference), physical terminal runoff, lateral flow and unequal-area OFEs independently of TotalWatSed3.
- **TotalWatSed3.** Expose [both interfaces](20261217_contract_decision.md#totalwatsed3-interfaces-and-rq-dependencies) over one Rust calculation. Support inline generation and a standalone `totalwatsed3` command consuming completed hillslope tables. Verify identical outputs and effective groundwater settings. Run `watershed` and `totalwatsed3` concurrently on a fresh hillslope generation. Ensure each publishes only its own files and can fail without damaging the other. Use the [R7 references](20261217_contract_decision.md#native-parallelism-and-totalwatsed3) for units, area, sediment and groundwater checks. Preserve Fortran production in wepppyo3. Keep the full-run summary intact. WaTAR-specific recalculation, native WaTAR physics and legacy phosphorus are deferred.
- **[Channel subsets](20261217_contract_decision.md#channel-subsets-for-dss-export).** Let standalone `totalwatsed3` accept an optional selection of WEPP hillslope IDs and an explicit, separate output path for subsets. Select across all input tables before aggregation. Compare a tributary with independently calculated values and the complete outlet selection with the full result. Verify that concurrent subset jobs, failure and retry preserve the canonical result.
- **Routing.** Use `wepp/runs` for the controls, `wepp/output` for the passes and `wepp/output/interchange` for tables. Keep the hillslope generation intact as the watershed adds results. Exercise the connected storm and leap-year cases. [SWAT recall](20261217_contract_decision.md#r8--swat-recall) is deferred. No ASCII pass export is required for it. Preserve nulls for unavailable estimates and distinguish a valid dry zero. Record any difference from the 1.2.0 reference after the pending merge, including the input, date, quantity, units and both values.

## Hillslope to watershed timing

The operator approved [R12](20261217_contract_decision.md#r12--route-resolved-hillslope-runoff) as a Forest release prerequisite. The 1.2.0 peak report alone cannot establish delivery of the hydrograph. Recheck the merged solver first. Trace `src/continuous/mod.rs` through `erosion.rs`, `erosion/timed.rs`, `hbp.rs`, `pass_store.rs` and `channel.rs`. Keep `peakflow.rs` reporting separate from the water and sediment budgets.

1. Replay the [ordinary storm](readiness.md#what-the-watershed-receives) and [scheduled pair](readiness.md#timed-storm-control). Include breakpoint rain, a short pulse straddling an interval, two pulses within an hour, a midnight recession, return-only water, multiple OFEs and converging hills. Keep the forcing fixed when comparing solvers.
2. Independently integrate accepted outlet departures over each pass interval. Compare decoded water and five sediment class amounts to the outlet and channel inlet. Check hourly and daily totals, return flow, storage carryover and dry periods. Detect uniform splitting of a resolved pulse, duplicate transfers, timing shifts and mixed dates.
3. Compare routed peak, time of peak, volume, transmission loss and sediment yield against the baseline and a finer reference where available. Check sensitivity to the hour boundary and runtime cost. Explain changes in runoff, erosion, deposition and WQ. Record supported cases, numerical tolerances and any limits in the Forest release evidence.

## Live batch progress

The [1.2.0 batch probe](readiness.md#batch-progress-probe) completed silently. Expose [actual progress](20261217_contract_decision.md#batch-supervision-and-later-aggregation) before the first hill completes, within long hills and through final publication. Test a single long hill, mixed durations, one stalled worker while others advance, an unchanged heartbeat, slow consolidation, cancellation and an interrupted stream. Record the largest gaps by stage, message volume and overhead. Keep terminal counts and hill-specific errors independent of progress sampling.

## Decisions to settle before freezing the interface

- Use the timing tests to determine whether HBP 2.2 and the 600-second MC4 grid suffice. Document the selected resolution and any resulting compatibility changes for both roles.
- Specify progress framing, update cadence and how to identify completed work. Document how to select inline or separate aggregation and bind the same baseflow inputs. Specify the ID selection and destination arguments and test the largest supported selection against worker argument limits.
- Agree on the water-year table filename, schema and source binding.
- Document each WQ field’s units and physical boundaries. Specify how to identify reporting levels and unrequested measures when different hills select different detail. Use [the retained aggregation comparison](readiness.md#daily-hillslope-aggregation-probe) as an arithmetic check only.

## Candidate evidence

From the post-merge Forest checkout, use the repository’s existing native workflow. Start focused verification with the following checks and extend the suites above as the interfaces change.

```sh
git rev-parse HEAD
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
cargo build --release --locked
target/release/wepp-forest-rs capabilities --json
```

Exercise real WQ histories through `tools/replay_wq.py` with Rust selection moved into the controls. Keep historical reference inputs reproducible. Follow `docs/release-checklist.md` and `release/README.md` for native builds, packaging, numerical comparisons, notices and review. Record the exact commands and pass or failure evidence in the Forest package. Keep scientific approval, publication and deployment separate.

Return the paired bundle, checksums, run-file and manifest examples, CLI help, progress and error samples, schemas and comparison report to the [WEPPpy ExecPlan](../prompts/completed/implementation.md#plan-of-work). Verify the new release with WEPPpy probes before replacing the six Fortran WQ beta pairs. A successful native run alone cannot establish compatibility with NoDb, workers, queries or reports.
