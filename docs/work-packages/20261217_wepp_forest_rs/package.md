# WEPP-Forest Rust support in WEPP NoDb

**Closed 2026-12-19 UTC by operator direction. Deployment held.** [Tracker](tracker.md) · [Completed plan](prompts/completed/implementation.md) · [Application contract](../../schemas/forest-native-contract.md)

See the later [1.3.0 qualification](artifacts/20261219_vendoring_130.md) for the sediment correction, unchanged selector and Forest development rollout.

## State at closure

WEPPpy implements Forest 1.2.1 through WEPP Exec, Builder, NoDb, Bootstrap and RQ. Both Palouse presets use the verified pair. Six WQ beta pairs were retired. The paired CLI owns the simulation and produces native passes, Parquet and TotalWatSed3. WEPPpy reads reports and verifies publication without decoding daily pass records.

| Evidence | Scope |
| --- | --- |
| [Forest development](artifacts/20261219_forest_development.md) and [regular projects and WEPP-WQ](artifacts/20261219_regular_projects.md) | Selection, reload, preparation, full and watershed-only runs, browser reports, native downloads and direct comparisons. The deployment checkout remains at f08d09da61199510fd394714399fe89d61f6df9d. |
| [Final local checks](artifacts/20261219_publication_review.md) | Quiet execution in f1220550f, watershed thread reuse in 0cb58c401, pass comparison removal in 606e2ee69, reduced hashing in 4b5be4ae7 and joined exports in eabb68956. 209 tests passed, all 46 children of six isolated queue runs finished and the six-year replay matched all 29 files. TotalWatSed3 remains single-threaded. |
| [Qualification limits](artifacts/20261219_qualification.md#gates-and-remaining-work) | The broader suite stopped on a Disturbed publication mismatch reproduced on the base revision. The rest of that suite remains unverified. |

The operator requested integration into master with deployment held. The original opaque-fleet job remains failed. The revised publication check accepted all 159 hills read-only. There was no live rerun. The independent native performance assignment covers the ordered writer, the original 100-year deck and a separate 1,000-year history on /wc1. It requires a Rust change and new measurements.

Native soil-loss rasters are excluded. Do not infer support for Omni scenarios or contrasts, weighted AgFields, SWAT recall, legacy phosphorus or storm runs. Separate follow-up work covers parent and child projects, DSS and WaTAR, mixed chemistry detail, additional interruption cases and service-level archive restoration. Keep later work in separate packages.

## Historical scope and planning baseline

The Rust series continues the WEPP-Forest release history. A modeler should be able to select a qualified release from that series on a compatible project, reload it, run hillslopes and route their output through a watershed, then open the usual reports. Preserve saved selections and historical results. Keep projects with retired WQ selections loadable for correction.

The operator subsequently requested implementation, availability in normal WEPP Exec and [deployment and testing on Forest](artifacts/20261219_forest_development.md). See the [December 19 evidence and remaining work](artifacts/20261219_qualification.md). Treat the following planning baseline as historical. The proposed first qualification case is a continuous metric, hourly, rainfed project with one overland flow element (OFE) per hillslope and an unimpounded watershed. Use parabolic MC4 channels, a 600-second step, zero constant channel base inflow, peak or timestep output and non-breakpoint channel climate. The operator designated the 1.2.0 Linux pair as the [qualified replacement for the six vendored Fortran WQ betas](artifacts/20261217_contract_decision.md#wq-binary-replacement). Coordinate their removal and Palouse selection with Rust integration. The operator also approved initial Bootstrap no-prep support with generic control and file checks under R2. The remaining mode decisions are open.

## Why this needs coordinated work

The model reads versioned TOML control files, writes binary hillslope passes (HBP) for routing and publishes Parquet tables directly. Today's runner supplies positional input and parts of the job chain wait for text files. A new executable alone would appear in the selector before those paths work.

At the planning baseline the packaged wepppyo3 reader rejected hourly HBP 2.2. WEPPpy #854 now pins the qualified reader for daily reporting. Weighted 2.2 routing remains unsupported. New source reads it for daily reporting but deliberately rejects weighted routing. Even when using direct Parquet, two native report consumers fail on the original files. The full catalog scan loses field definitions for all 20 example tables. Both WEPPpy provenance gates also reject the released pair because they require the Fortran runtime. See the [measured boundaries](artifacts/readiness.md#results).

## Compatibility and regression plan

WEPP NoDb is the primary input producer. Generate TOML controls directly from effective settings and staged files. After preparation, [the run files](artifacts/20261217_contract_decision.md#run-file-authority) determine Rust model inputs. Copying a deck with its referenced inputs must preserve selection regardless of unrelated sidecars. Reuse the locked `Wepp.wepp_bin` selection. WQ output detail becomes configurable. Propose no new NoDb key, payload or queue edge. Keep positional execution unchanged. Under R4, keep one WEPP Exec selector and use verified release capabilities across Builder, the run page, API and workers. Keep incompatible saved choices visible for correction. Decide how to publish fresh outputs before changing code. Validate both new and existing projects from the rendered page through reload, exact prepared files, model outputs and reports.

Preserve the requested daily or hourly balance in generated TOML for every soil format. WEPP-Forest decides soil compatibility. Assess multiple OFEs, special climate modes, single storms, batches, flowpaths, irrigation, ponds, uploaded inputs, Roads, AgFields and Omni separately. Record supported, rejected and deferred combinations. Never silently substitute a binary, drop a requested output or convert interval events to a coarser routing input.

Specify the optional `.wq` path in each hillslope run file under [R6](artifacts/20261217_contract_decision.md#r6--water-quality-in-hillslope-run-files). The [WQ manifest](artifacts/20261217_contract_decision.md#wq-output-selection) selects measures and optional OFE and soil layer detail. WeppWq NoDb explicitly requests six daily hillslope fluxes with OFE and soil layer output disabled. [Forest consolidates every emitted measure and requested level](artifacts/20261217_contract_decision.md#daily-hillslope-chemistry) in `H.wq.daily.parquet`. Update downstream consumers without a Fortran WQ backport, dual reader or migration. [Legacy phosphorus](artifacts/20261217_contract_decision.md#deferred-legacy-phosphorus) is deferred for Rust. Preserve Fortran legacy phosphorus support. Attempt every hill, collect all hill failures and report them together. A failed batch must withhold consolidated results and block routing.

The [R7 batch runner](artifacts/20261217_contract_decision.md) uses one Forest `hillslopes` invocation per selected set. Keep controls and inputs in `wepp/runs`, routing passes in `wepp/output` and combined tables in `wepp/output/interchange`. Forest owns bounded parallel execution, live progress within hills and during finalization, deterministic consolidation and native TotalWatSed3 production. Use [one calculation with two interfaces](artifacts/20261217_contract_decision.md#totalwatsed3-interfaces-and-rq-dependencies). RQ uses the standalone Forest command so routing can start independently of aggregation. Inline aggregation remains available to direct batch callers. Keep Fortran TotalWatSed3 in wepppyo3. Support the existing WEPPpy WaTAR workflow with Rust outputs. Defer WaTAR-specific TotalWatSed3 recalculation and porting the ash model itself to Forest.

Forest also supplies [annual hillslope water balance](artifacts/20261217_contract_decision.md#r9--native-hillslope-water-balance) by WEPP ID and water year during consolidation. WEPPpy maps Topaz IDs and preserves the existing reports. Keep the daily water data for other consumers.

The Forest release must qualify [hillslope hydrograph delivery to watershed routing](artifacts/20261217_contract_decision.md#r12--route-resolved-hillslope-runoff). Qualify ordinary CLIGEN and timed rain separately against decoded pass intervals and routed outlet results. The initial 600-second grid is the comparison baseline.

Forest embeds [field descriptions and applicable units](artifacts/20261217_contract_decision.md#r9--parquet-schemas-and-catalog-compatibility) in every output schema. Repair the shared wepppyo3 catalog reader and check both scan paths against the original files.

[Catalog activation and report access](artifacts/20261217_contract_decision.md#r10--retire-automatic-interchange-regeneration) discover existing interchange tables for both engines. Preserve normal post-run Fortran conversion and explicit legacy migration. Retire automatic regeneration and manifest-triggered deletion.

Use [shared run and failure behavior](artifacts/20261217_contract_decision.md#r11--shared-run-and-failure-behavior) for both engines. Keep one working set in the established project paths and use the existing status and retry workflow. Leave failed work inspectable until the next authorized run replaces its working files. Accept possible loss of earlier diagnostics on retry and avoid per-attempt copies. Compare equivalent successes and failures through the same report and recovery checks.

### Initial qualification matrix

| Combination | Planning disposition |
| --- | --- |
| Continuous single and multiple OFEs | Verify the connected baseline first, then multiple OFEs, both water balances, WQ on and off, and the two Palouse presets. Cover preparation, full no-prep and watershed-only no-prep. |
| WQ, WaTAR and derived reports | Verify the six daily hillslope fluxes from NoDb, explicit detailed deck outputs and WaTAR water inputs. Defer post-ash recalculation. Support [channel subsets for DSS export](artifacts/20261217_contract_decision.md#channel-subsets-for-dss-export) with isolated output paths. Keep native WaTAR physics and legacy phosphorus deferred. |
| SWAT recall and weighted AgFields routing | [SWAT recall](artifacts/20261217_contract_decision.md#r8--swat-recall) is deferred for Rust. Preserve Fortran recall. Weighted AgFields needs its own lossless routing qualification. Never use stale ASCII or daily summaries in place of interval passes. |
| Other workflows | Qualify single storms, flowpaths, specialized climates, irrigation, impoundments, uploads, Roads, Omni and project batches against the actual release before advertising support. Track individual results separately. |

## Complexity budget and exclusions

Use the existing runner, NoDb services, RQ jobs, native interchange and report readers. Keep model physics in Forest. Prefer direct output consumption with one owner per dataset. No new service, queue, storage system, external dependency, runtime identity or deployment topology is proposed. Retain evidence and cost before escalating. No unrelated default switch, model recalibration, historical migration, publication or deployment is authorized here. A change to scientific defaults, formulas, thresholds, conversions or fallback rules requires the [parameterization ADR gate](../../standards/parameterization-adr-standard.md).

## Acceptance and ownership

The implementation target is faithful integration. The scaffold cannot close implementation. After the native release, the [plan](prompts/completed/implementation.md) carries WEPPpy through milestones 1–5.

- Forest maintainers supply verified role binaries, compatible metadata, model fixtures and output definitions. Qualify the revised Forest producer on its own release identity. Preserve the wepppyo3 Fortran path as a regression control.
- WEPPpy maintainers reconcile the [selection contract](../../schemas/wepp-executable-selection-contract.md), [run input contract](../../schemas/wepp-run-input-contract.md), [binary lifecycle](../../binary-lifecycle.md) and relevant output contracts before implementation. Keep Builder, run page, schema, admission and workers consistent.
- Demonstrate direct CLI and NoDb agreement on IDs, actual dates, units, runoff, sediment and outlet results. Check passes, the 1.2.0 peak table and its nullable estimates, manifest, derived tables, catalog schemas, reports and failed reruns. Verify [artifact visibility and restoration](../../standards/artifact-observability-standard.md) on successful and interrupted attempts. Record every stage per the [artifact standard](../../standards/generated-artifact-validation-standard.md).
- Verify the real worker workflow under production-equivalent identities, filesystem and orchestration. Distinguish implementation, wiring, local validation, environment qualification and deployment.

## Security impact and review gate

**High impact.** Worker subprocesses and file handling were reviewed at the [contract checkpoint](artifacts/20261219_checkpoint_reviews.md) and in the [independent implementation reviews](artifacts/20261219_implementation_reviews.md). The latter records corrective commits and retests for the reported findings, including stale routed products and interrupted cleanup. The [final cost review](artifacts/20261219_publication_review.md) covers the later changes and their isolated verification. No separate production qualification or deployment is claimed.
