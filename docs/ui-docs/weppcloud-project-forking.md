# WEPPcloud Project Forking Details

> **See also:** [AGENTS.md](../../AGENTS.md) for RQ Background Tasks and Adding an RQ Background Task sections.  
> **Related:** [weppcloud-project-archiving.md](weppcloud-project-archiving.md), [controller-contract.md](controller-contract.md), [trigger-refactor.md](../mini-work-packages/completed/trigger-refactor.md)

## Introduction
The forking system clones an existing WEPPcloud run into a new run directory. The fork console lets users submit a fork job, monitor live status output, and open the new run after the job completes and WEPPcloud confirms the destination is visible. Forking can optionally "undisturbify" the run by clearing disturbance artifacts, rebuilding landuse/soils, and rerunning WEPP. It can also omit Omni scenario and contrast children while resetting the destination Omni controller to fresh state.

## Fork Console UI
Template: `wepppy/weppcloud/routes/fork_console/templates/rq-fork-console.htm`  
Control: `wepppy/weppcloud/templates/controls/fork_console_control.htm`

- Uses `control_shell` with a console-style status panel and stacktrace panel.
- Shows source run ID (read-only), an undisturbify checkbox, a `Skip wepp/runs and wepp/output` checkbox, a `Skip Omni Scenarios/Contrasts and reset controllers` checkbox, and submit/cancel controls.
- Disables and unchecks undisturbify when no usable SBS map is present, and
  Skip Omni when no configured scenarios/contrasts or retained child runs exist.
  Inline help explains each disabled option. Configured but unrun Omni work
  counts; empty collection directories alone do not. Existing derived SBS maps
  remain eligible when the original upload is missing.
- Emits bounded stage and heartbeat updates via the `<runid>:fork` StatusStream channel only while a job is tracked.
- Renders authoritative job status plus start/end timestamps in the status panel (`#rq_job`) via polling.
- Shows `Submitting fork job...` only while the submission request is pending.
  After acceptance, the log records `Fork job was submitted to the fork queue.`
  This past event remains in the log after dispatch; read the polled status for
  the current lifecycle state and the heartbeat for copy activity. Past-tense
  wording prevents retained submission history from implying the job is still
  waiting after it starts. Earlier serial fork/archive work may delay dispatch.
- Replaces copy-heartbeat text in a live status region instead of appending it to the console log.

## Front-End Orchestration
Script: `wepppy/weppcloud/static/js/fork_console.js`

- Reads run context from `data-fork-console-config` and the form.
- Preserves disabled checkbox state during bootstrap and explicitly submits
  disabled options as false, including when a stale query requested true.
  Restored jobs retain their original tracking regardless of current options.
- Submits the fork request with `fetch` to `/rq-engine/api/runs/<runid>/<config>/fork` with all three option booleans.
- Starts StatusStream on channel `fork` only after submission or session restoration and uses `controlBase` polling to keep job status authoritative:
  - `set_rq_job_id(...)` polls `/rq-engine/api/jobstatus/<job_id>` for status/started/ended timestamps.
  - Polling failures fetch `/rq-engine/api/jobinfo/<job_id>` to populate stacktraces.
  - WebSocket `FORK_COMPLETE`/`FORK_FAILED` triggers request immediate job-status reconciliation but do not terminate the UI by themselves.
  - Poll-origin `job:completed` begins destination-readiness reconciliation;
    `job:error` performs the idempotent failure transition.
- Checks the source-and-destination-authorized WEPPcloud readiness route once
  per second for at most 30 attempts after RQ success. The route also binds the
  exact finished `fork_rq` job to those run IDs. The load link appears only
  after the route sees the destination plus `ron.nodb`, `wepp.nodb`,
  `landuse.nodb`, and `soils.nodb`.
- Retains the tracked fork and presents a manual readiness retry if the bounded
  check is exhausted or a non-authorization transport error occurs.
- Stores source/config/job/destination identifiers (never tokens) in `sessionStorage` so same-tab reload restores polling.
- Reconciles status immediately on `visibilitychange`, `focus`, and `pageshow` after browser throttling or suspension.
- Retains at most 400 append-only messages and uses the shared StatusStream batched renderer; important lifecycle/error messages are discarded only after ordinary entries.
- Completion updates the console with the new run link; failure surfaces the status log + stacktrace panel.
- Auth failures (`401`/`403`, including stale session-tab cases) now trigger a reload/sign-in prompt instead of silently continuing with stale page state.
- Cancel uses `/rq-engine/api/canceljob/<job_id>` to request termination.

## Blueprint
Module: `wepppy/weppcloud/routes/fork_console/fork_console.py`

- Blueprint name: `fork`.
- Route:
  - `rq_fork_console`: renders the console template, parses the three optional boolean query parameters, and authorizes the run.
  - `fork_destination_readiness`: authorizes the source and destination runs,
    verifies that the finished fork job binds those exact run IDs, and reports
    whether WEPPcloud can resolve the destination's core root NoDb state. It is
    read-only and does not declare model-output readiness.

