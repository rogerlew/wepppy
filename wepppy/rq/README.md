# wepppy.rq
> Redis Queue (RQ) workers plus task modules that orchestrate every WEPPcloud background workflow—from DEM prep and WEPP runs to Omni scenarios and CAO/Ash agents.  
> **See also:** `docs/prompt_templates/module_documentation_workflow.prompt.md` for the documentation standards applied here, `AGENTS.md` for repository-wide task conventions, and `docs/schemas/weppcloudr-render-execution-contract.md` for the deployment-neutral DEVAL render boundary.

## Overview
- Encapsulates the Redis-backed job system that powers WEPPcloud. Each module exports RQ-safe helpers that lock NoDb controllers, publish granular StatusMessenger updates, and emit structured `job.meta` so the UI can render progress trees.
- Ships the custom `WepppyRqWorker` class, lifecycle utilities (job inspection/cancellation), and a library of domain-specific tasks: WEPP execution (`wepp_rq.py`), end-to-end project prep (`project_rq.py`), Omni scenarios (`omni_rq.py`), PATH cost-effective runs (`path_ce_rq.py`), land/soil extracts, interchange migrations, DEVAL rendering via weppcloudR, and CAO/Ash agent sessions.
- Provides orchestration primitives shared by Flask routes and CLI scripts: queue setup (`redis_connection_kwargs`), task gating via `RedisPrep`/`TaskEnum`, and consistent timeout/logging behavior.

## Architecture & Workflow
- **Queues & worker class.** All jobs run on Redis DB 9 (`RedisDB.RQ`) and are consumed by `WepppyRqWorker`, a thin wrapper around `rq.Worker` that (a) sets `default_result_ttl=604800`, (b) attaches per-run log files, (c) handles SIGUSR1 cancelations, and (d) publishes job lifecycle events to `<runid>:rq`.
- **Status fan-out.** Tasks publish human-readable updates using `StatusMessenger`. Channels follow the `<runid>:<panel>` convention (`:wepp`, `:batch`, `:omni`, `:path_ce`, etc.) so the UI knows which dashboard panes to refresh. Long-running flows additionally trigger synthetic events (for example `TRIGGER omni END_BROADCAST`).
- **Job metadata + cancellation.** Parent tasks stash child job ids under `job.meta["jobs:{order},..."]`. The `cancel_job` module relies on this ordering to propagate stop commands; `job_info.py` walks the same tree when the UI needs a recursive status snapshot.
- **Transactional enqueue metadata.** Actor, correlation and profile metadata enter the enqueue transaction before queue publication, including caller-supplied Redis pipelines. Preserve explicit actor and valid correlation metadata; the active profile slug overrides a stale supplied slug. A failed WATCH transaction must leave neither an admitted job nor a metadata-only job hash. Workers must see metadata on first consumption, not depend on a later metadata save.
- **WEPP single-flight tracking.** WEPP submission routes retain the short-lived
  orchestration root as the status and cancellation receipt, and admission
  follows its `job.meta["jobs:..."]` descendants until executable work is
  terminal. Failed dependencies do not turn stranded deferred descendants into
  a permanent run lockout. All normal, watershed, prep-only, and no-prep WEPP
  entry points share this per-run guard.
- **RedisPrep integration.** Project-scoped tasks update `RedisPrep` timestamps (`TaskEnum.*`) to keep the progress bars in sync with what actually ran. New tasks must cooperate with these timestamps to avoid double-running expensive steps.
- **Deferred retry admission.** Controller submissions treat a recorded
  `deferred` receipt as superseded rather than active. Admission verifies the
  run and workflow lineage, cancels and detaches the complete deferred graph in
  a watched Redis transaction, saves a preallocated replacement receipt, and
  then enqueues that exact ID. Queued, started, and scheduled work still blocks
  overlapping submission.
- **Timeouts & observability.** Most jobs share a 12-hour timeout (43 200 s) to accommodate large WEPP runs. Modules fall back to deterministic logging (`cligen.log`, `render_deval_*.stderr`, etc.) so operators can debug failures outside of Redis.

