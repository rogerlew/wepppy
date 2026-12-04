from __future__ import annotations

import logging
import os
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, List
from uuid import uuid4

import redis
from .payloads import PayloadRoute

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from rq import Queue
from rq.exceptions import NoSuchJobError
from rq.job import Job, JobStatus
from rq.registry import DeferredJobRegistry, FailedJobRegistry, FinishedJobRegistry, StartedJobRegistry

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.status_messenger import StatusMessenger
from wepppy.rq.migrations_rq import migrations_rq
from wepppy.rq.run_sync_rq import DEFAULT_TARGET_ROOT, STATUS_CHANNEL_SUFFIX, run_sync_rq
from wepppy.rq.auth_actor import current_auth_actor
from wepppy.observability.correlation import current_correlation_id, normalize_correlation_id

from .auth import AuthError, require_jwt, require_roles
from .payloads import parse_request_payload
from .responses import error_response, error_response_with_traceback
from wepppy.rq.job_dependencies import reconcile_deferred_workflow
from wepppy.rq.job_id import new_rq_job_id
from wepppy.rq.submission_recovery import (
    RqSubmissionConflict,
    RqEnqueueVerificationError,
    recover_committed_enqueue,
    rq_submission_lock,
)
from .webhooks import reject_unsupported as reject_unsupported_webhook

logger = logging.getLogger(__name__)

router = APIRouter(route_class=PayloadRoute)

RUN_SYNC_TIMEOUT = int(os.getenv("RQ_ENGINE_RUN_SYNC_TIMEOUT", "86400"))
MIGRATIONS_TIMEOUT = int(os.getenv("RQ_ENGINE_MIGRATIONS_TIMEOUT", "7200"))
SOURCE_RUN_TOKEN_TTL = int(os.getenv("RQ_ENGINE_SOURCE_RUN_TOKEN_TTL", "86400"))
SOURCE_RUN_TOKEN_KEY_PREFIX = "rq:run-sync:source-token"
RQ_ENQUEUE_SCOPES = ["rq:enqueue"]
RUN_SYNC_RECEIPT_KEY_PREFIX = "rq:run-sync:receipt"
MIGRATION_SYNC_RECEIPT_KEY_PREFIX = "rq:migration-sync:receipt"


@contextmanager
def _redis_conn():
    conn = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
    try:
        yield conn
    finally:
        close = getattr(conn, "close", None)
        if not callable(close):
            return
        try:
            close()
        except (OSError, redis.exceptions.RedisError) as exc:
            logger.debug("rq-engine failed to close Redis connection", exc_info=exc)


def _as_iso(value: datetime | None, *, rq_timestamp: bool = False) -> str | None:
    if value is None:
        return None
    if rq_timestamp:
        # RQ timestamps are UTC; retain the existing offset-free wire shape.
        value = value.replace(tzinfo=None)
    return value.isoformat()


def _job_is_run_sync(job: Job) -> bool:
    name = getattr(job, "func_name", "") or ""
    return name.endswith("run_sync_rq") or "run_sync_rq" in name


def _serialize_job(job: Job, status_label: str) -> Dict[str, Any]:
    meta = job.meta or {}
    args = list(job.args or [])
    runid = meta.get("runid") or (args[0] if len(args) > 0 else None)
    config = meta.get("config") or (args[4] if len(args) > 4 else None)
    source_host = meta.get("source_host") or (args[1] if len(args) > 1 else None)
    return {
        "id": job.id,
        "status": status_label,
        "job_status": job.get_status(refresh=False),
        "runid": runid,
        "config": config,
        "source_host": source_host,
        "enqueued_at": _as_iso(getattr(job, "enqueued_at", None), rq_timestamp=True),
        "started_at": _as_iso(getattr(job, "started_at", None), rq_timestamp=True),
        "ended_at": _as_iso(getattr(job, "ended_at", None), rq_timestamp=True),
    }


def _resolve_job(redis_conn: redis.Redis, job_id: str, status_label: str) -> Dict[str, Any] | None:
    try:
        job = Job.fetch(job_id, connection=redis_conn)
    except NoSuchJobError:
        return None

    if not _job_is_run_sync(job):
        return None

    return _serialize_job(job, status_label)


def _collect_run_sync_jobs(redis_conn: redis.Redis) -> List[Dict[str, Any]]:
    queue = Queue(connection=redis_conn)
    registries = [
        ("queued", queue.get_job_ids()),
        ("started", StartedJobRegistry(queue=queue).get_job_ids()),
        ("failed", FailedJobRegistry(queue=queue).get_job_ids()),
        ("finished", FinishedJobRegistry(queue=queue).get_job_ids()),
        ("deferred", DeferredJobRegistry(queue=queue).get_job_ids()),
    ]

    jobs: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for status_label, job_ids in registries:
        for job_id in job_ids[:50]:
            if job_id in seen:
                continue
            seen.add(job_id)
            job_payload = _resolve_job(redis_conn, job_id, status_label)
            if job_payload is None:
                continue
            jobs.append(job_payload)
    return jobs


