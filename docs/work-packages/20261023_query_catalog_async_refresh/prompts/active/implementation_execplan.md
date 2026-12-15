# Execute asynchronous query catalog refresh

This living ExecPlan follows `docs/prompt_templates/codex_exec_plans.md`. Keep Progress, Surprises & Discoveries, Decision Log, and Outcomes & Retrospective current. The canonical contract controls behavior; this plan sequences implementation and evidence.

## Purpose / Big Picture

Remove catalog traversal from eligible artifact-producing requests without losing updates, breaking immediate reports, or allowing old background work to publish into a replaced project. Reproduce the Mill Creek submission failure on an isolated copy; prove responsive submission, actual model execution and correct catalog-backed consumption after repair.

The operator authorized committing the reviewed contract and scaffolding execution on 2026-10-23. The operator subsequently instructed execution of this plan; implementation and bounded validation are complete. November 6 authority additionally covers production general enablement through the combined deployment package. User-project repair remains excluded. When instructed to execute, proceed milestone by milestone within the accepted contract; do not ask for repeated routine implementation approval.

## Progress

- [x] 2026-12-15 00:50 UTC. Traced two post-run WEPP failures to concurrent readers entering full reconciliation after 25 receipts drained.
- [x] 2026-12-15 01:03 UTC. Verified shared reader recovery through real report rows, repeated contention, project replacement and GL wait-mode tests. [Coverage and receipts](../../artifacts/20261214_report_catalog_contention.md)

- [x] November 22. Completed the [read-only declaration and writer audit](../../artifacts/declared_asset_audit/findings.md) across normal projects and both Omni child types.

- [x] November 22. Ran the Rocket test-project phase comparison and fixed-budget completion-hint replay. [Experiment and evidence](../../artifacts/rocket_refresh_phases_and_completion_replay.md)

