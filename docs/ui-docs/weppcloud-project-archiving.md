# WEPPcloud Project Archiving Details

> **See also:** [AGENTS.md](../../AGENTS.md) for RQ Background Tasks and Adding an RQ Background Task sections.  
> **Related:** [weppcloud-project-forking.md](weppcloud-project-forking.md), [controller-contract.md](controller-contract.md), [trigger-refactor.md](../mini-work-packages/completed/trigger-refactor.md)

## Introduction
The archiving system lets project owners capture point-in-time snapshots of a WEPPcloud run and later restore them. Archives are stored as zip bundles within each run's working directory, under an `archives/` subfolder. The front end provides a dedicated dashboard so users can trigger archiving, monitor progress over websockets, and restore previous snapshots without leaving the run.

## Dashboard UI
Template: `wepppy/weppcloud/routes/archive_dashboard/templates/rq-archive-dashboard.htm`  
Control: `wepppy/weppcloud/templates/controls/archive_console_control.htm`

- Uses `control_shell` + `status_panel` + `stacktrace_panel` (Pure UI macros).
- Accepts an optional 40-character archive comment (stored in zip metadata).
- Lists existing archives with comment, size, timestamp, download link, and Restore/Delete actions.
- Uses native `window.confirm` for restore/delete confirmation.
- Streams job progress into the status panel through the websocket channel `<runid>:archive`.
- Status panel renders job status + start/end timestamps via polling (`#rq_job` element).

Archive download links retain the existing public route shape under `/weppcloud/runs/{runid}/{config}/download/archives/{archive}.zip`. Current Docker/Caddy configuration routes exact archive ZIP delivery to the dedicated `download` microservice when that service is enabled, while archive listing, restore, delete, and non-archive browse/download behavior remain on `browse`.

## Front-End Orchestration
Script: `wepppy/weppcloud/static/js/archive_console.js`

- Uses StatusStream for live logs + trigger events (`ARCHIVE_COMPLETE`, `ARCHIVE_FAILED`, `RESTORE_COMPLETE`, `RESTORE_FAILED`).
- Uses `controlBase` (from `controllers-gl.js`) as a polling fallback for job status:
  - `set_rq_job_id(...)` starts polling `/rq-engine/api/jobstatus/<job_id>`.
  - `job:completed`/`job:error` dispatches funnel into the same handlers (idempotent guard).
  - Failure polling fetches `/rq-engine/api/jobinfo/<job_id>` to populate stacktrace.
- `setActiveJob(...)` is called on submit and when `rq_archive_list` reports `in_progress` so polling resumes after reloads.
- Fetches archive/restore/delete/list with `fetch` (requests are not routed through WCHttp).

## Blueprint
Module: `wepppy/weppcloud/routes/archive_dashboard/archive_dashboard.py`

- Blueprint name: `archive`.
- Routes:
  - `rq_archive_dashboard`: renders the dashboard template and ensures the user is authorized for the run.
  - `rq_archive_list`: returns JSON describing the run's archive zips (including comments). Creates `archives/` on demand, enumerates zip entries, and records `archive_job_id` state (so the dashboard can disable buttons while a job is running).

## RQ API
Module: `wepppy/microservices/rq_engine/fork_archive_routes.py`

- `archive` (POST): queues `archive_rq` and accepts an optional `comment` value (JSON or form) trimmed to 40 chars. Rejects missing runs, active `.nodb` locks, or an already running archive job (`RedisPrep.get_archive_job_id()`).
- `restore-archive` (POST): queues `restore_archive_rq`. Rejects missing runs, active locks, missing archive files, or a running archive job. Accepts `archive_name`.
- `delete-archive` (POST): synchronously removes a selected archive. Same guards as restore.
- Enqueue operations publish `ENQUEUED` status messages; deletes emit `Archive deleted: <name>` on the status stream.

## RQ Jobs
Module: `wepppy/rq/project_rq.py`

- `archive_rq(runid, comment)`: acquires the project-config amendment lock,
  recovers any pending amendment, and creates a timestamped zip under
  `archives/`. It excludes archive output plus the config amendment lock and
  pending journal, while preserving project-owned config and manifest bytes.
  It streams `Adding ...` status lines, emits completion/failure triggers, and
  always clears `archive_job_id` in Redis.
- `restore_archive_rq(runid, archive_name)`: validates the zip, then holds the
  same config lock while replacing project contents. It preserves the lock
  inode, ignores transaction-only members from older archives, expands project
  artifacts, and clears NoDb file cache. A restored owned config is used as-is;
  a legacy archive retains shared-defaults fallback.

## Additional Details
- Lock enforcement uses `wepppy.nodb.base.lock_statuses(runid)` to detect locked `.nodb` files before destructive operations.
- Archive + restore share a single websocket channel: `<runid>:archive`.
- Create, restore, and delete controls are mutually disabled while any archive
  mutation request or archive/restore job is active.
- Archive metadata comments are UTF-8 encoded and limited to 40 characters (zip comment constraint).
- Restore keeps `archives/` intact and blocks path traversal by validating zip entry destinations.
- Composite Omni run identities coordinate against the top-level project's
  config authority. Invalid or newer project manifests do not block restore;
  the reader reopens them in degraded mode with updates disabled.
- Dedicated archive download service health is observable through `download.complete` logs with status, bytes, duration, range metadata, request id, and sanitized archive basename.

## Directory permissions in restored snapshots

New snapshots retain ordinary directory modes and empty folders. Restore applies
private directory restrictions before writing payloads, then restores final
modes, so retained failed/intermediate attempts keep their directory privacy.
File modes and the restoring service's existing ownership behavior are unchanged.
Conflicting directory-mode records fail validation before current contents are
removed; inability to apply a recorded directory mode is a visible restore error.

Older ZIPs without directory-mode records still use the restoring process's
normal directory defaults. Their historical modes cannot be reconstructed from
filenames. This limitation does not mean their file bytes were omitted. The
[artifact observability standard](../standards/artifact-observability-standard.md#project-archive-directory-metadata)
defines the new and legacy behavior precisely.

## Restoring Omni scenarios and contrasts

Create the archive from the parent project and restore it there. The ZIP stores shared climate, watershed and other Omni inputs once. Restore recreates the relative links that let scenarios and contrasts read those inputs. It also restores shared Fortran contrast deck files. The normal freshness check can reuse a completed Forest contrast when its archived sources, selection and loss still match. An incomplete or stale comparison still needs a rerun. Protected declarative projects preserve their exact recorded bytes.

Older ZIPs that omitted the shared input links contain no record of which links existed. Restore cannot reconstruct those links from such a ZIP.