def _serialize_migration(record: Any) -> Dict[str, Any]:
    return {
        "id": record.id,
        "runid": record.runid,
        "config": record.config,
        "local_path": record.local_path,
        "source_host": record.source_host,
        "original_url": record.original_url,
        "pulled_at": _as_iso(record.pulled_at),
        "owner_email": record.owner_email,
        "version_at_pull": record.version_at_pull,
        "last_status": record.last_status,
        "archive_before": record.archive_before,
        "archive_after": record.archive_after,
        "is_fixture": record.is_fixture,
        "created_at": _as_iso(record.created_at),
        "updated_at": _as_iso(record.updated_at),
    }


def _load_migrations() -> list[Dict[str, Any]]:
    from wepppy.weppcloud.app import RunMigration, app as flask_app

    with flask_app.app_context():
        records = RunMigration.query.order_by(RunMigration.updated_at.desc()).limit(50).all()
        return [_serialize_migration(record) for record in records]


def _store_source_run_token(redis_conn: redis.Redis, source_run_token: str | None) -> str | None:
    normalized_source_run_token = (source_run_token or "").strip()
    if not normalized_source_run_token:
        return None

    source_run_token_key = f"{SOURCE_RUN_TOKEN_KEY_PREFIX}:{uuid4().hex}"
    redis_conn.setex(source_run_token_key, SOURCE_RUN_TOKEN_TTL, normalized_source_run_token)
    return source_run_token_key


def _cleanup_source_run_token(redis_conn: redis.Redis, source_run_token_key: str | None) -> None:
    if not source_run_token_key:
        return
    try:
        redis_conn.delete(source_run_token_key)
    except (OSError, redis.exceptions.RedisError) as exc:
        logger.warning("rq-engine failed to cleanup source run token key", exc_info=exc)