## RQ API
Module: `wepppy/microservices/rq_engine/fork_archive_routes.py`

- `fork` (POST): queues `fork_rq` for the source run.
  - Payload: form fields `undisturbify`, `skip_wepp_runs_output`, `skip_omni_scenarios_contrasts`, and optional `target_runid`.
  - Validates permissions (run owners, admin users, public runs, or ownerless runs).
  - Session tokens that cannot resolve to an authenticated user are treated as anonymous requests (public-run checks + CAPTCHA required).
  - Allocates a new run ID via `awesome_codename` when no target is supplied.
  - Registers the new run in the user database when owner/user context is available (authenticated `user` and authenticated `session` token classes).
  - Responds with `{ job_id, new_runid, undisturbify, skip_wepp_runs_output, skip_omni_scenarios_contrasts }`.

## RQ Jobs
Module: `wepppy/rq/project_rq.py`

- `fork_rq(runid, new_runid, undisturbify, skip_wepp_runs_output, skip_omni_scenarios_contrasts)`:
  - Holds the source project's config amendment lock across the copy and first
    recovers any pending config/manifest replacement. The destination therefore
    receives one byte-consistent project-owned config and manifest; configuration
    selection is not changed during fork. Composite Omni identities resolve this
    lock to their top-level project authority.
  - Uses `rsync -a --stats` to clone the run directory without publishing per-file or per-progress output.
  - **Remediation in progress (SURF-04A):** after rsync, normalize contract-listed legacy Omni child symlinks to
    destination-relative shared inputs. Targets are derived from link roles, so
    multi-generation forks do not retain dependencies on older runs; unrelated
    links remain unchanged and old targets are never followed or materialized.
    Dot-prefixed collection sidecars are ignored during link normalization.
  - Publishes copy stage transitions, a replaceable elapsed-time heartbeat every 10 seconds, and bounded final summary/error tails to `<runid>:fork`.
  - When `skip_wepp_runs_output=True` (or when `undisturbify=True`), excludes `wepp/runs` and `wepp/output` from content copy, then creates those directories in the destination run.
  - When `skip_omni_scenarios_contrasts=True`, excludes exactly `_pups/omni/scenarios` and `_pups/omni/contrasts`. If the project has an Omni controller, the fork recreates empty real collection and aggregate directories, resets only the destination Omni controller, clears its two completion timestamps, and invalidates copied query-engine catalog/cache. If `omni.nodb` is absent, the Omni reset is an explicit no-op and the fork continues.
  - An Omni-enabled source that has never created Omni child workspaces may legitimately lack
    `_pups` or `_pups/omni`. In skip mode the fork creates those missing real
    destination ancestors and continues; only an existing symlink, special
    entry, or non-directory ancestor is an error.
  - Remediation in progress (SURF-04A): in that skip mode,
    remove copied Omni contrast `wepp/runs` symlinks whose root targets were
    intentionally excluded; regular materialized contrast files remain
    unchanged.
  - Rewrites root `.nodb` paths, clears copied `_run_group`/`_group_name`
    identity for the interactive destination, removes copied Batch Runner
    `run_metadata.json`, and clears locks, `READONLY`, and `PUBLIC` markers.
  - When `undisturbify=True`, clears active SBS metadata without deleting copied SBS rasters, rebuilds landuse/soils, and enqueues WEPP; completion is emitted by
    `_finish_fork_rq` after WEPP finishes.
  - Emits `FORK_COMPLETE` on success and `FORK_FAILED` on failure.
  - **Remediation in progress (SURF-04A):** report success only after recognized Omni links validate inside the
    destination run.
- `_finish_fork_rq(runid)`: publishes the final completion trigger once dependent jobs finish.

## Fork Identity Compatibility and Regression Plan

An interactive destination fork must not retain batch-run identity from its source. For
each root-level `.nodb` payload, the destination contract requires `_run_group` and
`_group_name` to be absent or null even when the source is a Batch Runner leaf. Child
workspaces under `_pups/` are outside this normalization contract because they retain
their own orchestration identity. A copied `run_metadata.json` that identifies a batch
leaf is source execution metadata, not destination state, and must not remain active in
the interactive fork.

Compatibility is additive for ordinary forks: payloads with no batch identity remain
unchanged. Repair tooling must be dry-run-first, reject non-batch group identities,
validate an operator-supplied batch name when provided, create timestamped backups
before writing, update files atomically, and clear the destination's NoDb cache after a
successful repair. Source IDs, every root controller, and copied batch metadata must
name the same batch; incomplete or conflicting metadata fails before the first write.
If a later write fails, already-published root changes are restored atomically. If file
repair succeeds but cache invalidation fails, operators retry only cache invalidation
from the prepared, hash-verified backup manifest. This preserves model inputs and
outputs while changing only stale orchestration identity and copied batch execution
metadata.

Regression coverage must demonstrate that dry-run mode is non-mutating, apply mode
clears batch identity across root controllers, `_pups/` is untouched, mismatched group
identity fails before any write, batch `run_metadata.json` is backed up and removed,
and an already-repaired run is an idempotent no-op. The production acceptance check is
that `Ash.run_group` is unset and the ash route proceeds to WATAR enqueue rather than
returning the Batch Runner input-only response.

