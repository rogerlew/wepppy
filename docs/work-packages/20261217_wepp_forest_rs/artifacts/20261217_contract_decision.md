# WEPP-Forest Rust contract decisions

Starting WEPPpy revision `8910a13ead44542f74a026252c864c05d3c67123`. This record collects operator decisions for milestone 1. Canonical amendments, independent contract reviews and the standalone checkpoint remain pending. No production change or deployment has been approved through this record.

## Release sequence

**Operator direction on 2026-12-18 at 04:50 UTC.** Continue planning in WEPPpy. Wait for the pending Forest worktree to merge into `main` before starting implementation. Confirm the merged source, then complete the [Forest release plan](forest-release-plan.md) first. WEPPpy integration and the WQ binary replacement follow the enhanced release. The public 1.2.0 build is the qualified model baseline. Keep the new release ID open until Forest assigns it.

## R1 — Rust binary provenance and vendoring

**Operator approved the design and initial target on 2026-12-18 at 01:20 UTC.** Use the official Linux x86-64 WEPP-Forest Rust 1.2.0 release (`wepp_forest_rs_261218` and `wepp_forest_rs_261218_hill`) as the baseline. For integration, vendor the enhanced pair with its own names and `.json` sidecars under `wepp_runner/bin`. See [release identities](readiness.md#identities) for the exact source, archive and executable digests.

This is an extension to the Fortran-only provenance rule. The released Rust roles have identical bytes and different duties. Verify the official release identity and each executable hash, then validate the paired names, distinct roles, source repository, branch, commit, release tag, package version and capabilities. Use verified metadata to determine the release implementation and control format. A missing library or filename alone cannot establish Rust identity.

Retain the ELF interpreter, RPATH/RUNPATH and system-library protections in both `tools/check_wepp_binary_provenance.sh` and `wepp_runner/wepp_runner.py`. Apply the existing `libgfortran` requirement to Fortran only. Both current checks reject the verified Rust pair because it does not link that runtime. A blanket bypass would remove protections for unrelated binaries. Preserve unrelated historical releases, positional controls, saved selections and defaults. The WQ replacement below is the specific exception.

Add the Rust qualification procedure to [binary lifecycle](../../../binary-lifecycle.md) and reconcile [runner guidance](../../../../wepp_runner/AGENTS.md) and [executable selection](../../../schemas/wepp-executable-selection-contract.md) at the contract checkpoint. Test both real roles at vendoring and launch, mismatched roles, tampered hashes, conflicting declarations, untrusted dependencies and legacy Fortran behavior. Keep the candidate outside shared discovery until the supported workflow qualifies.

### WQ binary replacement

**Operator direction on 2026-12-18 at 04:48 UTC.** WEPP-Forest Rust 1.2.0 (`wepp_forest_rs_261218`) is the qualified replacement for the vendored Fortran WEPP-WQ betas. Remove all [six WQ beta pairs](readiness.md#vendored-wq-inventory) from `wepp_runner/bin` with their paired metadata in the WEPPpy integration change. Keep `wepp_261207` and `wepp_261210` because they are separately selectable, chemistry-disabled releases. Preserve `wepp`, `latest`, source notices and release history.

Coordinate both Palouse presets and the beta-6-only preparation guard with this replacement. Use verified capabilities for WQ admission and the qualified Rust release for new Palouse selections. Keep stored beta IDs visible as unavailable with a correction path. Do not silently change saved projects, use a hydrology alias for WQ or discard historical results.

Model qualification is settled. The [integration probe](readiness.md#vendored-wq-inventory) found that discovery alone leaves the 1.2.0 pair unavailable to the current WQ runner. Resolve the TOML manifest, native batch and WQ output gaps under R6 and R7. Identify and test any revised build separately from the published 1.2.0 digest. Verify replacement and removal together so the Palouse presets can still prepare and execute.

## R2 — Bootstrap controls and file access

**Operator approved initial Bootstrap support and requested generic validation on 2026-12-18 at 01:23 UTC.** Keep generated `.run.toml` controls read-only under the same Bootstrap Git policy as `.run`. Preserve supported edits to climate, soil, management and slope files. Full and watershed-only no-prep jobs consume the checked-out inputs without regenerating them or switching commits.

Use the same control identity and project path checks across model versions. Compare protected controls with the trusted baseline in the actual hook. Verify the worker consumes the admitted controls. Apply a shared path check to file references, including optional inputs and passes, using the model's path base and the project's authorized roots. Preserve legitimate `../output/H1.hbp` and approved links. Reject changed bindings or references outside those roots. Use the producer's knowledge of file references when writing controls. Avoid guessing paths from arbitrary strings or duplicating a list of TOML fields in the Bootstrap hook.

Forest owns TOML keys, types and model parameter rules. WEPPpy reads only what it needs for orchestration, compatibility and safe file access. Adding an ordinary Forest setting should require no Bootstrap validator change. New file locations or changes to the workload interface still require review. This division limits maintenance drift while preserving the existing project boundary.

Reconcile the [Bootstrap Git contract](../../../schemas/bootstrap-git-input-contract.md), [Bootstrap specification](../../../weppcloud-bootstrap-spec.md) and [run input contract](../../../schemas/wepp-run-input-contract.md). Test the real hook and both no-prep paths with an unchanged generated control containing a new non-path option, an edited supported input, a changed control, valid relative and linked inputs, and an out-of-scope target. Check byte preservation through execution. R3 covers workload sizing separately.

## R3 — No-prep watershed timeout

**Operator approved the design on 2026-12-18 at 01:25 UTC.** Preserve the [WRT-01 timeout policy](../../../schemas/wepp-run-input-contract.md#continuous-watershed-runtime-budget-wrt-01) for Rust. The operator expects faster execution, so the existing allowance is a conservative starting point. Reassess only with representative runtime measurements. This decision makes no performance claim.

For full and watershed-only continuous no-prep jobs, use the control format selected by the verified executable pair. Read `years` and count `inputs.hillslopes_block` entries in the checked-out `wepp/runs/pw0.run.toml`. Validate positive integral years and a nonempty inventory with unique IDs 1 through N. Keep validation focused on workload inputs. Reject missing or invalid workload data and files over the limit before any child enqueue. Never substitute another deck or current controller values. Keep the checked-out files unchanged. Preparation paths still use controllers.

Read at most 8 MiB plus one overflow detection byte for TOML. Accept exactly 8 MiB. Keep the existing positional `pw0.run` limit of 2 MiB. The [50,000-block sizing exercise](../tracker.md#verification-log) reached 4.23 MiB with CRLF, exceeding the positional limit. Record this format-specific extension to [ADR-0165](../../../adrs/ADR-0165-prepared-watershed-reader-capacity.md) at the contract checkpoint.

Retain 0.05 seconds per hillslope-year through 1,908 hillslopes and 0.08 above that threshold across the full workload. Round up to whole hours, preserve the 12-hour floor and any larger supplied pipeline timeout. Preserve alarm range checks, job metadata and dependency edges. Verify both size boundaries, conflicting control formats, malformed workloads, threshold cases, serialized child budgets and input byte equality.

## R4 — WEPP-Forest release continuity and selection

**Operator clarified the release lineage on 2026-12-18 at 01:28 UTC.** The Rust series continues WEPP-Forest. Treat Fortran and Rust as implementations in the same model history. Preserve the exact release ID for reproducibility. Use the implementation distinction where it affects provenance, controls and output handling. The existing WEPP Exec selector already links to the WEPP-Forest Change Log. Include the Rust series in that history when updating user documentation.

**Operator approved unified selection and metadata-driven compatibility on 2026-12-18 at 01:31 UTC.** Offer compatible releases through the existing WEPP Exec selector and Config Builder. Persist the exact installed ID through the existing `Wepp.wepp_bin` lock and reload path. Existing projects can select a compatible release without recreating their configuration. Preserve defaults outside the [WQ replacement](#wq-binary-replacement), saved choices, historical graphs and existing alias rules. No separate Rust switch or project type is needed.

Use verified paired declarations for workflow compatibility and dispatch across selection, schema, submission and execution. Avoid release-name lists and duplicate model validation. Forest validates scientific inputs and solver constraints. A new release with unchanged interfaces should be selectable through its capabilities. A capability does not by itself qualify a new execution or output interface.

Keep a project with an unavailable or incompatible saved choice loadable and offer correction. Validate the effective release even for omitted or unchanged selections before mutation and again before destructive preparation. Never silently substitute another release.

Reconcile [executable selection](../../../schemas/wepp-executable-selection-contract.md), [run-page version selection](../../../ui-docs/contracts/wepp-exec-version-selection-contract.md) and [project-owned configuration](../../../schemas/project-owned-config-contract.md). Test ordinary and Builder projects, persisted selection, the real rendered page, incompatible submissions and capability-only changes to both Builder and live schema revisions.

## R5 — WEPP NoDb input production

**Operator clarified input ownership on 2026-12-18 at 01:33 UTC.** WEPP NoDb is the primary producer of WEPP-Forest project inputs. Its preparation workflow generates physical inputs and writes the selected release’s controls directly from effective project settings and the files staged for that run. Both synchronous and RQ preparation must honor this ownership. Bootstrap no-prep continues to consume the checked-out inputs unchanged under R2.

For TOML releases, generate `p<ID>.run.toml` and `pw0.run.toml` without first generating or parsing positional controls. Forest’s `tools/convert_run.py` is a development utility only. It supplies neither the production workflow nor the expected answers for acceptance tests. This keeps project intent and optional input selection under one producer even when the development tool changes.

Validate by comparing project settings with the actual files under `wepp/runs`, checking their meaning against the selected Forest run-file specification and executing those exact inputs with the qualified pair. Verify fresh results and reports. Retain the standalone Forest fixture as an independent model smoke test.

### Run file authority

**Operator clarification on 2026-12-18 at 04:34 UTC.** For Rust, the hillslope and watershed TOML controls are authoritative for model input selection. NoDb uses project settings to prepare the deck. Once written, the controls and their explicit references determine the inputs for execution, replay and reports. Copying a deck with its referenced files must preserve those choices even when unrelated files differ between directories.

Remove input discovery by sidecar existence from the Rust workflow. Use the schema defaults for omitted optional settings. Never infer an input from a conventional filename, a directory scan, an inherited environment variable, a prior selection receipt or current NoDb settings at execution time. Validate declared references under R2 and surface missing or invalid inputs without substitution. This applies to both stages, including individual and batch hillslopes and Bootstrap no-prep. Keep output verification and executable provenance checks intact.

### Water balance and soil compatibility

**Operator decision on 2026-12-18 at 01:35 UTC.** WEPP-Forest determines whether the selected soil format supports hourly water balance. For Rust preparation, write `water_balance = "hourly"` when the effective `run_wepp_ui` choice is true and `"daily"` when false. Apply this mapping to 2006-format soils too. The legacy `wepp_ui.txt` marker and its soil-version check must have no effect on TOML. Keep the Fortran preparation path unchanged.

The model owns compatibility because support can change between releases. Preserve existing soil validation and capacity checks. Surface any model rejection with its diagnostic. Never silently switch to daily mode or retry with another release. Under R2 the checked-out TOML remains authoritative for no-prep execution.

Test both settings with 2006 and other supported soil formats through synchronous and RQ preparation. Read back the controls with the marker absent and stale, run the actual release and verify either fresh outputs for the requested mode or a visible model rejection. Retain a Fortran regression. Include this rule in the [run input contract](../../../schemas/wepp-run-input-contract.md) at the checkpoint.

## R6 — Water quality in hillslope run files

**Operator direction on 2026-12-18 at 04:30 UTC.** Each Rust hillslope run file specifies its own optional `.wq` input. WEPP NoDb stages the selected file alongside `p<ID>.run.toml` in `wepp/runs/`. The proposed Forest spelling for hillslope 12 is

```toml
[inputs]
wq = "p12.wq"
```

Resolve the path relative to the run file under the existing input path rules. Omission disables WQ on that hill even if a stale file exists. A missing or invalid referenced file is a hill failure. Use the same control for individual and batch execution so a batch can mix hills with different chemistry and hills without it. Remove `WEPP_WQ_CONFIG` as a Rust input selector. Do not use a separate batch mapping. [Existing WEPPpy chemistry processing](readiness.md#water-quality-selection-and-copied-decks) includes file discovery and positional control assumptions. For Rust, preflight and reporting must follow the declared selections for the completed attempt. A receipt can record what ran but cannot select inputs. Leave positional Fortran execution unchanged. The new WQ output contract applies to Rust alone.

[Forest 1.2.0 rejects the proposed field](readiness.md#run-file-chemistry-and-batch-failures). Require a capable release before accepting WQ runs. The referenced manifest controls [WQ output selection](#wq-output-selection).

### WQ output selection

**Operator direction on 2026-12-18 at 04:45 UTC.** The referenced `.wq` file selects measures and whether to emit OFE and soil layer detail. Reduce the NoDb default to the six nutrient fluxes below, with OFE and layer detail off. Keep a single source for output choices so a copied deck reproduces both the simulation and requested outputs.

**Operator clarification on 2026-12-18 at 04:47 UTC.** WeppWq NoDb explicitly requests daily hillslope output with OFE and soil layer detail disabled. Apply that selection when preparing both management-driven and manually supplied WQ inputs. Keep the original saved chemistry intact. Once a deck is prepared, Forest follows its referenced manifest. Existing no-prep decks remain authoritative under R2.

The proposed NoDb-generated `.wq` section is

```toml
[outputs]
measures = ["runoff_n", "sediment_n", "vertical_n", "runoff_p", "sediment_p", "vertical_p"]
ofes = false
soil_layers = false
```

For separately authored decks, honor the manifest’s explicit output selections. Forest validates requested measures and flags. The flags control output only. `ofes` requests daily results by OFE. `soil_layers` requests soil layer rows with their parent OFE IDs. Preserve the actual reporting level of each value. Surface and profile-bottom losses must never be repeated across layers. Define the applicable layer boundaries for each requested flux. [Forest 1.2.0 requires a manifest parser change](readiness.md#wq-output-selection-probe).

### Deferred legacy phosphorus

**Operator decision on 2026-12-18 at 04:35 UTC.** Defer implementing legacy phosphorus in WEPP-Forest Rust. Keep explicit `.wq` chemistry in scope and preserve Fortran phosphorus support and saved settings.

Forest 1.2.0 leaves outlet pollutant masses and annual phosphorus discharge null. Keep these values unavailable in Rust reports. A saved configuration, stale `phosphorus.txt` or WQ selection cannot establish that phosphorus was modeled. Verify that an explicit request for unsupported legacy phosphorus is surfaced before execution and that unrelated runs and reports remain available.

### Daily hillslope chemistry

**Operator decision at 04:40 UTC, clarified at 04:45 UTC on 2026-12-18.** Forest aggregates to one row per WQ-enabled hillslope and physical day by default. This reduces query load even for small watersheds. The `.wq` file controls the output detail. `H.wq.daily.parquet` consolidates **all measures and rows actually emitted** by the current WQ runs, including requested OFE and soil layer detail in that same file. The six defaults are a producer choice. The writer must never filter to a fixed list, discard requested detail or force every output through a second hillslope reduction.

Use `(wepp_id, date)` for daily hillslope rows. Preserve `ofe_id` for OFE rows and both `ofe_id` and `soil_layer` for layer rows. Distinguish reporting levels unambiguously when combined. For mixed selections, propose the union of emitted measures with nulls where a hill or level did not request a measure. Preserve real zeros. Check each hill’s outputs against its manifest before publication. A missing requested result must be reported. Keep summaries and their contributing detail out of the same sum.

Target `wepp/output/interchange/H.wq.daily.parquet` with an explicit schema version and identifiable reporting levels. Include modeled hillslope area in hectares and units for each measure. Do not backport this output to Fortran, migrate its few historical WQ runs or maintain a second reader for the old layout. Leave existing artifacts untouched. Check the schema before offering WQ results so a legacy file at the same path cannot be mistaken for an aggregate.

Use the six [ADR-0163](../../../adrs/ADR-0163-annual-hillslope-nutrient-flux.md) fluxes for the default hillslope summary. For nitrogen and phosphorus, report runoff, sediment and loss below the soil profile in kg N/ha or kg P/ha for each day. These WQ phosphorus measures are separate from deferred legacy phosphorus. Use one surface or bottom contribution per OFE for each pathway. Combine both sediment P components. Weight per-hectare values by modeled OFE area and divide by total modeled area. Preserve valid zeros and missing values. Require complete coverage for the affected measure.

Verify the Rust species, units, internal transfers and boundary definitions before adopting field names. Forest distinguishes `bottom` from `vertical`, which includes internal movement. Avoid double counting transfers between OFEs. Preserve the distinction between area-weighted hillslope processes and outlet delivery. Preserve other explicitly emitted measures with their native meanings and units. A request for additional fields does not imply an aggregation formula for stocks, concentrations or stresses.

The [readiness comparison](readiness.md#daily-hillslope-aggregation-probe) checks the time and area calculations on retained examples. Update query, dashboard and Agriculture readers together. Keep annual and scenario summaries consistent and measure actual query performance before acceptance.

## R7 — Batch execution and project directories

**Operator direction on 2026-12-18 at 01:40 UTC.** Keep the existing project layout. Use a dedicated `wepp_rs_runner` to invoke Forest’s `hillslopes` batch command once for the selected set, including a single hillslope. Forest owns combined output. Revise its batch interface as needed to support the runner. This decision concerns continuous hillslope execution, independent of WEPPcloud batch projects and single-storm batches.

| Path | Responsibility |
| --- | --- |
| `wepp/runs/` | WEPP NoDb prepares physical inputs, `p<ID>.run.toml` controls and `pw0.run.toml`. |
| `wepp/output/H<ID>.hbp` | Forest writes requested routing passes. The watershed control references them as `../output/H<ID>.hbp`. |
| `wepp/output/interchange/` | Forest publishes one set of hillslope tables. The watershed stage adds its tables. WEPPpy verifies the generation and produces derived reports. |

The [two-hill experiment](readiness.md#r7-runner-experiment) showed that separate invocations collide in a shared destination. Per-hill directories would require extra consolidation and diverge from established project paths. Keep one native writer and preserve the existing NoDb and RQ stage boundaries. Start watershed execution only after the complete requested pass set is verified.

Use 1.2.0 as the baseline. Its hillslope loop is sequential. Qualify any new Forest behavior against a separately identified build and paired metadata. See the [progress requirements](#batch-supervision-and-later-aggregation). Test large control lists in the worker environment, cancellation, a failing second hill, retained diagnostics and rerun freshness. Prevent partial or stale output from reaching routing or reports.

### Attempt every hillslope and report all failures

**Operator direction on 2026-12-18 at 04:30 UTC.** Attempt every selected hill. Collect failures during run file parsing, input validation and simulation. Continue scheduling independent hills after each failure, including with one thread. This lets users fix all offending inputs in one pass. Keep incremental progress and report every failure through `wepp_rs_runner` to the caller and job log. Include the hill ID when known, control path, failed stage and cause. Use the control path to identify unreadable files. Give final attempted, succeeded and failed counts and order the failure list deterministically.

After all hills finish, return a nonzero status if any failed. Retain diagnostics and keep incomplete results out of published tables, TotalWatSed3, routing and reports. Honor cancellation, timeouts and fatal errors affecting the entire batch. Distinguish any unattempted hills from failed hills in an interrupted batch. [The baseline stops at the first failed hill](readiness.md#run-file-chemistry-and-batch-failures).

### Native parallelism and TotalWatSed3

**Operator approved the native batch enhancements and selected option B on 2026-12-18 at 01:45 UTC.** Extend Forest’s `hillslopes` command with `--threads N` using the CPU allocation passed by `wepp_rs_runner`. Forest must bound memory, process hills concurrently, report incremental progress, identify failing hillslopes and publish consolidated Parquet in deterministic numeric hill order only after success. The runner supervises the process, forwards progress and verifies the outputs.

Forest owns the Rust implementation of TotalWatSed3. Keep `wepppyo3.wepp_interchange` for Fortran WEPP interchange. The Rust calculation may fork from `wepp_interchange/src/totalwatsed.rs` and `totalwatsed_schema.rs` in wepppyo3 revision `fd01cc0c642a5c0e2703837d7708961edc458782` and evolve independently. Record the source and any deliberate differences.

### TotalWatSed3 interfaces and RQ dependencies

**Operator decision on 2026-12-18 at 05:03 UTC.** Expose one Forest calculation through both an optional inline step in `hillslopes` and a standalone `totalwatsed3` command. The earlier assumption that every batch must produce the summary before returning would delay watershed routing. Queued runs use the standalone command. Inline mode remains available to callers that want a single invocation.

| Execution | Responsibility |
| --- | --- |
| Inline | Calculate from the successfully consolidated hillslope data, include `totalwatsed3.parquet` in publication and verify it once. Skip duplicate work in subsequent processing. |
| Separate | Publish the complete HBP set and native hillslope tables first. Run `totalwatsed3` against those verified tables without repeating hydrology or requiring watershed outputs. Publish only `wepp/output/interchange/totalwatsed3.parquet`. |

Both interfaces must use the same effective baseflow settings from the admitted hillslope inputs, including the case where groundwater is disabled. Avoid rereading mutable NoDb state or depending on preparation of `pw0.run.toml`. Compare schema, units, physical dates, missing values, area weighting, runoff, sediment and groundwater accounting for identical inputs. Verify serial and parallel results.

Preserve the [existing RQ split](readiness.md#rq-dependency-check) for full and no-prep continuous runs. `_run_hillslopes_rq` must verify the complete pass set and native tables before success. A failed batch releases neither branch. With a successful batch, both branches become eligible independently, subject to available workers.

```text
_run_hillslopes_rq
  ├─ _prep_watershed_rq (prepared runs only) → run_watershed_rq
  └─ _build_hillslope_interchange_rq (verify) → _build_totalwatsed3_rq
```

Routing must not wait for the summary. Return-period analysis waits for both the watershed postprocessing and TotalWatSed3. Overall success requires all requested jobs. If aggregation fails, preserve valid routing results and diagnostics and allow a summary-only retry against unchanged inputs. If routing fails, preserve a valid summary. Neither failure can mark the whole run complete.

Use independent staging and publish disjoint files in the same interchange directory. Preserve the original manifest and source tables. A retry or cancellation must never roll back its sibling’s files. Refresh documentation and catalog entries without losing concurrent additions. Test both completion orders and hold aggregation open while confirming that routing actually starts with available workers.

The standalone command also supports [channel subsets](#channel-subsets-for-dss-export). WaTAR-specific recalculation is deferred. R9 also covers the shared catalog and water balance consumers.

### WaTAR compatibility and deferred native model

**Operator direction on 2026-12-18 at 04:23 UTC.** Fortran TotalWatSed3 stays in wepppyo3. WEPP-Forest Rust owns its own TotalWatSed3 and should support WaTAR. Keep the existing WEPPpy ash transport workflow for this integration. Defer implementing the WaTAR model itself in `wepp-forest-rs` to future work.

**Operator clarification on 2026-12-18 at 04:56 UTC.** Defer TotalWatSed3 support for WaTAR on Rust runs. Keep the original full-run summary intact when WaTAR finishes. Do not run a second aggregation or fall back to Fortran interchange. Reports must distinguish the original summary from ash products and never claim that it includes the new ash results. Preserve Fortran behavior.

Continue to qualify the existing WEPPpy WaTAR reader, source fingerprint checks, ash transport and AshPost against fresh Forest `H.wat.parquet`. Test normal and batch workflows, missing or stale ash products and unchanged full-run summary bytes after ash processing.

### Batch supervision and later aggregation

**Operator direction on 2026-12-18 at 04:55 UTC.** Forest must expose real progress while a batch runs. The older runner used elapsed time because it could not observe the simulation. Drop the proposal to reuse Fortran per-hill limits for Rust stall detection. Healthy progress may continue beyond those limits. Keep cancellation, the enclosing job deadline and the R3 watershed budget separate.

**Proposed reporting contract.** Emit bounded, machine-readable progress during control validation, simulation, consolidation and publication. Report active hill IDs and completed simulation days within long hills, then completed work such as batches written or tables finalized during consolidation. Flush updates while work is in progress. Preserve terminal outcomes for every hill and the final counts. Keep diagnostics separate. Coalesce frequent updates so the cost stays bounded on large projects.

`wepp_rs_runner` should consume updates continuously and forward a concise status through the existing job log and status channel. Track the last advance for each active hill and stage. Repeated heartbeats, log noise or other hills advancing cannot prove a particular hill advanced. A silent interval warrants diagnostics. Choose any threshold or automatic recovery policy only after measuring representative gaps. An elapsed-time cutoff or automatic replay of a progressing batch is inappropriate. Verify completion from process exit, final counts and fresh artifacts.

### Channel subsets for DSS export

**Operator decision on 2026-12-18 at 05:06 UTC.** Support partitioned DSS exports through an optional selection of WEPP hillslope IDs on the standalone Forest `totalwatsed3` command. Reuse the full-run calculation on the selected inputs. A channel subset summarizes its contributing hillslopes. The separate `chan.inp` file selects routed channel reports.

WEPPpy resolves each requested Topaz channel against the matching project network. Reuse `_channel_wepp_ids` and `upland_hillslopes` to include local and upstream hillslopes and supply sorted, unique WEPP IDs. Retain the Topaz channel ID for DSS naming. If a channel has no contributing hillslopes, follow the existing export skip behavior. Never expand an empty selection to the full watershed.

Forest treats an omitted selection as the full run. Validate explicit nonempty selections against the same completed hillslope generation. Reject unknown or incomplete inputs. Apply the selection consistently to all contributing tables before calculating areas, daily totals and baseflow. Use the complete simulation history with the original groundwater settings. WEPPpy then applies the DSS date filter.

Require a separate destination for each subset and export attempt. Protect the source tables, manifest and canonical full-run summary from replacement or aliasing, including through links. Publish each complete subset independently. Use the returned path for DSS conversion. Keep the existing direct and queued exports, channel filters, dates, units, sediment CSV and archive conventions. Preserve independent watershed and full-run aggregation scheduling. The [selection and destination probe](readiness.md#channel-subset-probe) shows why the shared output path is unsafe.

Compare nested and disjoint channels, a single hill and an outlet covering all hills. Check overlapping membership once per channel, selection order, invalid IDs and an empty set. Run subsets alongside full aggregation. Verify a failed subset or retry leaves the full summary and other channels intact. WaTAR-specific aggregation remains deferred.

## R8 — SWAT recall

**Operator decision on 2026-12-18 at 04:57 UTC.** Defer SWAT recall compatibility for Rust. Native WEPP-WQ reduces the incremental benefit of building a new HBP recall reader. The current SWAT recall reader requires ASCII `H<ID>.pass.dat`. For this integration, block the Rust and SWAT recall combination before mutation or enqueue and explain how to choose a compatible workflow. Preserve existing Fortran recall. Test Rust with HBP alone, both stale ASCII and HBP, and each `delete_after_interchange` setting. Retaining an HBP does not make it readable as ASCII.

## R9 — Native hillslope water balance

**Operator decision on 2026-12-18 at 05:09 UTC.** Forest produces a compact annual hillslope water-balance table during native hillslope consolidation. Accumulate the same physical observations used for `H.wat.parquet` while writing the daily data. Keep the daily table. This avoids a second full scan to compute the report and removes the Rust report’s dependency on the Fortran interchange reader.

Write one row per `(wepp_id, water_year)` with modeled area in m² and annual depths in mm for precipitation, percolation, surface runoff, lateral flow and transpiration plus evaporation. Include partial water years at both ends of the simulation. Use the existing [hillslope water aggregation contract](../../../schemas/hillslope-water-aggregation-contract.md) and [ADR-0099](../../../adrs/ADR-0099-mofe-physical-water-consumers.md). Weight local fluxes by represented OFE area. Use physical terminal WAT `Q` for runoff, including subthreshold flow, and convert terminal `latqcc` using the terminal and full hillslope areas. Never infer these values from PASS or `QOFE`. Preserve missing-value rules, geometry validation and the `mofe-water-v2` aggregation marker.

WEPPpy maps the native IDs to Topaz IDs, retains existing report labels and annual averaging, and produces the watershed presentation. Bind the compact table, its source generation and the mapping to the [report cache](../../../schemas/report-cache-freshness-contract.md). Keep native output separate from the mapped report cache. Verify ordinary one-to-one mappings first. Many-to-one mappings can require daily weighting before annual aggregation. Require equivalent results before enabling those scopes. Preserve Fortran reporting.

Confirm the native filename and schema with Forest. Compare the [single-OFE reference](readiness.md#water-year-summary-reference), unequal-area multiple OFEs, leap years, changed mappings, stale summaries and missing terminal data. Validate both report and export values. The new summary is independent of standalone TotalWatSed3 and watershed routing.

## R9 — Parquet schemas and catalog compatibility

**Operator decision on 2026-12-18 at 05:15 UTC.** Forest owns the schema embedded in each Parquet file. Define ordered field names and types, a description for every field and units wherever applicable in the native writer. Describe identifiers and flags without inventing physical units. Cover existing hillslope and watershed tables, selected WQ measures and detail, annual water balance and both TotalWatSed3 interfaces. Keeping the definitions with the writer lets the catalog reflect the actual output selection.

Fix the shared wepppyo3 catalog scanner so it reads these schemas directly. The [1.2.0 probe](readiness.md#embedded-schema-probe) found both incomplete field metadata and a full scan that lost every field. Completing descriptions alone cannot resolve the reader failure. Diagnose the reader error against untouched files and preserve existing Fortran catalog behavior.

For every emitted table compare the full scan and directory refresh to PyArrow readback of the same file. Require matching ordered names, types, units and descriptions. Check metadata completeness independently of reader agreement. Execute real queries on the original outputs. A path with no fields fails qualification.

## R10 — Retire automatic interchange regeneration

**Operator decision on 2026-12-18 at 05:23 UTC.** For both Rust and Fortran, catalog activation and refresh discover existing datasets only. Rebuilding a catalog may update its index. Neither catalog operations nor report access may create, replace or delete WEPP interchange tables. Keep normal Fortran conversion after model execution and explicit migration of legacy Fortran outputs. The [history and caller review](readiness.md#interchange-regeneration-history) shows that cleanup can leave Parquet as the only surviving copy for either engine.

Apply this rule to MCP forced activation, WEPPcloudR Deval, ordinary queries and direct Python callers, including the existing `run_interchange=True` path. A text-only legacy run needs explicit migration before a report that depends on those tables can run.

Retire manifest-triggered directory deletion in both aggregate writers. Preserve validation and prevent mixing incompatible results. Leave existing files intact when the producer, version or source coverage is uncertain. Explain which affected reports require migration, restoration or a fresh run. Keep unrelated datasets available. Require verified Fortran inputs before explicit migration and preserve prior outputs through any failed conversion.

## R11 — Shared run and failure behavior

**Operator direction on 2026-12-18 at 05:25 UTC.** Keep the Fortran and Rust contracts substantially similar. Use the same project layout, NoDb and RQ status conventions, report readiness rules and retry workflow. Keep one working set for both engines. Do not copy or accumulate per-attempt trees. Duplicating decks, passes and Parquet on each attempt would add substantial file churn and storage costs.

Keep controls, inputs and diagnostics in `wepp/runs/`, model results and passes in `wepp/output/` and report tables in `wepp/output/interchange/`. Preserve the existing project browser, downloads and archive behavior. Let the runners handle format and execution differences such as positional versus TOML controls, per-hill versus batch execution, and converted versus native Parquet. Expose the failing stage, hill when applicable and cause through the usual logs and job status. Preserve R7 batch failure reporting.

**Operator approved the retry boundary on 2026-12-18 at 05:28 UTC.** Leave failed work in place for inspection, download and normal project archive. Keep existing logging. An authorized rerun may replace the working files it normally owns, including earlier failure diagnostics. With unchanged inputs and conditions, deterministic failures should reproduce and leave current evidence. A transient failure may clear on retry, and its earlier files may be lost. The operator accepts this tradeoff to avoid automatic snapshots and accumulated copies.

A no-prep rerun must preserve its prepared inputs. Retrying one downstream stage must preserve the other stage’s results. Catalog and report access never trigger cleanup.

At the contract checkpoint document the exact files affected by normal cleanup, including `wepp/runs/p<ID>.err` and `wepp/runs/pw0.err`, the approved rationale and what existing logs and job status actually retain under the [artifact observability standard](../../../standards/artifact-observability-standard.md#required-design-and-review-gate). No additional deletion is authorized.

For a new run, verify the outputs required by the requested stages against that run before marking it complete. A loss file alone can survive a later failure. Allow independent stages to use verified prerequisites as soon as available. Preserve access to historical runs without requiring new records retroactively. Test both engines before changing shared Fortran behavior.

## R12 — Route resolved hillslope runoff

**Operator approval on 2026-12-18 at 05:37 UTC.** Qualify resolved hillslope runoff in Forest before the WEPPpy integration release. Forest must carry the hillslope outlet hydrograph through the binary pass into watershed routing, including ordinary non-breakpoint CLIGEN. The [1.2.0 example](readiness.md#what-the-watershed-receives) splits each wet hour equally while the [scheduled rain control](readiness.md#timed-storm-control) preserves timing. Qualify both paths after the pending merge.

Use actual outlet departures wherever the model resolves them. For ordinary CLIGEN, determine how to resolve within-hour outflow from the modeled storm and hillslope processes. Label any reconstructed timing and document where inputs support hourly resolution only. Preserve return flow, water in storage across midnight and sediment delivery by class. Avoid routing a resolved wave twice. Keep this calculation in Forest. WEPPpy consumes the resulting pass and tables without reshaping the hydrograph.

A rolling five-minute maximum cannot specify a sequence of arrivals. Preserve the distinction between the five-minute direct runoff estimate, the clock-hour pass peak and the routed watershed peak. Check the peak and duration contract, including channel transmission losses. Keep the 1.2.0 output as a comparison baseline. Any changed physical results need explanation and qualification.

**Open design choice.** Evaluate the existing HBP 2.2 and 600-second MC4 path first. It can preserve the volume delivered in each ten-minute interval. It cannot distinguish two pulses within that same interval. Assess whether finer resolution is needed with short and shifted storms before selecting a new time step or pass format. See the [Forest checks](forest-release-plan.md#hillslope-to-watershed-timing).

## Native results and recovery

R9 through R12 are agreed. Forest still needs to qualify the numerical design for R12. See the [planning review](review-disposition.md#open-implementation-gates). Implementation evidence is pending.

| Finding | Owner and required result | Failure control |
| --- | --- | --- |
| R9. Water balance and catalog | Forest supplies native results. WEPPpy verifies correct water-year summaries, ID mapping, MOFE area weighting and source freshness. Verify [catalog compatibility](#r9--parquet-schemas-and-catalog-compatibility) through both scan paths. Execute real queries on the original files. | Replay the [missing catalog fields and water balance failures](readiness.md#additional-checks-during-independent-review). A listing alone is insufficient. Avoid rewriting the source tables to make them readable. |
| R10. Interchange preservation | Verify [discovery without regeneration](#r10--retire-automatic-interchange-regeneration) for both engines. Identify the producing attempt before migration or cleanup. Protect original Parquet and routing passes. | Remove or corrupt a manifest, change its major version, omit a required table and leave stale text. Require a recoverable error with original bytes intact. |
| R11. Failed attempts | Apply [shared run and failure behavior](#r11--shared-run-and-failure-behavior) to equivalent Fortran and Rust cases. Verify status, browser access, downloads and archive restore. | Fail before consolidation, during routing and after loss publication. Verify reports never treat partial or earlier output as fresh. Check the failed state in place and through archive restore before retry. Repeat a deterministic failure and clear a transient failure on retry using one working set. |
| R12. Peaks and dates | Forest [routes resolved arrivals](#r12--route-resolved-hillslope-runoff) and publishes `H.peak.parquet` with physical dates. WEPPpy preserves the separate five-minute estimate, existing pass peak and routed outlet peak. | Check an ineligible null, a dry zero with no start, a wet event, leap day and water-year rollover. Never substitute a reporting estimate for the routing input. |

For R9, compare the exact post-merge producer with the deployed readers. Verify [the native summary](#r9--native-hillslope-water-balance) against the existing report schema and numerical results.

## December 19 implementation checkpoint

Operator authorization to execute the 1.2.1 integration applies the decisions above. Base 8801193413fe034ec9ee430e3aa456751b39b06b includes #854. Planning head 8e219dd16 merged as 7a977c0ba. [Canonical delta](../../../schemas/forest-native-contract.md) and [ADR-0183](../../../adrs/ADR-0183-forest-prepared-workload.md) supersede the proposed inputs.wq spelling and pending release assumptions. Preserve the historical 1.2.0 results. The final CLI uses the new progress and standalone commands. R12 is qualified upstream for represented 600 s amounts only.

### Compatibility and regression plan

These are new application capabilities plus two shared behavior corrections, discovery without regeneration and completion after verified publication. Security impact is high at worker execution, file, Git, and overwrite boundaries. Retain existing access checks. The amendments to selection, project config, Palouse, runner and lifecycle govern R1/R4. Bootstrap, input, soil, persistence, pass and RQ govern R2/R3/R5/R7/R8. WQ, dashboard, output, water, cache and catalog govern R6/R9–R12. Conformance pending.

Cross each admitted workflow with absent, empty, populated, legacy, stale and hostile state. Create missing optional state when needed. Omitted settings use effective saved values. Reject invalid execution and unsafe references before mutation under existing RQ errors. Report malformed artifacts as unavailable only for dependent actions. Check the real rendered page, lock/reload, Git hook, child metadata and actual worker readback. Verify source and output hashes through interruption, migration and retry. Exercise both cleanup settings, both engines and recovery matrix in the active plan. Preserve positional controls, defaults and saved choices. Keep unqualified modes hidden.

Compare identical prepared inputs from day one, exact IDs, units, nulls, dates, field order, schemas, decoded numeric values and deterministic bytes. Use half the last printed unit for rounded text, exact native values for same-build replay, and report any difference before changing baselines. For independent reductions report actual rounding error and compare against accumulated input precision. Separate release changes from application errors. No deployment or beta retirement on partial evidence.

### December 19 operator amendment on soil-loss rasters

Native runs do not support soil-loss rasters. The legacy visualization library consumes spatial plot data absent from the released inventory. Omit the native grid job and withhold stale grid responses. Preserve the Fortran workflow. See [queued evidence](20261219_qualification.md).
