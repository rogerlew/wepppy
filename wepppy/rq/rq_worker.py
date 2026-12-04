"""Custom Redis Queue worker that adds per-run logging and cancellation hooks."""

from __future__ import annotations

from wepppy.observability.safe_traceback import render_exception, safe_text
from wepppy.observability.safe_logging import current_profile, install as install_safe_logging
from wepppy.observability.secret_profiles import WORKER, worker_profile
import sys
install_safe_logging(worker_profile(tuple(arg for arg in sys.argv if arg in {"default", "batch", "fork-archive", "query-catalog"})))

import os
import time
from os.path import join as _join
from os.path import split as _split
from os.path import exists as _exists

import signal
import select

import logging

import json
from typing import Any, cast
from multiprocessing import Process

import redis
from wepppy.config.redis_settings import (
    RedisDB,
    redis_connection_kwargs,
    redis_host,
)
from wepppy.observability.correlation import (
    install_correlation_log_record_factory,
    normalize_correlation_id,
    reset_correlation_id,
    set_correlation_id,
)

import rq
from rq import Worker, Queue
from rq.command import handle_stop_job_command
from rq.defaults import DEFAULT_LOGGING_DATE_FORMAT, DEFAULT_LOGGING_FORMAT
from rq.job import Job
from rq.utils import now
from rq.registry import StartedJobRegistry
from rq.exceptions import NoSuchJobError

from wepppy.weppcloud.utils.helpers import get_wd
from wepppy.nodb.status_messenger import StatusMessenger
from wepppy.profile_coverage import load_settings_from_env
from wepppy.profile_coverage.runtime import (
    install_rq_hooks,
    reset_profile_trace_slug,
    set_profile_trace_slug,
)
from wepppy.rq.auth_actor import (
    install_rq_auth_actor_hook,
    reset_auth_actor,
    set_auth_actor,
)
from wepppy.rq import webhook_hooks
try:
    from coverage import Coverage
    from coverage.exceptions import CoverageException
except ImportError as exc:  # coverage is required for profile tracing
    raise RuntimeError("coverage.py must be installed for profile coverage") from exc

from uuid import uuid4


REDIS_HOST = redis_host()
RQ_DB = int(RedisDB.RQ)

DEFAULT_RESULT_TTL = 604_800  # 1 week

LOGGER = logging.getLogger(__name__)
install_correlation_log_record_factory()
PROFILE_COVERAGE_SETTINGS = load_settings_from_env()
if PROFILE_COVERAGE_SETTINGS.enabled and Coverage is not None:
    PROFILE_COVERAGE_SETTINGS.ensure_data_root(LOGGER)
    install_rq_hooks()

install_rq_auth_actor_hook()
webhook_hooks.install()


class JobCancelledException(Exception):
    """Custom exception raised when a job is cancelled."""
    pass


def _extract_runid(job: Job) -> str | None:
    """Best-effort runid extraction for jobs with positional or keyword args."""
    if str(getattr(job, "id", "")).startswith("query_catalog_refresh_"):
        # Catalog jobs authorize canonical project scopes themselves; never turn
        # their filesystem locator into an ordinary runid/logging path.
        return None
    if getattr(job, "func_name", None) in {
        "wepppy.rq.batch_rq.run_batch_hillslopes_rq",
        "wepppy.rq.batch_rq.run_batch_watershed_rq",
    }:
        # These tasks validate their composite leaf identity before run-tree
        # access. Preserve supplied metadata and defer run logging to the task;
        # args[0] is a batch name, not a leaf runid or authorized log location.
        return None
    if job.args:
        candidate = job.args[0]
        if isinstance(candidate, str) and candidate:
            return candidate

    if isinstance(job.kwargs, dict):
        candidate = job.kwargs.get("runid")
        if isinstance(candidate, str) and candidate:
            return candidate

    if isinstance(job.meta, dict):
        candidate = job.meta.get("runid")
        if isinstance(candidate, str) and candidate:
            return candidate

    return None


_FORK_STALL_MESSAGE = "Fork stopped because the file copy made no progress while waiting on storage."