The alternative of changing only `ash.nodb` is rejected because the copied batch
identity affects other interactive controllers. Treating a primary-run URL as
authoritative while ignoring serialized group identity is also rejected because batch
leaf controllers depend on that identity inside their native Batch Runner context.

## Additional Details
- Status messages and triggers are published on the source run channel `<runid>:fork`.
- Fork worker completion is signaled by both StatusStream and polling.
  `/jobstatus/<job_id>` is authoritative for worker success; stream triggers
  accelerate reconciliation and guarded handlers prevent duplicate terminal
  flows. Worker success does not expose the load link until the WEPPcloud
  destination-readiness route succeeds.
- The new run ID is plain text while the fork is pending. Readiness adds the
  sole destination link to the console action panel.
- Operational thresholds and rationale are recorded in `docs/adrs/ADR-0021-fork-console-status-backpressure-thresholds.md`.
- Destination-readiness retry thresholds and rationale are recorded in
  `docs/adrs/ADR-0031-fork-destination-readiness-retry-budget.md`.

### Optional-state readiness and troubleshooting

The [fork-console contract](contracts/fork-console-contract.md) defines current
option availability and readiness rules. Capability inspection reads persisted
JSON without hydrating controllers or migrating source projects. It never
creates Omni or an SBS map just to enable a checkbox.

A completed fork with skip Omni selected and no Omni controller is ready when
the core destination files exist and optional Omni directories are absent or
real and empty. Existing Omni controllers still require the complete empty
reset directory structure. Unsafe entries and populated inconsistent state do
not pass. API clients and already-queued jobs retain their existing flags.

The October 6, 2026 Mariana incident was a false readiness rejection: the
worker skipped absent Omni correctly, while the old web check demanded Omni
reset files. Waiting or pressing retry could not satisfy that old predicate.
After this patch is deployed, an existing affected console can use **Check
project readiness** to obtain its link; it does not need another fork or a new
project. A readiness timeout otherwise means the 30 checks were exhausted, not
that the job is still copying. Inspect the exact job and destination state
before retrying or declaring a copy failure.

## Initial Read Recovery and Prerequisite Failures

Initial Wepp/Watershed reads in WEPP preparation tolerate ENOENT/ESTALE within a shared two-minute retry window
under [ADR-0049](../adrs/ADR-0049-fork-preparation-read-retry.md). No user action is
needed when a transient read recovers. Exhausted or permanent failures retain
the original filesystem error in operator diagnostics; the fork log identifies
the failing child job without exposing raw filesystem paths.

Fork WEPP pipeline children carry server-generated root/source/target lineage
and a failure callback. `wepppy/rq/fork_failure.py` verifies the fetched root,
registered child, and current destination receipt, then atomically stores failure
and publishes `FORK_FAILED` using the shared Redis server. The worker supervisor
also invokes guarded reporting for abrupt work-horse failures. Strict downstream
jobs remain blocked and siblings are allowed to finish. While siblings are
active, the console continues authoritative polling; after they quiesce, the
aggregate becomes failed even if the finalizer remains deferred. A finished
parent alone does not mean undisturbify outputs are ready.

This implementation does not rerun existing failed forks. Operators should
inspect the reported failing child and verify inputs before recovery. See the
[incident and operator notes](../infrastructure/ui-rcds-nfs-vs-dev-nfs.md#production-incident-fork-preparation-file-visibility-failures-2026-09-06)
and [RQ contract](../schemas/rq-response-contract.md#fork-prerequisite-failure-reporting-fork-read-01).


## Opening the destination during recovery

The destination URL shows an authorized status page while the core project
files are being copied. After copying, the owner can open the project and
see whether the fork is still processing or which step failed. The details
link opens the specific fork attempt. The source console link is available
to viewers who can also open the source project.

Query-backed results are unavailable while the fork is incomplete. Once
the fork finishes, open GL Dashboard from the project header or WEPP Reports.
If the dataset catalog is still preparing, the dashboard waits and displays a
status message. If a result cannot load, **Retry** checks the catalog again. Opening the
destination or retrying catalog readiness does not submit WEPP work.

[Destination project page contract](contracts/fork-run-page-contract.md)

## Read-only storage during fork setup

If the fork console says the project is under `/geodata/weppcloud_runs`
and the worker has read-only access, send the project ID and error ID to
a WEPPcloud administrator. Ask them to move the project to `/wc1/runs`
before you retry. Skipping WEPP outputs does not bypass the lock.

For other locations, ask the administrator to check write access to the
directory named in the error. The project and lock directories can differ.
The live log hides paths. The console summary uses the controlled message
from job information and includes recognized storage locations.

Operators can check the worker's view of the source, destination and
coordination mounts. Keep the lock files in place. Verify both project and
catalog locking after any authorized migration. For unrecognized storage
roots, use the error ID and job ID to investigate without exposing private
paths. See the [fork failure contract](../schemas/rq-response-contract.md#read-only-fork-storage).
