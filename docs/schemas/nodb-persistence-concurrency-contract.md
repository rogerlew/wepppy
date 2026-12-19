# NoDb Persistence and Concurrency Contract

**Conformance pending.** The [Forest native contract](forest-native-contract.md#inputs-and-execution) takes precedence for its scope. Apply the native TOML, protected checkout, workload and stage admission rules for Rust. Preserve existing leases, locks and response shapes.

> Authoritative contract for `NoDbBase` lock ownership, cache hydration, and atomic `.nodb` persistence behavior.
> **See also:** `docs/schemas/rq-response-contract.md`, `docs/standards/rq-scoped-nodb-mutation-cache-guard-standard.md`, `docs/infrastructure/ui-rcds-nfs-vs-dev-nfs.md`, `tests/nodb/test_base_boundary_characterization.py`

## Normative Status
- This document is normative and authoritative for NoDb persistence/concurrency behavior.
- Requirement keywords `MUST`, `MUST NOT`, `SHOULD`, and `MAY` are interpreted per RFC 2119.
- If implementation and this contract diverge, either:
  - implementation MUST be corrected, or
  - this contract MUST be updated in the same change set.

## Scope
- Covers `wepppy/nodb/base.py` behavior for:
  - distributed lock acquisition/release,
  - cache and hydration semantics,
  - stale-write rejection,
  - atomic file persistence and cleanup behavior.
- Applies to all NoDb controllers inheriting `NoDbBase`.
- Does not redefine RQ/API payload schema (see `docs/schemas/rq-response-contract.md`).

## RedisPrep metadata boundary

RedisPrep does not inherit NoDbBase. Its live Redis authority, recovery snapshots
and pending RPS-01 repair are governed separately by the
[RedisPrep snapshot contract](redisprep-snapshot-contract.md). The singleton,
disk-authority and NFMS-01 rules below remain unchanged.

## Derived query catalog refresh (specified; implementation pending)

[Query-engine catalog refresh](query-engine-catalog-refresh-contract.md) governs
async-preferred metadata invalidation after artifact publication. Committed
NoDb/scientific artifacts, durable catalog refresh intent and consumer readiness
are separate outcomes. Do not hold controller locks for background catalog
scans, or mirror maintenance job ownership in NoDb files. Existing synchronous
callers retain their contracts until individually migrated with reader barriers.

## Run log descriptor lifetime

Run-file logging MUST hold a descriptor only during a record's serialized
open/append/flush/close operation, including direct and cached NoDb controllers.
Keep existing format, level, asynchronous delivery and non-file sinks. Preserve
constructor file creation/path validation, then immediately release its stream. A file
I/O failure MUST use sanitized diagnostics and MUST NOT terminate the listener
or prevent delivery to other sinks; logging MUST NOT recreate a deleted run
directory. Close the stream even when writing fails. RQ worker and migration
run-file sinks share this lifecycle rule. This removes idle NFS handles; it does
not provide cross-process exclusion between active logging and deletion.
Retained NFS handles during run deletion require explicit failure and manual
operator recovery; cleanup must not wait for handles or automatically restart
their owning processes. This does not change unrelated NoDb read-retry contracts.

Rationale: logger-retained handlers outlive NoDb cache membership and requests.
Closing only cached instances cannot release direct-constructor or remote-worker
handles. See the [support cleanup outcome](weppcloud-test-support-contract.md#run-cleanup-outcome).

## Canonical Storage Model

- Each NoDb controller persists to exactly one `.nodb` JSON file under the run working directory.
- The NoDb file is the durable state source of truth.
- Redis cache mirrors are performance accelerators and MUST be treated as non-authoritative mirrors.
- Redis decode/write failures are handled as best-effort paths; Redis read/connect failures may still surface to callers unless explicitly guarded by the caller path.

## Writer Ownership and Mutation Topology

### Preferred single-writer or finalizer pattern

- A workflow SHOULD designate one writer for each NoDb file during a concurrent
  orchestration phase.
- Parallel jobs SHOULD write disjoint per-job or per-run artifacts and record
  live job state in RQ metadata. A dependency finalizer SHOULD read those
  artifacts after the parallel jobs reach terminal states and perform the
  consolidated NoDb update.
- Updating different attributes or different keys in a controller dictionary
  MUST NOT be treated as disjoint storage. A NoDb dump serializes and replaces
  the whole controller payload, so independently hydrated writers can otherwise
  overwrite unrelated changes.
- Job identifiers or statuses that already have an authoritative orchestration
  source SHOULD NOT be redundantly written to the same NoDb file by multiple
  processes unless a compatibility contract requires the mirror.

This pattern keeps expensive work outside the shared commit path and makes
writer ownership observable. It is preferred, not mandatory: some workflows
cannot defer every state change to one writer.

### Long-running collect-then-finalize pattern

A long-running workflow MAY snapshot the persisted inputs that determine its
derived outputs, collect those outputs without holding the NoDb lock, and then
finalize them in a short lock transaction. The finalizer MUST rehydrate the
current durable controller while holding the lock and compare every relevant
input in the snapshot with the refreshed state before publishing results.

- If a relevant input changed, the finalizer MUST return or raise an explicit
  conflict/superseded outcome and MUST NOT publish the collected outputs.
- If relevant inputs are unchanged, the finalizer MUST apply an explicit
  allowlist of collected derived fields only; it MUST preserve unrelated fields
  from the refreshed controller.
- The collected result MUST NOT be a serialized whole-controller mutation base,
  and the finalizer MUST NOT perform a generic automatic object merge.
- Collection failure MUST leave the NoDb controller unmodified; the finalizer
  remains the sole persistence boundary for collected derived state.

This pattern is a specialized form of the bounded read-modify-write
transaction above. It does not weaken stale-write detection and does not
authorize retrying `dump()` on a stale object.

### Permitted multiple-writer pattern

Multiple processes or jobs MAY mutate the same NoDb file when a single writer
or finalizer is impractical. Each mutation MUST be implemented as a bounded,
conflict-aware read-modify-write transaction:

1. Perform expensive model execution, raster processing, remote access, and
   other preparatory work without holding the NoDb lock.
2. Acquire the distributed lock before establishing the persisted state that
   will be used as the mutation base.
3. Refresh or rehydrate the controller from the durable NoDb file while the
   lock is held, then apply only the intended mutation while preserving all
   unrelated fields from that refreshed state.
4. Keep the mutation idempotent, or give it a stable operation identity, so the
   entire transaction can be safely reapplied.
5. Persist atomically and release the lock promptly.

Multi-writer paths MUST also satisfy these failure rules:

- `NoDbAlreadyLockedError` MAY trigger bounded retry with backoff.
- `NoDbStaleWriteError` MUST discard the stale mutation base, reacquire the
  lock, refresh durable state, and reapply the operation from the beginning.
  Retrying `dump()` on the same stale object is prohibited.
- A mutation that cannot preserve unrelated concurrent changes or cannot be
  reapplied safely MUST fail explicitly instead of guessing at a merge.
- Cache invalidation, atomic replace, and stale-write detection are safeguards;
  none of them substitutes for explicit writer ownership and merge semantics.
- Regression coverage for a multi-writer path MUST exercise representative
  interleavings and prove that unrelated updates are not lost.

### Decision rationale

Single-writer aggregation is the default because it removes whole-object merge
contention from parallel execution. An absolute multi-writer prohibition is
rejected because some workflows require durable cross-process updates before a
finalizer can run. Uncoordinated or best-effort multi-writer dumps are also
rejected because locking the final dump does not repair a mutation based on an
object hydrated before another writer committed.

## Distributed Lock Contract
### Keying and ownership
- Lock key format MUST be `nodb-lock:<runid>:<relpath>`.
- `relpath` normalization MUST use forward slashes.
- Lock payload MUST include:
  - `token`,
  - `owner` (`<hostname>:<pid>`),
  - `acquired_at`,
  - `expires_at`,
  - `ttl`.
- Lock acquisition MUST write with Redis `SET key payload NX EX <ttl>`.
- Legacy hash fields (`locked:<relpath>`) MAY be mirrored for compatibility, but distributed lock keys are authoritative.

### Acquisition and failure semantics
- `lock()` on a writable run MUST:
  - attempt distributed lock acquisition,
  - raise `NoDbAlreadyLockedError` when lock is already held,
  - record local lock token on success.
- `lock()` on a `READONLY` run MUST fail explicitly.

### Unlock semantics
- `unlock()` without force MUST require matching local token ownership.
- `unlock("-f" | "--force")` MAY release a non-owned lock for operator recovery paths.
- If distributed lock key is already absent, `unlock()` MUST normalize legacy hash state to `false` and clear local token.

### TTL and non-goals
- Default TTL MUST come from `WEPPPY_LOCK_TTL_SECONDS`, fallback `21600` seconds (6 hours).
- Locking is cooperative and participant-scoped:
  - it coordinates writers that use `NoDbBase.lock()/locked()/dump()`,
  - it does not protect against out-of-band file mutation by non-participating processes.
- Locking currently has no built-in heartbeat/renewal; long-running critical sections SHOULD avoid exceeding TTL.
- Lock ownership is validated before persistence and not continuously revalidated during every write step; TTL expiry mid-operation remains a contention risk boundary.

## Hydration and Cache Contract
### `getInstance(...)` singleton semantics
- `getInstance(wd)` SHOULD reuse one in-process cached singleton per controller class and absolute working directory for writable paths.
- `readonly` and `ignore_lock` paths MAY bypass singleton cache insertion/reuse and return detached-style instances.
- Cached singleton reuse MUST be invalidated when on-disk signature differs from tracked signature.
- Signature comparison MUST include `(mtime, size)` checks.
- On signature mismatch, rehydration MUST replace stale cached instance state in place when needed.

### `load_detached(...)` semantics
- `load_detached(wd)` MUST bypass singleton cache insertion and logging initialization side effects.
- It MUST still enforce signature checks when using Redis cache payloads.

### Coherent disk-read versions (implemented)

Disk hydration MUST associate decoded bytes with the mtime/size of the same
opened descriptor. It MUST NOT tag those bytes with a later pathname stat taken
after decoding. A concurrent atomic replacement may return the complete earlier
generation with its own tracked signature; subsequent cache reuse and writes
still compare against current disk and refresh/reject that older generation.

Compare descriptor device, inode, size and nanosecond mtime before/after reading.
Observable drift raises `OSError(ESTALE)` through the existing initial-read retry
boundary; outside that opt-in boundary it propagates immediately. Optional ENOENT
still returns absence; permission and other required-read errors retain their
existing classification. This explicitly classifies detected read drift, without
adding a retry loop or changing the 120-second budget.

Do not reject an old open descriptor solely because ctime changed: an ordinary
atomic replacement removes its former directory entry and may change ctime
while its bytes remain a valid complete generation. Canonical producers remain
atomic, with monotonic mtime for same-size changes; this amendment does not
extend the supported writer contract to arbitrary in-place preserved-time edits.
The rationale and real replacement baseline are retained in the file-dependency
freshness execution package; payload/version association is durable governance.

### Redis cache usage
- Redis cache reads MAY be used before disk hydration.
- Corrupt cache payload decode failures MUST NOT block disk fallback.
- Stale cache payloads with signature mismatch MUST be ignored and refreshed from disk.
- Callers SHOULD treat transient Redis read/connect errors as operational incidents; some hydrate paths currently surface those failures directly.

## Persistence Contract (`dump`)
### Preconditions
- `dump()` MUST fail when distributed lock ownership is missing or token does not match.
- `dump()` MUST reject stale writes when tracked pre-write `(mtime, size)` does not match current on-disk signature, raising `NoDbStaleWriteError`.

### Atomic write protocol
- Persistence MUST use write-to-temp + atomic replace in the same directory:
  1. create temp file `.<target-basename>.*.tmp` under target directory,
  2. apply target mode (`existing mode` or first-create `0o666 & ~umask`),
  3. write payload, flush, `fsync(temp_fd)`,
  4. atomically `os.replace(temp_path, target_path)`,
  5. best-effort `fsync(parent_dir)`.
- This protocol exists to prevent readers from observing truncate/write partial JSON windows.
- Temp files MUST be cleaned up on failed writes/replaces.
- Internal signature (`_nodb_mtime`, `_nodb_size`) MUST update only after committed write.

### Monotonic signature enforcement
- For same-size rapid rewrites, implementation MUST enforce monotonic post-write mtime so detached stale writers remain rejectable.
- When monotonic mtime advancement cannot be guaranteed, `dump()` MUST fail with `NoDbStaleWriteError` rather than silently persisting ambiguous state.

### Best-effort post-write mirrors
- After a successful durable write, implementation SHOULD best-effort:
  - mirror serialized state to Redis NoDb cache,
  - update run `last_modified` metadata,
  - mirror `last_modified` into Redis lock hash.
- Failures in these mirrors MUST NOT reclassify a committed file write as failed persistence.

### Portable deployment observer (specified; implementation pending)

The [run catalog projection specification](run-catalog-projection-contract.md)
defines the planned replacement of the direct WEPPcloud timestamp import with
an optional, storage-neutral post-commit observer. Files remain authoritative;
lock ownership, stale-write rejection, atomic replacement, and existing Redis
mirrors are unchanged. Standalone-disabled integration must not import web/SQL
dependencies or attempt database access. Enabled-deployment SQL failures remain
observable post-commit mirror failures, never rollback of committed file state.

Ron commits additionally invalidate the rebuildable catalog; other NoDb dumps
retain only their existing last-modified semantics. READONLY and TTL have
separate producer boundaries. This amendment is part of the pending catalog
contract checkpoint, not a claim the observer is wired or deployed. The catalog
specification governs reconciliation/freshness and never grants SQL authority
over scientific project files.

## Why Temp Files Are Required
- Direct truncate/write is unsafe under concurrency because readers can observe:
  - empty file at open time,
  - partial JSON snapshots.
- The atomic replace protocol avoids this by publishing either:
  - previous complete payload, or
  - next complete payload.
- The prior truncate/write deficiency is intentionally characterized in
  `tests/nodb/test_base_boundary_characterization.py::test_legacy_truncate_write_window_can_raise_jsondecodeerror`.

## Why Redis Locking Alone Is Not Sufficient
- Redis lock correctness depends on all writers participating in the lock protocol.
- Lock expiry can allow a second writer while the first writer still runs if critical section time exceeds TTL.
- Filesystem-level atomicity and stale-signature validation are required in addition to lock coordination:
  - lock protocol prevents most concurrent writers,
  - stale-write guard rejects detached stale writers,
  - atomic replace prevents decode windows for readers.

## NFS Durability and Error Classification
- Parent directory `fsync` MAY fail on NFS after a successful `os.replace` (for example ESTALE-like conditions).
- When replace has committed and parent-dir fsync fails, implementation SHOULD treat this as a durability warning path, not a stale-write rejection by default.
- Stale-write checks depend on observed `(mtime,size)` signatures; NFS attribute-cache timing and metadata visibility latency can affect when competing writes become visible across clients.
- Operational triage for NFS anomalies and stale-handle symptoms is documented in:
  - `docs/infrastructure/ui-rcds-nfs-vs-dev-nfs.md`.

## Decoding Expectations and Failure Mode
- `.nodb` payloads MUST always be valid JSON-compatible `jsonpickle` payloads.
- `json.decoder.JSONDecodeError` at `line 1 column 1 (char 0)` is a high-signal indicator of empty/invalid payload ingestion and SHOULD trigger:
  - run-path artifact inspection,
  - cache/file consistency checks,
  - lock/write-path incident triage.

## Cache/Lock Repair Utilities
- `clear_nodb_file_cache(runid, pup_relpath=...)` MAY be used to clear stale Redis cache entries with run-root path safety checks.
- Lock clear utilities MAY normalize legacy hash flags and distributed lock keys for recovery operations.

## Required Regression Coverage
- Changes to lock/persistence behavior MUST maintain or extend targeted regression coverage in:
  - `tests/nodb/test_base_boundary_characterization.py`
- At minimum, coverage MUST include:
  - stale-write rejection,
  - atomic replace contention safety,
  - temp-file cleanup on failure,
  - signature behavior across same-size rewrites,
  - decode-window characterization guardrails.
- Baseline validation commands:
  - `wctl run-pytest tests/nodb/test_base_boundary_characterization.py --maxfail=1`
  - `wctl run-pytest tests/nodb/test_base_unit.py tests/nodb/test_base_misc.py --maxfail=1`

## Change Management
- Any change to lock semantics, signature checks, write protocol, or error classification MUST update this contract in the same change set.
- `wepppy/nodb/README.md` and `wepppy/nodb/AGENTS.md` pointers MUST stay aligned with this document.
- Root `AGENTS.md` repository contract pointers MUST include this contract.

## Implementation References
- `wepppy/nodb/base.py`
- `wepppy/nodb/README.md`
- `wepppy/nodb/AGENTS.md`
- `tests/nodb/test_base_boundary_characterization.py`

## Failed high-level mutation state (NFMS-01)

Implementation status: implemented locally; production deployment is separate.

A failed high-level mutation MUST NOT leave rejected or uncommitted state
available through the affected controller to later reads, unrelated successful
mutations, or generated-input preparation. Lock release and unchanged disk
signatures do not prove clean memory. This extends the previous lock/disk
contract to reuse of already-returned controller references.

### Ownership and recovery state machine

Before acquisition, failed acquisition MUST leave the legitimate owner's memory,
signatures and lock token untouched. Producers MUST stage proposed mutable
values outside the live controller or begin an owned mutation before changing
live fields; late lock acquisition does not protect earlier mutations.

After acquisition, an escaping operation or persistence exception MUST discard
uncommitted controller state. Before reuse, restore the same controller identity
in place from a coherent authoritative disk generation under appropriate writer
coordination, or make the affected instance explicitly unusable until that
recovery succeeds. Merely evicting a singleton or invalidating its signature is
insufficient for held references. Recovery MUST replace persisted state,
including nested values and newly added/deleted attributes. Shared failed-state
recovery MUST NOT merge rejected changes with durable data or write old entry
snapshots back to disk; separately authorized domain compensation is governed
by the composite-operation rule below.

Recovery MUST preserve owner-token fencing and MUST NOT overwrite another
same-process owner's active state. If ownership has been lost, do not release
the replacement owner's lock. Obtain safe coordination before restoration or
quarantine the failed instance without changing the replacement owner's object.
Concurrent singleton readers MUST NOT advertise dirty failed state as current.
Stale-write rejection remains an explicit conflict: recover the latest durable
generation and reapply an intended operation from that generation, never redump
the rejected stale object. Recovery may observe a newer committed generation;
it must associate decoded bytes with their own descriptor signature.

Atomic replacement is the commit boundary. An exception after replacement,
an explicit intermediate dump, or an earlier component commit MUST NOT cause
shared failed-state recovery to restore pre-commit memory or old disk bytes.
Separately authorized domain compensation remains subject to the composite rule. Recover the currently
authoritative generation if committed state cannot be trusted in memory.
Existing directory-fsync warnings and best-effort mirror classifications remain
unchanged. Validation, metadata, notification, unlock and post-dump-hook errors
must preserve this distinction. A returned exception is not proof of no commit.

When recovery fails (including missing, malformed or unreadable durable data,
Redis outage or lost ownership), the original operation failure MUST remain
diagnosable with observable recovery/cleanup context. The failed instance MUST
reject ordinary state reads, new mutations and persistence until safe recovery;
unchanged signatures or unavailable Redis cannot authorize dirty reuse. Allow
bounded explicit recovery after the fault clears. Do not introduce retry loops,
global cache clearing, force unlocks, or silently substitute partial records.
Cancellation and other escaping BaseException subclasses require the same
minimal cleanup boundary and MUST propagate; process death is outside in-memory
recovery guarantees.

### Reference, lifecycle and compatibility limits

Controller identity is preserved when recovery succeeds. References to nested
mutable values obtained before failure are invalid after recovery; arbitrary
external Python aliases cannot be transparently repaired. Audited consumers
MUST reacquire nested values from the recovered controller and MUST NOT reattach
or persist a rejected alias. Producers that mutate options before acquiring a
lock require local staging or a correctly placed owned mutation boundary.

Logging resources and declared transient fields are not persisted snapshots.
Recovery MUST preserve or deliberately rebuild their lifecycle without duplicate
listeners, leaked handlers, copied locks/clients or stale derived caches.
Runtime-only recovery metadata MUST NOT enter jsonpickle payloads. Successful
setters SHOULD NOT serialize/copy/reload state solely for rollback; any added
healthy-path cost requires representative controller measurements.

If first initialization fails before a durable file exists, preserve the
initialization error and make that failed object unusable; retry initialization
with a fresh object. Do not fabricate an authoritative empty record. Independent
optional reads still return absence as contracted. Fresh initialization,
present-empty, populated, supported legacy, detached and readonly/ignore-lock
reads retain their existing behavior. Detached writable objects have the same
failed high-level mutation guarantee; readonly objects still reject writes.
Existing coherent hydration and legacy decode hooks remain authoritative.

Low-level direct `dump()` retains explicit retry semantics for pre-commit I/O
failure: the caller may retry its intentionally retained payload while still
owning the lock and satisfying stale-write checks. This is not an aborted
high-level mutation. Manual high-level lock/mutate/dump/unlock producers MUST
establish an abort boundary for both body and persistence failures; unlocking
alone is insufficient. `dump_and_unlock()` is a high-level completion boundary.

Composite operations MUST classify each file's actual commit outcome. This
contract grants no new distributed rollback or reversal of published artifacts
or external actions. Existing explicitly bounded grouped compensation may remain
only while ownership and generation checks authorize it; it MUST NOT redump stale
entry snapshots over another writer's generation. After compensation succeeds or
fails, live state MUST match actual durable bytes or be unusable. Shared recovery
MUST NOT itself initiate compensation or double-apply controller-local rollback.

### Consumer and acceptance obligations

Apply this guarantee to `locked`, `nodb_setter`, high-level completion and
confirmed manual producers, including fresh-hydration helpers and BatchRunner
receipts. The Batch receipt next-read signature invalidation remains useful but
MUST also satisfy immediate held-reference safety. RQ scoped cache guards keep
their existing placement; they do not repair failed live mutations.

Regression evidence MUST use real serialized files, held singleton references,
scalar/nested/list/option mutations, unrelated follow-up saves, at least two real
controllers, and a manual producer. Exercise acquisition rejection, domain and
serialization errors, temp-write/fsync/replace failures, stale writes, ownership
loss, post-commit errors, intermediate commits and failed recovery followed by
safe recovery. Preserve direct-dump retry, legacy and optional-state tests.
Validate a reachable failure followed by accepted edits and actual preparation;
parse the exact executable input under `wepp/runs/` for accepted values.
Measure successful-path cost and repeated-failure resource lifecycle. Independent
correctness, security and QA review must distinguish tested coverage from
unresolved consumers and must not infer class-wide closure from base tests.

Rationale: eager authoritative recovery can repair held controller references
without healthy-path deep copies; explicit unusability is required when disk or
ownership prevents safe restoration. Cache eviction alone and shallow snapshots
cannot meet the outcome. Local staging is appropriate for consumers mutating
aliased options before acquisition. These mechanisms are bounded to failed
state reuse and do not change scientific values, on-disk schemas, lock TTL,
authentication, permissions or queue topology.

## Bounded Initial Preparation Reads (FORK-READ-01)

Implemented locally (2026-09-07 UTC); production rollout validation pending. Initial WEPP preparation
controller loading MAY opt into one 120-second filesystem-read budget under
[ADR-0049](../adrs/ADR-0049-fork-preparation-read-retry.md). Only ENOENT and ESTALE
from stat/open/read operations MAY retry, with 2-second exponential delays
capped at 10 seconds. No attempt is scheduled after budget exhaustion. Blocking
kernel I/O is not bounded by this application deadline.

Required disk loads MUST attempt the actual read and preserve the original
OSError errno and filename, rather than replace it with an exists()-derived
error. Optional missing controllers (allow_nonexistent) MUST still return None
immediately. Empty/malformed data, permissions, EIO, Redis errors and mutations
MUST NOT be retried. Outside this opt-in scope, reads retain zero retry delay.
Cache signatures, disk authority, locking and atomic writes remain mandatory;
within the scope a failed signature check MUST NOT authorize stale cache reuse.
Retry/recovery/exhaustion diagnostics MUST identify operation, errno, path,
attempts, elapsed time, host, run and job where available. This scope addresses
transient reads under fork activity without attributing causality to a host.

## Batch job receipt compatibility mirror

`BatchRunner.rq_job_ids` remains the compatibility mirror for batch status and
deferred recovery; root RQ metadata is authoritative. The two `run_batch_rq`
receipt sites use `BatchRunner.set_rq_job_id_fresh`: acquire the distributed
lock, hydrate durable disk state without the Redis payload fast path, check
controller identity, apply only the named key, dump once, and unlock. This is
an application of Writer Ownership and Mutation Topology, not a stale-write
retry or merge of independently mutated objects.

Retain external lock-token ownership while refreshing attributes. Failed
acquisition must not modify an existing owner's mutation signature. After an
acquired transaction fails, the NFMS-01 failed high-level mutation state section
requires immediate held-reference safety as well as safe next-read hydration.
Signature-only invalidation is insufficient. Never clear global caches. This
extension is implemented locally; production deployment is separate.

Save root finalizer linkage and release a ready deferred finalizer before the
compatibility receipt, so a receipt failure cannot skip RQ bookkeeping.
Named lock-contention/stale-write, I/O, and Redis errors remain logged receipt
failures. Unexpected errors, including untyped RuntimeError/RecursionError,
propagate through the RQ boundary. This keeps finalizer dependencies and Omni
linkage intact while preserving failure observability.

### Derived input byte verification (implemented)

PRISM climate revision and RAP analysis MUST compare actual input bytes at
collection and locked finalization. Required-file signatures include resolved
source path, size, mtime and an uncached SHA-256 read from a verified descriptor.
Size/mtime alone cannot detect restored-time rewrites. Retain mtime comparison
as the existing conservative transaction guard: a touch during collection may
still produce a superseded outcome. This is distinct from persisted accepted
scientific output currentness, where byte-equivalent metadata changes can be
irrelevant. Do not weaken rollback ownership checks to content equivalence.

This bounded amendment verifies only the existing main-path input set. Preserve
source-path provenance, configured years/bands, watershed selection and existing
controller comparisons. It does not claim complete raster dependency closure:
GDAL auxiliary files, nested VRT sources and virtual filesystem members require
a separate reviewed extension. Do not add a new raster format/path restriction
or treat one level of GDAL GetFileList as proof of complete native inputs.
Directory-backed native datasets (for example Zarr) retain their existing root
path/mtime/size transaction identity in this bounded wave, with an explicit
absent digest. Do not reject a valid directory-backed format or misrepresent
root metadata as a content digest; member verification belongs to raster closure.

Each file read MUST reject observable descriptor/path replacement, growth,
truncation or version drift with an explicit filesystem error. Hash at most the
captured size plus one byte. Do not cache these transaction-local hashes: each
build collects once and rechecks once, and correctness must not depend on stat
clock resolution. Existing atomic-producer/locking assumptions still apply;
a before/after snapshot cannot detect an arbitrary change-and-restore entirely
inside numerical processing. No new general writer-isolation guarantee is made.
Missing or unreadable required files fail explicitly; present empty files remain
hashable and existing numerical consumers retain their own validation.
There is no persisted signature migration. Existing NoDb stale-write, atomic
publication and rollback behavior remain mandatory.

## Declarative DEM v1 (conformance pending)

See the [bounded DEM contract](declarative-dem-v1-contract.md).
A declarative admission marker prohibits ordinary mutation while building and
after finalization; READONLY cannot be cleared through ordinary calls. Absent
markers retain existing behavior; malformed markers fail closed for mutation.
No general NoDb lock or catalog-write exemption is introduced.

## Land-use Parquet backfill eligibility

When the canonical land-use Parquet and a legacy `landuse.csv` are both absent,
derive backfill eligibility from
the persisted NoDb data that can generate the hillslope summary. Require a
nonempty set of hillslope assignments and a management summary for every code
used by those hillslopes. Use the same channel filter as the writer. Channel-only
assignments cannot produce hillslope Parquet. Support both flat state and the
`py/state` representation. Existing runtime-generated treatment keys are
eligible when their summaries are persisted. No current catalog lookup is
required for historical data.

Assignment-only, summary-only, empty, or mismatched state is incomplete for
this repair. Neither a dry run nor actual migration may generate Parquet from
that state. The run-page eligibility check keeps the failed run accessible for
retry. Preserve existing read and decode diagnostics and their error-state
routing. A malformed file is distinct from valid but incomplete state. Preserve
legacy CSV handling, normalization of existing Parquet, and schema-version
migration. This check verifies the persisted hillslope-to-summary associations.
It does not establish that a standalone build or replacement completed all stages.