- [x] November 22. Completed the [production reconciliation visit experiment](../../tracker.md#november-22-reconciliation-visit-experiment) over eight consecutive scheduler ticks.

- [x] November 22. Implemented and activated the temporary Rocket batch-owner cap on the three-host fleet. Four Rocket test catalogs passed peer readback.
- [x] November 22. Assessed the natural cycle and recorded a failed 24-hour fleet-capacity gate with peer receipt, ordinary-job and artifact evidence. [Fleet result](../../tracker.md#november-22-fleet-capacity-acceptance)
- [ ] Record matched production-window performance and natural-cycle capacity acceptance. The [rollout checkpoint](../../tracker.md#november-22-production-rollout-closeout) records the 33-hour cycle in progress and the wpc1 handoff.

- 2026-11-21 UTC. Implemented the Admin/Root RQ catalog panels against reviewed checkpoint `2dacc6b57`. The route and real-Redis catalog suites passed 58 tests.

- [x] October 28 default-queue contract checkpoint `0e6302905`, independent reviews, runtime wiring and 129 focused real-Redis/artifact regressions; local normal-worker live job-tree readback passed.
- [x] October 28 broad sweep attempted: 6,810 passed/61 skipped, stopped by preexisting Roads provenance mismatch; explicitly not a full-suite pass. Final bounded implementation handoff complete; production migration/general enablement remain excluded.

- [x] M0–M3: reviewed contracts, native/publication/queue/lifecycle/reader implementation and local regression gates complete.
- [x] M4–M5: producer migrations and fresh October 26 full scientific/report acceptance complete; earlier October 23 failure retained as historical evidence.
- [x] October 27 remediation: all four roots/30,891 scopes discovered, bounded RQ timeout recovery, HTTP responsiveness and independent reviews passed.
- [x] Bounded admission/controller implementation and independent local gates complete; broad baseline 11,862 passed/201 skipped with final-source focused gates retained separately.
- [x] Full canonical deployment of `0da9c9071` completed on wepp1–3; source-only candidate and active-job hold superseded by authorized deployment.
- [x] Deployed pilot preflight: eight compatible consumers, production identity and matching source/native configuration across both batch hosts.
- [x] Actual shared-batch pilot: one inventory plus 16 refresh jobs, both eight-scope artifact waves, 48 query checks, receipt acknowledgment and sentinel noninterference passed.
- [x] Explicit pause, retained lease rejection and post-expiry resume preserved original budgets/window; all admitted work drained. No active-job exception was used.
- [x] Nine scratch scopes retired under lifecycle guards to private evidence storage; 711 source hashes and eight catalog hashes preserved, old managed paths absent.
- [x] Independent execution correctness/security review complete; exact evidence limits retained. Secondary QA documented separately.
- [x] November 6 authorized production deployment: compatible fleet, fresh default-worker pilot, scheduler routing/storage parity and general async configuration converged.
- [ ] M6 general fleet rollout acceptance: the November 21 cycle missed its deadline. A passing cycle under the deployed cap, continuous ordinary-arrival evidence, full-union age census and peer artifact matrix remain open.
- [x] M7 bounded handoff: reconcile package/tracker/contracts/operator notes and publish retained sanitized evidence; do not relabel fleet enablement complete.

## Surprises & Discoveries

The December 14 production trace shows two failed attempts with empty receipt lists within 14 seconds of publication. A stale pending observation can initiate a full scan of unrelated, changing files.

- November 22. All three parent catalogs differed from a projected union of their child catalogs. Contrast children used parent-backed climate and watershed paths even without explicit physical path fields.

- November 22. The climate-heavy fixture made 321 Python-visible Arrow schema reads for 82 Parquet datasets. Eleven verified live publications still occupied FIFO positions several minutes after workers finished.

- November 22. Of 200 visits, 186 cycled to the tail. Three long-running run workers sampled on both hosts were repeatedly in kernel RPC wait.

- November 22. Discovery finished in 46 minutes, while reconciliation was still pending at 39 h 39 min. Outstanding current-incarnation receipts dated back to November 6 across multiple namespaces.

- Seven same-owner arrivals behaved differently when synchronized and when replayed at the tightest observed production offsets. Limiting admission to two saved active worker time in all eight pairs.

- The general cursor contains a fleet-sized pending list. The page can avoid transferring it by reading a compact summary written in the existing cursor transaction.

November 6: scheduler direct reconciliation required the same host storage mappings
as workers; the reviewed one-line wepp1 volume anchor repair restored all namespace
visibility. Manual parent attendance failed observation 01 despite a healthy
collector, and whole-pending age reads exceeded the sample bound. Observation 02
uses machine supervision and bounded diagnostic samples; global census remains mandatory.

2026-10-28: routing is also enforced in admission, execution claims and pilot manifests, not just the Queue constructor. Preserve the historically named ledger to avoid resetting permits. Production defaults have twelve default consumers, versus eight batch consumers.

2026-10-27 completed execution: source/native hashes and genuine worker capabilities
matched after the full deployment. An early controller resume was correctly
rejected while its old lease remained; explicit post-expiry resume preserved the
manifest, budgets and deadline. Artifact checks passed before consumer calls.
Post-acceptance canonical invalidation overwrites status metadata, so future
retirement needs a raw metadata snapshot before invalidation; never reconstruct
missing status bytes from a successful result.

2026-10-27 security reproduction: installed RQ `Job.cancel()` can label running
work canceled without stopping the process. A claimed canceled job now retains
its permit and uncertainty until the worker records execution exit; normal
finished/failed/stopped workhorse recovery remains unchanged. Actual-process
regression and final 72-test RQ suite pass. The broad run began before this final
fix; final RQ validation is therefore a separately retained source-specific gate.

2026-10-27 pilot: the normal NFS directory has the same inode on wepp1/wepp2
but local devices 105/68. Scope authority now binds stable inode to canonical
namespace/incarnation/marker, excluding host-local device numbering. A final
claim transaction watches job status as well as the admission ledger.

2026-10-27 pilot: local development images omit the bind-mounted native scanner;
the source-image gate correctly rejected that image. At that preparation checkpoint, real image derivation was being tested against
an existing local production-style image and a backport was isolated at `813d912be`.
The later full deployment superseded that optional activation path.

2026-10-27 remediation: complete discovery now passes for all four roots, but
legacy needed 4,032.650 cumulative process seconds across a deliberate fenced
restart. The unchanged 3,600-second attempt budget therefore requires retained
progress and retries; a separate normal-worker timeout canary validates that
boundary with shortened test timing. Full inventory is not full reconciliation.
Some representative read-only scan samples exceed a 60-second component bound;
capacity calculations must retain those censored observations. See
[full inventory](../../artifacts/20261027_full_inventory.md) and
[capacity review](../../artifacts/capacity-independent-assessment.md).

2026-10-26 rollout gates: active owned legacy projects make the proposed three-root
configuration incomplete. A four-root candidate parses identically on all hosts,
but legacy enumeration exceeds the inventory lease before checkpointing.
Cross-host lock exclusion passes while waits reach 30.5 s; Python heartbeat
survival does not prove async HTTP event-loop readiness. Controlled production
identity reconciliation passed with both SimpleWorker and a normal forking
Worker; full fleet capacity remains unproved. See
[gate disposition](../../artifacts/20261026_rollout_gate_disposition.md).

2026-10-26: The fresh clone initially inherited an empty Parquet attempt under
`wepp/reports/cache` from the failed case. Strict initial catalog refresh rejected
it. Quarantining only the fresh clone's generated reports outside its project
allowed normal retry and receipt acknowledgment; no schema check was weakened.
Production scratch exclusion passed but post-release guard handoff took 24–26 s;
production capacity remains unproved. See the October 26 evidence artifacts.

The apparent soil writer stall followed a fast Parquet write. A missing catalog invoked native traversal of 4,561 NFS-backed files, holding the GIL long enough to miss Uvicorn's five-second heartbeat. Production probes measured 8.56 s scan and 5.70 s heartbeat gap; local temporary Parquet write was 0.011 s, not an NFS write benchmark.

Actual cross-host testing found `flock` did not exclude an NFS client from a server-local filesystem contender. POSIX `lockf` with per-owner thread coordination passed both cross-host and same-process tests. Independent review also exposed same-size/mtime schema replacement and parent-to-child source override cases; strict barriers must read actual source schema and select the current authorized source.

Existing report helpers generally check missing catalog membership, not freshness of already-indexed schemas/paths. Existing restore deletes `_query_engine`, so a lock there cannot fence managed lifecycle replacement. Queue deduplication alone cannot recover a crash between artifact publication and invalidation.

The unchanged 184-year isolated model produced duplicate daily observations in raw `H1.wat.dat` beginning simulation year 104. The strict water-balance report rejects those observations; catalog query, authenticated summary and exact-byte download pass. The watershed then failed at simulation year 100 at 22:59:54 UTC with `PASS components error: SOURCES3 date mismatch` and `STOP 1`. Original production raw output is absent, so baseline attribution is unproved; the paired native build also includes explicitly recorded preexisting calendar/HBP edits. The scoped supervisor stopped on failure without finalization. Retain these acceptance limitations without changing scientific inputs or weakening validation.

## Decision Log

2026-12-15 UTC. For all WEPP reports, restore the existing [reader freshness contract](../../../../schemas/query-engine-catalog-refresh-contract.md#reader-freshness-and-caches). Recheck work under the publication guard and retry transient same-project conflicts at the shared metadata boundary. Preserve direct HTML and CSV responses, GL's asynchronous handshake, explicit scans and source verification. Replaying entire views risks repeating cache and export writes.

- November 22. Consolidate producer, Feature Export and query-engine asset locators in one shared declaration surface. Moving an output should require one naming change. [Ownership and first parity comparison](#shared-project-asset-declarations)

- November 22. Prefer producer-owned relative declarations for a shadow resolver. Preserve child-local overrides and treat parent-qualified visibility as a separate compatibility decision.

- November 22. Evaluate redundant schema opens during collection and bounded completion-directed confirmation separately. Preserve strict verification and check displaced FIFO work.

- November 22. Measure the slow run phases and replay confirmation priority at fixed permit and visit budgets before changing concurrency.

- November 22. Record a failed fleet-capacity observation. The deadline preceded cap activation, so attributing the miss to the cap requires a separate trial.

- November 21: target worker capacity on Rocket with a reversible, deployment-selected owner limit. Re-evaluate at wpc1 cutover. Four paced trials do not establish a general batch latency improvement.

- Show simultaneous admission blockers and scheduler health separately on manual refresh. See the current catalog refresh contract under “Admin admission and health snapshot”.

November 6: the operator authorized combined notifications/catalog production
deployment. Preserve observation 01 as failed and use independently reviewed
paired supervision for observation 02, retaining the original deadline and requiring
a later natural cycle. This addresses measured control failures without resetting
state, shortening reconciliation spacing or weakening global acceptance.

- 2026-10-28: operator directs catalog maintenance onto default because batch backlog can last days. Execute the October 28 contract decision; retain cap, timing, guards and disabled production mode.
- 2026-10-27 / operator: “complete pending work” resumes the bounded pilot after the separately authorized full canonical deployment completed on all three hosts. Reuse the existing controller and normal batch workers; no source overlay, service restart, broader namespace mutation or general async enablement is needed. The canonical pilot explicitly excludes general enablement even after success; finish its evidence and disposition the distinct whole-fleet capacity gate honestly.
- 2026-10-27 / operator: “standby. we will do a full deploy when the jobs clear”. Preserve the active-job gate and select the full canonical deployment path after quiescence. The one-job exception proposal is not approved; retain the scoped candidate as historical preparation. Commit/push authorization does not resume deployment.
- 2026-10-27 / operator: “execute the bounded pilot” authorizes the proposed guard and actual shared-batch pilot. General enablement remains excluded; ordinary disabled-mode behavior must remain unchanged.

- 2026-10-27 / operator: “i don’t care about the read only mount” dispositions
  the proposed legacy-routing scope question. Keep that preexisting workflow
  limitation outside this catalog release and remove it as a rollout blocker.
  Do not infer permission to alter mounts, routing, authorization or cancellation.
  Preserve all four catalog namespaces and the passing external-guard evidence.

- 2026-10-27 / operator: “proceed as recommended” authorizes the four remediation
  steps above within this package. HTTP thread offload is a conformance fix for
  responsive serving with unchanged synchronous result/error/auth semantics and
  the already released native GIL. Regression must show unrelated requests make
  progress during a held freshness guard, and freshness still waits for release.
  Inventory design is under independent review before implementation; preserve
  durable progress and stale-writer fencing without a new service/queue/store.

- 2026-10-26 / rollout evidence: retain disabled production mode while namespace,
  inventory progress/capacity and HTTP contention conditions remain unmet. Do not
  exclude active legacy projects or change production mount permissions to make a
  preflight pass. This is a measured gate result, not an operational-default change.

- 2026-10-26 / operator: `wepp_261021` should resolve the SOURCES3 failure; proceed with acceptance and rollout-preparation steps. Regenerate both hillslope and watershed outputs on a fresh isolated clone, preserving the failed case and all scientific inputs except executable selection. Production enablement remains gated on scientific, identity, coordination and capacity evidence; no affected-user-project repair is implied.

- 2026-10-23 / operator and reviewed checkpoint: Async preferred for eligible producer notifications; preserve explicit synchronous APIs and externally synchronous readers/finalizers.
- 2026-10-23 / reviewed contract: Durable immutable receipt acknowledgment plus recurring source reconciliation; Redis admission/discovery is not sole durable intent.
- 2026-10-23 / reviewed contract: Stable external managed-owner guard; standalone local mode only outside managed identity/roots; preserve READONLY offline preparation exception.
- 2026-10-23 / implementation review: Preserve explicit permitted parent `fs_path` selection without a matching producer receipt; captured producer intent and full recurring reconciliation advance canonical child selection. Canonical Reader freshness section retains the rationale.
- 2026-10-23 / implementation: Enabled mode requires explicit root configuration; unavailable configured namespaces are degraded and retried. Default remains disabled. ADR-0104 records provisional operational bounds and required fleet measurement.
- 2026-10-23 / scaffold: Implement prerequisites and prove consumer compatibility before any producer wave is enabled. Public pending-state API/UX changes are not part of initial execution.
- 2026-10-23 / validation: Keep the full isolated scientific run unchanged after discovering duplicate raw daily records. Record the independent report failure and expected finalizer limitation separately from successful catalog behavior; a scientific repair is outside this catalog change.
## Outcomes & Retrospective

December report remediation passed local focused tests. The broad run stopped on the existing native climate incompatibility. Inspect actual Parquet and query results under contention with `wctl run-pytest --profile python -- tests/query_engine/test_catalog_refresh.py tests/wepp/reports`. No deployment or user-project writes are part of this work.

- November 22. Audited 43,259 catalog entries. The source and data support a shadow feasibility trial; changing the live discovery contract and fleet acceptance remain open.

- November 22. With publication times held fixed, two hint slots cleared all eleven known publications in the modeled window. The Rocket fixture measured receipt-to-publication independently.

- November 22. Fourteen cursor exits and eleven worker finishes occurred in four minutes. FIFO depth implies roughly 97 minutes before another visit to a requeued locator at the observed cadence.

- November 22. The bounded peer sample proves a freshness miss. Six measured ordinary jobs met the wait threshold and one newly published catalog passed independent query readback. The fleet gate remains open.

November 22 closed the deployment milestone. Production admission and cross-host artifact readback passed. The current cycle exceeded the configured 24-hour target. Fleet-capacity acceptance remains open.

- November 21: experimental evidence is complete for the six-file sibling fixture. Real RQ admission, operator visibility, rollback and the large-child workload remain pilot gates.

- Admin monitoring is implemented on the task branch. Missing summaries on mixed-version deployments render explicitly. Production panel rollout remains pending.

November 6 09:44 UTC: all three production deployments and the fresh default-worker
pilot passed. General async is live under bounded machine supervision. Observation
02 has no reported cycle errors or unavailable namespaces, but complete-cycle,
global-age and target-cycle ordinary-arrival gates remain open. Deployment success
does not establish fleet acceptance. The combined package retains exact private
evidence locations, recovery controls and outstanding sample/cleanup limitations.

2026-10-28: default routing is implemented and focused/local normal-worker checks pass. Admission history survives migration and legacy authority is rejected. [Validation](../../artifacts/20261028_default_queue_validation.md) retains evidence and review dispositions; full pytest stopped at preexisting Roads provenance mismatch after 6,810 passed/61 skipped. No full-suite pass is claimed; production unchanged.

The authorized implementation, full deployment and actual bounded pilot are
complete. See [production acceptance](../../artifacts/20261027_shared_pilot_acceptance.md)
and [sanitized results](../../artifacts/20261027_shared_pilot/summary.json).
The pilot finished 17 jobs on seven genuine workers across both batch hosts,
verified both artifact waves and preserved ordinary disabled-mode behavior.
The reconstructed outstanding peak was seven; ten-second samples peaked at four.

General fleet enablement remains HOLD. The one ordinary job observed was already
running, so this is not new-arrival delay evidence. The intentional drained
controller restart left a 90.32-second observation gap. Lifecycle retirement
preserved source/catalog bytes and receipt histories but replaced original
refresh-status bytes before a separate snapshot; exact status replay is unavailable.
Future cleanup must snapshot that metadata first. The independent reviewer also
retained an unexercised low-priority late-deadline readback limitation.

Earlier scientific, inventory, HTTP and local regression evidence remains valid
for its recorded scope. No user project was repaired or mutated by this pilot,
and no general async configuration was enabled. Whole-fleet capacity requires a
separately bounded rollout acceptance, not another equivalent component probe.

## Context and Orientation

Authoritative specification: `docs/schemas/query-engine-catalog-refresh-contract.md`; five related canonical amendments are enumerated in `artifacts/2026-10-23_contract_decision.md`. Evidence inventory: `artifacts/caller_matrix.md` (79 calls, 41 files, transitive wrappers and direct readers/writers). Independent contract reviews and disposition are in the same artifacts directory.

`wepppy/query_engine/activate.py` owns current update/activation and catalog publication. `context.py`, `core.py`, server/MCP routes, `wepppy/wepp/reports/helpers.py` and domain readers consume catalog-selected paths/schema. `wepppy/rq/wmesque_rq.py` supplies transactional admission precedent; Runs catalog is a separate PostgreSQL projection, not a destination for these assets. `wepppy/tools/scheduler.py` and `docker/scheduled-tasks.yml` provide existing scheduling. Project fork/archive/restore and combined-viewer preparation also modify catalog state.

Native GIL boundary: sibling repository `/home/workdir/wepppyo3`, `wepp_interchange/src/lib.rs:catalog_scan` and `catalog.rs`. Observed scaffold baseline: `c941cb6f17884904bf1420ad0ed8a808bac5c330`; record actual revision and dirty state before implementation. Do not overwrite or absorb unrelated sibling changes. No new branch without operator direction.

## Milestones and Plan of Work

### M0 — Admission and environment map

Verify `git merge-base --is-ancestor dc2b2ddbe HEAD`. Read nearest AGENTS for every touched subsystem and sibling native repository; read the testing skill before gates and production operator skill before production access. Re-run direct/aliased call inventory against current source; annotate drift in caller matrix rather than treating old line numbers as permanent truth. Record supported project roots, nested scenarios, shared batch consumers, standalone tools, lock-order participants and current queue/scheduler behavior. Name exact source files for each implementation slice before editing them.

Acceptance: no unresolved authority conflict or unclassified new caller; native paired-release/build path and production-equivalent test environment identified. Missing environment access blocks that evidence grade, not unrelated local implementation work.

### M1 — Publication, identity and native boundary

Implement catalog identity, atomic catalog publication and digest-bound status using focused query-engine collaborators. Bring all synchronous and asynchronous publishers into the shared guard protocol before enabling background work. Include combined-viewer exclusive publication/rollback and project lifecycle operations; preserve their existing contracts. Managed guard lives outside replaceable trees, with documented lock ordering. Standalone temporary directories retain synchronous operation without Redis or `/wc1` access.

Refactor native catalog traversal to release the GIL during filesystem work and construct Python objects only with the GIL held. Exclude exactly `_query_engine/refresh/**` from query indexing while preserving browse/archive records; implement matching subtree behavior. Preserve existing catalog schema, path precedence and offline best-effort API semantics. Native release/build instructions come from that repository, not an invented wheel workflow.

Acceptance: real concurrent publishers never expose partial JSON or overwrite newer publication; restore/delete/recreate rejects old-incarnation scans; standalone and READONLY offline preparation pass. Native heartbeat probe runs during real catalog traversal. Cross-host NFS guard evidence is required before rollout even if local tests pass.

### M2 — Durable request, queue admission and recovery

Add `request_catalog_refresh(wd, asset_path=None)` without changing the synchronous API return shapes. Persist unique request receipts after artifact publication; return durable intent/admission distinctly. Implement one active admission per exact scope using existing Redis/RQ transactions and canonical prefixed maintenance IDs. Use existing default queue and scheduler dispatch; verify every eligible consumer's protocol/storage/coordination compatibility.

Worker snapshots finite receipt IDs, coalesces paths, performs index-only scan/update, publishes under the shared guard with current revision/incarnation checks, records acknowledgment and removes only incorporated receipts. Failed or late requests remain pending. Implement ownership-safe release/successor and bounded passes. Reconciliation discovers durable requests despite Redis loss and performs recurring source reconciliation for changes with no receipt. Define measured cycle/backoff/budget configuration and operator visibility; assess ADR requirements before introducing thresholds/defaults under the parameterization standard.

Acceptance: real Redis concurrency, WATCH contention, ambiguous enqueue outcome, kill/restart, final-check race and no-worker cases converge without duplicate active admission or lost requests. Kill immediately after artifact rename before receipt creation; reconciliation must repair without a later user request. Demonstrate bounded admission and visible cycle progress for representative project counts.

### M3 — Freshness barriers and maintenance disclosure

Upgrade internal readers affected by candidate producers before migration. A freshness barrier validates required receipt/source identity, incorporates required changes, reads actual schema/path selection and reloads held contexts. Existing catalog presence is not sufficient. Cover report helpers, run context, Geneva, query planning, return-period initial activation and domain finalizers. Preserve external synchronous response shapes, report-cache selection checks, GL session reload behavior, Roads source lifecycle and explicit activation semantics. Do not wait on a child task queued behind the only worker occupied by its parent; use coordinated inline finalization or a proven dependency layout.

Classify `query_catalog_refresh_` before job payload deserialization in all relevant polling paths. Preserve successful jobstatus shape; job-info returns only the contract's sanitized fields. Unknown/expired, recursive, batch, failed imports and rollback-retained IDs remain safe. Detail remains in existing authorized project inspection.

Acceptance: already-cataloged files with changed schema/alias/fs_path cannot produce stale immediate queries/reports; contexts reload. Public polling cannot disclose paths, receipts or traceback. Existing synchronous activation and finalizer tests pass with real required-entry readback.

### M4 — Incident producer wave

Migrate managed soils, landuse, DEM and watershed notifications in the caller matrix to explicit asynchronous requests. Cover alias/import injection and best-effort wrappers; invalidation failure must be observable and recoverable, not silently swallowed. Reusable standalone operation remains explicit synchronous mode. Coalesce overlapping Peridot paths. Preserve primary model job responses and generated input values.

Acceptance: isolated Mill Creek project with absent catalog submits without catalog traversal in the serving process. Inspect generated model input/output and catalog semantics, then run immediate UI/report consumer and finalizer. Repeat with populated and malformed catalog, queue/storage outage, and simultaneous projects. No production project mutation is required for the reproduction.

### M5 — Remaining producer waves

Convert eligible managed climate, module, interchange and nested Omni/PathCE notifications by caller family. Keep mixed A/C reusable scientific functions operable without Redis when standalone. Return-period trailing notifications are separate from the retained initial barrier. Leave migrations/admin CLI, explicit activation APIs, READONLY combined-viewer workflow and readiness finalizers synchronous unless their required barrier is implemented within the existing response contract.

Acceptance: update every matrix row with implemented source revision, regression/artifact evidence or explicit retained-sync disposition. No blanket rename. Verify nested scope admission independence and authorized parent-source precedence. No completed wave may rely solely on mocks of catalog writes.

### M6 — Validation and independent implementation review

Populate `artifacts/execution_evidence.md`. Run focused tests after each slice; complete substantive repository gates once changes settle. Update RQ dependency documentation, generated graph if drift is reported, and inspect a real job tree. Validate visible diagnostics through authenticated browser/download plus byte-preserving archive/restore under actual identities/mounts/umask. Check reconciliation capacity rather than assuming coalescing bounds distinct-project backlog.

Obtain independent correctness and security reviews; agents do not approve their own implementation. Close medium/high findings with post-fix confirmation. Update affected developer, operator and user docs to explain actual readiness/status and recovery. Retain limitations and distinguish local tests from environment validation.

### M7 — Handoff and separately authorized rollout

Record exact Python/native revisions, build artifacts and compatibility preflights. Inspect canonical deployment entry point before proposing rollout. Preserve existing identities, mounts and orchestration. Deployment is not included in scaffold authority. When separately authorized, verify live workflow, queue/tree and artifact readback before claiming incident resolved; repairing Jackson's runs is a distinct recorded action.

Rollback: stop new admission, reconcile/drain workers and preserve pending receipts/diagnostics. Restore synchronous producers only with compatible common publication/lifecycle guard; keep maintenance-ID sanitization through retention. No mixed-version publisher rollout without demonstrated coordination compatibility.

## Concrete Steps and Validation Commands

Run from `/home/workdir/wepppy`, using canonical wrappers and nearest instructions:

```bash
git merge-base --is-ancestor dc2b2ddbe HEAD
wctl run-pytest tests/query_engine --maxfail=1
wctl run-pytest tests/nodb tests/rq --maxfail=1
wctl check-rq-graph
wctl run-pytest tests --maxfail=1
python3 tools/check_broad_exceptions.py --enforce-changed --base-ref dc2b2ddbe
python3 tools/code_quality_observability.py --base-ref dc2b2ddbe
wctl doc-lint --path docs/work-packages/20261023_query_catalog_async_refresh
```

Select focused new/existing report, lifecycle and route tests before broader suites. Run `wctl run-stubtest <changed-module>` and `wctl check-test-stubs` if API/stubs change. Frontend edits require `wctl run-npm lint` and `wctl run-npm test`; this plan does not authorize an unnecessary frontend redesign. Run native tests/build per sibling guidance and record exact commands/results. After graph drift, use only `python tools/check_rq_dependency_graph.py --write`, then recheck. Capture failures and dependencies honestly; no arbitrary pass counts are promised.

## Interfaces and Dependencies

Proposed focused implementation locations (names may follow adjacent established patterns): `query_engine/catalog_refresh.py` for durable intent/status/barrier helpers; `rq/query_catalog_rq.py` for admission/worker; existing scheduler integration. Prefer cohesive small helpers over a generic queue framework. `request_catalog_refresh` is additive; synchronous update/activation retain signatures/returns. Filesystem receipts, status, attempt evidence and reserved job prefix follow the canonical contract exactly. Lifecycle/native files are coupled prerequisites, not optional later hardening.

No new service, queue, datastore, dependency or deployment topology. File coordination on existing shared storage is explicitly contracted. Registry/roots enumeration and companion consumers must be resolved in M0, not guessed.

## Idempotence and Recovery

All probes use isolated copies and unique namespaces unless explicitly authorized otherwise. Repeated admission coalesces; repeated acknowledgment replays safely; failures retain evidence. Never remove an external guard inode as cleanup. Preserve unrelated dirty files and generated Usersum index. Maintain the package tracker and this plan after every milestone. Contract changes discovered during execution require a new reviewed ancestor checkpoint before affected behavior changes.

## Artifacts and Acceptance Claims

Use `artifacts/execution_evidence.md` for status, exact commands, project IDs, timestamps, revisions and semantic readback. Record implemented, locally validated, environment validated, deployed, repaired and incident resolved separately. Persisted state/RQ success alone cannot prove output correctness. This package closes only after every selected migration row is implemented or explicitly retained synchronous, reviews are clear, and residual deployment/repair scope is accurately handed off.

2026-10-23 revision note: recorded completed implementation/review and segmented regression, the transactional enqueue metadata correction, and the terminal scientific failure. M4/M6 remain open because successful catalog behavior cannot substitute for the failed full-workflow acceptance criterion. All isolated model workers stopped; private diagnostic artifacts remain available for follow-up.

Commit/push handoff: user authorized committing and pushing the implementation. This checkpoint includes the reviewed task files and retained validation evidence; paired native commit is `47e51b8e73146872056b68934977db56d91c9119`. Earlier uncommitted-state notes are chronological. Scientific acceptance remains blocked, async rollout remains disabled, and no deployment or production repair is authorized by this push.

## 2026-10-26 resumed acceptance and compatibility plan

Preserve `/wc1/runs/qc/qcat-mill-creek-20261023` and its failure artifacts. Create
`qcat-mill-creek-20261026` from its scientific inputs using independent files,
excluding generated model outputs, admission/catalog state, run logs and inherited
job markers. Rebase NoDb paths with canonical fork helpers and reset fork metadata.
Record the exact binary/sidecar hashes and input comparison before submission.
Select only `wepp_261021`; preserve 184 years and 1908 hillslopes. Use scoped local
queues and process-local async settings so normal consumers are not reconfigured.
Validate raw daily uniqueness/calendar progression, full watershed completion,
finalizers, catalog convergence, report semantics and authenticated downloads.
No schema/data migration of existing projects is performed.

In parallel, retain read-only production native/protocol/identity/mount and
consumer-fleet evidence, bounded inventory/capacity measurements and a concrete
root/configuration/rollback proposal. Reconcile deployment chronology in package
status without treating deployed-but-disabled code as async acceptance.

2026-10-26 revision: refreshed deployment chronology and retained the strict clone-cache failure/recovery and production latency limitation while full model acceptance executes.

Revision (2026-10-27): reconciled the completed full deployment and bounded shared-batch pilot; retained the separate general-capacity hold and exact observation/retirement evidence limits. No runtime code or general enablement changed.

## October 28 execution sequence

Review and commit `artifacts/20261028_default_queue_contract_decision.md` with
canonical amendments first. Update `query_catalog_rq.py`, `_query_catalog_admission.py`,
`_query_catalog_pilot.py` and `tools/query_catalog_pilot.py` for default routing,
queue-bound compatibility and historical evidence retention. Update actual Redis
worker fixtures and add backlog/isolation/legacy regressions. Run focused tests,
`wctl check-rq-graph`, local live job-tree/artifact checks and broad pytest. Update
the queue catalog, operations guide and this plan/tracker with exact results.
Rollback local code through an ordinary revert; production queue migration is
separate, requires old-work drain, and must preserve receipts/ledger/pilot history.

Acceptance means jobs actually run on default with verified catalog artifacts
while batch backlog exists, default backlog defers admission, and incompatible
workers cannot execute. No production deploy or general enablement is claimed.

## November 6 combined production-cutover planning

The operator requests production notification deployment and this package's
cutover together. The [combined readiness plan](../../../20261105_production_notifications_catalog_cutover/notes/production-deployment-readiness.md#combined-notification-and-query-catalog-production-cutover)
records the current fleet/RQ prerequisite, flag staging, default-worker pilot,
proposed bounded general observation and independent rollback boundaries.
No production feature flags were changed during planning.

- [x] Repair the confirmed scheduler YAML batch/default mismatch and test the
  actual configuration-to-dispatch-to-admission boundary; preserve notification batch routing.
- [x] Publish reviewed correction and deploy compatible participants with general async disabled.
- [x] Complete fresh default-worker pilot and ordinary-arrival delay evidence.
- [ ] Review the full-root observation manifest and complete the general-cycle gate.

Discovery: the prior scheduler regression used a handwritten batch task and a
stub accepting any queue. The installed actual-YAML probe passed batch through
unchanged, and the admission guard rejected it before any Redis access. Direct
pilot success therefore cannot replace actual scheduler execution evidence.
Decision: repair to the already accepted default-queue contract, keep the shared
ledger/history, and use the existing merged service environment instead of adding
unnecessary Compose configuration layers. Outcomes: readiness findings retained;
production cutover and full-capacity acceptance remain pending.

November 6 execution checkpoint: the operator authorized the combined work
package and production deployment, superseding the earlier pilot-only authority
for this rollout. Candidate 8d079b41d is published; full suite 13,361 passed/281
skipped. wepp1/wepp2 canonical deployments completed with twelve real default
consumers, general async false and matching seven root locators/four namespaces.
wepp3 deployment is underway. Exactly two proven completed historical permits
were retired under independently reviewed guards; pilot history and ledger
identity remain intact. The deployment-owned catalog pause remains set. Default
pilot and complete reconciliation/ordinary-arrival observation were still open
at that checkpoint. The fresh default-worker pilot subsequently passed both
artifact waves on eight scopes, with actual ordinary model waits below 0.13 seconds.
All three initial deployments completed. General configuration is now staged true;
wepp1's second canonical deployment passed and wepp2 is building, while the owned
admission pause and scheduler hold preserve the transition boundary. General-cycle
acceptance remains open; reviewed monitoring must start only after convergence.
See the combined package tracker and independent security/correctness reviews
for the live execution and recovery evidence.


## Temporary Rocket batch-owner admission pilot

Use the Rocket NFS study `/wc1/query-catalog-validation/batch-owner-qh05IUvH/evidence` as the baseline. Under production arrival offsets, limiting two children reduced median active worker time from 24.3 to 15.9 worker-seconds but won only two of four burst-completion pairs. Simultaneous arrivals favored two in all four pairs. All 224 timed receipts and their catalogs passed peer readback. The fixture contained six Parquet inputs per child. The live flat-project study observed second protected sections up to 76 seconds, so large children still need coverage.

1. Specify the temporary policy in the query-catalog refresh and pilot contracts. Record two as a pilot parameter with its rationale and retirement condition in an ADR. Enable it explicitly for selected Rocket batch roots, initially off. Keep blocking filesystem guards and the existing global cap of seven subject to compatible-worker capacity and ordinary-work priority.
2. Apply it in the existing watched admission transaction before RQ enqueue. Count outstanding refresh bindings for the canonical filesystem guard owner (namespace plus relative owner path) across workers, path aliases and child scopes. Count reservations as well as started jobs. Resolve owner identity before the watched section and reuse existing binding scope/configuration for legacy entries. Exercise a mixed-version ledger and stage activation only after all enqueue participants enforce the rule. Use the existing terminal and uncertain-execution accounting.
3. Return an owner-capacity pending reason on saturation. Preserve the receipt and retry path; let the scheduler consider eligible work from other owners. Derive availability from outstanding jobs so completion opens a slot. Avoid a separate semaphore, persistent pause, retry-budget debit or a worker waiting for admission. Disabling the pilot restores ordinary admission on the next admission decision; existing jobs drain normally.
4. Extend the catalog panel in rq/info-details with the effective policy, per-owner outstanding count and capacity deferrals. Validate concurrent enqueuers on both hosts, alias identity, independent owners, retry after completion/failure, cancellation while execution is uncertain, scheduler progress past a saturated owner, and rollback with in-flight jobs. Test the real default-queue scheduler and workers on test batches with small and large children. Verify every receipt and query each published catalog from the peer.
5. Compare disabled/enabled matched windows. Primary measures are occupied worker-seconds per seven verified child refreshes and ordinary-job queue delay. Also record batch completion, oldest pending receipt, other-owner progress and worker compatibility. Require repeatable capacity savings and complete receipt drainage; roll back if receipts strand, ordinary work suffers or batch tails regress beyond the operator's accepted tradeoff. Retain permit, job and artifact evidence.
6. At migration, start wpc1 with its normal blocking policy and the Rocket limit disabled. Replay the same sibling schedules and larger children through the real queue on wpc1. Retire the override, parameter and temporary monitoring specific to the pilot once Rocket is drained unless wpc1 evidence justifies a new policy.

### Worker continuity during rollout

Land the admission code disabled and stage it with the next routine deployment that covers every admission producer. Model jobs can call request_catalog_refresh on default or batch workers, independently of scheduler reconciliation. Updating the scheduler alone cannot enforce a fleet-wide limit. Keep the activation setting in admission policy, outside the exact-match worker compatibility advertisement and serialized job configuration. Read it at admission time so activation and rollback require only a policy change.

Before activating, verify the deployed admission implementation on every producer, including both worker pools that run model jobs. Verify queued legacy jobs can execute across revisions. Account for existing outstanding refreshes and let an owner already above two drain through normal completion. Rehearse activation and rollback with ordinary default and batch jobs in flight. Verify the same workers remain registered, the in-flight jobs finish with their artifacts, the default and batch queues continue serving work, and receipt drainage resumes for deferred owners. Avoid a dedicated worker rollout for this temporary optimization. If routine deployment cannot preserve in-flight work, leave the pilot disabled until a suitable window or the wpc1 reevaluation.

Implementation checkpoint on November 21. The watched cap and admin monitoring
are implemented. Independent correctness and security reviews closed the
malformed selector and retained-scope findings. Disposable Redis and real RQ
scheduler/worker tests demonstrated cross-alias admission, other-owner progress,
receipt drainage and catalog readback. Fleet rollout and Rocket acceptance remain open.

November 22 revision records the production capacity verdict and distinguishes the mixed-release cycle from a future cap-specific trial.

November 22 revision adds the live visit experiment to distinguish confirmation delay from worker service time.

November 22 revision records the matched phase experiment and the fixed-budget replay of completion hints.

November 22 revision records the read-only writer and declaration audit requested before selecting a maintenance representation.

## Shared project asset declarations

Define each asset family once with a stable identifier, a producer-owned locator or naming function, its scope parameters, and any explicit parent projection. Put the shared interface below both consumers. Feature Export layer sources and dependencies reference asset identifiers; the query engine enumerates families eligible for its catalog. A producer uses the same locator when publishing or notifying a refresh. Keep existing public dataset keys as the names clients query.

Start with Feature Export's validated locator forms (`relpath`, `path_template`, `nodb_ref`). A template can resolve one selected contrast for an export; catalog enumeration also needs the owning producer's list of valid contrast IDs. A NoDb reference needs an explicitly supplied, read-only controller resolver. Asset location is separate from permission to open the resolved file.

Feature Export owns joins, geometry roles, required/optional inputs and dependency fingerprints. The query engine owns catalog visibility, freshness, schema verification and publication. A shared dependency marker can be required by an export without becoming a query dataset. Reuse the current access-scope checks for child overrides, authorized parent-backed inputs and relocated projects.

First migrate one fixed path (`watershed/hillslopes.parquet`) and the baseline/Omni uses of `loss_pw0.hill.parquet` in shadow mode. Compare each producer output with the current Feature Export resolution and the query engine's logical key and selected physical source. Include a normal project, a scenario override, a contrast and its explicitly parent-qualified export path. Verify the same export dependency fingerprint, catalog schema and query result. Parent visibility beyond the named qualified paths remains a compatibility decision. Retire duplicated path literals only after parity.

November 22 revision records the operator's consolidation direction and the first comparison for validating it.

2026-12-15 UTC revision. Recorded synchronous reader recovery after the December 14 report incident and retained local acceptance limits.