Continuous watershed jobs receive an allowance of 0.05 seconds per hillslope-year through
1,908 hillslopes and 0.08 above that count, rounded up to whole hours, with a 12-hour minimum. Any larger
existing pipeline allowance is preserved. For example, 1,000 years over 1,908
hillslopes receives 27 hours. A 45-year run over 47,582 hillslopes receives 48 hours.
The full and watershed-only workflows both apply this policy. No-preparation
workflows read workload from the checked-out `wepp/runs/pw0.run`, so newer saved
settings cannot shorten that artifact's budget. Invalid workload fails before
child submission. Single-storm, hillslope and preparation limits are unchanged.

Operators can inspect the child job's `timeout` and `meta["watershed_timeout"]`
for years, hillslopes, source, binary and policy version. Existing queued or
failed jobs retain their stored timeout; automatic retry is not introduced.
See [WRT-01](../../docs/schemas/wepp-run-input-contract.md#continuous-watershed-runtime-budget-wrt-01)
and [ADR-0076](../../docs/adrs/ADR-0076-watershed-runtime-budget.md).

The same WRT-01 options apply to newly enqueued continuous
`run_omni_scenario_rq` and `run_omni_contrast_rq` leaves. Their coordinators
compute the budget once before child metadata or queue mutation; contrast
admission also precedes any hillslope rerun. Empty/skipped workflows do not read
unused workload. Omni coordinators, compilers and finalizers retain their fixed
allowances. See [WRT-02](../../docs/schemas/wepp-run-input-contract.md#omni-leaf-application-wrt-02).

## Module Guide
| Module | Primary entry points | Responsibility |
| --- | --- | --- |
| `rq_worker.py / rq_worker.pyi` | `WepppyRqWorker`, `start_worker()` | Custom worker class, logging hooks, SIGUSR1 cancellation, queue bootstrap helper. |
| `project_rq.py` | `test_run_rq` | Replaces the `-latest` copy, prepares pending inputs and executes WEPP inline. Each preparation stage checks its RedisPrep timestamp before starting. |
| `project_rq.py` | `build_channels_rq` | Applies WBT options and builds channels under the watershed lock. Required [conditioning diagnostics](../../docs/schemas/wbt-conditioning-diagnostics-contract.md) feed both job metadata and the completion trigger. |
| `project_rq.py` | `_enqueue_serial_subcatchment_tree` | Watches prior builds to find the active predecessor, then registers the new build and its completion receipt in one Redis transaction. |
| `project_rq.py` | `set_run_readonly_rq` | Holds the catalog lifecycle guard while refreshing pending parent and nested catalogs, setting read-only state, and verifying parent manifest creation. Thaw removes the manifest. |
| `project_rq_subcatchment_state.py` | WBT admission state helpers | Reads persisted jobs, dependencies, queue membership, and tail state for the admission transaction in `project_rq.py`. |
| `wepp_rq.py / wepp_rq.pyi` | `run_*_rq`, `compress_fn` | Hillslope/watershed execution, interchange doc generation, WEPP runner integration (single storm + batch). |
| `batch_rq.py / batch_rq.pyi` | `run_batch_rq`, `run_batch_watershed_rq` | Launches batched watershed runs via `BatchRunner`, tracks child jobs, emits Discord notifications when done. |
| `omni_rq.py / omni_rq.pyi` | `run_omni_scenario_rq`, `run_omni_scenarios_rq` | Executes Omni scenarios (optionally with job-pool concurrency), maintains dependency hashes, updates `Omni.scenario_run_state`. |
| `path_ce_rq.py / path_ce_rq.pyi` | `run_path_cost_effective_rq` | Runs the PATH cost-effective optimization flow and timestamps the result in `RedisPrep`. |
| `land_and_soil_rq.py / land_and_soil_rq.pyi` | `land_and_soil_rq` | Builds landuse/soils extracts for arbitrary extents, bundles them via `tar -I pigz`, returns the archive path. |
| `interchange_rq.py / interchange_rq.pyi` | `run_interchange_migration` | Generates WEPP interchange products (hillslope + watershed) and TotalWatSed summaries once the required outputs exist. |
| `weppcloudr_rq.py`, `weppcloudr_backends.py` | `render_deval_details_rq`, `DockerExecBackend`, `KubernetesJobBackend` | Validates run-scoped DEVAL requests and selects either the existing Compose Docker-exec adapter or an authenticated Kubernetes render-control-plane client. |
| `agent_rq.py / agent_rq.pyi` | `spawn_wojak_session` | Starts CAO/Ash (Codex Agent Orchestrator) sessions for Wojak, stores JWT/environment metadata in Redis, and kicks off bootstrap scripts. |
| `job_info.py / job_info.pyi` | `get_wepppy_rq_job_info`, `get_wepppy_rq_job_status` | Recursively inspects job trees for UI diagnostics (elapsed time, child states, aggregated status). |
| `cancel_job.py / cancel_job.pyi` | `cancel_jobs` | Stops a job plus all descendants by replaying the stored `job.meta["jobs:*"]` hierarchy. |

> **Note:** Every runtime module ships with a `.pyi` sibling. When adding new public helpers, update both files and run `wctl run-stubtest wepppy.rq.<module>` to keep the stubs honest.

### Job-status queue snapshot

`get_wepppy_rq_job_status()` may add an optional top-level `queue` object to a
successful status response. It is an advisory, current snapshot of the
one-based Redis-list position of the earliest queued member in the requested
registered job tree. The object contains `name`, `rank`, `jobs_ahead`,
`position_job_id`, `basis`, and `observed_at`; it is omitted for terminal or
non-queued trees, missing or mixed queue origins, and normal Redis/status
races. The traversal reads one ordered queue list per status calculation and
does not expose unrelated job metadata or fabricate a cross-queue rank.

## Quick Start / Examples

### Optional Discord configuration

Discord credentials are optional for task imports, including project forks,
WEPP, Omni, and batch jobs. If the optional client package is absent, its sender
is disabled. If the installed client cannot read its credential file because it
is missing or inaccessible, task imports log `Discord notifications disabled`
and continue without a sender. A configured client retains its existing behavior.
This import guard does not change delivery-time network error handling.

### Run a worker locally
```bash
wctl exec weppcloud bash -lc \
  "rq worker -u redis://$REDIS_HOST:6379/9 \
   --worker-class 'wepppy.rq.WepppyRqWorker' high default low"
```
- The worker class automatically listens for `SIGUSR1` so UI-driven cancelations take effect immediately.
- Use `rq worker-pool -n 8 -u redis://... --worker-class wepppy.rq.WepppyRqWorker high default low` when you need multiple OS processes on bare metal (see `wepppy/weppcloud/_baremetal/...` for full instructions).

### Enqueue a WEPP run from a shell
```python
import redis
from rq import Queue
from wepppy.rq.wepp_rq import run_watershed_rq
from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs

conn = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
q = Queue('default', connection=conn)
job = q.enqueue(run_watershed_rq, 'my-runid', wepp_bin='wepp_250915')
print("queued job", job.id)
```
- Jobs automatically log to `<run>/rq.log` and publish to `<runid>:wepp`.
- Generate preallocated RQ job IDs with
  `wepppy.rq.job_id.new_rq_job_id()`. It returns the canonical hyphenated
  `str(uuid4())` representation used by RQ itself. Never use `uuid4().hex` for
  an RQ job ID. Treat stored IDs as opaque exact strings when linking jobs,
  building URLs, or polling; legacy bare-hex IDs must not be reformatted.
- Store dependent job ids in `job.meta['jobs:<order>,...]` if you need cascading cancellation.

### Inspect or cancel a job tree
```python
from wepppy.rq.job_info import get_wepppy_rq_job_status
print(get_wepppy_rq_job_status(job.id))

from wepppy.rq.cancel_job import cancel_jobs
cancel_jobs(job.id)
```
- `cancel_jobs` walks the stored metadata and issues `send_stop_job_command` for running descendants before calling `Job.cancel()` on queued ones.

### Directory locks after cancellation

After cancellation stops a running job's writers, `WepppyRqWorker` releases
directory maintenance locks owned by that execution. This includes detached
CLIGEN writers and locks acquired in workhorse threads or forked process pools.
Queued cancellation does not clear another job's locks. NoDb controller locks
and legacy directory locks without execution identity retain explicit operator
recovery.

Stop acknowledgment and RQ's `stopped` status can precede cleanup. Operators can
inspect `Job.fetch(job_id, connection=...).get_meta(refresh=True)`:
`directory_lock_cleanup.state` is `not_requested`, `terminating_writers`,
`complete`, or `pending`. A pending receipt includes its reason; a complete
receipt lists `cleared_keys`. Redis diagnostic failures are logged with job and
execution identity and do not prevent local process termination. Retained locks
must not be cleared manually until their writers are confirmed stopped.

The supervisor uses Linux child-subreaper adoption and pidfds to stop and reap
detached descendants. The verified RQ scheduler is preserved. Missing process
inspection or uncertain ownership retains locks with diagnostics. A supervisor
with residual writers retires before taking another job; worker-pool replaces it
so an earlier execution's descendants cannot be attributed to a later one.
Whole-container death still requires existing expiry/operator recovery.

Each fork creates a fresh server-owned execution UUID, separate from the RQ job
ID. Directory lock payloads add `rq_job_id` and `rq_execution_id`; release
compares the complete payload atomically, including its token. This protects
replacement locks and retries of the same job. See the
[directory lock contract](../../docs/schemas/directory-maintenance-lock-contract.md).

Run focused guards with `wctl run-pytest tests/rq/test_directory_lock_cleanup.py`.
Unique-key real Redis scenarios run automatically when a Redis credential file
is configured, including normal development Compose runs. For other development
Redis configurations, explicitly enable them with:

```bash
wctl docker compose exec -T -e RQ_CANCEL_TEST_REAL_REDIS=1 weppcloud \
  /opt/venv/bin/pytest tests/rq/test_directory_lock_cleanup.py
```

The real tests use the scheduler-enabled worker, detached writers, immediate
lock reacquisition, Redis diagnostic faults, and crash/replacement-worker
recovery. They never flush Redis. Production rollout requires running the probe
under the worker container's identity and run mount, with
`RQ_CANCEL_TEST_RUN_PARENT` naming a writable disposable-run parent.

## Developer Notes

### WEPPcloudR execution backends

`WEPPCLOUDR_EXECUTION_BACKEND` accepts only `docker-exec` (the migration
default) or `kubernetes-job`. Compose keeps the existing `weppcloudr` container,
Docker socket, and mount topology; its command timeout is
`WEPPCLOUDR_COMMAND_TIMEOUT`. Both backends receive canonical `run_root` and
`active_root` values, retain protected bounded diagnostics under
`<active_root>/_logs/weppcloudr/`, and verify the final regular HTML artifact.

The Kubernetes selection uses the dedicated queue named by
`WEPPCLOUDR_K8S_QUEUE` (default `weppcloudr`). It requires an HTTPS internal
controller endpoint in `WEPPCLOUDR_K8S_CONTROL_PLANE_URL`, a workload-identity
token file in `WEPPCLOUDR_K8S_IDENTITY_TOKEN_FILE`, a digest-pinned image in
`WEPPCLOUDR_K8S_IMAGE`, the exact receipt namespace in
`WEPPCLOUDR_K8S_NAMESPACE`, and `WEPPCLOUDR_DEPLOYMENT_REVISION`. Workers submit a
strict request-v1 document and reconcile receipts; they never receive
Kubernetes credentials or arbitrary image/command/volume controls.

`WEPPCLOUDR_K8S_ACTIVE_DEADLINE` defaults to 600 seconds and
`WEPPCLOUDR_K8S_TERMINAL_BUDGET` defaults to 120 seconds. The outer
`WEPPCLOUDR_JOB_TIMEOUT` must cover their sum. The controller/deployment owns
pending timeout, hard admission, PVC mapping, resources, cancellation grace,
and the 1200-second post-collection TTL. This refactor supplies the pure,
injectable controller state machine, but not its durable-store, Kubernetes API,
or authenticated HTTP deployment adapters. Keep `kubernetes-job` disabled until
the separately reviewed deployment supplies and operates those controls.

- **Task structure.** Follow the established pattern: resolve `job = get_current_job()`, compute a status channel (`f"{runid}:panel"`), call `StatusMessenger.publish` for STARTED/COMPLETED/EXCEPTION, and `raise` so the worker records the failure. Timeouts default to 12 hours—set `timeout=TIMEOUT` for ordinary children. Continuous watershed leaves use `watershed_timeout_options` at pipeline entry, before any enqueue; preserve its metadata when adding fork lineage.
- **RedisPrep timestamps.** When a task materially advances a `TaskEnum`, call `prep.remove_timestamp(...)` just before the work starts and `prep.timestamp(...)` once it finishes. This keeps the dashboard in sync and prevents accidental short-circuiting the next time the run resumes.
- **Job dependencies.** Parent tasks (batch, omni, project) should save child job ids in `job.meta['jobs:{order},runid:{child_runid}] = child_job.id`. The ordering string is arbitrary but should remain stable so `cancel_job` and `job_info` can display the tree predictably.
- **Dependency graph automation.** When editing enqueue sites or dependency edges (`wepppy/rq/*.py`, `wepppy/microservices/rq_engine/*`, or rq-initiated route handlers), run `wctl check-rq-graph` before handoff. Regenerate artifacts with `python tools/check_rq_dependency_graph.py --write` when drift is reported.
- **Observed enqueue tracing (optional).** Set `WEPPPY_RQ_TRACE_ENQUEUE=1` to append runtime enqueue traces, then run `python tools/export_rq_observed_graph.py --write` to refresh `wepppy/rq/job-dependency-graph.observed.json`.
- **Status channels & UI triggers.** Use `StatusMessenger.publish(channel, f"rq:{job.id} TRIGGER <panel> <event>")` whenever the front-end needs to broadcast custom lifecycle events (for example, `BATCH_RUN_COMPLETED`, `OMNI_SCENARIO_RUN_TASK_COMPLETED`).
- **Testing.** Route-level tests under `tests/microservices/test_rq_engine_*.py` exercise the rq-engine APIs that enqueue these tasks. Run them via `wctl run-pytest tests/microservices -k rq_engine` before shipping changes to queue wiring. Worker-specific helpers (job_info/cancel_job) are covered by unit tests in the same suite; extend them when adding new metadata conventions.
- **Type stubs & linting.** Whenever you adjust task signatures, edit the companion `.pyi` and run `python tools/sync_stubs.py`. The existing modules already import `from __future__ import annotations` for forward references—maintain that style.

RQ targets exactly 2.12.0. Use status enum values and public started-registry
discovery, preserve legacy timestamp presentation and transactional metadata,
and leave native webhooks disabled/unexposed. See
[RQ migration and recovery](../../docs/dev-notes/rq-2-12-migration.md) for
compatibility rules, historical-state gates and rollback constraints.

## Further Reading
- `AGENTS.md` – operational expectations for RQ workers within the broader WEPPcloud stack.
- `docs/prompt_templates/module_documentation_workflow.prompt.md` – the workflow used for writing/maintaining documentation like this README.
- `wepppy/microservices/rq_engine/` – rq-engine endpoints that call into these modules; useful when tracing how user actions map to background jobs.

## Batch task boundary

See [Batch hillslope and watershed jobs](../../docs/dev-notes/batch-task-boundary.md)
for phase ownership, job-tree inspection, durable handoff records and retry.
