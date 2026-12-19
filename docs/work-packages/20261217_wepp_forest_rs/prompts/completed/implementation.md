# Run WEPP-Forest Rust through WEPP NoDb

## Outcome on 2026-12-19 UTC

Closed for WEPPpy integration with deployment held. [State at closure](../../package.md#state-at-closure) records the revisions and qualification limits. The operator excluded the soil-loss raster, requested quiet execution and assigned long-history batch performance to Rust. The [publication review](../../artifacts/20261219_publication_review.md) explains why WEPPpy removed the daily pass comparison. The remaining unchecked qualification items are historical follow-ups.

## Purpose / Big Picture

A modeler should be able to choose a qualified Rust executable, reopen the project, run a continuous hillslope and watershed simulation and inspect the usual water and sediment reports. A successful result should identify the exact executable and inputs that produced it. Preserve ordinary Fortran execution and provide a correction path for retired WQ selections. This living plan follows `docs/prompt_templates/codex_exec_plans.md`. Maintain the four living sections and [tracker](../../tracker.md) together.

## Progress

- [x] 2026-12-18 00:43 UTC — Confirmed the operator requested the scaffold and readiness findings only.
- [x] 2026-12-18 00:47 UTC — Replayed the connected storm and isolated packaged and source reader behavior. Retained [reproduction steps and results](../../artifacts/readiness.md).
- [x] 2026-12-18 00:51 UTC — Repeated the documented probe on fresh output and confirmed the same pass digest and consumer results.
- [x] 2026-12-18 01:14 UTC — Recorded decisions from four independent planning reviews. See the [review record](../../artifacts/review-disposition.md).
- [x] 2026-12-18 01:20 UTC — Recorded R1 approval for the initial release and provenance design.
- [x] 2026-12-18 01:23 UTC — Recorded R2 initial Bootstrap support and generic validation.
- [x] 2026-12-18 01:25 UTC — Recorded R3 approval for WRT-01 and the 8 MiB Rust control limit.
- [x] 2026-12-18 01:28 UTC — Recorded the shared WEPP-Forest lineage under R4.
- [x] 2026-12-18 01:31 UTC — Recorded R4 selection and compatibility approval.
- [x] 2026-12-18 01:33 UTC — Recorded R5 input ownership and development-only converter scope.
- [x] 2026-12-18 01:35 UTC — Recorded R5 water balance mapping and Forest ownership of soil compatibility.
- [x] 2026-12-18 01:38 UTC — Compared combined and isolated two-hill execution for the proposed runner.
- [x] 2026-12-18 01:40 UTC — Recorded R7 batch invocation and unchanged project layout.
- [x] 2026-12-18 01:45 UTC — Recorded R7 native parallelism and Forest ownership of TotalWatSed3.
- [x] 2026-12-18 04:23 UTC — Recorded WaTAR compatibility and deferred native ash modeling.
- [x] 2026-12-18 04:30 UTC — Recorded per-hill WQ input and complete batch failure reporting. Reproduced both gaps in Forest 1.2.0.
- [x] 2026-12-18 04:34 UTC — Confirmed run file authority for Rust and traced WQ execution and downstream discovery.
- [x] 2026-12-18 04:35 UTC — Deferred legacy phosphorus for Rust under R6.
- [x] 2026-12-18 04:40 UTC — Recorded daily hillslope WQ aggregation and excluded Fortran compatibility work for the new dataset.
- [x] 2026-12-18 04:45 UTC — Recorded WQ manifest output controls, six default fluxes and consolidation of all selected detail in the same Parquet file.
- [x] 2026-12-18 04:48 UTC — Recorded explicit WeppWq NoDb output settings and the qualified 1.2.0 replacement. Rehearsed removal of six WQ pairs in an isolated runner inventory.
- [x] 2026-12-18 04:52 UTC — Sequenced the pending Forest merge, native release, then WEPPpy integration. Added the [release handoff](../../artifacts/forest-release-plan.md).
- [x] 2026-12-18 04:57 UTC — Specified observable Rust progress and deferred WaTAR-specific TotalWatSed3 recalculation and Rust SWAT recall.
- [x] 2026-12-18 05:03 UTC — Recorded both TotalWatSed3 interfaces and verified the existing RQ dependency split in source.
- [x] 2026-12-18 05:06 UTC — Confirmed channel subset support and probed current upstream mapping and destination selection.
- [x] 2026-12-18 05:09 UTC — Recorded Forest ownership of annual hillslope water balance and checked ten single-OFE reference values.
- [x] 2026-12-18 05:15 UTC — Checked embedded metadata and recorded separate Forest writer and wepppyo3 scanner responsibilities.
- [x] 2026-12-18 05:20 UTC — Traced regeneration history and callers and checked six manifest cases in scratch.
- [x] 2026-12-18 05:23 UTC — Recorded approval to retire automatic regeneration for both engines and defined preservation checks.
- [x] 2026-12-18 05:25 UTC — Recorded shared R11 direction and identified cleanup and log overwrite points.
- [x] 2026-12-18 05:28 UTC — Recorded the R11 retry decision and compared the three R12 peak values in the 1.2.0 example.
- [x] 2026-12-18 05:32 UTC — Decoded hourly and interval runoff and traced the watershed use of peak and duration.
- [x] 2026-12-18 05:35 UTC — Compared a scheduled storm pair through the binary pass and outlet. Added the R12 routing objective to Forest qualification.
- [x] 2026-12-18 05:37 UTC — Recorded operator approval of R12 as a Forest release prerequisite. Planning decisions cover R1–R12.
- [x] 2026-12-19 UTC — Verified Forest #20, the public 261219 pair and R12 interval qualification. Recheck application behavior separately.
- [x] 2026-12-19 UTC — Reviewed contract 2c626fe0b. Reconcile the released R6 and R7 interfaces, specify subset arguments and progress details, verify the R8 exclusion and incorporate the R9–R12 acceptance cases. Complete the reviewed contract checkpoint.
- [x] 2026-12-19 UTC — Staged 7bfbec682, implemented d9918ef42 and eaff2b14c, applied review changes at 292feb043 and e8518bf5b. [Queue and numerical evidence](../../artifacts/20261219_qualification.md).
- [x] 2026-12-19 UTC — Deployed a6cb194c7 and verified the [regular and manual WEPP-WQ workflows](../../artifacts/20261219_regular_projects.md) in Forest browsers and workers.
- [x] 2026-12-19 04:37 UTC — Implemented quiet execution in f1220550f with deployment held.
- [x] 2026-12-19 04:52 UTC — Verified matching watershed threads in 0cb58c401. Deployment remains on hold.
- [x] 2026-12-19 05:19 UTC — Removed daily pass comparisons and redundant scans. Completed [three execution cost reviews](../../artifacts/20261219_publication_review.md).
- [ ] 2. Validate released native outputs and their WEPPpy consumers.
- [x] 3. Implemented and tested preparation and execution in the test stack and on Forest.
- [x] 4. Wired NoDb, job finalization, native reports and compatible selection. See [Forest tests](../../artifacts/20261219_forest_development.md) for remaining combinations.
- [ ] 5. Qualify the real workflow and close independent reviews.

## Surprises & Discoveries

The binary pass peak scales with rounded event volume. Exact daily equality rejected a legitimate event on opaque-fleet. A 16,384-observation writer window also explains the limited overlap on long decks.

Without progress enabled the published CLI already exits 1 on hill failure. An invalid soil on each of two hills produced both control names and failure counts on stderr with zero bytes on stdout. No Rust revision was needed.

Manual input files staged as documented in wepp/runs were vulnerable to removal during full preparation. Preserve declared files in place and check the submitted controls, bindings and hashes at launch.

The December 19 browser test found a positional return-period JSON cache that prevented a no-prep rerun. Native runs now ignore that cache, retain its bytes and rebuild event and rank tables on rerouting. An incomplete retirement cannot expose the earlier loss as successful.

December 19 update. Forest 1.2.1 and the #854 reader resolve the historical scanner and routing prerequisites. The legacy visualizer consumes spatial plot data absent in the release. The first loss-grid failure withheld completion. Both approved no-grid replays then finished.

Forest 1.2.0 emits native Parquet and a binary hillslope pass (HBP) for each routing input. The shipped wepppyo3 Python extension rejects hourly HBP 2.2. A scratch build from main decodes it for daily reporting. Both fail to read native Parquet metadata for water balance and TotalWatSed3, the daily combined water and sediment report. These findings describe the baseline. The selected Rust workflow removes the dependency on this extension for model interchange. A successful startup preflight proves import, API and artifact identity only.

The full catalog scan returned zero populated schemas for 20 tables while the directory scan returned 20. The current runtime and vendoring guards independently reject both roles for missing `libgfortran`. Passing the standalone example therefore leaves three distinct checks open for launch, native reporting and discovery.

The [R7 experiment](../../artifacts/readiness.md#r7-runner-experiment) confirmed sequential execution inside one Forest invocation and collisions across invocations sharing a destination. Two isolated processes reproduced both passes and all seven logical tables.

The [four-hill probe](../../artifacts/readiness.md#run-file-chemistry-and-batch-failures) found that Forest 1.2.0 reports the first of two missing climate files. Both individual and batch commands reject the proposed `inputs.wq` field.

In the [copied deck probe](../../artifacts/readiness.md#water-quality-selection-and-copied-decks) an extra malformed `p1.wq` left all 1.2.0 output bytes unchanged. An environment selection changed execution. Legacy interchange can still discover controls by filename.

At `f672459`, `src/interchange/watershed.rs` writes null pollutant masses and `src/interchange/loss.rs` writes null annual phosphorus discharge. `Wepp.has_phosphorus` checks settings and `phosphorus.txt`, which can outlive the run that produced them.

The [daily aggregation probe](../../artifacts/readiness.md#daily-hillslope-aggregation-probe) reduced rows by a factor of nine or ten on three fixtures. All 150 annual nutrient values matched within 1.5e-14 kg/ha. Rust distinguishes internal vertical transfers from bottom loss.

The [WQ output selection probe](../../artifacts/readiness.md#wq-output-selection-probe) found that the WEPPpy parser retains `[outputs]` while Forest 1.2.0 rejects it. Its existing layer writer reports pools. Verify the selected fluxes independently.

The [vendored WQ inventory](../../artifacts/readiness.md#vendored-wq-inventory) identified six release pairs. Both Palouse presets and input preparation depend on beta 6. The dated hydrology aliases share bytes but disable WQ in metadata.

The pre-merge Forest worktree starts at `6abb51b`. Several branches are active. Confirm the merge by its actual revision before relying on any path, version or behavior in the native plan.

The [batch progress probe](../../artifacts/readiness.md#batch-progress-probe) confirmed that the 1.2.0 two-hill batch produced both passes with empty stdout and stderr. Hill completion counts alone would leave the runner blind during a long simulation or finalization.

The [RQ dependency check](../../artifacts/readiness.md#rq-dependency-check) found that both full pipelines already allow routing and summary production to overlap. Computing TotalWatSed3 unconditionally inside the queued hillslope process would serialize them.

The [channel subset probe](../../artifacts/readiness.md#channel-subset-probe) confirmed upstream ID translation and a shared destination for current full and subset requests. The existing export test double uses separate paths.

The [water-year reference](../../artifacts/readiness.md#water-year-summary-reference) spans two partial water years. Annual values retain both. Existing multi-OFE rules distinguish terminal physical runoff from the PASS export and weight lateral flow differently from runoff.

The [embedded schema probe](../../artifacts/readiness.md#embedded-schema-probe) found descriptions for 173 of 315 fields and units for 189. PyArrow read every field while the full scanner returned none.

The [regeneration history](../../artifacts/readiness.md#interchange-regeneration-history) shows the version check predates optional source deletion. The only major version issued is 1. Fortran can also lose its sole copy.

The Fortran runner writes `p<ID>.err` and `pw0.err` under `wepp/runs/`. A prepared RQ run clears that directory via `Wepp.clean()`. A direct retry can also truncate a log when opening it for writing.

The [peak comparison](../../artifacts/readiness.md#peak-comparison) found three different rates in m³/s in the same example. The rolling hillslope estimate excludes soil return and has its own eligibility rules.

The [decoded HBP 2.2 event](../../artifacts/readiness.md#what-the-watershed-receives) has six equal rates per wet hour. A ten-minute routing grid alone cannot establish subhourly source resolution. Check timed and hourly-only inputs separately after the merge.

The [timed rain control](../../artifacts/readiness.md#timed-storm-control) shifted the largest ten-minute mean at both inlet and outlet by 600 seconds. Ordinary CLIGEN needs separate qualification. The five-minute reporting calculation does not retain continuous routing storage.

## Decision Log

2026-12-19 UTC — The operator removed Python pass validation. Leave pass semantics in Forest, reuse digests for unchanged files and verify the routing and summary inputs before building one return-period report for both TSVs.

2026-12-19 04:52 UTC — The operator limited the thread update to watershed routing. Save hillslope_threads in the application generation state after a successful batch. Older generations use the default hillslope allocation. Standalone TotalWatSed3 in Forest 1.2.1 supports one CPU and has no threads flag.

2026-12-19 04:37 UTC — Operator requested no internal progress collection and held deployment. Omit the optional progress flag, discard stdout and retain only the last 64 KiB of stderr for failure diagnostics. Reject unsuccessful process exits and independently verify publication. Per-hill success events and individual unattempted IDs are no longer collected. Historical progress-enabled probes remain tied to their original commits.

2026-12-19 UTC — The operator explicitly requested ordinary project and WEPP-WQ access. Use the existing WEPP Exec list and manual module. Keep the ordinary default and the existing module permissions.

2026-12-19 UTC — The operator excluded soil-loss raster support for Rust. The operator subsequently directed normal WEPP Exec availability, Forest deployment and testing. The preset switch and six beta retirements followed successful Palouse runs. Keep the original decisions below for context.

On 2026-12-18 00:43 UTC the operator limited this turn to the scaffold and readiness. On 2026-12-18 00:47 UTC Codex selected the tagged 1.2.0 connected storm as a reproducible initial control. The older sibling tree and the development extension have local edits. Release selection was pending at that point.

On 2026-12-18 01:14 UTC Codex accepted the four reviewers’ planning corrections. Keep the initial proof on generated inputs. Bootstrap no-prep needs a separate decision on protected controls and workload parsing. The scaffold review confers no contract or release approval.

On 2026-12-18 01:20 UTC the operator approved [R1](../../artifacts/20261217_contract_decision.md) for the official `wepp_forest_rs_261218` Linux pair. Verify engine identity before applying the Fortran-only dependency check. Preserve all common runtime protections and defaults.

On 2026-12-18 01:23 UTC the operator approved [R2](../../artifacts/20261217_contract_decision.md). Use generic file and control checks to avoid maintaining a second model schema in WEPPpy.

On 2026-12-18 01:25 UTC the operator approved [R3](../../artifacts/20261217_contract_decision.md). Keep existing runtime allowances while collecting Rust timings. The 50,000-block example exceeds the positional reader limit.

On 2026-12-18 01:28 UTC the operator clarified [R4](../../artifacts/20261217_contract_decision.md). The Rust series continues WEPP-Forest. Keep the release history together while preserving executable identity and implementation-specific checks.

On 2026-12-18 01:31 UTC the operator approved [R4 unified selection](../../artifacts/20261217_contract_decision.md). Use the existing selector and verified metadata so compatible releases can be introduced without a separate project type or version-specific branches. Forest retains scientific validation.

On 2026-12-18 01:33 UTC the operator clarified [R5 input ownership](../../artifacts/20261217_contract_decision.md). WEPP NoDb produces the project inputs. Forest validates and consumes them. Its conversion tool serves developers only.

On 2026-12-18 01:35 UTC the operator assigned [hourly soil compatibility](../../artifacts/20261217_contract_decision.md#water-balance-and-soil-compatibility) to WEPP-Forest. Preserve the selected mode in Rust controls even when the soil version is 2006.

On 2026-12-18 at 01:38 UTC the operator proposed `wepp_rs_runner`. Evaluate the execution boundary before settling WQ. The experiment compared execution choices.

On 2026-12-18 at 01:40 UTC the operator selected [R7 batch execution](../../artifacts/20261217_contract_decision.md) to preserve existing project paths and native table ownership. Extend Forest as needed. Per-hill output trees and a WEPPpy merge step are outside the design.

On 2026-12-18 at 01:45 UTC the operator selected [native parallelism and TotalWatSed3](../../artifacts/20261217_contract_decision.md#native-parallelism-and-totalwatsed3). Forest may fork the existing kernel. WEPPpy supervises and verifies. Keep wepppyo3 WEPP interchange for Fortran.

On 2026-12-18 at 04:23 UTC the operator confirmed [WaTAR compatibility](../../artifacts/20261217_contract_decision.md#watar-compatibility-and-deferred-native-model) with the existing ash model. Keep Fortran TotalWatSed3 in wepppyo3. Defer the native WaTAR port. At that point a standalone interface was undecided.

On 2026-12-18 at 04:30 UTC the operator selected [per-hill WQ run file inputs](../../artifacts/20261217_contract_decision.md#r6--water-quality-in-hillslope-run-files) and [attempting every hill](../../artifacts/20261217_contract_decision.md#attempt-every-hillslope-and-report-all-failures). Each control carries its own chemistry choice. A hill failure must leave the rest of the batch running so users receive all errors together.

On 2026-12-18 at 04:34 UTC the operator made [the Rust run files authoritative](../../artifacts/20261217_contract_decision.md#run-file-authority). Copying a prepared deck must preserve input selection. Remove sidecar discovery throughout the Rust workflow and retire environment selection for Rust WQ.

On 2026-12-18 at 04:35 UTC the operator [deferred legacy phosphorus](../../artifacts/20261217_contract_decision.md#deferred-legacy-phosphorus) for Rust. Keep `.wq` chemistry in scope and retain existing Fortran behavior.

On 2026-12-18 at 04:40 UTC the operator chose [one WQ row per hillslope per physical day](../../artifacts/20261217_contract_decision.md#daily-hillslope-chemistry) because detailed data overwhelms the query engine. Forest aggregates before publication. No Fortran WQ backport or historical reader is required.

On 2026-12-18 at 04:45 UTC the operator clarified that [the WQ manifest](../../artifacts/20261217_contract_decision.md#wq-output-selection) selects measures and detail. Six fluxes per hillslope per day are the default. Consolidate all emitted measures, including requested OFE and soil layer rows in the same `H.wq.daily.parquet`. This supersedes the earlier assumption that the file always has one row per hill and day.

On 2026-12-18 at 04:47 UTC the operator specified daily hillslope output without OFEs or layers for [WeppWq NoDb](../../artifacts/20261217_contract_decision.md#wq-output-selection). At 04:48 UTC the operator confirmed [Rust 1.2.0 replaces all six Fortran WQ betas](../../artifacts/20261217_contract_decision.md#wq-binary-replacement). Coordinate this exception to preserving historical binaries with the two Palouse presets.

On 2026-12-18 at 04:50 UTC the operator kept the work in planning and specified [the release sequence](../../artifacts/20261217_contract_decision.md#release-sequence). Forest work starts after its pending merge. Complete the enhanced release before WEPPpy integration and beta removal.

On 2026-12-18 at 04:55–04:57 UTC the operator requested [visible batch progress](../../artifacts/20261217_contract_decision.md#batch-supervision-and-later-aggregation) and deferred [WaTAR-specific recalculation](../../artifacts/20261217_contract_decision.md#watar-compatibility-and-deferred-native-model) and [SWAT recall](../../artifacts/20261217_contract_decision.md#r8--swat-recall). WEPP-WQ reduces the value of adding SWAT recall. Keep native batch TotalWatSed3 and existing Fortran workflows.

On 2026-12-18 at 05:03 UTC the operator selected [both TotalWatSed3 interfaces](../../artifacts/20261217_contract_decision.md#totalwatsed3-interfaces-and-rq-dependencies). Keep one calculation in Forest and run it in the existing separate RQ task so watershed execution can start independently.

On 2026-12-18 at 05:06 UTC the operator selected [channel subsets](../../artifacts/20261217_contract_decision.md#channel-subsets-for-dss-export) through the standalone command. WEPPpy resolves the contributing hillslopes and Forest writes each selection to a distinct destination.

On 2026-12-18 at 05:09 UTC the operator approved [R9 native water balance](../../artifacts/20261217_contract_decision.md#r9--native-hillslope-water-balance). Forest calculates per-hill water-year rows during consolidation. WEPPpy owns mapping, caching and presentation.

On 2026-12-18 at 05:15 UTC the operator approved [R9 schema ownership and scanner repair](../../artifacts/20261217_contract_decision.md#r9--parquet-schemas-and-catalog-compatibility). Forest defines the metadata and wepppyo3 reads it for the shared catalog.

On 2026-12-18 at 05:23 UTC the operator approved [R10](../../artifacts/20261217_contract_decision.md#r10--retire-automatic-interchange-regeneration). Limit catalog activation to discovery and preserve normal Fortran production and explicit migration. Automatic regeneration risks deleting the only surviving results for either engine.

On 2026-12-18 at 05:25 UTC the operator requested [substantially similar Fortran and Rust contracts](../../artifacts/20261217_contract_decision.md#r11--shared-run-and-failure-behavior). Keep recovery in the established WEPP workflow. Keep failures visible in place. Copying or accumulating attempt trees would add excessive file churn and storage costs.

On 2026-12-18 at 05:28 UTC the operator accepted loss of earlier diagnostics under normal rerun behavior. Repeated deterministic failures should leave current evidence. A successful retry can clear a transient failure. Use existing logging and one working set.

On 2026-12-18 at 05:37 UTC the operator approved [resolved hillslope runoff through watershed routing](../../artifacts/20261217_contract_decision.md#r12--route-resolved-hillslope-runoff) as a Forest prerequisite for the integration release. Forest owns the physical solution. The grid and pass design remain open.

## Outcomes & Retrospective

The revised publication accepted all 159 hills in a read-only check. 209 tests passed and all 46 children in six isolated queues finished. See the [measurements and unresolved native work](../../artifacts/20261219_publication_review.md). Deployment remains held.

The same isolated quiet execution suite passed 114 tests after the routing update. The new tests capture actual arguments for 1, 3 and 16 threads through initial routing and rerouting, including the cap, changed worker defaults, invalid saved allocations and the historical fallback. Repeating the six-year replay below with 16 threads for hillslopes and watershed matched all 29 earlier files byte for byte. This checks output equivalence on the test deck, without measuring speedup.

Local quiet execution passed 111 tests in the isolated stack. Run pytest on tests/wepp_runner/test_forest_runner.py, tests/nodb/test_{wepp_clean,wepp_run_service,wepp_prep_service,palouse_project}.py and tests/rq/test_wepp_rq_pipeline.py. Tests cover the real paired CLI, multiple failures, cancellation, silent nonzero exit, diagnostic truncation and missing publication after exit zero. A scratch replay of the six-year form-wepp deck from the [Forest record](../../artifacts/20261219_forest_development.md) removed the previous p2.wq.csv from the copy and used fresh output. The updated runner and a separate direct CLI run without progress each matched all 29 prior files byte for byte. Hillslopes, watershed and standalone aggregation produced zero stdout bytes each.

The regular and manual 0-wbt project replays matched 27 and 29 native files respectively. The latter returned daily nutrient measures only for the selected hillslope.

December 19 update. [Development deployment](../../artifacts/20261219_forest_development.md) supersedes the initial candidate restrictions. Both installed Palouse workflows, signed-in Builder and WEPP Exec, six-year application replay and normal routing were exercised.

2026-12-19 UTC — Four full no-prep and two watershed-only trees finished on synthetic project inputs. All 102 compared native files matched standalone execution. The [independent reviews](../../artifacts/20261219_implementation_reviews.md) and qualification gaps keep milestones 2–5 open. The following account describes the earlier planning probe.

The CLI connected a fresh pass to a watershed and wrote 20 tables. The development build passed 23 selected Rust tests and seven native Python writer tests. The original outputs exposed a separate reader failure. Review added negative controls for unsupported modes, failure recovery and missing catalog fields. The WQ and multiple-failure probes identify required Forest changes. The copied deck control establishes a baseline for testing input selection and report consistency. Legacy phosphorus implementation is outside this package. WQ output selection and the default six fluxes are settled. Native mapping, detail semantics and performance qualification remain open. The inventory rehearsal isolated the exact six WQ replacements. Binary removal and Palouse integration remain implementation work. The release must expose work completed within a hill and during consolidation. Stall thresholds and automatic recovery remain undecided. The RQ split is established in source. Concurrent execution, retry isolation and equivalent outputs remain to be proven. Channel subsets are in scope. End-to-end DSS readback and destination isolation remain unverified. The single-OFE reference is available for native qualification. Forest metadata completion and shared catalog reader repair remain unverified. Text-only runs will require explicit migration for affected reports. Their prevalence remains unmeasured. R11 is agreed and needs verification on both engines. R12 has ordinary and scheduled baselines. The ordinary CLIGEN timing change remains unqualified and blocks the integration release. No production behavior changed. This scaffold cannot count as implemented or wired. Start with the Forest prerequisite after the merge when implementation is authorized.

## Context and orientation

From the WEPPpy root, read `wepppy/nodb/AGENTS.md`, `wepp_runner/AGENTS.md` and `tests/AGENTS.md`. NoDb persists project settings in files. `wepppy/nodb/core/wepp.py` exposes `Wepp.wepp_bin`, `pass_family`, preparation and execution. `wepp_prep_service.py` and `wepp_run_service.py` in the same directory orchestrate files and processes. `wepp_runner/wepp_runner.py` discovers installed binaries, makes positional controls and launches them. `wepp_runner/wepp_binary_capabilities.py` validates paired metadata. RQ is the background job queue. Its postprocessing stages in `wepppy/rq/wepp_rq_stage_post.py` currently expect source files for conversion.

Forest v1 run controls are TOML files with named fields. Forest reads paths relative to each control. The command-line output directory is relative to the working directory. A single batch produces combined hillslope tables. The watershed consumes individual HBP files and adds its tables to the same directory. Existing files can cause refusal. Interchange 1.2 describes the report format, independently of the run control and HBP versions.

## Plan of work

### Forest release prerequisite

Wait for the pending worktree to merge. Follow the [native release handoff](../../artifacts/forest-release-plan.md) in the Forest repository from the verified merged revision. Compare these targets with that revision first. This prerequisite has no dependency on new WEPPpy code.

Use the 1.2.0 [readiness probe](../../artifacts/readiness.md#repeat-the-local-probes) only as a historical control. In a separate Forest task checkout follow that repository’s instructions. Extend `src/main.rs` and `src/continuous/parquet.rs` for bounded `--threads N` execution, incremental progress and hill-specific errors. Coordinate ordered publication via `src/interchange/mod.rs`. Test one and multiple threads with varied hill sizes, unsorted IDs, dry and wet cases, an interrupted batch and a failed later hill. Check deterministic ordering and values, process memory, CPU allocation and absence of false success. Publish the full set only on success.

Define and test the [live progress interface](../../artifacts/forest-release-plan.md#live-batch-progress) in the release. Inspect the completed day loop in `src/continuous/mod.rs` and the staged writes in `src/interchange/mod.rs`. Rate-limit reports without dropping final hill outcomes. Confirm that enabling progress preserves numerical results.

Extend `HillInputs` in `src/runfile.rs` and pass each optional WQ path to `src/continuous/wq/mod.rs` for both individual and batch runs. Keep chemistry state local to each hill. Test distinct WQ inputs, omitted inputs and matching individual and parallel results.

Extend `Manifest` in `src/continuous/wq/input.rs` for R6. Use a fixture matching the six daily hillslope fluxes and both detail flags false for WeppWq NoDb. Use separately authored decks to test explicit detail choices. Test subsets, other supported measures, both flags independently and together, inconsistent settings and a copied deck. Confirm selection changes only outputs.

Verify Forest’s default daily hillslope summaries against independent native budgets for unequal areas, unequal layer counts, multiple OFEs with runon and a single OFE. Check each of the six fluxes, surface and bottom boundaries, units, zeros, missing components and leap days. Expect one unique `(wepp_id, date)` per selected hill and physical day with default controls.

During consolidation preserve every emitted measure and requested OFE and layer record in `H.wq.daily.parquet`. Compare native and Parquet values, coordinates, counts and units for each selection. Exercise mixed batches, an unrequested measure versus a missing requested value, an all-disabled rerun and a detailed run followed by defaults. Check deterministic publication, bounded memory, failure before publication and absence of stale detail.

Replace early returns for individual control and simulation failures. Repeat the four-hill probe with one and multiple threads. Require attempts for all four, success for 2 and 4, both failures reported with causes, a nonzero final exit and no published generation. Repeat with malformed TOML and an invalid WQ reference. Check final counts and the full failure list from the CLI. Verify cancellation and batch-wide failure report outstanding work accurately.

Complete the embedded schemas in Forest’s `src/interchange` writers. Verify descriptions for all fields and units for physical quantities against the model definitions. Read back the released files for all output selections, including zero-row tables.

Accumulate water-year results alongside `src/continuous/parquet.rs` daily WAT writes. Use the [R9 contract](../../artifacts/20261217_contract_decision.md#r9--native-hillslope-water-balance) and `wepp_interchange/src/hillslope_watbal.rs` at `fd01cc0` as references. Verify all five measures, geometry, water-year rollover, subthreshold events, unequal OFEs, missing terminal observations and serial versus parallel output. Publish the summary with the hillslope generation even when inline TotalWatSed3 is off.

Implement one Forest TotalWatSed3 calculation. Support inline batch publication and standalone `totalwatsed3` on the same consolidated inputs. Test both on equivalent fresh attempts, including explicit and omitted groundwater inputs. Verify the standalone command works without watershed preparation and writes only its result. Test overlap with watershed publication, interrupted writes and a summary-only retry. Use the R7 source reference and WEPPpy’s `tests/wepp/interchange/test_totalwatsed3.py` to define matched controls. Track any fork explicitly. Preserve date keys, schema metadata, units, null handling, single and multiple OFE weighting, configured groundwater and sediment accounting. Verify that groundwater is counted once. Compare native values against independent expected results on common fixtures. The historical count of 20 tables and old pass digest apply to the original example only. Verify the revised release’s complete inventory separately.

Add optional hillslope selection and a distinct subset output destination to standalone `totalwatsed3`. Check coverage, units, groundwater history and overlapping upstream selections. Compare a full outlet selection with the original full result. Test empty and unknown IDs, alias rejection, concurrent runs and isolated failures.

Run the [R12 timing checks](../../artifacts/forest-release-plan.md#hillslope-to-watershed-timing) before qualifying the release. Use decoded pass intervals and a routed storm. Confirm ordinary CLIGEN behavior independently of the five-minute report. Compare single and batch runs and document any solver changes.

Follow the Forest release checklist and retain the candidate evidence. Pass the release identities and fixtures to the WEPPpy contract review. Keep distribution and deployment separate.

### 1. Agree on the WEPPpy contract before implementation

Start from the readiness identities and record the actual base. Use `docs/standards/contract-first-change-standard.md`. Complete `artifacts/20261217_contract_decision.md` with the exact change, alternatives, operator approval, valid states and tests. Reconcile `docs/schemas/wepp-executable-selection-contract.md`, `docs/ui-docs/contracts/wepp-exec-version-selection-contract.md`, `docs/schemas/wepp-run-input-contract.md` and applicable project-owned config, soil, pass, WQ, output scope, persistence and RQ contracts. Define direct dataset ownership, calendar mapping, invalidation, no-prep and rerun semantics. Compare the mode list in [the package](../../package.md) against both roles and downstream consumers. State how to correct an unsupported choice without blocking page load.

Reconcile `docs/schemas/hillslope-water-aggregation-contract.md`, `docs/schemas/report-cache-freshness-contract.md` and `docs/schemas/output-scope-contract.md` for the R9 native source. Preserve the established formulas and mapped report schema.

For R10 reconcile `docs/schemas/query-engine-catalog-refresh-contract.md`, `wepppy/query_engine/README.md` and `wepppy/wepp/interchange/README.md`. Document legacy migration, recovery when sources were removed and the change to the `run_interchange` option.

For R6 reconcile `docs/schemas/wepp-wq-daily-chemistry.md` and `docs/ui-docs/contracts/gl-dashboard-wepp-wq.md` with ADR-0163. Define schema identity, the six defaults, requested measures, reporting levels, units, missing values and coverage. Specify how to distinguish hillslope, OFE and layer records in one file, including mixed selections. Document approved aggregation formulas under the parameterization ADR standard. State explicitly that the detailed Fortran WQ layout receives no compatibility reader.

Apply the approved R1 design. `docs/binary-lifecycle.md` and `wepp_runner/AGENTS.md` describe Fortran builds and source authority. The released pair identifies a Rust build branch merged into main. Record accepted source and equivalent verification requirements before vendoring. Keep both binaries outside discovery until qualified. After explicit approval, amend the canonical documents with conformance pending, obtain two independent read-only reviews of those amendments, disposition findings and commit a standalone checkpoint. Record its SHA in the tracker. Verify it precedes implementation with `git merge-base --is-ancestor <checkpoint> HEAD`.

Include `docs/schemas/wepp-wq-contract.md`, `docs/schemas/palouse-agriculture-mvp.md` and the runner and user documentation in the R1 replacement checkpoint. Preserve release notes, source notices and licenses. Record the 1.2.0 identity and the exact interface differences for any revised build.

The release requires explicit evidence at `tools/check_wepp_binary_provenance.sh` and `wepp_runner/wepp_runner.py::_assert_binary_runtime_provenance`. Define a Rust rule bound to a verified release and both exact roles. Preserve the system loader, dependency path, RPATH and Fortran library checks. Do not infer Rust from a missing dependency or use a bypass. Test both real binaries, an untrusted pair and a legacy control before discovery and at launch.

Reconcile `docs/schemas/bootstrap-git-input-contract.md`, `docs/weppcloud-bootstrap-spec.md` and WRT-01 in the run input contract. Today `wepppy/weppcloud/bootstrap/pre_receive.py` protects only `.run` controls and `wepppy/rq/watershed_timeout.py` parses only `pw0.run`. Apply R2 to both no-prep pipelines. Protect generated `.run.toml` controls by identity through the actual Git hook and verify the admitted controls at execution. Preserve supported input edits and checked-out bytes. Use shared path checks for file references. Forest owns the model schema. Demonstrate that an added non-path parameter requires no Bootstrap validation change. Apply R3 before any child is queued. Read `years` and count validated `inputs.hillslopes_block` entries in the selected `pw0.run.toml` with an 8 MiB limit and one overflow detection byte. Preserve WRT-01 and the 2 MiB positional limit. Document the format-specific limit in an ADR. Test protected file changes, missing and malformed decks, files over the limit and conflicting controls, both no-prep pipelines, actual job timeout metadata and unchanged input bytes.

Inventory the existing paths for controls, inputs, passes, partial work, diagnostics, release identity and results under R11. Trace which files a full run, no-prep run and stage retry may replace and what evidence survives in existing logs. Document the approved R11 overwrite boundary, affected paths and remaining evidence under `docs/standards/artifact-observability-standard.md`. Use the existing WEPP layout and one working set. Avoid per-attempt copies and automatic archives.

### 2. Validate released native outputs and WEPPpy consumers

Use the exact extracted release and repeat the [Forest cases](../../artifacts/forest-release-plan.md). Confirm declaration and behavior agree before admitting each feature. Run the [R9–R12 acceptance cases](../../artifacts/20261217_contract_decision.md#native-results-and-recovery) against the delivered artifacts.

Keep the Fortran producer and its normal preflight intact. Do not require a wepppyo3 HBP 2.2 release for Rust execution. In R9, trace `wepppy/wepp/reports/hillslope_watbal.py` and full and subset scans in `wepppy/query_engine/activate.py`. Capture the reader error in wepppyo3 `wepp_interchange/src/catalog.rs` and correct the shared scanner. Compare both scan paths to PyArrow on each unmodified file under the [R9 schema decision](../../artifacts/20261217_contract_decision.md#r9--parquet-schemas-and-catalog-compatibility). Check mappings, aggregation semantics and real queries with Rust and Fortran controls. Preserve rejection of lossy weighted routing.

### 3. Prepare exact controls and execute the selected pair

Replace the six [WQ beta pairs and sidecars](../../artifacts/readiness.md#vendored-wq-inventory) with the operator-qualified Rust release in the integrated task branch. Check the installed inventory and hashes, including both chemistry-disabled aliases. Update `wepppy/nodb/configs/palouse-agriculture.cfg` and `palouse-agriculture-mofe.cfg` together with `wepppy/nodb/mods/weppwq/palouse.py`. Replace the exact beta name and Fortran-only HBP checks for Rust with verified capabilities. Exercise both presets, manual WQ, saved unavailable choices, parent and child reruns and ordinary hydrology. Update `tests/nodb/test_wepp_binary_policy.py` and `tests/nodb/test_palouse_project.py`. Check `tools/palouse_*.py` for historical release assumptions and make historical replay provenance explicit. Do not substitute Rust in a historical Fortran study.

Extend paired validation while preserving the existing boolean capability API. Validate names, roles, release identity, hashes and matching `features.run_file_format`, `run_file_version` and `run_file_schemas`. For TOML require integer 1 and exact `wepp-forest-hillslope-runfile-v1` and `wepp-forest-watershed-runfile-v1` declarations. Preserve positional operation when both lack run-file declarations. Reject partial, mismatched and unknown declarations. Include effective capabilities in selection freshness. Use installed IDs only.

Today `wepppy/nodb/core/wepp_prep_service.py` and `wepppy/rq/wepp_rq_stage_prep.py` generate controls before refreshing optional inputs. Bind the final TOML to this attempt's staged frost, groundwater, plant and evaporation parameters, snow, vegetation and WEPP UI settings. Test enabled, disabled and re-enabled runs on both paths. Validate the control and every required and optional file and pass at worker consumption. Resolve against authorized project roots, retaining approved links and legitimate `../output` references. Reject wrong-run targets and changed bindings.

Follow `make_hillslope_runs` in the prep service and `Wepp._make_watershed_run`. Have WEPP NoDb generate `p<ID>.run.toml` and `pw0.run.toml` directly from the effective settings and staged inputs. Exercise both preparation paths with no legacy controls or `tools/convert_run.py` present. Verify generated values against project intent and the selected Forest run-file specification. Run the exact files through Forest and inspect the outputs. Check years, hill IDs, water balance, climate, management, slope, soil, optional parameter files, channel geometry, structure and requested reports. Read back TOML with `tomllib`. Resolve `inputs.soil` relative to the control for `_validate_run_soil_capacity`. Check the actual selected capacity and preserve the current soil validation. Match every `outputs.pass` to exactly one correct `inputs.hillslopes_block` entry by ID.

Copy a prepared hillslope and watershed deck with all referenced inputs into a fresh project. Replay with unrelated marker files, an extra malformed `.wq`, an old selection receipt, conflicting environment settings and changed NoDb preferences. Verify the same admitted controls, effective inputs, model results and report selection as the clean copy. Test an explicitly referenced WQ file with a different permitted basename. Remove it while leaving a conventional file in place and require a named hill failure. Cover single, batch and no-prep execution.

For Rust, map effective `run_wepp_ui` directly to `water_balance` (true selects hourly, false selects daily). Avoid the legacy `Wepp._prep_wepp_ui` marker check for this decision. Test both modes on 2006 and other soils with absent and stale markers. Preserve normal soil validation and Fortran behavior. Run the prepared controls and report any native incompatibility without a mode change.

Use the following as release qualification cases. Avoid mirroring the model parser in Bootstrap. For Forest 1.2.0 read back `pw0.str`, `pw0.chn`, `chan.inp`, channel management and `pw0.cli`. Require an unimpounded network, stable fallow channel management, parabolic MC4 (`ishape=2`, `ipeak=4`), normalized 600 seconds, zero constant channel inflow, `ichout` 1 or 3 and non-breakpoint channel forcing. Exercise a saved 300-second override without coercion. Require IDs 1 through N exactly once, matching `H<ID>.hbp` headers, calendars and compatible event layouts. Reject mixed daily and hourly histories.

Verify that `WeppWq.materialize` and `wepppy/nodb/mods/weppwq/palouse.py` explicitly request the six daily hillslope fluxes with both detail flags false for Rust. Read back staged manifests, compare daily keys and preserve saved manual inputs. Generate the optional `[inputs]` entry `wq = "p<ID>.wq"` (proposed spelling) from effective WQ selection. Test manual and management-driven inputs, a stale unselected file, path handling and a requested file that is missing. Verify the selected release supports the field before use. Isolate `WEPP_WQ_CONFIG`, `WEPP_WQ_BUDGET_FILE`, `WEPP_WQ_CARBON_FILE`, `WEPP_WQ_SURFACE_FILE` and `WEPP_WQ_LAYER_FILE` in the Rust child environment for all runs. Test each. Leave Fortran execution alone.

Verify that Rust reports preserve unavailable legacy phosphorus values without converting nulls to zero. Test a stale `phosphorus.txt`, saved settings, a WQ-enabled hill and a switch back to Fortran. Surface an explicit unsupported request before execution. Preserve saved settings and verify unrelated reports remain accessible.

In the run service and runner, use argument vectors matching the interfaces below. Preserve process supervision, cancellation, logging, resource bounds and failure reporting. Use the two-hill control to verify the chosen runner. Dispatch the entire selected set to `wepp_rs_runner` before the existing Fortran per-hill executor loop. Give Forest sole ownership of the combined native tables. Any parallel hillslope work belongs inside Forest. Check final counts and the full failure list in direct and queued execution. Verify numeric ID ordering, schema metadata, pass identity, bounded memory and cleanup after a failed hill. Measure batch memory and elapsed time on representative projects. Keep canonical paths stable across attempts and retain diagnostics per R11. Verify pass inventory and dates before routing. Prove a failed or repeated run cannot publish mixed generations. Validate isolated CLI versus prepared inputs before enabling discovery.

Consume progress during execution and publish concise updates through existing status and logging paths. Test a healthy batch longer than the old per-hill limit, a stuck hill alongside advancing peers, unchanged or out-of-order messages, slow consolidation and interruption. Retain the last completed work on failure. Avoid inherited Fortran timeouts and automatic retries based on elapsed time. Check cancellation and the enclosing job deadline independently.

### 4. Wire the result into the normal workflow

For Rust, have `HillslopeWatbalReport` and `_run_hillslope_watbal_rq` use the compact native summary. Verify the aggregation marker, attempt identity, source coverage, area and mapping before cache publication. Check changed mappings, corrupt or stale summaries and scope isolation. Compare the HTML and exported annual averages using the existing divisor and the area-weighted watershed years. Confirm the report does not aggregate the full daily table again. Preserve the Fortran reader.

Keep Rust chemistry preflight and reporting bound to the executed controls and verified outputs. Check `wepppy/wepp/interchange/hill_interchange.py`, `hill_chemistry.py` and `wepppy/wepp/reports/agriculture_fertilizer.py` for scans, constructed names or positional reads. Verify that unrelated files cannot require a chemistry writer or introduce a hill into a report. Use the new output schema for both default and detailed Rust runs.

Update `wepppy/wepp/reports/agriculture_chemistry.py` and `wepppy/weppcloud/static/js/gl-dashboard/data/water-quality.js` to read default hillslope summaries directly without shape queries. Discover available measures and reporting levels. Keep detailed rows available to queries. Verify that summaries and detail never contribute twice, and handle omitted measures without breaking unrelated views. Check schema-aware discovery in `gl_dashboard_water_quality.py`, Agriculture reports, scenario isolation in `wepppy/query_engine/core.py`, catalog refresh, generated dataset descriptions and user help. Test legacy files at the same path without offering incompatible results or modifying old files. Confirm complete-year statistics and matched scenarios. Measure row counts, query time and peak memory on small and representative watersheds through the real query engine. Measure the default and detail-enabled cases separately.

For Rust RQ runs, finish `_run_hillslopes_rq` after verifying native hillslope tables and passes with inline TotalWatSed3 disabled. Keep the prepared and no-prep dependencies in `wepppy/rq/wepp_rq_pipeline.py`. In `wepppy/rq/wepp_rq_stage_post.py` have `_build_hillslope_interchange_rq` verify native results and `_build_totalwatsed3_rq` invoke the standalone Forest command exactly once. Preserve Fortran processing. For direct runs consuming inline results, verify the matching summary and avoid recomputation in `wepppy/nodb/core/wepp_run_service.py`. Preserve documentation and catalog refreshes in either completion order.

Test with at least two available workers. Hold the standalone command before publication and prove routing starts. Reverse completion order, fail each branch separately and retry only aggregation against unchanged source data. Check artifact hashes, job statuses, return-period dependencies and final completion. Cover a failed hillslope batch, hillslope-only and watershed-only jobs. Record actual job trees and confirm that the separate command never consumes a different attempt.

In `wepppy/wepp/interchange/watershed_totalwatsed_export.py` use the admitted attempt’s mapping and network to translate Topaz channel selections to unique upstream WEPP hillslope IDs. Dispatch Rust subsets through `wepp_rs_runner`. Preserve the existing Fortran producer. Exercise `Wepp._export_partitioned_totalwatsed2_dss` and `post_dss_export_rq` with actual aggregation. Check date filtering after baseflow calculation, DSS series and units, sediment CSV and ZIP contents. Keep routed `chanout_dss_export` distinct. Extend `tests/wepp/interchange/test_watershed_totalwatsed_export.py` beyond its fake per-channel writer. Hash the full summary before and after subset processing and verify other channel results survive failures. Trace Observed, Roads, AgFields and migration consumers separately.

Qualify existing WaTAR in `wepppy/nodb/mods/ash_transport/ash.py` and `wepppy/nodb/batch_runner.py` with fresh Forest output. Test daily water and provenance binding, ash transport, AshPost and the displayed ash report. In `wepppy/rq/project_rq.py::run_ash_rq` preserve the Fortran refresh. For Rust, verify no post-ash TotalWatSed3 computation occurs, the original summary stays byte-identical and reports never present stale ash values. Native ash physics and Rust post-ash TotalWatSed3 support are deferred.

Exercise both direct `Wepp.run_watershed` and `wepppy/rq/wepp_rq.py::run_watershed_rq`. The latter calls the runner directly. In `wepppy/rq/wepp_rq_pipeline.py` watershed work can overlap hillslope postprocessing. Test both completion orders and stale jobs. Bind each reader and writer to the same admitted release and attempt, including after reload. Forest compares the interchange manifest byte for byte and uses hard links to extend a dataset. Test the actual mount, conflicting files, altered manifest formatting, partial publication, interruption and clean retry. Keep the original manifest intact while routing.

Handle direct tables in both `WeppRunService` and `wepppy/rq/wepp_rq_stage_post.py`. Trace `_build_hillslope_interchange_rq`, `_post_watershed_interchange_rq`, `_build_totalwatsed3_rq` and `_run_hillslope_watbal_rq`. Bypass obsolete text waits and conversions only for validated direct output. Include `_post_run_cleanup_out_rq` with stale `*.out` and `tc_out.txt`. Defer Rust SWAT recall. Reject explicit incompatible requests before mutation or enqueue. Test both deletion settings with HBP alone and stale `H<ID>.pass.dat` present. Ensure Fortran recall still works and unrelated Rust projects can run.

Apply R10 in `wepppy/query_engine/activate.py` and `context.py`, including callers passing `run_interchange=True`. Test ordinary and forced activation, MCP and WEPPcloudR Deval with and without a catalog. Verify no converter runs and the interchange file inventory and hashes stay unchanged. Include an absent interchange directory on a text-only run, stale text alongside native tables, missing or malformed manifests, incompatible majors and missing required tables. Require actionable errors for affected reports while unrelated datasets stay usable.

Remove manifest-triggered deletion from the hillslope and watershed aggregate writers. Keep compatibility checks in `wepppy/wepp/interchange/versioning.py`. Test fresh Fortran conversion with both `delete_after_interchange` settings and protect passes until routing completes. Exercise explicit migration through `wepppy/tools/migrations/` and `wepppy/rq/interchange_rq.py`. Confirm a known legacy run with complete sources converts successfully. Verify forced migration, missing inputs, uncertain provenance, native results and interrupted conversion cannot destroy prior results. Test partial retries and preserve the existing queue graph where possible.

Distinguish rendering and preserving saved state from permission to execute. `wepppy/nodb/wepp_binary_policy.py` permits unchanged or omitted choices and ordinary single-OFE projects can bypass the governed list. Validate effective compatibility before mutation and again before `run_wepp_rq` calls `Wepp.clean`, which resets input and result directories. Test both ordinary and flattened projects. A sidecar-only change must reach the Builder registry snapshot and live schema revision independently. Check `wepppy/nodb/config_builder/registry.py`, `wepppy/nodb/locales/capability_graph.py` and `wepppy/microservices/rq_engine/schema_defaults_runtime.py`. Preserve previously stored graphs.

Exercise Builder, existing project, schema freshness, admission before mutation, lock and reload, normal runs and checked-out no-prep runs. Verify selection, real page recovery, access checks and error messages before making the qualified pair discoverable. Check the WEPP-Forest Change Log linked from `wepppy/weppcloud/templates/controls/wepp_pure_advanced_options/wepp_bin.htm` for release continuity. Update affected user, operator and developer documentation and the NoDb playbook.

### 5. Verify and review

Run the commands below and retain a real project replay under production-equivalent worker identity, groups, mounts, umask, configuration and orchestration. Trace one successful run and a failure followed by retry. Complete both dated review artifacts with independent reviewers. Resolve medium and high findings. Record implementation, wiring, local validation, environment validation and deployment separately.

## Concrete steps

Use the [native candidate evidence](../../artifacts/forest-release-plan.md#candidate-evidence) first. The following commands cover the subsequent WEPPpy integration.

Run from a task worktree whose source is consumed by the test runtime. Begin with the [scratch probe](../../artifacts/readiness.md#repeat-the-local-probes). Add focused coverage beside the named tests and exercise the new test files explicitly.

    wctl run-pytest tests/wepp_runner/test_binary_capabilities.py tests/nodb/test_wepp_binary_policy.py tests/nodb/test_wepp_prep_service.py tests/nodb/test_wepp_run_service.py tests/nodb/test_wepp_has_run_interchange.py --maxfail=1
    wctl run-pytest tests/weppcloud/bootstrap/test_pre_receive.py tests/rq/test_watershed_timeout.py tests/rq/test_wepp_rq_pipeline.py tests/rq/test_wepp_rq_stage_post.py --maxfail=1
    wctl run-pytest tests/wepp_runner tests/wepp/interchange tests/rq --maxfail=1
    wctl run-pytest tests --maxfail=1

Expect the new regressions to demonstrate the failure before correction and pass with the selected pair. Include the actual rendered page test for affected controls. Run frontend lint and tests if changed. If job edges change, update `wepppy/rq/job-dependencies-catalog.md`, run `wctl check-rq-graph` and check a live job tree.

## Interfaces and dependencies

Run `wepp_rs_runner` with the child working directory set to `wepp/runs`. Supply explicit admitted control basenames as separate arguments in numeric ID order. The example shows a two-hill run and the subsequent routing stage.

    <hill-role> hillslopes ../output p1.run.toml p2.run.toml
    <watershed-role> watershed pw0.run.toml ../output

These commands show the 1.2.0 baseline. The enhanced release must expose a way to select inline aggregation and a standalone `totalwatsed3` command. Document the final CLI syntax from the released pair. For RQ, keep inline aggregation off and launch the standalone command from its own task. For the enhanced batch pass the allocated worker count via `--threads N` once the verified release supports it. Test the largest supported argument list on the actual worker. Reproduce the failed second hill and verify the watershed job does not consume an old or incomplete pass set. Qualify any revised batch interface against the exact new release. Use the qualified paired binaries and existing `Wepp.run_hillslopes` and `Wepp.run_watershed` entry points. Keep selection durable via `wepp_bin`. Keep Rust routing and TotalWatSed3 in Forest.

## Validation and acceptance

Capture the request, reloaded state, prepared `wepp/runs` files, process arguments and fresh `wepp/output` artifacts. Compare the same inputs against direct execution using declared units and pre-agreed tolerances. Check calendar years against actual climate dates, ordered identifiers, runoff volume, sediment mass and outlet totals. The reference fixture produced 365 pass rows and day-one outlet sediment of about 6263.243 kg. For 1.2.0 require `H.peak.parquet` with one row per hill and physical day. Preserve null estimates for ineligible cases and distinguish eligible dry days with zero rate and null start. Compare five-minute and existing peaks separately. Add Forest `tests/parquet.rs::leap_year_storm_routes_into_the_same_interchange` as a second control. Verify February 29, October water-year rollover, date keys per hill and consistent pass volumes and sediment after routing. Inspect the catalog, TotalWatSed3, water balance and displayed watershed loss. Include a legacy control, stale artifacts, mismatched metadata, missing pass, failed model, unavailable optional output and unsupported input. Success requires verified reports and no false completion.

Run equivalent R11 cases on Fortran and Rust with the existing directory layout. Compare ordinary and no-prep retries, direct and queued execution, hill and watershed errors, access to historical projects and report readiness for the requested stages. Inspect failures in place before `Wepp.clean()` or a direct retry. Repeat a deterministic failure with unchanged inputs and check current diagnostics. Clear a transient failure on retry and verify fresh results without requiring the old diagnostics to survive. Verify repeated failures create no duplicate project trees. Check that a retry changes only the intended files and that incomplete data never appears current.

Induce a failure after loss appears but before derived reporting finishes. `Wepp.has_run` currently accepts an existing loss path when unlocked. Reopen the real page and report to verify the failure is visible and no partial result appears current. Use the normal project browser and downloads under service identities. Before retry, exercise `archive_rq` and `restore_archive_rq` on a disposable failed project and compare member paths and restored bytes for every inventoried artifact. Retry with changed inputs, verify fresh results and repeat the archive test on the successful state. Require this evidence in both reviews.

## Idempotence and recovery

Use disposable project copies. Preserve existing selections, prepared decks and historical results. Retry with a new clean attempt after any partial output. Reject mismatched passes and honor no-prep restrictions. Withhold new selection on failed qualification. Restore the previous matched release and extension through the existing release process if later authorized. Never rewrite saved project choices during rollback.

## Artifacts and notes

Store compact commands, hashes, comparisons and outstanding risks under `artifacts/`. Link them in the tracker. The initial [readiness record](../../artifacts/readiness.md) includes both success and failure controls.

Revision 2026-12-18 00:49 UTC — Initial plan reflects the scoped handoff and two independently reproduced native compatibility failures.

Revision 2026-12-18 01:14 UTC — Incorporated independent scaffold reviews to cover actual launch, publication, recovery and user-facing acceptance boundaries.

Revision 2026-12-18 01:20 UTC — Recorded the approved initial release and Rust provenance rules. Qualification remains pending.

Revision 2026-12-18 01:23 UTC — Included Bootstrap in initial scope and separated generic control protection from Forest schema validation.

Revision 2026-12-18 01:25 UTC — Recorded R3 approval and separated control size from runtime allowance.

Revision 2026-12-18 01:28 UTC — Recorded release continuity separately from the open selection policy.

Revision 2026-12-18 01:31 UTC — Recorded the approved selection policy and advanced the discussion to R5.

Revision 2026-12-18 01:33 UTC — Clarified R5 input ownership and how to validate generated controls independently of the development converter.

Revision 2026-12-18 01:35 UTC — Recorded the R5 water balance decision and regression cases.

Revision 2026-12-18 01:38 UTC — Captured the proposed runner and isolated execution experiment ahead of the WQ decision.

Revision 2026-12-18 01:40 UTC — Selected one Forest batch invocation and preserved canonical project paths.

Revision 2026-12-18 01:45 UTC — Assigned parallel simulation and TotalWatSed3 production to Forest and identified later aggregation consumers.

Revision 2026-12-18 04:23 UTC — Separated current WaTAR compatibility from the deferred native model.

Revision 2026-12-18 04:30 UTC — Added R6 run file selection and R7 full batch failure reporting with baseline controls.

Revision 2026-12-18 04:34 UTC — Recorded run file authority and copied deck controls from preparation through reporting.

Revision 2026-12-18 04:35 UTC — Deferred legacy phosphorus and retained checks for unsupported requests and report accuracy.

Revision 2026-12-18 04:40 UTC — Set the WQ publication grain, recorded fixture comparisons and removed Fortran compatibility work for that dataset.

Revision 2026-12-18 04:45 UTC — Made WQ outputs configurable and preserved every emitted measure and requested reporting level in one Parquet file.

Revision 2026-12-18 04:48 UTC — Explicitly request daily hillslope output in WeppWq NoDb. Record 1.2.0 as the qualified WQ replacement and coordinate removal of all six beta pairs.

Revision 2026-12-18 04:53 UTC — Made the post-merge Forest release the first dependency. Separated native verification from WEPPpy integration and assigned the remaining review cases.

Revision 2026-12-18 04:57 UTC — Replace the per-hill timeout proposal with observable progress. Defer Rust post-ash TotalWatSed3 and SWAT recall.

Revision 2026-12-18 05:03 UTC — Approved two Forest TotalWatSed3 interfaces with independent watershed and aggregation scheduling in RQ.

Revision 2026-12-18 05:06 UTC — Added channel subsets to standalone TotalWatSed3 and recorded the current destination collision risk.

Revision 2026-12-18 05:09 UTC — Added the Forest water-year summary and the WEPPpy report and cache checks.

Revision 2026-12-18 05:15 UTC — Recorded Forest schema ownership, measured metadata coverage and the separate wepppyo3 reader fix.

Revision 2026-12-18 05:20 UTC — Added regeneration history and the pending R10 proposal covering both engines.

Revision 2026-12-18 05:23 UTC — Recorded R10 approval and separated catalog discovery, Fortran production and explicit migration checks.

Revision 2026-12-18 05:25 UTC — Aligned R11 across engines around a single working set and in-place failure inspection.

Revision 2026-12-18 05:28 UTC — Recorded approval of normal rerun replacement and the R12 peak comparison.

Revision 2026-12-18 05:32 UTC — Traced hourly peak, interval volumes and effective duration through routing. R12 remains open.

Revision 2026-12-18 05:35 UTC — Added Forest hydrograph delivery to R12 and recorded the scheduled storm comparison.

Revision 2026-12-18 05:37 UTC — Recorded R12 approval and required Forest timing evidence before integration.

Revision 2026-12-19 UTC — Execute the operator's 1.2.1 brief. Use the [checkpoint](../../artifacts/20261217_contract_decision.md#december-19-implementation-checkpoint) and [released interface](../../../../schemas/forest-native-contract.md) in place of the historical Forest prerequisite, inputs.wq proposal and 1.2.0 command examples. Retain earlier measurements.

Revision 2026-12-19 03:38 UTC — Recorded the staging, review mitigations, raster decision, reproducible queue probes and remaining application gates.
