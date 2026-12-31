# NoDb Agents Guide

This file captures the operational quirks of `NoDbBase` so debugging (and test
harnesses) stay consistent across agents.

Canonical behavioral contract:

* Follow [CLIGEN-01](../../docs/schemas/cligen-executable-selection-contract.md)
  for project generator selection. Preserve omission and pinning at creation.
  Bind the build before cleanup and propagate it to process workers.
  Keep raw generator outputs separate from active WEPP climate inputs.
  Apply [gridMET ordering](../../docs/schemas/cligen-executable-selection-contract.md#gridmet-temperature-ordering)
  to derived forcing only. Keep original Tmin for dew point clipping.

* The shipped Builder registry is a process-lifetime snapshot. Restart consuming processes after changing its deployment inputs. See [project-owned config section 7.2](../../docs/schemas/project-owned-config-contract.md#72-builder-creation).

* TOPAZ and WBT edge ID readiness follows “Subcatchment build completion” in
  `docs/schemas/rq-response-contract.md`.

* Soil transport selection and source tracking follow
  `docs/schemas/soil-data-source-provenance-contract.md`; preserve legacy XML and
  isolate explicit JSON caches by endpoint/profile/release.

* Follow `docs/standards/contract-first-change-standard.md`, including its finite
  canonical-authority set, conflict handling, and ancestor-checkpoint gate.
* `docs/schemas/nodb-persistence-concurrency-contract.md` is the authoritative
  lock/persistence/cache specification for `NoDbBase`.
* MOFE scenario generation follows `docs/schemas/mofe-management-artifact-contract.md`;
  regression evidence must read combined managements and prepared WEPP inputs.
  Cover edits regenerate managements; summary rebuild preserves canopy and both ground overrides.
  Applying configured cover defaults also regenerates once, including retries.
* Future MACA selection/default/member behavior follows
  `docs/schemas/maca-cmip5-selection-contract.md`; preserve the saved projection
  through parser rollback and generated/prepared climate readback.
* Project developer mode follows `docs/schemas/project-developer-mode-contract.md`;
  Ron activation takes the catalog lifecycle guard before its NoDb lock and fresh
  hydration. Archive/fork replacement uses incoming mode, with no sticky state.
* Uploaded soil preparation follows `docs/schemas/single-user-defined-inputs-contract.md`;
  preserve admitted versions and explicit hydraulic values through single/MOFE preparation.
* Generated hillslope, MOFE and channel soil inputs follow
  `docs/schemas/soil-horizon-boundary-contract.md`; preserve the explicit upload
  exception and validate emitted 200 mm boundaries before publication.
* WEPP input omission follows `docs/schemas/wepp-run-input-contract.md`:
  omitted kslast preserves saved state; explicit clearing remains supported.
* Roads repository baselines and project-owned overrides follow
  `docs/schemas/roads-parameterization-baseline-contract.md` and
  `docs/schemas/roads-settings-contract.md`. Unrutted strip geometry follows
  `docs/schemas/roads-unrutted-strip-contract.md`; preserve area readback and
  source-membership provenance without inferring switchback connectivity. `roads.nodb` owns retained template
  contents and overrides; generated soil/management files are readback evidence.
  Reset removes overrides against the bound baseline, not current repository
  defaults. Validate native input propagation and legacy binding/invalidation.
* Armored Bare follows `docs/ui-docs/contracts/armored-bare.md` and ADR-0179 with the proposed ADR-0180 spatial amendment.
  Keep SSURGO evidence independent of the selected management and verify reversibility in prepared inputs.

* Treatment soil class selection follows `docs/schemas/disturbed-treatment-soil-lookup-contract.md`:
  thinning prefixes use the effective thinning row in both soil writers; mulch
  retains burned base classes. Keep the shared suffix helper unchanged for RUSLE.
* The isolated [Disturbed OSS recipe](../../docs/schemas/disturbed-oss.md)
  binds Climate and Soils to the same verified project generation. Leave
  ordinary projects on their existing inputs and executable registry.
* Daymet acquisition artifact ownership follows the “Daymet acquisition source
  preservation” section of `docs/schemas/climate-parquet-lineage-contract.md`.
* Historic PRISM downstream climate eligibility and parent-file inheritance follow
  `docs/schemas/prism-downstream-eligibility-contract.md`.
* Specialized 9005/RAP preparation follows
  `docs/schemas/specialized-revegetation-consumer-contract.md`; preserve the bound
  reference science, exact cover years, canonical dates and archive-visible prior inputs.
* Applicable current canonical domain and shared/cross-cutting contracts are
  normative for UI-coupled NoDb inputs, mutation, persistence, and reload.
  Historical and archived plans are context only.
* Before an intended behavior change, complete the accepted contract-decision
  checkpoint and amend every applicable contract in its ancestor revision; then
  update NoDb code, tests, and this playbook. If code diverges from an unchanged contract, restore
  conformance and add regression evidence without rewriting normative behavior.
  If contracts conflict or intent is unclear, stop and ratify the resolution
  before editing implementation.

Continuous hillslope time budgets follow the [WEPP-WQ contract](../../docs/schemas/wepp-wq-contract.md#continuous-hillslope-time-limit).

For AgFields execution and native aggregation follow the [HBP routing contract](../../docs/schemas/pass-components-v3-contract.md#agfields-hbp-routing).

## Facade + Collaborator Standard

* Canonical Option-2 extraction guidance lives at
  `docs/standards/nodb-facade-collaborator-pattern.md`.
* Use that standard when refactoring a NoDb controller into collaborators while
  preserving facade contracts.
* Keep the extraction order consistent: input parser -> build
  router/orchestrator -> mode-specific builders -> scaling -> artifact export ->
  station/catalog resolution. For ranked lists and observation reuse follow
  [the station contract](../../docs/ui-docs/contracts/climate-station-ranking-contract.md#server-side-search).

## Task Start: `nodb/core` Bugfixes

* First-hop files:
  * `wepppy/nodb/base.py` (locking, serialization, cache behavior)
  * `wepppy/nodb/core/*.py` (controller-specific behavior)
  * `tests/nodb/` (unit/integration expectations for NoDb flows)
* Iteration checks:
  * `wctl run-pytest tests/nodb --maxfail=1`
  * `wctl run-pytest tests/nodb/test_base_unit.py tests/nodb/test_base_misc.py --maxfail=1`
* Handoff checks:
  * `wctl run-pytest tests --maxfail=1` (or document why not run)
* For shared fixtures, markers, and stub isolation expectations, read
  `tests/AGENTS.md`.

## Project Data / Schema Mutations (Required)

* Applies to lookup-table headers, NoDb keys, route payload contracts, and
  generated artifact schemas.
* Before edits, write a short downstream-impact and backward-compatibility plan.
  If operator intent is unclear, ask before mutating schemas.
* Prefer additive compatibility. Do not rename/remove user-visible columns or
  keys unless explicitly approved by the operator.
* Validation must include both:
  * regression tests for the mutated path, and
  * propagation evidence that mutations reach expected generated outputs (for
    disturbed flows, this includes `wepp/runs/*` artifacts when applicable).
* Update related docs in the same change set (`README`, `ENDUSER`, usersum/API
  docs as relevant).

## Locking & TTL Notes

* Every NoDb controller serializes state to `<wd>/<controller>.nodb` and keeps a
  distributed lock in Redis (`nodb-lock:<runid>:<relpath>`). The default TTL is
  read from `WEPPPY_LOCK_TTL_SECONDS` (6 hours if unset).
* Current implementation has no built-in heartbeat/renewal. Lock ownership is
  checked before persistence, but long critical sections that exceed TTL can
  still be contended by another participant after expiry.
* For TTL-sensitive tests, patch `LOCK_DEFAULT_TTL` or pass `ttl=` to `lock()`
  in targeted unit tests; do not assume additional TTL override helpers exist.

## Writer Ownership

* Prefer one writer per NoDb file during a concurrent orchestration phase.
  Parallel workers should write per-run artifacts or RQ metadata, and a
  dependency finalizer should consolidate them into shared NoDb state.
* Multiple writers are allowed when a finalizer cannot own the updates. Keep
  each write as a short transaction: acquire the lock, refresh durable state
  while holding it, apply an idempotent mutation, dump, and unlock.
* Different attributes or `_runs[run_id]` keys are not disjoint write scopes;
  NoDb serializes and replaces the entire controller.
* On `NoDbStaleWriteError`, discard the stale mutation base and reapply the
  operation to freshly loaded state. Never retry by dumping the stale object.
* The authoritative requirements and rationale are in
  `docs/schemas/nodb-persistence-concurrency-contract.md` under "Writer
  Ownership and Mutation Topology."
* Long-running derived builders may collect outside the lock and finalize only
  after fresh hydration, explicit relevant-input comparison, and allowlisted
  derived-field application. Conflicts must be explicit; generic whole-object
  merging is not permitted.

## Cache Refresh Semantics

* Instances are cached per working directory. Cache reuse is gated by on-disk
  `os.stat` signature checks (`mtime` + `size`); writable `getInstance()`
  refresh checks use strict signature comparison, while Redis/detached cache
  signature checks use mtime epsilon tolerance for precision drift.
  There is no SHA-256 digest gate in the current path.
* When a writable cached instance drifts from disk, `getInstance()` rehydrates
  and updates the cached object in place so existing references see refreshed
  attributes.
* Redis cache payloads are treated as a fast path, but stale-signature payloads
  are ignored and refreshed from disk.

Initial WEPP preparation reads opt into `_read_retry.initial_read_retry` for
bounded ENOENT/ESTALE recovery. Keep the context around initial controller loads
only; never enclose mutation or model execution. Required read errors retain
errno, optional absence returns None immediately, and scoped signature errors
must not authorize stale cache reuse. See the canonical persistence contract's
"Bounded Initial Preparation Reads" section and `tests/nodb/test_initial_read_retry.py`.

Cold disk hydration uses `_read_retry.read_text_snapshot`: text and tracked
mtime/size come from one opened descriptor. Never replace that version with a
later pathname stat after decoding. Atomic replacement may return the complete
old generation with its own signature; cache reuse/dump then refresh/reject it.
Read-time device/inode/size/mtime drift raises ESTALE through the existing
initial-read scope. Ctime alone is not a rejection: unlinking an old inode can
change ctime without changing its open bytes. See the canonical contract's
"Coherent disk-read versions" section.

## Failed Mutation State

Follow the canonical persistence contract's NFMS-01 section. Acquired failures
must recover held controller state from authoritative disk or block reuse; cache
eviction/signature invalidation alone is insufficient. Preserve direct `dump()`
precommit retry semantics, commit-aware recovery and existing bounded grouped
compensation. Stage prelock option/map flags locally, and reacquire nested aliases
after failure. New manual producers need the shared acquired recovery boundary.

## Persistence Semantics (Atomic Write Path)

* `NoDbBase.dump()` persists via temp-file write + `os.replace()` in the same
  directory, not in-place truncate/write. This is required so concurrent readers
  do not observe empty/partial JSON windows.
* Parent directory fsync can fail on NFS after replace (for example stale handle
  interruptions). Treat that as a durability warning path: the content replace
  may already be committed and should not be reclassified as a stale-write
  rejection.
* Replace failures must not poison `_nodb_mtime`/`_nodb_size`; signatures are
  assigned only after commit so retry attempts are not falsely rejected.
* Mode semantics:
  * rewrites preserve existing file mode,
  * first-create uses umask-derived mode (`0o666 & ~umask`).
* Regression coverage anchor:
  `tests/nodb/test_base_boundary_characterization.py` (atomic contention,
  legacy truncate deficiency characterization, replace-failure cleanup/retry,
  mode semantics, and ESTALE post-commit fsync behavior).

## Common Debug Hooks

* `lock_statuses(runid)` reports distributed-lock-derived lock status and
  normalizes legacy `locked:*` compatibility flags.
* `clear_locks(runid, pup_relpath=...)` and
  `clear_nodb_file_cache(runid, pup_relpath=...)` are the canonical recovery
  hooks for lock/cache cleanup during triage.
* `redis_lock_client` is expected to exist for tests that exercise locking; the
  test harness stubs the client when running without Redis.

## When Adding Features

* Make sure every new public helper is exported via `__all__` so tests can opt
  in explicitly.
* If you add behaviors that depend on environment variables, also expose a test
  seam so targeted pytest modules can simulate edge cases without rewriting
  global process state.

Artifact producers use `wepppy.query_engine.request_catalog_refresh` after publication. Managed asynchronous refresh is rollout-gated; standalone calls remain synchronous. Do not swallow durable admission errors. Keep query/report/finalizer readiness barriers synchronous; see `docs/schemas/query-engine-catalog-refresh-contract.md`.

## RedisPrep snapshots

RedisPrep is not a NoDbBase singleton. Follow
`docs/schemas/redisprep-snapshot-contract.md` and
`docs/dev-notes/redisprep-snapshot-recovery.md` for atomic ordered snapshot
publication, conditional restore, lifecycle fencing and split-store failures.
Use `update_metadata` for multi-field changes; do not rebuild the shared hash
field by field or delete unrelated live ownership.

Culvert per-run candidate/receipt lifecycle and legacy compatibility follow
`docs/schemas/culvert-stream-selection-contract.md`.

New culvert admissions resolve and persist original-stream outlets before pruning;
retain road-point coordinates separately and install the fixed outlet downstream.
See the selection contract for original_outlet_v1 and retained-policy compatibility.

PRISM 800 m Multiple revisions pass dated raw dew points to the native daily writer. See [Native hillslope dew-point revision](../../docs/schemas/prism-historic-climate-contract.md#native-hillslope-dew-point-revision) for the output and failure contracts.

WEPP-WQ mod state and scenario-local hillslope input preparation follow
`docs/schemas/wepp-wq-contract.md`. The executable selector remains available to ordinary runs.