class _ForkHorseStillRunning(Exception):
    """The signaled horse still exists after the automatic cleanup deadline."""


def _record_fork_stall(
    job: Job, execution_id: str, evidence: dict[str, Any], *, stopped: bool = False,
) -> bool:
    """Persist the decision on the exact active execution before signaling."""
    with job.connection.pipeline() as pipe:
        pipe.watch(job.key)
        raw_meta, status = pipe.hmget(job.key, ("meta", "status"))
        if not raw_meta or status != b"started":
            return False
        meta = job.serializer.loads(raw_meta)
        if meta.get("directory_lock_execution_id") != execution_id:
            return False
        meta["fork_stall"] = {
            "execution_id": execution_id, "code": "fork_copy_stalled", "phase": "rsync_copy",
            "samples": evidence["samples"], "stationary_seconds": evidence["stationary_seconds"],
            "state": "stopped" if stopped else "detected",
        }
        if stopped:
            meta["exc_string"] = _FORK_STALL_MESSAGE
        pipe.multi()
        pipe.hset(job.key, "meta", job.serializer.dumps(meta))
        pipe.execute()
        job.meta = meta
        return True


class WepppyRqWorker(Worker):
    """RQ worker that attaches run-scoped logs and supports SIGUSR1 cancellations."""

    def __init__(self, *args, **kwargs):
        from wepppy.nodb.persistence_events import initialize_project_commits
        initialize_project_commits()
        super().__init__(*args, **kwargs)
        self._fork_stall_policy = ("off", 0)
        if "fork-archive" in self.queue_names():
            from wepppy.rq.fork_stall import monitor_policy

            # Invalid enforcement settings must fail before the first dequeue.
            self._fork_stall_policy = monitor_policy()
        # Set the signal handler for SIGUSR1
        signal.signal(signal.SIGUSR1, self.handle_cancel_signal)

    def register_birth(self):
        super().register_birth()
        self.connection.hset(self.key, 'webhook_configuration', json.dumps({
            'protocol': 'rq-wh-01', 'environment': os.getenv('RQ_WEBHOOK_ENVIRONMENT', ''),
        }))
        from wepppy.rq.query_catalog_rq import catalog_worker_configuration
        self.connection.hset(self.key, "query_catalog_configuration", json.dumps(catalog_worker_configuration()))
        if os.getenv("WEPPPY_PROJECT_COMMIT_MODE", "disabled") == "postgres":
            from wepppy.rq.run_catalog_rq import deployment_identity
            self.connection.hset(self.key, "run_catalog_configuration", json.dumps({
                "protocol": 1, "database": deployment_identity(),
                "write_mode": os.getenv("WEPPCLOUD_RUN_CATALOG_WRITE_MODE", "timestamp_only"),
            }))

    def _start_scheduler(
        self,
        burst: bool = False,
        logging_level: str | None = "INFO",
        date_format: str = DEFAULT_LOGGING_DATE_FORMAT,
        log_format: str = DEFAULT_LOGGING_FORMAT,
    ) -> None:
        # A forked scheduler must not retain the supervisor's future blocking
        # dequeue socket: after supervisor SIGKILL it would consume an orphan job.
        # Leave the in-use pubsub connection and its subscription thread intact.
        self.connection.connection_pool.disconnect(inuse_connections=False)
        super()._start_scheduler(burst, logging_level, date_format, log_format)

    def run_maintenance_tasks(self) -> None:
        # Maintenance can fork a replacement scheduler without _start_scheduler.
        self.connection.connection_pool.disconnect(inuse_connections=False)
        super().run_maintenance_tasks()

    def _start_job_coverage(self, job: Job):
        if not PROFILE_COVERAGE_SETTINGS.enabled:
            return None
        slug = None
        if isinstance(job.meta, dict):
            slug = job.meta.get("profile_trace_slug")
        if not slug:
            LOGGER.info(
                "Profile coverage: job %s has no profile_trace_slug meta; skipping coverage.",
                job.id,
            )
            return None
        token = uuid4().hex
        ctx_token = set_profile_trace_slug(slug)
        kwargs = PROFILE_COVERAGE_SETTINGS.coverage_kwargs(slug, token)
        LOGGER.info(
            "Profile coverage: starting for job %s slug=%s data_file=%s context=%s",
            job.id,
            slug,
            kwargs.get("data_file"),
            kwargs.get("context"),
        )
        try:
            cov = Coverage(**cast(dict[str, Any], kwargs))
            try:
                cov.load()
            except CoverageException:
                pass
            cov.start()
        except Exception as exc:  # pragma: no cover - defensive logging
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/rq/rq_worker.py:110", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            reset_profile_trace_slug(ctx_token)
            LOGGER.warning(
                "Failed to start profile coverage for job %s (slug=%s): %s",
                job.id,
                slug,
                exc,
            )
            return None
        return cov, ctx_token, slug

    def _stop_job_coverage(self, state) -> None:
        coverage_state, ctx_token, slug = state
        try:
            coverage_state.stop()
            coverage_state.save()
        except CoverageException as exc:  # pragma: no cover - logging only
            LOGGER.warning("Profile coverage save failed for slug %s: %s", slug, exc)
        except Exception as exc:  # pragma: no cover - defensive logging
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/rq/rq_worker.py:128", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            LOGGER.exception("Unexpected error while saving coverage for slug %s: %s", slug, exc)
        finally:
            reset_profile_trace_slug(ctx_token)
        
    def perform_job(self, job: 'Job', queue: 'Queue') -> bool:
        """Override perform_job to capture PID/runid metadata and log to rq.log."""
        from wepppy.nodb.persistence_events import initialize_project_commits
        initialize_project_commits()
        self.default_result_ttl = DEFAULT_RESULT_TTL
        runid = _extract_runid(job)
        if not isinstance(job.meta, dict):
            job.meta = {}
        job.meta['pid'] = os.getpid()
        if runid is not None:
            job.meta['runid'] = runid
        job.save()

        auth_token = None
        correlation_token = None
        if isinstance(job.meta, dict):
            auth_actor = job.meta.get("auth_actor")
            if isinstance(auth_actor, dict) and auth_actor:
                auth_token = set_auth_actor(auth_actor)
            raw_correlation_id = job.meta.get("correlation_id")
            if isinstance(raw_correlation_id, str):
                correlation_id = normalize_correlation_id(raw_correlation_id)
                if correlation_id:
                    correlation_token = set_correlation_id(correlation_id)

        wd = None
        if runid is not None:
            try:
                wd = get_wd(runid)
            except Exception:
                # Boundary catch: preserve contract behavior while logging unexpected failures.
                __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/rq/rq_worker.py:151", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
                wd = None

        file_handler = None
        if wd and os.path.isdir(wd):
            try:
                from wepppy.observability.run_logging import RunFileHandler
                file_handler = RunFileHandler(_join(wd, 'rq.log'))
                self.log.addHandler(file_handler)
            except OSError:
                file_handler = None

        coverage_state = self._start_job_coverage(job)
        webhook_token = webhook_hooks.execution_started(job)
        original_perform = job.perform

        def protected_perform():
            if wd is not None:
                from wepppy.declarative.policy import require_queued_job
                require_queued_job(wd, job)
            try:
                return original_perform()
            finally:
                if getattr(self, "_fork_stall_monitor", None) is not None:
                    from wepppy.rq.fork_stall import copy_stop_requested

                    if copy_stop_requested():
                        # The task has unwound its retention and filesystem
                        # guards. Give its RQ supervisor the terminal stop.
                        os._exit(1)

        # RQ catches execution errors here and owns failed registry/result handling.
        job.perform = protected_perform
        try:
            print(f"Starting job {job.id}")
            return super().perform_job(job, queue)
        finally:
            job.perform = original_perform
            webhook_hooks.execution_returned(job, webhook_token)
            if coverage_state:
                self._stop_job_coverage(coverage_state)
            if auth_token is not None:
                reset_auth_actor(auth_token)
            if correlation_token is not None:
                reset_correlation_id(correlation_token)
            if file_handler:
                self.log.removeHandler(file_handler)
                file_handler.close()
                
    def handle_job_failure(
        self,
        job: Job,
        queue: Queue,
        started_job_registry: StartedJobRegistry | None = None,
        exc_string: str = '',
    ) -> None:
        """Publish job failure events while preserving the superclass behavior."""
        job_was_stopped = getattr(self, "_stopped_job_id", None) == job.id
        stalled = job_was_stopped and getattr(self, "_fork_stall_deadline", None) is not None
        if stalled:
            job.ended_at = now()
            exc_string = _FORK_STALL_MESSAGE
            try:
                _record_fork_stall(job, self._directory_lock_execution_id, self._fork_stall_evidence, stopped=True)
            except redis.RedisError:
                # RQ's result still carries the fixed stall reason if a parallel
                # metadata write wins before RQ records the terminal state.
                LOGGER.exception("Fork stop metadata unavailable job_id=%s", job.id)
        else:
            exc_string = safe_text(exc_string, source_profile=current_profile(WORKER))
        controlled_error = (
            job.meta.get("error")
            if isinstance(job.meta, dict)
            else None
        )
        if isinstance(controlled_error, dict):
            sanitized = safe_text(controlled_error.get("message") or "Controlled job failure", source_profile=current_profile(WORKER))
            super().handle_job_failure(
                job,
                queue,
                started_job_registry,
                exc_string=sanitized,
            )
            job.meta["exc_string"] = sanitized
            job.save_meta()
        else:
            super().handle_job_failure(
                job,
                queue,
                started_job_registry,
                exc_string=exc_string,
            )
        if stalled:
            # The stopped horse skips fork_rq's exception/finally path. The
            # receipt update checks the destination still belongs to this job.
            from wepppy.rq.project_rq import _set_fork_destination_outcome

            runid = job.args[0] if job.args else job.kwargs["runid"]
            target = job.args[1] if len(job.args) > 1 else job.kwargs["new_runid"]
            try:
                _set_fork_destination_outcome(job.connection, runid, target, job.id, "failed")
                StatusMessenger.publish(f"{runid}:fork", f"rq:{job.id} EXCEPTION {_FORK_STALL_MESSAGE}")
                StatusMessenger.publish(f"{runid}:fork", f"rq:{job.id} TRIGGER   fork FORK_FAILED")
            except redis.RedisError:
                LOGGER.exception("Fork stop destination notification unavailable job_id=%s", job.id)
        from wepppy.rq.batch_outcome import observe_failure, BatchReconciliationUnavailable
        try:
            observe_failure(job)
        except (BatchReconciliationUnavailable, ValueError, LookupError, OSError, redis.RedisError):
            # Worker notification is best-effort; polling repeats the same guarded reconciliation.
            LOGGER.exception("Batch failure observation deferred job_id=%s", job.id)
        if job_was_stopped:
            # RQ 2.12 blocks every stopped-parent edge. Preserve the approved
            # terminal observers without releasing strict scientific work.
            from wepppy.rq.job_dependencies import release_deferred_job_if_ready

            for dependent in Job.fetch_many(
                job.dependent_ids, connection=job.connection, serializer=job.serializer,
            ):
                if dependent is None or not dependent.allow_dependency_failures:
                    continue
                dependent_queue = Queue(
                    dependent.origin, connection=job.connection,
                    job_class=type(dependent), serializer=dependent.serializer,
                )
                release_deferred_job_if_ready(
                    dependent_queue, dependent, stopped_parent_id=job.id,
                )
        if isinstance(job.meta, dict) and isinstance(job.meta.get("fork_failure"), dict):
            # RQ's per-job failure callback is skipped when the work horse dies
            # (for example OOM/SIGKILL). Reconcile from the surviving supervisor.
            # Duplicate task-callback reports are suppressed by the receipt Lua.
            from wepppy.rq.fork_failure import report_fork_failure

            try:
                if job.get_status(refresh=True) == "failed":
                    report_fork_failure(job, job.connection, None, None, None)
            except redis.RedisError:
                LOGGER.exception("Could not inspect failed fork prerequisite job_id=%s", job.id)
        if isinstance(job.meta, dict):
            try:
                from wepppy.rq.project_rq import (
                    _WBT_ADMISSION_RECEIPT_KEY,
                    _release_subcatchment_tail,
                )

                if isinstance(job.meta.get(_WBT_ADMISSION_RECEIPT_KEY), str):
                    runid = _extract_runid(job)
                    if runid is not None:
                        _release_subcatchment_tail(
                            job.connection,
                            runid,
                            job.id,
                        )
            except redis.RedisError:
                LOGGER.exception(
                    "Could not release failed WBT subcatchment mutation tail "
                    "(job_id=%s)",
                    job.id,
                )
        StatusMessenger.publish('f{runid}:rq', json.dumps({'job': job.id, 'status': 'failed'}))
        print(f"Job {job.id} Failed")

    def handle_job_success(self, job: Job, queue: Queue, started_job_registry: StartedJobRegistry) -> None:
        """Publish job success events while preserving the superclass behavior."""
        super().handle_job_success(job, queue, started_job_registry)
        if job.get_result_ttl(self.default_result_ttl) == 0:
            job._webhook_zero_ttl_success = True
        StatusMessenger.publish('f{runid}:rq', json.dumps({'job': job.id, 'status': 'success'}))
        print(f"Finished job {job.id}")

    def handle_cancel_signal(self, signum: int, frame: object | None) -> None:
        """Handle SIGUSR1 by raising an exception to stop the job."""
        raise JobCancelledException("Job was canceled")
        
    def handle_exception(self, job: Job, *exc_info) -> None:
        """Publish exception details before delegating back to the superclass."""
        controlled_error = (
            job.meta.get("error")
            if isinstance(job.meta, dict)
            else None
        )
        if isinstance(controlled_error, dict):
            message = safe_text(controlled_error.get("message") or "Controlled job failure", source_profile=current_profile(WORKER))
            error_id = str(job.meta.get("error_id") or "")
            edge_ids = (
                controlled_error.get("details", {}).get("edge_hillslope_ids", [])
                if isinstance(controlled_error.get("details"), dict)
                else []
            )
            runid = _extract_runid(job)
            self.log.error(
                "Controlled RQ failure "
                "[error_id=%s job_id=%s runid=%s edge_hillslope_ids=%s]: %s",
                error_id,
                job.id,
                runid,
                edge_ids,
                message,
                extra={
                    "error_id": error_id,
                    "job_id": job.id,
                    "runid": runid,
                    "edge_hillslope_ids": edge_ids,
                },
            )
            job.meta["exc_string"] = message
            job.save_meta()
        else:
            # RQ 2.12's superclass formats raw diagnostics and includes job args.
            # Preserve its handler ordering/arguments, sanitizing before output.
            exc_string = render_exception(exc_info[1], source_profile=current_profile(WORKER))
            self.log.error("Worker %s: job %s raised an exception\n%s", self.name, job.id, exc_string)
            for handler in self._exc_handlers:
                fallthrough = handler(job, *exc_info)
                if fallthrough is not None and not fallthrough:
                    break
            job.meta['exc_string'] = exc_string
            job.save()
        StatusMessenger.publish('f{runid}:rq', json.dumps({'job': job.id, 'status': 'exception'}))
        print(f"Job {job.id} Raised Exception")


    def fork_work_horse(self, job: Job, queue: Queue) -> None:
        job._webhook_execution_id = self.execution.id if self.execution else None
        from wepppy.rq.directory_locks import prepare_containment
        from wepppy.runtime_paths.thaw_freeze import maintenance_lock_execution

        self._directory_lock_cancel_requested = False
        self._directory_lock_containment_error = None
        self._directory_lock_protected_children = {}
        try:
            scheduler_process = getattr(getattr(self, "scheduler", None), "_process", None)
            scheduler_pid = (
                scheduler_process.pid
                if scheduler_process is not None and scheduler_process.is_alive()
                else None
            )
            self._directory_lock_protected_children = prepare_containment(scheduler_pid)
        except (OSError, RuntimeError) as exc:
            # Cleanup boundary: cancellation still stops RQ, but uncertain
            # process ownership must never authorize directory-lock release.
            self._directory_lock_containment_error = safe_text(exc, source_profile=current_profile(WORKER))
            LOGGER.exception("Directory lock containment unavailable job_id=%s", job.id)
        with maintenance_lock_execution(job.id) as execution_id:
            self._directory_lock_execution_id = execution_id
            job.meta["directory_lock_execution_id"] = execution_id
            job.meta["directory_lock_cleanup"] = {"execution_id": execution_id, "state": "not_requested"}
            if webhook_hooks.binding(job) is None:
                job.save_meta()
            else:
                # Register the attempt before fork in the existing metadata
                # write, avoiding a separate notification round trip. Only the
                # tagged receipt error is isolated from computation failures.
                with job.connection.pipeline() as pipeline:
                    webhook_hooks.save_attempt_metadata(job, pipeline)
                    webhook_hooks.begin_attempt(job, pipeline=pipeline)
                    pipeline.execute()
            webhook_hooks.prepare_handoff(job)
            self._fork_stall_monitor = None
            self._fork_stall_deadline = None
            if (
                self._fork_stall_policy[0] != "off" and job.origin == "fork-archive"
                and job.func_name == "wepppy.rq.project_rq.fork_rq"
            ):
                from wepppy.rq.fork_stall import ForkStallMonitor

                self._fork_stall_monitor = ForkStallMonitor(self._fork_stall_policy)
            try:
                super().fork_work_horse(job, queue)
            except OSError:
                if self._fork_stall_monitor is not None:
                    self._fork_stall_monitor.close()
                webhook_hooks.close_handoff(job)
                raise
            webhook_hooks.parent_handoff(job)

    def kill_horse(self, sig: signal.Signals = signal.SIGKILL) -> None:
        if self._stopped_job_id is not None:
            self._directory_lock_cancel_requested = True
        super().kill_horse(sig)

    def maintain_heartbeats(self, job: Job) -> None:
        super().maintain_heartbeats(job)
        monitor = getattr(self, "_fork_stall_monitor", None)
        if monitor is None or self._stopped_job_id or self._directory_lock_containment_error:
            return
        decision = monitor.check(self.horse_pid)
        if decision == "observed":
            evidence = monitor.evidence()
            LOGGER.warning("Observed a stalled fork copy job_id=%s phase=rsync_copy samples=%d stationary_seconds=%s",
                           job.id, evidence["samples"], evidence["stationary_seconds"])
        if decision != "stop":
            return

        # The monitor holds the copy-phase lock until the receiver signal or
        # abort. Pin the workhorse so both grace periods follow this execution.
        horse_fd = None
        try:
            try:
                horse_fd = os.pidfd_open(self.horse_pid)
                if self._stopped_job_id or self.get_current_job_id() != job.id:
                    return
                evidence = monitor.evidence()
                if not _record_fork_stall(job, self._directory_lock_execution_id, evidence):
                    return
                if not monitor.stop_receiver():
                    return
                self._stopped_job_id = job.id
                self._fork_stall_evidence = evidence
                self._directory_lock_cancel_requested = True
                self._fork_stall_deadline = time.monotonic() + self.job_monitoring_interval
            except (OSError, redis.RedisError):
                LOGGER.exception("Cannot confirm fork stall stop job_id=%s", job.id)
                return
            finally:
                monitor.release_decision()

            # Let the workhorse unwind project/retention leases. If it stays
            # blocked, RQ's job-scoped group stop also covers the rsync family.
            if select.select([horse_fd], [], [], self.job_monitoring_interval)[0]:
                return
            super().maintain_heartbeats(job)
            handle_stop_job_command(self, {"job_id": job.id})
            self._fork_stall_deadline = time.monotonic() + self.job_monitoring_interval
            if not select.select([horse_fd], [], [], self.job_monitoring_interval)[0]:
                raise _ForkHorseStillRunning()
        finally:
            if horse_fd is not None:
                os.close(horse_fd)

    def monitor_work_horse(self, job: Job, queue: Queue) -> None:
        webhook_exited = False
        webhook_supervisor_token = webhook_hooks.execution_started(job)
        try:
            super().monitor_work_horse(job, queue)
            webhook_exited = True
        except _ForkHorseStillRunning:
            # The destination remains fenced by the live writer. Preserve this
            # horse PID for cleanup, retire its parent, and let the pool refill.
            self._stop_requested = True
            if job.stopped_callback:
                job.execute_stopped_callback(self.death_penalty_class)
            self.handle_job_failure(job, queue, exc_string=_FORK_STALL_MESSAGE)
            LOGGER.error("Retiring worker after fork copy stop deadline job_id=%s", job.id)
        finally:
            try:
                try:
                    self._cleanup_canceled_directory_locks(job)
                finally:
                    producers_gone = self._retire_if_writers_remain(job)
                    if webhook_exited and webhook_hooks.binding(job) is not None:
                        webhook_deadline = time.monotonic() + webhook_hooks.policy.HOOK_SECONDS
                        try:
                            # Preserve retirement; observe brief adopted helper
                            # exit within the approved incremental hook budget.
                            if not self._directory_lock_containment_error:
                                if producers_gone:
                                    # The existing retirement check already
                                    # positively observed no remaining writers.
                                    # Repeating /proc traversal costs milliseconds
                                    # per transition even for an empty hierarchy.
                                    from wepppy.rq.directory_locks import _verify_protected_children
                                    _verify_protected_children(self._directory_lock_protected_children)
                                else:
                                    producers_gone = webhook_hooks.producers_exited(self._directory_lock_protected_children)
                        except (OSError, RuntimeError):
                            producers_gone = False
                            LOGGER.warning("Webhook producer exit cannot be verified job_id=%s", job.id)
                        if producers_gone:
                            webhook_hooks.execution_exited(job, deadline=webhook_deadline)
                    for fd in self._directory_lock_protected_children.values():
                        os.close(fd)
                    self._directory_lock_protected_children = {}
            finally:
                webhook_hooks.close_handoff(job)
                webhook_hooks.supervisor_finished(webhook_supervisor_token)
                monitor = getattr(self, "_fork_stall_monitor", None)
                if monitor is not None:
                    monitor.close()
                    self._fork_stall_monitor = None

    def _cleanup_canceled_directory_locks(self, job: Job) -> None:
        if getattr(self, "_directory_lock_cancel_requested", False):
            from wepppy.rq.directory_locks import cleanup_stopped_execution, record_cleanup

            try:
                cleanup_stopped_execution(self, job)
            except (OSError, RuntimeError, ValueError, redis.RedisError) as exc:
                # Post-stop cleanup boundary: retain exclusion on uncertain
                # termination/Redis state and preserve RQ's terminal handling.
                LOGGER.exception("Directory lock cleanup failed job_id=%s", job.id)
                record_cleanup(job, self._directory_lock_execution_id,
                               "pending", reason=safe_text(exc, source_profile=current_profile(WORKER)))

    def _retire_if_writers_remain(self, job: Job) -> bool:
        from wepppy.rq.directory_locks import has_remaining_writers

        try:
            if not self._directory_lock_containment_error and not has_remaining_writers(
                self._directory_lock_protected_children
            ):
                return True
        except (OSError, RuntimeError):
            LOGGER.exception("Could not inspect residual writers job_id=%s", job.id)
        # Subreaper adoption survives job failure. Never attribute a crashed
        # execution's surviving descendants to the next job. The worker pool
        # replaces this supervisor; failed-job locks retain existing recovery.
        self._stop_requested = True
        LOGGER.error("Retiring worker with uncertain/residual writers job_id=%s", job.id)
        return False

def start_worker() -> None:
    """Start a worker that listens on the high/default/low queues."""
    conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
    redis_conn = redis.Redis(**conn_kwargs)
    qs = [
        Queue('high', connection=redis_conn),
        Queue('default', connection=redis_conn),
        Queue('low', connection=redis_conn),
    ]
    w = WepppyRqWorker(qs, connection=redis_conn)
    w.work()


if __name__ == '__main__':
    num_workers = 5
    workers = []

    for _ in range(num_workers):
        p = Process(target=start_worker)
        p.start()
        workers.append(p)

    for p in workers:
        p.join()