@router.post("/run-sync")
async def run_sync(request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        require_roles(claims, ["Admin", "Root"])
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine run-sync auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        payload = await parse_request_payload(
            request,
            boolean_fields={"run_migrations", "archive_before"},
            blank_false_fields={"run_migrations", "archive_before"},
        )
    except (UnicodeDecodeError, ValueError, RuntimeError) as exc:
        logger.info("rq-engine run-sync invalid payload: %s", exc)
        return error_response("Invalid payload", status_code=400, code="validation_error", details=str(exc))

    runid = payload.get("runid")
    if not runid:
        return error_response("runid is required", status_code=400)

    source_host = payload.get("source_host") or "wepp.cloud"
    target_root = payload.get("target_root") or DEFAULT_TARGET_ROOT
    owner_email = payload.get("owner_email") or None
    config = payload.get("config") or None
    source_run_token = payload.get("source_run_token")
    if source_run_token is not None:
        source_run_token = str(source_run_token).strip() or None
    run_migrations = payload.get("run_migrations", True)
    archive_before = payload.get("archive_before", False)

    try:
        with _redis_conn() as redis_conn:
            with rq_submission_lock(redis_conn, f"{runid}:migration-sync", lifecycle_key=runid) as lease:
                queue = Queue(connection=redis_conn)
                receipt_key = f"{RUN_SYNC_RECEIPT_KEY_PREFIX}:{runid}"
                shared_receipt_key = f"{MIGRATION_SYNC_RECEIPT_KEY_PREFIX}:{runid}"
                prior_job_ids = [
                    redis_conn.get(shared_receipt_key),
                    redis_conn.get(receipt_key),
                ]
                def belongs_to_migration_sync(candidate: Job) -> bool:
                    return (
                        (
                            str(getattr(candidate, "func_name", ""))
                            == f"{run_sync_rq.__module__}.{run_sync_rq.__qualname__}"
                            and tuple(candidate.args or ())[:1] == (runid,)
                        )
                        or (
                            str(getattr(candidate, "func_name", ""))
                            == f"{migrations_rq.__module__}.{migrations_rq.__qualname__}"
                            and len(tuple(candidate.args or ())) > 1
                            and tuple(candidate.args or ())[1] == runid
                        )
                    ) and str(candidate.origin) == str(queue.name)
                for prior_job_id in dict.fromkeys(prior_job_ids):
                    if isinstance(prior_job_id, bytes):
                        prior_job_id = prior_job_id.decode("utf-8")
                    if not prior_job_id:
                        continue
                    result = reconcile_deferred_workflow(
                        str(prior_job_id),
                        connection=redis_conn,
                        association=belongs_to_migration_sync,
                        root_association=belongs_to_migration_sync,
                        lease_checkpoint=lease.checkpoint,
                    )
                    if result.state in {"active", "mismatch"}:
                        raise RqSubmissionConflict("A run sync job is already active.")
                    lease.checkpoint()

                sync_job_id = new_rq_job_id()
                redis_conn.set(receipt_key, sync_job_id)
                redis_conn.set(shared_receipt_key, sync_job_id)
                lease.checkpoint()
                source_run_token_key = _store_source_run_token(redis_conn, source_run_token)
                meta = {"runid": runid}
                auth_actor = current_auth_actor()
                if auth_actor is not None:
                    meta["auth_actor"] = auth_actor
                correlation_id = normalize_correlation_id(current_correlation_id())
                if correlation_id is not None:
                    meta["correlation_id"] = correlation_id
                if source_run_token_key:
                    meta["source_run_token_key"] = source_run_token_key

                try:
                    if run_migrations:
                        sync_job = queue.create_job(
                            run_sync_rq,
                            (runid, source_host, owner_email, target_root, config),
                            timeout=RUN_SYNC_TIMEOUT,
                            meta=meta,
                            job_id=sync_job_id,
                        )
                    else:
                        sync_job = queue.enqueue_call(
                            run_sync_rq,
                            (runid, source_host, owner_email, target_root, config),
                            timeout=RUN_SYNC_TIMEOUT,
                            meta=meta,
                            job_id=sync_job_id,
                        )
                except redis.RedisError:
                    sync_job = recover_committed_enqueue(
                        redis_conn, sync_job_id, func=run_sync_rq,
                        runid=runid, origin=str(queue.name),
                        args=(runid, source_host, owner_email, target_root, config),
                    )
                    if sync_job is None:
                        _cleanup_source_run_token(redis_conn, source_run_token_key)
                        raise
                except RqEnqueueVerificationError:
                    raise
                except Exception:
                    _cleanup_source_run_token(redis_conn, source_run_token_key)
                    raise

                jobs_info: Dict[str, Any] = {
                    "sync_job_id": sync_job.id,
                    "job_id": sync_job.id,
                }
                job_ids = [sync_job.id]

                if run_migrations:
                    prefix = str(runid)[:2].lower()
                    wd = f"{target_root}/{prefix}/{runid}"
                    migration_job = queue.create_job(
                        migrations_rq,
                        (wd, runid),
                        {"archive_before": archive_before},
                        timeout=MIGRATIONS_TIMEOUT,
                        depends_on=sync_job,
                        meta=meta,
                        job_id=new_rq_job_id(),
                        status=JobStatus.DEFERRED,
                    )
                    pipeline = redis_conn.pipeline()
                    queue._enqueue_job(sync_job, pipeline=pipeline)
                    migration_job.save(pipeline=pipeline)
                    migration_job.register_dependency(pipeline=pipeline)
                    try:
                        pipeline.execute()
                    except redis.RedisError:
                        committed_sync = recover_committed_enqueue(
                            redis_conn, sync_job.id, func=run_sync_rq,
                            runid=runid, origin=str(queue.name),
                            args=(runid, source_host, owner_email, target_root, config),
                        )
                        committed_migration = recover_committed_enqueue(
                            redis_conn, migration_job.id, func=migrations_rq,
                            runid=runid, origin=str(queue.name), run_arg_index=1,
                            args=(wd, runid), kwargs={"archive_before": archive_before},
                        )
                        if committed_sync is None or committed_migration is None:
                            _cleanup_source_run_token(redis_conn, source_run_token_key)
                            raise
                        sync_job = committed_sync
                        migration_job = committed_migration
                    except RqEnqueueVerificationError:
                        raise
                    except Exception:
                        _cleanup_source_run_token(redis_conn, source_run_token_key)
                        raise
                    jobs_info["migration_job_id"] = migration_job.id
                    job_ids.append(migration_job.id)
                    jobs_info["job_ids"] = job_ids
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="job_active")
    except Exception:
        logger.exception("rq-engine run-sync enqueue failed")
        return error_response_with_traceback("Failed to enqueue run sync job", status_code=500)

    try:
        StatusMessenger.publish(
            f"{runid}:{STATUS_CHANNEL_SUFFIX}",
            f"rq:{sync_job.id} ENQUEUED run_sync_rq({runid})",
        )
    except redis.RedisError:
        logger.warning("Status publish failed after run-sync enqueue for %s", runid, exc_info=True)

    return JSONResponse(jobs_info)


@router.get("/run-sync/status")
def run_sync_status(request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request)
        require_roles(claims, ["Admin", "Root"])
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine run-sync status auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    try:
        with _redis_conn() as redis_conn:
            jobs = _collect_run_sync_jobs(redis_conn)
        migrations = _load_migrations()
        return JSONResponse({"jobs": jobs, "migrations": migrations})
    except Exception:
        logger.exception("rq-engine run-sync status failed")
        return error_response_with_traceback("Failed to load run sync status", status_code=500)


__all__ = ["router"]
