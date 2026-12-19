# Tracker for WEPP-Forest Rust support

**Closed 2026-12-19 UTC** · [Package](package.md) · [ExecPlan](prompts/completed/implementation.md) · [Readiness](artifacts/readiness.md)

## Status

**Deployment held by operator.** The [publication fix and three independent reviews](artifacts/20261219_publication_review.md) cover the opaque-fleet failure, repeated reads and remaining native bottlenecks. Local code through eabb68956 passed six isolated queue runs. The long-run Rust writer still needs separate work. Local commit 0cb58c401 matches the watershed thread allocation to the hillslope batch, including watershed-only reruns. TotalWatSed3 stays on one CPU. Local commit f1220550f drops progress collection for hillslopes and TotalWatSed3. The [quiet execution contract](../../schemas/forest-native-contract.md#inputs-and-execution) supersedes the earlier JSONL requirement for WEPPpy. Forest remains at f08d09da6 with the earlier event logging.

Implementation started from 880119341 with planning merge 7a977c0ba. Forest 1.2.1 verified. [Reviewed checkpoint](artifacts/20261219_checkpoint_reviews.md) committed at 2c626fe0b1f7f1fbd58f03f081aa3559b36b4e7d before implementation.

[Candidate qualification](artifacts/20261219_qualification.md) and [implementation reviews](artifacts/20261219_implementation_reviews.md). [Forest development deployment and checks](artifacts/20261219_forest_development.md). The normal WEPP Exec list and Builder include the installed pair. Both Palouse presets use Rust and the six beta pairs have been retired.

[Ordinary projects and manual WEPP-WQ](artifacts/20261219_regular_projects.md) were tested on Forest at a6cb194c7. Both ran through the visible project controls. Staged manual chemistry now survives full preparation.

## Task board

| Stage | Owner | Status and exit evidence |
| --- | --- | --- |
| 0. Establish baseline | WEPPpy | Done. Released Linux pair, example output, installed extension, pinned package and isolated source build compared. |
| Forest prerequisite | Forest | Public 261219 verified, including timing at 600 s. |
| 1. Decide scope and contracts | Operator and WEPPpy | Done. R1–R12 reconciled against the published CLI and metadata. ADR-0183 and the reviewed checkpoint precede code. |
| 2. Qualify native outputs | Forest, wepppyo3 and WEPPpy | Partial. Hourly, leap, daily, MOFE, both chemistry presets, consumer scans and direct numerical comparisons recorded. |
| 3. Prepare and run | Runner and NoDb | Partial. Bundle 7bfbec682 and implementation d9918ef42. Controls, runner, provenance and queue validation exercised. Verified selection, real preparation and reload on Forest. |
| 4. Wire reports and jobs | WEPPpy | Partial. eaff2b14c, 292feb043 and e8518bf5b. No-prep trees, catalog reads, chemistry, completion, migration and regression checks. Browser reports, native downloads and GeoPackage verified. Additional export and recovery cases remain. |
| 5. Accept | Independent reviewers and operator | Closed at the operator’s request for application integration. Correctness and security reviews repeated for the installed pair. Base Disturbed publication drift stops broad gate. See the qualification record. |

## Decisions and risks

- **2026-12-19 UTC** — Operator excluded native soil-loss rasters. Leave Fortran grid jobs intact. Four full no-prep and two watershed-only test trees finished. Keep the package open for application qualification.

- **2026-12-18 05:37 UTC** — Operator approved [resolved hillslope runoff in watershed routing](artifacts/20261217_contract_decision.md#r12--route-resolved-hillslope-runoff). Forest must qualify this before the integration release. Routing resolution remains open.
- **2026-12-18 05:28 UTC** — Operator approved [R11 retry behavior](artifacts/20261217_contract_decision.md#r11--shared-run-and-failure-behavior). Normal reruns can replace earlier diagnostics. Deterministic failures should reproduce. Transient failures can clear without keeping a snapshot.
- **2026-12-18 05:25 UTC** — Operator requested [substantially similar contracts for both engines](artifacts/20261217_contract_decision.md#r11--shared-run-and-failure-behavior). Keep a single working set and inspect failed work in place. Per-attempt copies would cause excessive file churn. Check what existing logs retain after a rerun.
- **2026-12-18 05:23 UTC** — Operator approved [R10](artifacts/20261217_contract_decision.md#r10--retire-automatic-interchange-regeneration) for both engines. Retire automatic conversion on access and manifest-triggered deletion. Keep normal Fortran production and explicit legacy migration.
- **2026-12-18 05:15 UTC** — Operator approved [R9 schema ownership](artifacts/20261217_contract_decision.md#r9--parquet-schemas-and-catalog-compatibility). Forest completes descriptions and applicable units. The shared wepppyo3 scanner must read the embedded fields.
- **2026-12-18 05:09 UTC** — Operator approved [R9 native hillslope water balance](artifacts/20261217_contract_decision.md#r9--native-hillslope-water-balance). Forest produces compact water-year rows. WEPPpy maps IDs and presents the report. Catalog compatibility remains open.

- **2026-12-18 05:06 UTC** — Operator approved [channel subsets for DSS](artifacts/20261217_contract_decision.md#channel-subsets-for-dss-export). Pass upstream WEPP hillslope IDs to standalone Forest TotalWatSed3 and keep each subset separate from the full-run summary.

- **2026-12-18 05:03 UTC** — Operator approved [inline and standalone TotalWatSed3](artifacts/20261217_contract_decision.md#totalwatsed3-interfaces-and-rq-dependencies). RQ uses the standalone command. Routing can start once hillslopes and any required watershed preparation finish.

- **2026-12-18 04:57 UTC** — Operator requested [live batch progress](artifacts/20261217_contract_decision.md#batch-supervision-and-later-aggregation) and deferred [Rust post-ash TotalWatSed3](artifacts/20261217_contract_decision.md#watar-compatibility-and-deferred-native-model) and [SWAT recall](artifacts/20261217_contract_decision.md#r8--swat-recall). Preserve initial batch aggregation, existing WaTAR inputs and Fortran behavior.

- **2026-12-18 04:53 UTC** — [Release sequence](artifacts/20261217_contract_decision.md#release-sequence) recorded. Keep implementation on hold through the pending Forest merge. The enhanced Forest release must precede WEPPpy integration and beta removal. Review [remaining decisions](artifacts/20261217_contract_decision.md#batch-supervision-and-later-aggregation) and [native result checks](artifacts/20261217_contract_decision.md#native-results-and-recovery).

- **2026-12-18 04:48 UTC** — Operator qualified [Rust 1.2.0 as the replacement](artifacts/20261217_contract_decision.md#wq-binary-replacement) for all six vendored WQ beta pairs. Remove them with their sidecars during integration. [WeppWq NoDb](artifacts/20261217_contract_decision.md#wq-output-selection) explicitly specifies daily hillslope output with OFE and layer detail off.

- **2026-12-18 04:45 UTC** — Operator set [WQ output selection](artifacts/20261217_contract_decision.md#wq-output-selection) in `.wq`. Default to six daily hillslope fluxes. [Consolidate all emitted measures and requested OFE and layer rows](artifacts/20261217_contract_decision.md#daily-hillslope-chemistry) in the same `H.wq.daily.parquet`.

- **2026-12-18 04:40 UTC** — Operator chose [daily hillslope WQ aggregation](artifacts/20261217_contract_decision.md#daily-hillslope-chemistry) in Forest to reduce query load. The 04:45 clarification makes this the default. Exclude Fortran WQ backports and historical compatibility readers.

- **2026-12-18 04:35 UTC** — Operator [deferred legacy phosphorus](artifacts/20261217_contract_decision.md#deferred-legacy-phosphorus) for Rust. Retain WQ chemistry and Fortran support. Check null outputs and stale settings.

- **2026-12-18 04:34 UTC** — Operator made [Rust run files authoritative](artifacts/20261217_contract_decision.md#run-file-authority) for input selection. Remove sidecar discovery from Rust execution and reporting so copied decks retain their meaning.

- **2026-12-18 04:30 UTC** — Operator specified [WQ in each hillslope run file](artifacts/20261217_contract_decision.md#r6--water-quality-in-hillslope-run-files) and [attempts for every hill with all failures reported](artifacts/20261217_contract_decision.md#attempt-every-hillslope-and-report-all-failures). Keep incomplete generations out of routing and reports.

- **2026-12-18 04:23 UTC** — Operator confirmed [WaTAR compatibility and deferred native model](artifacts/20261217_contract_decision.md#watar-compatibility-and-deferred-native-model). Preserve Fortran TotalWatSed3 in wepppyo3. Native WaTAR is future work.
- **2026-12-18 01:45 UTC** — Operator approved [native parallelism and TotalWatSed3](artifacts/20261217_contract_decision.md#native-parallelism-and-totalwatsed3). Forest owns Rust consolidation and may fork the calculation. Keep wepppyo3 interchange for Fortran WEPP.
- **2026-12-18 01:40 UTC** — Operator selected [R7 batch execution](artifacts/20261217_contract_decision.md). Keep established project directories and one Forest writer. Extend Forest batch support where necessary.
- **2026-12-18 01:38 UTC** — Operator proposed a dedicated `wepp_rs_runner`. [Two-hill probe](artifacts/readiness.md#r7-runner-experiment) confirmed isolated invocations can reproduce the combined hill outputs. This was a diagnostic comparison only.
- **2026-12-18 01:35 UTC** — Under [R5 water balance and soil compatibility](artifacts/20261217_contract_decision.md#water-balance-and-soil-compatibility), pass the requested mode to Forest even for 2006-format soils. Keep Fortran behavior unchanged.
- **2026-12-18 01:33 UTC** — Operator identified [WEPP NoDb as the primary input producer under R5](artifacts/20261217_contract_decision.md). Forest’s converter is a development utility only.
- **2026-12-18 01:31 UTC** — Operator approved [R4 unified selection](artifacts/20261217_contract_decision.md). Use existing controls and verified capabilities across projects, API and execution.
- **2026-12-18 01:28 UTC** — Operator clarified [R4 release continuity](artifacts/20261217_contract_decision.md). The Rust series continues WEPP-Forest. Preserve one model history and exact release identities.
- **2026-12-18 01:25 UTC** — Operator approved [R3 workload sizing](artifacts/20261217_contract_decision.md). Keep WRT-01 and the 2 MiB positional reader. Allow 8 MiB for Rust TOML. Runtime comparisons remain unmeasured.
- **2026-12-18 01:23 UTC** — Operator approved [R2 Bootstrap support](artifacts/20261217_contract_decision.md) with generic validation. Forest owns the TOML schema. WEPPpy protects generated controls and checks authorized file access.
- **2026-12-18 01:20 UTC** — Operator approved [R1 provenance and vendoring](artifacts/20261217_contract_decision.md) for `wepp_forest_rs_261218`. Implementation and qualification remain open.
- **2026-12-18 00:43 UTC** — Operator limited this turn to scaffolding and readiness. No implementation or release changes.
- **2026-12-18 00:47 UTC** — Use the tagged 1.2.0 example for repeatable checks because the sibling working tree is on an older build. Leave the target release and production mode matrix open.
- Keep selection disabled until the supported route is proven. Merely placing a matching file under `wepp_runner/bin` affects discovery. Existing vendoring guidance assumes the Fortran source tree.
- Direct Parquet and HBP decoding have independent failure modes. Changing a source pin alone leaves the shipped extension unchanged. AgFields requires separate routing qualification.

## Verification log

**2026-12-18 00:51 UTC** — Replayed the documented commands in a second fresh directory. Both runs produced the same HBP digest and day-one outlet mass. The packaged reader rejected the pass again, the source build returned 365 days and both reproduced the two native report failures. Worktree-local wctl2 lint covered the six package files and both root pointers. The AGENTS size gate passed. WEPPpy implementation tests and worker qualification remain pending.

**2026-12-18 01:16 UTC** — Accepted all four agents’ planning findings. Replayed both diagnostic paths against fresh output copies and verified failures now exit 1. Full and subset catalog probes returned 0/20 and 20/20 populated Parquet schemas, respectively. Both existing binary provenance checks independently rejected the release. The [review record](artifacts/review-disposition.md) maps each finding to evidence and milestones.

**2026-12-18 01:23 UTC** — R3 sizing evidence only. Expanding the Forest `f672459` example `pw0.run.toml` to 50,000 hillslope blocks with `../output/H<ID>.hbp` and one blank line per block produced 4,229,028 bytes with LF and 4,429,060 with CRLF. This synthetic size check uses the existing WEPPpy capacity target. Rust model capacity remains unverified.

**2026-12-18 04:23 UTC** — The [WaTAR water input probe](artifacts/readiness.md#watar-water-input-probe) read all 365 daily records and bound the source fingerprint. Full ash execution, AshPost and Rust aggregation remain unverified.

**2026-12-18 04:30 UTC** — [Forest 1.2.0 probes](artifacts/readiness.md#run-file-chemistry-and-batch-failures) rejected `inputs.wq` and reported only the first missing climate file in a four-hill batch.

**2026-12-18 04:34 UTC** — [Copied deck probe](artifacts/readiness.md#water-quality-selection-and-copied-decks) matched all output bytes with an unselected malformed `p1.wq`. Confirmed environment selection in Forest and a separate filename fallback in legacy reporting.

**2026-12-18 04:40 UTC** — [Daily WQ comparison](artifacts/readiness.md#daily-hillslope-aggregation-probe) reduced rows ninefold or tenfold while preserving 150 annual flux values within 1.5e-14 kg/ha. Native Rust mapping and query performance remain unverified.

**2026-12-18 04:45 UTC** — [WQ parser probe](artifacts/readiness.md#wq-output-selection-probe) confirmed that WEPPpy reads the proposed `[outputs]` table but Forest 1.2.0 rejects it.

**2026-12-18 04:48 UTC** — [Isolated inventory check](artifacts/readiness.md#vendored-wq-inventory) verified all 12 WQ binary hashes. Removing 24 beta files and adding the Rust pair changed discovery from 86 to 81 choices. The current WQ helper rejects the Rust metadata. The live inventory is unchanged.

**2026-12-18 04:54 UTC** — Validated all nine package documents and checked local links and internal headings. The separate Forest planning checkout remains clean at `6abb51b`. This revision changes WEPPpy planning documents only.

**2026-12-18 04:55 UTC** — [Batch progress probe](artifacts/readiness.md#batch-progress-probe) confirmed 1.2.0 completed both hills with zero bytes on either process stream.

**2026-12-18 05:03 UTC** — [RQ source inspection](artifacts/readiness.md#rq-dependency-check) confirmed that prepared and no-prep pipelines already schedule independent branches. Prove overlap and failure isolation on the actual workers during implementation.

**2026-12-18 05:06 UTC** — [Channel subset probe](artifacts/readiness.md#channel-subset-probe) confirmed tributary and outlet membership and the current shared output path. Actual DSS and concurrent publication tests remain pending.

**2026-12-18 05:09 UTC** — [Water-year reference](artifacts/readiness.md#water-year-summary-reference) matched all ten annual values from a single OFE using a diagnostic copy for the pinned reader. The proposed Forest writer and MOFE cases remain unverified.

**2026-12-18 05:15 UTC** — [Schema readback](artifacts/readiness.md#embedded-schema-probe) found 315 fields across 20 files, 173 descriptions and 189 unit annotations. The pinned full scanner still returned no fields.

**2026-12-18 05:20 UTC** — [History and scratch check](artifacts/readiness.md#interchange-regeneration-history) confirmed removal for absent, malformed and 2.0 manifests. The three released 1.x versions survived.

**2026-12-18 05:25 UTC** — Source review found that `wepp_runner/wepp_runner.py` opens `p<ID>.err` and `pw0.err` for writing in the runs directory. `run_wepp_rq` calls `Wepp.clean()` before a prepared run. A retry can erase diagnostics before the next model invocation. No retry was executed.

**2026-12-18 05:28 UTC** — Replayed the [three peak measurements](artifacts/readiness.md#peak-comparison) from the connected 1.2.0 example. The five-minute estimate, pass peak and watershed discharge differ. R12 remains open.

**2026-12-18 05:32 UTC** — [Decoded the 1.2.0 binary pass](artifacts/readiness.md#what-the-watershed-receives). The example has six equal rates per wet hour. Confirm the merged release’s actual interval timing separately from the reported peak.

**2026-12-18 05:35 UTC** — [Scheduled rain control](artifacts/readiness.md#timed-storm-control) shifted the inlet and outlet maxima by one ten-minute interval. The ordinary CLIGEN example still needs separate work. Remote Forest `main` remained at `6abb51b`.

## Handoff at closure

The operator requested a PR and merge to master while holding deployment. The [closure record](package.md#state-at-closure) separates Forest at f08d09da6 from later verified application changes. Use the [application contract](../../schemas/forest-native-contract.md) for future work. The Rust performance assignment must exercise opaque-fleet on /wc1 and a continuous 1,000-year case. No model performance change is included here.
