from __future__ import annotations

from wepppy.query_engine.catalog_refresh import (
    ForkCopyWriterConflict, catalog_lifecycle_guard, invalidate_catalog_incarnation,
)

import logging
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
import fcntl
import shutil
import stat
import time
from os.path import exists as _exists
from typing import Any, Callable, Mapping
from contextlib import ExitStack, contextmanager

import redis
from .payloads import PayloadRoute, request_payload
from wepppy.request_payload import RequestPayloadError

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from rq import Queue
from rq.exceptions import DeserializationError, NoSuchJobError
from rq.job import Job
from rq.registry import (
    CanceledJobRegistry,
    DeferredJobRegistry,
    FailedJobRegistry,
    FinishedJobRegistry,
    ScheduledJobRegistry,
    StartedJobRegistry,
)

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.config.secrets import get_secret
from wepppy.nodb.base import lock_statuses, run_replacement_guard
from wepppy.nodb.core import Ron
from wepppy.nodb.single_input_policy import single_input_uploads_enabled
from wepppy.rq.single_input_admission import require_idle
from wepppy.nodb.redis_prep import RedisPrep
from wepppy.nodb.status_messenger import StatusMessenger
from wepppy.rq.job_id import new_rq_job_id
from wepppy.rq.job_dependencies import reconcile_deferred_workflow
from wepppy.rq.submission_recovery import (
    RqEnqueueVerificationError,
    RqSubmissionConflict,
    SubmissionLease,
    prepare_redisprep_job_id,
    rq_submission_lock,
)
from wepppy.rq.project_rq import _finish_fork_rq, archive_rq, fork_rq, restore_archive_rq
from wepppy.rq.wepp_rq import (
    WeppSingleFlightConflict,
    bootstrap_enable_rq,
    _wepp_job_targets_run,
    ensure_no_active_wepp_job,
    reconcile_deferred_wepp_jobs,
)
from wepppy.microservices.vector_upload_normalization import (
    RetentionActor,
    RedisScopeLeaseFactory,
    VectorUploadError,
    acquire_retention_maintenance_lease,
    begin_retention_rebuild_obligation,
    complete_retention_rebuild_obligation,
    reconcile_retention,
    retention_rebuild_obligation_pending,
)
from wepppy.microservices.vector_retention_lifecycle import retained_tree_operation, retained_tree_repair_pending
from wepppy.weppcloud.utils.helpers import get_primary_wd, get_run_owners_lazy, get_wd
from wepppy.weppcloud.utils.runid import generate_runid

from .auth import AuthError, authorize_run_access, require_jwt, _normalize_roles
from .openapi import agent_route_responses, rq_operation_id
from .payloads import parse_request_payload
from .responses import error_response, error_response_with_traceback
from .webhooks import reject_unsupported as reject_unsupported_webhook

logger = logging.getLogger(__name__)


class ArchiveAdmissionUnavailable(RuntimeError):
    """Archive receipt reconciliation or enqueue storage is unavailable."""


def _repair_private_archive_deletion(
    *,
    wd: str,
    runid: str,
    archive_path: str,
    relative_archive: Path,
    remove_bundle: bool,
) -> None:
    """Delete/reconcile private evidence without blocking the ASGI event loop."""
    filesystem_id = os.getenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", "").strip()
    configured_root = os.getenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", "").strip()
    if not filesystem_id or not configured_root:
        raise VectorUploadError(
            "vector_retention_quota_exceeded",
            "Vector evidence retention is not configured.",
            status_code=507,
        )
    filesystem_root = Path(configured_root).resolve(strict=True)
    target = (
        Path(wd).resolve().relative_to(filesystem_root.resolve())
        / relative_archive.parent
    ).as_posix()
    if not remove_bundle and not retention_rebuild_obligation_pending(
        filesystem_root,
        operation="private_archive_delete",
        target=target,
    ):
        return
    maintenance_lease = acquire_retention_maintenance_lease()
    vector_lease = None
    try:
        vector_lease = RedisScopeLeaseFactory()(f"run:{runid}")
        vector_lease.assert_owned()
        pending_repair = retention_rebuild_obligation_pending(
            filesystem_root,
            operation="private_archive_delete",
            target=target,
        )
        if not remove_bundle and not pending_repair:
            return
        # Pending repair relaxes missing provenance, never path containment.
        _resolve_run_archive_path(
            wd,
            Path(archive_path).relative_to(Path(wd) / "archives").as_posix(),
            verify_private=remove_bundle and not pending_repair,
        )
        obligation = begin_retention_rebuild_obligation(
            filesystem_root,
            operation="private_archive_delete",
            target=target,
        )
        bundle = Path(archive_path).parent
        if remove_bundle or bundle.exists():
            shutil.rmtree(bundle)
        # An absent bundle may be the result of an interrupted, unflushed unlink.
        # Retry must prove durability too before releasing the rebuild obligation.
        descriptor = os.open(bundle.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        vector_lease.assert_owned()
        reconcile_retention(
            filesystem_root,
            apply=True,
            rebuild_ledger=True,
            stale_seconds=0,
            committed_only=True,
            maintenance_lease=maintenance_lease,
            required_scope_leases=(vector_lease,),
        )
        maintenance_lease.assert_owned()
        vector_lease.assert_owned()
        complete_retention_rebuild_obligation(obligation)
    finally:
        if vector_lease is not None:
            try:
                vector_lease.release()
            except VectorUploadError:
                logger.warning("Private archive retention scope release deferred to TTL", exc_info=True)
        try:
            maintenance_lease.release()
        except VectorUploadError:
            logger.warning("Private archive maintenance release deferred to TTL", exc_info=True)


@contextmanager
def _archive_admission_boundary():
    try:
        yield
    except (OSError, redis.RedisError) as exc:
        raise ArchiveAdmissionUnavailable from exc

router = APIRouter(route_class=PayloadRoute)

RQ_TIMEOUT = int(os.getenv("RQ_ENGINE_RQ_TIMEOUT", "216000"))
RQ_ENQUEUE_SCOPES = ["rq:enqueue"]
PROFILE_FORK_CLAIM_STALE_SECONDS = 900
FORK_DESTINATION_RECEIPT_KEY_PREFIX = "rq:fork:destination"
FORK_DESTINATION_PLANNED_KEY_PREFIX = "rq:fork:planned"
TARGET_MUTATION_POLICY: dict[str, tuple[frozenset[str], int]] = {
    name: (frozenset({"default"}), 0)
    for name in (
        "wepppy.rq.project_rq.build_climate_rq",
        "wepppy.rq.project_rq.build_landuse_rq",
        "wepppy.rq.project_rq.build_rangeland_cover_rq",
        "wepppy.rq.project_rq.build_rusle_rq",
        "wepppy.rq.project_rq.build_soils_rq",
        "wepppy.rq.project_rq.build_subcatchments_and_abstract_watershed_rq",
        "wepppy.rq.project_rq.build_treatments_rq",
        "wepppy.rq.project_rq.delete_run_rq",
        "wepppy.rq.project_rq.fetch_and_align_polaris_rq",
        "wepppy.rq.project_rq.fetch_and_analyze_openet_ts_rq",
        "wepppy.rq.project_rq.fetch_and_analyze_rap_ts_rq",
        "wepppy.rq.project_rq.fetch_dem_and_build_channels_rq",
        "wepppy.rq.project_rq.modify_landuse_mapping_rq",
        "wepppy.rq.project_rq.run_ash_rq",
        "wepppy.rq.project_rq.run_debris_flow_rq",
        "wepppy.rq.project_rq.run_rhem_rq",
        "wepppy.rq.project_rq.set_outlet_rq",
        "wepppy.rq.project_rq.set_run_readonly_rq",
        "wepppy.rq.project_rq.upload_cli_rq",
        "wepppy.rq.land_and_soil_rq.land_and_soil_rq",
        "wepppy.rq.wepp_rq.post_dss_export_rq",
        "wepppy.rq.weppcloudr_rq.render_deval_details_rq",
        "wepppy.rq.ag_fields_rq.run_ag_fields_watershed_rq",
        "wepppy.rq.ag_fields_rq.run_ag_fields_watershed_suite_rq",
        "wepppy.rq.ermit_export_rq.run_ermit_export_rq",
        "wepppy.rq.features_export_rq.run_features_export_rq",
        "wepppy.rq.features_export_rq.run_features_export_cache_hit_rq",
        "wepppy.rq.geneva_rq.run_geneva_build_frequency_panel_rq",
        "wepppy.rq.geneva_rq.run_geneva_prepare_hrus_rq",
        "wepppy.rq.geneva_rq.run_geneva_run_batch_rq",
        "wepppy.rq.interchange_rq.run_interchange_migration",
        "wepppy.rq.omni_rq.delete_omni_contrasts_rq",
        "wepppy.rq.omni_rq.run_omni_contrasts_rq",
        "wepppy.rq.omni_rq.run_omni_scenarios_rq",
        "wepppy.rq.path_ce_rq.run_path_cost_effective_rq",
        "wepppy.rq.roads_rq.run_roads_prepare_rq",
        "wepppy.rq.roads_rq.run_roads_rq",
        "wepppy.rq.swat_rq.run_swat_rq",
        "wepppy.rq.run_sync_rq.run_sync_rq",
    )
}
TARGET_MUTATION_POLICY["wepppy.rq.migrations_rq.migrations_rq"] = (
    frozenset({"default"}),
    1,
)
for _omni_func in (
    "delete_omni_contrasts_rq",
    "run_omni_contrast_rq",
    "run_omni_contrasts_rq",
    "run_omni_scenario_rq",
    "run_omni_scenarios_rq",
    "_compile_hillslope_summaries_rq",
    "_finalize_omni_contrasts_rq",
    "_finalize_omni_scenarios_rq",
):
    TARGET_MUTATION_POLICY[f"wepppy.rq.omni_rq.{_omni_func}"] = (
        frozenset({"batch"}),
        0,
    )
for _ag_fields_func in (
    "build_ag_fields_subfields_rq",
    "finalize_ag_fields_watershed_suite_rq",
    "process_ag_fields_plant_db_rq",
    "run_ag_fields_wepp_rq",
):
    TARGET_MUTATION_POLICY[f"wepppy.rq.ag_fields_rq.{_ag_fields_func}"] = (
        frozenset({"default"}),
        0,
    )
for _watershed_func in (
    "abstract_watershed_rq",
    "build_channels_rq",
    "build_subcatchments_rq",
    "fetch_dem_rq",
):
    TARGET_MUTATION_POLICY[f"wepppy.rq.project_rq.{_watershed_func}"] = (
        frozenset({"default"}),
        0,
    )
TARGET_MUTATION_POLICY[f"{fork_rq.__module__}.{fork_rq.__qualname__}"] = (
    frozenset({"fork-archive"}),
    1,
)
TARGET_MUTATION_POLICY[f"{_finish_fork_rq.__module__}.{_finish_fork_rq.__qualname__}"] = (
    frozenset({"default"}),
    1,
)
TARGET_MUTATION_POLICY[f"{archive_rq.__module__}.{archive_rq.__qualname__}"] = (
    frozenset({"fork-archive"}),
    0,
)
TARGET_MUTATION_POLICY[f"{restore_archive_rq.__module__}.{restore_archive_rq.__qualname__}"] = (
    frozenset({"fork-archive"}),
    0,
)
TARGET_MUTATION_POLICY[f"{bootstrap_enable_rq.__module__}.{bootstrap_enable_rq.__qualname__}"] = (
    frozenset({"default"}),
    0,
)


def _fork_job_belongs_to_lineage(job: Job, source_runid: str, target_runid: str) -> bool:
    args = tuple(job.args or ())
    func_name = str(job.func_name)
    if func_name == f"{fork_rq.__module__}.{fork_rq.__qualname__}":
        return (
            len(args) > 1
            and str(args[0]) == source_runid
            and str(args[1]) == target_runid
            and str(job.origin) == FORK_ARCHIVE_QUEUE
        )
    if func_name == f"{_finish_fork_rq.__module__}.{_finish_fork_rq.__qualname__}":
        return (
            len(args) > 1
            and str(args[0]) == source_runid
            and str(args[1]) == target_runid
            and str(job.origin) == "default"
        )
    return _wepp_job_targets_run(job, target_runid)


def _fork_root_belongs_to_destination(
    job: Job, source_runid: str, target_runid: str
) -> bool:
    args = tuple(job.args or ())
    return (
        str(job.func_name) == f"{fork_rq.__module__}.{fork_rq.__qualname__}"
        and str(job.origin) == FORK_ARCHIVE_QUEUE
        and len(args) > 1
        and str(args[0]) == source_runid
        and str(args[1]) == target_runid
    )


def _discover_legacy_fork_root(
    redis_conn: Any, source_runid: str, target_runid: str
) -> str | None:
    queue = Queue(FORK_ARCHIVE_QUEUE, connection=redis_conn)
    candidate_ids: set[str] = set(queue.get_job_ids())
    for registry_class in (
        StartedJobRegistry,
        DeferredJobRegistry,
        ScheduledJobRegistry,
        FinishedJobRegistry,
        FailedJobRegistry,
        CanceledJobRegistry,
    ):
        candidate_ids.update(
            str(job_id)
            for job_id in registry_class(
                queue=queue, connection=redis_conn
            ).get_job_ids()
        )
    matches: list[str] = []
    for candidate_id in candidate_ids:
        try:
            candidate = Job.fetch(candidate_id, connection=redis_conn)
        except NoSuchJobError:
            continue
        if _fork_root_belongs_to_destination(
            candidate, source_runid, target_runid
        ):
            matches.append(str(candidate.id))
    if len(matches) > 1:
        raise RqSubmissionConflict(
            "Multiple legacy fork workflows match this destination."
        )
    return matches[0] if matches else None


def _target_executable_job_ids(redis_conn: Any, target_runid: str) -> tuple[str, ...]:
    """Return a WATCH-stable inventory of executable work for one run."""
    for _attempt in range(5):
        pipe = redis_conn.pipeline()
        try:
            pipe.watch("rq:queues")
            queues = Queue.all(connection=redis_conn)
            watched_keys: list[str] = []
            registries: list[Any] = []
            for queue in queues:
                watched_keys.extend((queue.key, queue.intermediate_queue_key))
                registries.extend(
                    registry_class(queue=queue, connection=redis_conn)
                    for registry_class in (
                        StartedJobRegistry,
                        DeferredJobRegistry,
                        ScheduledJobRegistry,
                    )
                )
            watched_keys.extend(registry.key for registry in registries)
            if watched_keys:
                pipe.watch(*watched_keys)

            candidate_ids: set[str] = set()
            for queue in queues:
                candidate_ids.update(str(job_id) for job_id in queue.get_job_ids())
                candidate_ids.update(
                    job_id.decode("utf-8") if isinstance(job_id, bytes) else str(job_id)
                    for job_id in redis_conn.lrange(queue.intermediate_queue_key, 0, -1)
                )
            for registry in registries:
                candidate_ids.update(str(job_id) for job_id in registry.get_job_ids())

            if candidate_ids:
                pipe.watch(*(Job.key_for(candidate_id) for candidate_id in candidate_ids))
            jobs: list[Job] = []
            for candidate_id in candidate_ids:
                try:
                    jobs.append(Job.fetch(candidate_id, connection=redis_conn))
                except NoSuchJobError:
                    continue
            matches: list[str] = []
            for candidate in jobs:
                raw_status = candidate.get_status(refresh=True)
                status = str(getattr(raw_status, "value", raw_status)).lower()
                if status in {"queued", "started", "scheduled", "deferred"} and _job_plausibly_targets_destination(
                    candidate, target_runid
                ):
                    matches.append(str(candidate.id))
            pipe.multi()
            pipe.ping()
            pipe.execute()
            return tuple(sorted(matches))
        except redis.WatchError:
            continue
        finally:
            pipe.reset()
    raise RqSubmissionConflict("Target job inventory changed during replacement.")


def _job_targets_destination(candidate: Job, target_runid: str) -> bool:
    """Apply authoritative metadata or an explicit legacy argument policy."""
    policy = TARGET_MUTATION_POLICY.get(str(candidate.func_name))
    if policy is None:
        return False
    allowed_origins, legacy_arg_index = policy
    if str(candidate.origin) not in allowed_origins:
        return False
    metadata = candidate.meta if isinstance(candidate.meta, dict) else {}
    metadata_runid = str(metadata.get("runid") or "")
    args = tuple(str(value) for value in tuple(candidate.args or ()))
    args_match = len(args) > legacy_arg_index and args[legacy_arg_index] == target_runid
    if metadata_runid:
        return metadata_runid == target_runid and args_match
    return args_match


def _job_plausibly_targets_destination(candidate: Job, target_runid: str) -> bool:
    """Conservatively identify same-resource work that must at least block."""
    metadata = candidate.meta if isinstance(candidate.meta, dict) else {}
    metadata_runid = str(metadata.get("runid") or "")
    args = tuple(str(value) for value in tuple(candidate.args or ()))
    policy = TARGET_MUTATION_POLICY.get(str(candidate.func_name))
    if policy is None:
        args_target = target_runid in args
    else:
        arg_index = policy[1]
        args_target = len(args) > arg_index and args[arg_index] == target_runid
    return metadata_runid == target_runid or args_target


def _reconcile_target_deferred_jobs(
    redis_conn: Any,
    target_runid: str,
    *,
    lease_checkpoint: Callable[[], None],
) -> tuple[str, ...]:
    """Cancel exact deferred target workflows, then return live conflicts."""
    candidate_ids = _target_executable_job_ids(redis_conn, target_runid)

    def belongs_to_target(candidate: Job) -> bool:
        return _job_targets_destination(candidate, target_runid)

    for candidate_id in candidate_ids:
        try:
            candidate = Job.fetch(candidate_id, connection=redis_conn)
        except NoSuchJobError:
            continue
        raw_status = candidate.get_status(refresh=True)
        status = str(getattr(raw_status, "value", raw_status)).lower()
        if status != "deferred":
            continue
        if not _job_targets_destination(candidate, target_runid):
            continue
        reconcile_deferred_workflow(
            candidate_id,
            connection=redis_conn,
            association=belongs_to_target,
            root_association=belongs_to_target,
            lease_checkpoint=lease_checkpoint,
        )
    return _target_executable_job_ids(redis_conn, target_runid)


def _is_profile_target_runid(runid: str) -> bool:
    parts = str(runid).split(";;")
    return len(parts) == 3 and parts[0] == "profile" and parts[1] == "fork" and bool(parts[2])


def _owner_snapshot(owners: list[Any]) -> str:
    identities = sorted(
        f"{getattr(owner, 'id', '')}\0{getattr(owner, 'email', '')}"
        for owner in owners
    )
    return "\n".join(identities)


def _profile_fork_claim_path(target_wd: str) -> str:
    target = target_wd.rstrip("/")
    return os.path.join(os.path.dirname(target), f".{os.path.basename(target)}.fork-claim")


@contextmanager
def _profile_fork_claim_lock(target_wd: str):
    lock_path = f"{_profile_fork_claim_path(target_wd)}.lock"
    lock_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)


def _release_profile_fork_claim(target_wd: str, job_id: str) -> None:
    with _profile_fork_claim_lock(target_wd):
        claim_path = _profile_fork_claim_path(target_wd)
        try:
            with open(claim_path, encoding="utf-8") as claim_file:
                if claim_file.read().strip() != job_id:
                    return
            os.unlink(claim_path)
        except FileNotFoundError:
            return


def _recover_stale_profile_fork_claim(
    target_wd: str,
    target_runid: str,
    *,
    redis_conn: Any,
    lease_checkpoint: Callable[[], None],
    recoverable_root: tuple[str, str] | None = None,
) -> bool:
    claim_path = _profile_fork_claim_path(target_wd)
    try:
        claim_stat = os.stat(claim_path, follow_symlinks=False)
        if not stat.S_ISREG(claim_stat.st_mode):
            return False
        with open(claim_path, encoding="utf-8") as claim_file:
            job_id = claim_file.read().strip()
        try:
            finalizer = Job.fetch(job_id, connection=redis_conn)
        except NoSuchJobError:
            os.unlink(claim_path)
            return True
        args = tuple(finalizer.args or ())
        source_runid = str(args[0]) if args else ""
        if recoverable_root == (job_id, source_runid) and _fork_root_belongs_to_destination(
            finalizer, source_runid, target_runid
        ):
            stall = finalizer.meta.get("fork_stall") or {}
            if (
                stall.get("code") == "fork_copy_stalled" and stall.get("state") == "stopped"
                and finalizer.get_status() == "stopped"
            ):
                lease_checkpoint()
                os.unlink(claim_path)
                return True
        if (
            str(finalizer.func_name)
            != f"{_finish_fork_rq.__module__}.{_finish_fork_rq.__qualname__}"
            or str(finalizer.origin) != "default"
            or len(args) < 2
            or str(args[1]) != target_runid
            or not source_runid
        ):
            return False
        result = reconcile_deferred_workflow(
            job_id,
            connection=redis_conn,
            association=lambda candidate: _fork_job_belongs_to_lineage(
                candidate, source_runid, target_runid
            ),
            root_association=lambda candidate: (
                str(candidate.func_name)
                == f"{_finish_fork_rq.__module__}.{_finish_fork_rq.__qualname__}"
                and str(candidate.origin) == "default"
                and tuple(candidate.args or ())[:2]
                == (source_runid, target_runid)
            ),
            lease_checkpoint=lease_checkpoint,
        )
        if result.state == "canceled":
            os.unlink(claim_path)
            StatusMessenger.publish(
                f"{source_runid}:fork",
                f"rq:{job_id} TRIGGER   fork FORK_FAILED",
            )
            return True
        if result.state in {"active", "mismatch"}:
            return False
        finalizer_status = str(
            getattr(
                finalizer.get_status(refresh=True),
                "value",
                finalizer.get_status(refresh=False),
            )
        ).lower()
        if finalizer_status in {"failed", "stopped", "canceled"}:
            os.unlink(claim_path)
            return True
        if time.time() - claim_stat.st_mtime < PROFILE_FORK_CLAIM_STALE_SECONDS:
            return False
        os.unlink(claim_path)
        return True
    except FileNotFoundError:
        return True


async def _strict_request_boolean(request: Request, field: str) -> bool:
    raw = await request_payload(request)
    if isinstance(raw, dict):
        if field not in raw:
            return False
        value = raw[field]
        if not isinstance(value, bool):
            raise ValueError(field)
        return value
    form = raw
    values = form.getlist(field)
    if not values:
        return False
    if len(values) != 1 or not isinstance(values[0], str):
        raise ValueError(field)
    token = values[0].strip().lower()
    if token in {"1", "true", "yes", "on"}:
        return True
    if token in {"0", "false", "no", "off"}:
        return False
    raise ValueError(field)


def _resolve_bearer_claims(request: Request) -> Mapping[str, Any] | None:
    if "authorization" not in {key.lower() for key in request.headers.keys()}:
        return None
    return require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)


def has_archive(runid: str) -> bool:
    wd = get_wd(runid)
    archives_dir = os.path.join(wd, "archives")
    if not os.path.isdir(archives_dir):
        return False
    for entry in os.scandir(archives_dir):
        if entry.is_file() and entry.name.endswith(".zip"):
            return True
    private_root = Path(archives_dir) / "private"
    if private_root.is_dir() and not private_root.is_symlink():
        for bundle in private_root.iterdir():
            if bundle.is_dir() and not bundle.is_symlink() and any(
                child.is_file() and not child.is_symlink() and child.suffix.lower() == ".zip"
                for child in bundle.iterdir()
            ):
                return True
    return False


_RUNNING_ARCHIVE_JOB_STATUSES = {"queued", "started", "scheduled"}
_ARCHIVE_JOB_STATUS_ERROR = "__status_lookup_error__"


def _archive_job_status(job_id: str) -> str | None:
    try:
        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with redis.Redis(**conn_kwargs) as redis_conn:
            job = Job.fetch(job_id, connection=redis_conn)
            return job.get_status(refresh=True)
    except NoSuchJobError:
        return None
    except Exception:  # broad-except: HTTP boundary preserves canonical error response
        # API boundary: treat status lookup failures as "in progress" to avoid double-enqueue.
        logger.exception("rq-engine archive job status lookup failed", extra={"job_id": job_id})
        return _ARCHIVE_JOB_STATUS_ERROR


def _archive_job_in_progress(prep: Any) -> bool:
    existing_job_id = prep.get_archive_job_id()
    if not existing_job_id:
        return False

    status = _archive_job_status(existing_job_id)
    if status in _RUNNING_ARCHIVE_JOB_STATUSES:
        return True
    if status == "deferred":
        return False
    if status == _ARCHIVE_JOB_STATUS_ERROR:
        return True

    return False


def _reconcile_archive_receipt(
    prep: Any,
    redis_conn: Any,
    runid: str,
    *,
    lease_checkpoint: Callable[[], None] | None = None,
) -> str:
    prior_job_id = prep.get_archive_job_id()
    if not prior_job_id:
        return "missing"
    allowed_functions = {
        f"{archive_rq.__module__}.{archive_rq.__qualname__}",
        f"{restore_archive_rq.__module__}.{restore_archive_rq.__qualname__}",
    }
    result = reconcile_deferred_workflow(
        prior_job_id,
        connection=redis_conn,
        association=lambda candidate: (
            bool(candidate.args)
            and str(candidate.args[0]) == runid
            and str(candidate.origin) == FORK_ARCHIVE_QUEUE
            and str(candidate.func_name) in allowed_functions
        ),
        root_association=lambda candidate: (
            bool(candidate.args)
            and str(candidate.args[0]) == runid
            and str(candidate.origin) == FORK_ARCHIVE_QUEUE
            and str(candidate.func_name) in allowed_functions
        ),
        lease_checkpoint=lease_checkpoint,
    )
    return result.state


def _resolve_run_archive_path(
    wd: str,
    archive_name: str,
    *,
    verify_private: bool = True,
) -> str:
    """Resolve an ordinary basename or one validated private archive identity."""
    name = str(archive_name).strip()
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    ordinary = len(parts) == 1
    private = len(parts) == 3 and parts[0] == "private"
    if not name or not (ordinary or private) or any(
        not part or part in {".", ".."} or part != os.path.basename(part)
        for part in parts
    ) or not parts[-1].lower().endswith(".zip"):
        raise ValueError("Invalid archive_name")
    canonical_wd = os.path.realpath(wd)
    archives_entry = os.path.join(canonical_wd, "archives")
    if os.path.islink(archives_entry) or not os.path.isdir(archives_entry):
        raise ValueError("Invalid archives directory")
    archives_root = os.path.realpath(archives_entry)
    if archives_root != archives_entry:
        raise ValueError("Invalid archives directory")
    archive_path = os.path.join(archives_root, *parts)
    if os.path.lexists(archive_path) and os.path.islink(archive_path):
        raise ValueError("Invalid archive_name")
    resolved = os.path.realpath(archive_path)
    expected_parent = archives_root if ordinary else os.path.join(archives_root, parts[0], parts[1])
    if os.path.dirname(resolved) != expected_parent:
        raise ValueError("Invalid archive_name")
    if private and verify_private and os.path.exists(resolved):
        bundle = Path(expected_parent)
        if bundle.is_symlink() or bundle.parent.is_symlink():
            raise ValueError("Invalid archive_name")
        sidecar_path = Path(resolved).with_suffix(".zip.sensitive.json")
        receipt_path = bundle / "normalization.json"
        try:
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            size = Path(resolved).stat().st_size
            digest = hashlib.sha256()
            with Path(resolved).open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("Private archive provenance is invalid") from exc
        expected_rel = Path(resolved).relative_to(Path(canonical_wd)).as_posix()
        if (
            sidecar.get("schema") != "vector-upload-private-archive-v1"
            or sidecar.get("archive") != Path(resolved).name
            or sidecar.get("archive_size") != size
            or sidecar.get("archive_sha256") != digest.hexdigest()
            or sidecar.get("contains_vector_upload_attempts") is not True
            or receipt.get("schema") != "vector-normalization-v1"
            or receipt.get("status") not in {"accepted", "accepted_recovered"}
            or receipt.get("canonical_path") != expected_rel
            or receipt.get("canonical_size") != size
            or receipt.get("canonical_sha256") != digest.hexdigest()
        ):
            raise ValueError("Private archive provenance is invalid")
    return resolved


def _authorize_private_archive(claims: Mapping[str, Any], runid: str, archive_name: str) -> None:
    if not str(archive_name).replace("\\", "/").startswith("private/"):
        return
    if "root" in _normalize_roles(claims.get("roles")):
        return
    principal = claims.get("feature_access_principal")
    candidate = claims.get("user_id")
    if candidate is None and isinstance(principal, Mapping) and principal.get("kind") == "human":
        candidate = principal.get("id")
    try:
        user_id = int(candidate)
    except (TypeError, ValueError):
        user_id = 0
    if user_id > 0 and any(int(getattr(owner, "id", 0) or 0) == user_id for owner in (get_run_owners_lazy(runid) or ())):
        return
    raise AuthError("Private archive requires project owner or Root", status_code=403, code="forbidden")


def _archive_retention_actor(claims: Mapping[str, Any]) -> dict[str, object]:
    principal = claims.get("feature_access_principal")
    candidate = claims.get("user_id")
    if candidate is None and isinstance(principal, Mapping) and principal.get("kind") == "human":
        candidate = principal.get("id")
    try:
        user_id = int(candidate)
    except (TypeError, ValueError):
        user_id = 0
    if user_id > 0:
        return {"kind": "human", "identifier": user_id}
    token_class = str(claims.get("token_class") or "").strip().lower()
    subject = str(claims.get("sub") or "").strip()[:160]
    if token_class in {"service", "mcp"} and subject:
        return {"kind": token_class, "identifier": subject}
    return {"kind": "unattributed", "identifier": None}


def _fork_retention_actor(
    claims: Mapping[str, Any] | None, resolved_user: Any | None,
) -> RetentionActor:
    """Charge the verified copier while preserving the source upload actor."""
    token_class = _token_class_from_claims(claims)
    if token_class in {"service", "mcp"}:
        return RetentionActor(token_class, str(claims.get("sub") or ""))
    user_id = getattr(resolved_user, "id", None)
    if token_class in {"user", "session"} and isinstance(user_id, int) and user_id > 0:
        return RetentionActor("human", user_id)
    return RetentionActor("unattributed", None)


def _delete_fork_replacement_tree(
    new_wd: str,
    new_runid: str,
    checkpoint: Callable[[], None],
) -> None:
    """Keep deletion repair tied to the destination, including absent retries."""
    target = Path(new_wd)
    # Admission creates a new job id on each retry. A stable tombstone keeps
    # repeated absent-target retries from orphaning a previous partial removal.
    tombstone = target.with_name(f".{target.name}.replacing-retained")
    # Authorized API recovery may replace a failed worker copy. Finish that
    # exact destination obligation; unrelated pending operations still block.
    operation = "fork_copy" if retained_tree_repair_pending(
        target, "fork_copy", recovery_paths=(tombstone,),
    ) else "fork_target_replace"
    with retained_tree_operation(
        target=target,
        project_keys=(f"run:{new_runid}",),
        operation=operation,
        recovery_paths=(tombstone,),
    ) as retention:
        checkpoint()
        retention.checkpoint()
        if tombstone.exists():
            shutil.rmtree(tombstone)
            retention.checkpoint()
        if target.exists():
            os.replace(target, tombstone)
            # The original path is detached before recursive cleanup begins.
            retention.checkpoint()
            shutil.rmtree(tombstone)
        retention.checkpoint()
        checkpoint()


def _ensure_anonymous_access(runid: str, wd: str) -> None:
    owners = list(get_run_owners_lazy(runid) or [])
    if not owners:
        return
    ron = Ron.getInstance(wd)
    if ron.public:
        return
    raise AuthError("Run not found", status_code=404, code="not_found")


def _resolve_user_from_claims(
    claims: Mapping[str, Any],
) -> tuple[Any | None, Any | None, Any | None]:
    token_class = str(claims.get("token_class") or "").strip().lower()
    if token_class not in {"user", "session"}:
        return None, None, None

    from wepppy.weppcloud.utils.helpers import get_user_models
    from wepppy.weppcloud.app import app as flask_app

    Run, User, user_datastore = get_user_models()

    user = None
    sub = claims.get("sub")
    user_id_claim = claims.get("user_id")
    email = claims.get("email")

    with flask_app.app_context():
        for raw_user_id in (user_id_claim, sub):
            try:
                user_id = int(str(raw_user_id))
            except (TypeError, ValueError):
                user_id = None
            if user_id is not None:
                user = User.query.filter(User.id == user_id).first()
                if user is not None:
                    break

        if user is None and email:
            if hasattr(user_datastore, "find_user"):
                try:
                    user = user_datastore.find_user(email=str(email))
                except Exception:
                    # Best-effort user lookup: failures should not block fork flow.
                    logger.exception("rq-engine fork user_datastore lookup failed")
                    user = None

        if user is None and email:
            try:
                user = User.query.filter(User.email == str(email)).first()
            except Exception:
                # Best-effort user lookup: failures should not block fork flow.
                logger.exception("rq-engine fork user query by email failed")
                user = None

    return user, user_datastore, flask_app


def _token_class_from_claims(claims: Mapping[str, Any] | None) -> str:
    if claims is None:
        return ""
    return str(claims.get("token_class") or "").strip().lower()


def _resolve_cap_config(request: Request) -> tuple[str, str, str]:
    base_url = os.getenv("CAP_BASE_URL", "")
    site_key = os.getenv("CAP_SITE_KEY", "")
    secret = get_secret("CAP_SECRET") or ""

    if not base_url:
        raise AuthError("CAP_BASE_URL is required for CAPTCHA verification.", status_code=500)
    if not site_key:
        raise AuthError("CAP_SITE_KEY is required for CAPTCHA verification.", status_code=500)
    if not secret:
        raise AuthError("CAP_SECRET is required for CAPTCHA verification.", status_code=500)

    base_url = base_url.rstrip("/")
    if base_url.startswith("/"):
        base_root = str(request.base_url).rstrip("/")
        base_url = f"{base_root}{base_url}"

    return base_url, site_key, secret


def _verify_cap_token(request: Request, token: str) -> None:
    import requests

    if not token:
        raise AuthError("CAPTCHA token is required.", status_code=403, code="forbidden")

    base_url, site_key, secret = _resolve_cap_config(request)
    verify_url = f"{base_url}/{site_key}/siteverify"

    try:
        response = requests.post(
            verify_url,
            json={"secret": secret, "response": token},
            timeout=6,
        )
    except requests.RequestException as exc:
        raise AuthError(f"CAPTCHA verification failed: {exc}", status_code=500) from exc

    if response.status_code != 200:
        raise AuthError(
            f"CAPTCHA verification failed (status {response.status_code}).",
            status_code=500,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise AuthError("CAPTCHA verification failed (invalid response).", status_code=500) from exc

    if not isinstance(payload, dict):
        raise AuthError("CAPTCHA verification failed (invalid response).", status_code=500)

    if not payload.get("success"):
        raise AuthError("CAPTCHA verification failed.", status_code=403, code="forbidden")


def _requested_fork_target(
    payload: Mapping[str, Any], runid: str, wd: str, *, anonymous: bool,
) -> tuple[str, str] | None | JSONResponse:
    requested_runid = payload.get("target_runid")
    if isinstance(requested_runid, list):
        requested_runid = requested_runid[0] if requested_runid else None
    if requested_runid is not None and not isinstance(requested_runid, str):
        return error_response("Invalid target_runid", status_code=400, code="validation_error")
    if isinstance(requested_runid, str):
        requested_runid = requested_runid.strip() or None
    if not requested_runid:
        return None
    try:
        requested_wd = get_wd(requested_runid, prefer_active=False)
    except ValueError:
        return error_response("Invalid target_runid", status_code=400, code="validation_error")
    source_path = Path(wd).resolve()
    target_path = Path(requested_wd).resolve()
    if (
        requested_runid == runid
        or source_path == target_path
        or source_path in target_path.parents
        or target_path in source_path.parents
    ):
        return error_response(
            "Fork target must differ from the source run",
            status_code=400,
            code="validation_error",
        )
    if requested_runid.startswith("profile;;") and not _is_profile_target_runid(requested_runid):
        return error_response("Invalid target_runid", status_code=400, code="validation_error")
    if _is_profile_target_runid(requested_runid) and anonymous:
        return error_response("Profile fork targets require authentication", status_code=403, code="forbidden")
    if _is_profile_target_runid(requested_runid):
        profile_root = os.path.realpath(
            os.path.dirname(get_wd("profile;;fork;;__root_probe__", prefer_active=False))
        )
        resolved_target = os.path.realpath(requested_wd)
        if os.path.dirname(resolved_target) != profile_root:
            return error_response("Invalid target_runid", status_code=400, code="validation_error")
    return requested_runid, requested_wd


@dataclass(frozen=True)
class _ForkOptions:
    requested_target: tuple[str, str] | None
    undisturbify: bool
    skip_wepp_runs_output: bool
    skip_omni_scenarios_contrasts: bool


async def _parse_fork_options(
    request: Request, runid: str, wd: str, *, anonymous: bool,
) -> _ForkOptions | JSONResponse:
    try:
        skip_omni_scenarios_contrasts = await _strict_request_boolean(
            request,
            "skip_omni_scenarios_contrasts",
        )
    except (ValueError, TypeError):
        return error_response(
            "Invalid skip_omni_scenarios_contrasts",
            status_code=400,
            code="validation_error",
        )

    payload = await parse_request_payload(
        request,
        boolean_fields={"undisturbify", "skip_wepp_runs_output"},
        blank_false_fields={"undisturbify", "skip_wepp_runs_output"},
    )
    undisturbify = bool(payload.get("undisturbify", False))
    skip_wepp_runs_output = bool(payload.get("skip_wepp_runs_output", False))
    target = _requested_fork_target(
        payload, runid, wd, anonymous=anonymous,
    )
    if isinstance(target, JSONResponse):
        return target

    if anonymous:
        cap_token = payload.get("cap_token", "")
        if isinstance(cap_token, list):
            cap_token = cap_token[0] if cap_token else ""
        _verify_cap_token(request, str(cap_token).strip())

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    return _ForkOptions(target, undisturbify, skip_wepp_runs_output, skip_omni_scenarios_contrasts)


def _generate_fork_destination(
    claims: Mapping[str, Any] | None, resolved_user: Any,
) -> tuple[str, str]:
    while True:
        email = ""
        if claims is not None:
            email = str(claims.get("email") or "")
        if not email and resolved_user is not None:
            email = str(getattr(resolved_user, "email", "") or "")
        new_runid = generate_runid(email)
        new_wd = get_primary_wd(new_runid)
        if not _exists(new_wd):
            return new_runid, new_wd


@dataclass(frozen=True)
class _ForkRecoveryPlan:
    source_runid: str
    target_runid: str
    claim_identity: str
    token_class: str
    recorded: Mapping[str, str]

    def matches_unfinished_fork(self) -> bool:
        return (
            self.recorded.get("source_runid") == self.source_runid
            and self.recorded.get("target_runid") == self.target_runid
            and self.recorded.get("state", "planned") != "succeeded"
        )

    def matches_principal(self) -> bool:
        return (
            self.matches_unfinished_fork()
            and bool(self.claim_identity)
            and self.recorded.get("claim_identity") == self.claim_identity
            and self.recorded.get("token_class") == self.token_class
        )


def _authorize_fork_destination(
    plan: _ForkRecoveryPlan, new_wd: str, target_owners: list[Any],
    claims: Mapping[str, Any] | None, is_anonymous_session: bool,
) -> JSONResponse | None:
    if not _exists(new_wd) and not target_owners:
        return None
    if claims is None or is_anonymous_session:
        if not target_owners and plan.matches_unfinished_fork():
            return None
        return error_response(
            "Authentication is required to replace an existing target.",
            status_code=403,
            code="forbidden",
        )
    try:
        authorize_run_access(claims, plan.target_runid, allow_fork_preparing=True)
    except AuthError as exc:
        unchanged_owners = (
            not target_owners or plan.recorded.get("owner_snapshot") == _owner_snapshot(target_owners)
        )
        if not (plan.matches_principal() and unchanged_owners):
            return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    return None


def _started_job_uses_source(job: Job, runid: str) -> bool:
    """Include both sides of a fork and respect nonstandard run argument positions."""
    if job.get_status(refresh=False) != "started":
        return False
    # A fork uses both projects. Other jobs may have a batch name or
    # configuration in their arguments, so prefer explicit project identity.
    if job.func_name in {
        f"{fork_rq.__module__}.{fork_rq.__qualname__}",
        f"{_finish_fork_rq.__module__}.{_finish_fork_rq.__qualname__}",
    }:
        return runid in job.args[:2]
    recorded = job.meta.get("runid") or job.kwargs.get("runid")
    if recorded:
        return recorded == runid
    policy = TARGET_MUTATION_POLICY.get(job.func_name)
    index = policy[1] if policy else 0
    return len(job.args) > index and job.args[index] == runid


def _require_idle_fork_source(
    runid: str, prep: RedisPrep, connection: redis.Redis, *, single_input: bool,
) -> None:
    message = "This project has active tasks. Wait for them to finish, then try forking again."
    require_idle(prep, connection, include_deferred=single_input, conflict_message=message)
    # A running job can outlive its receipt. Inspect only started registries,
    # without triggering RQ cleanup or changing another project's work.
    started = {
        job_id
        for queue in Queue.all(connection=connection)
        for job_id in queue.started_job_registry.get_job_ids(cleanup=False)
    }
    if started:
        jobs = Job.fetch_many(started, connection=connection)
        if any(_started_job_uses_source(job, runid) for job in jobs if job is not None):
            raise RqSubmissionConflict(message)


def _prior_fork_job_id(
    redis_conn: Any, receipt_key: str, wd: str, runid: str, new_runid: str,
) -> str | None:
    prior_job_id = redis_conn.get(receipt_key)
    if isinstance(prior_job_id, bytes):
        prior_job_id = prior_job_id.decode("utf-8")
    if not prior_job_id:
        source_prep = RedisPrep.getInstance(wd)
        legacy_job_id = source_prep.get_rq_job_id("fork_rq")
        if legacy_job_id:
            try:
                legacy_job = Job.fetch(str(legacy_job_id), connection=redis_conn)
            except NoSuchJobError:
                legacy_job = None
            if legacy_job is not None and _fork_root_belongs_to_destination(
                legacy_job, runid, new_runid
            ):
                prior_job_id = str(legacy_job_id)
                redis_conn.set(receipt_key, prior_job_id)
        if not prior_job_id:
            prior_job_id = _discover_legacy_fork_root(
                redis_conn, runid, new_runid
            )
            if prior_job_id:
                redis_conn.set(receipt_key, prior_job_id)
    return prior_job_id


def _fork_workflow_has_failed_job(redis_conn: Any, job_ids: tuple[str, ...]) -> bool:
    for terminal_job_id in job_ids:
        try:
            terminal_job = Job.fetch(
                terminal_job_id, connection=redis_conn
            )
        except NoSuchJobError:
            continue
        terminal_status = str(
            getattr(
                terminal_job.get_status(refresh=True),
                "value",
                terminal_job.get_status(refresh=False),
            )
        ).lower()
        if terminal_status in {"failed", "stopped", "canceled"}:
            return True
    return False


def _can_recover_fork_destination(
    redis_conn: Any, prior_job_id: str | None, plan: _ForkRecoveryPlan, lease: SubmissionLease,
) -> bool | JSONResponse:
    prior_state = "missing"
    prior_failed_terminal = False
    if prior_job_id:
        try:
            recorded_root = Job.fetch(str(prior_job_id), connection=redis_conn)
        except NoSuchJobError:
            recorded_root = None
        if recorded_root is not None and not _fork_root_belongs_to_destination(
            recorded_root, plan.source_runid, plan.target_runid
        ):
            return error_response(
                "Recorded fork job does not belong to this destination.",
                status_code=409,
                code="conflict",
            )
        prior_result = reconcile_deferred_workflow(
            str(prior_job_id),
            connection=redis_conn,
            association=lambda candidate: _fork_job_belongs_to_lineage(
                candidate, plan.source_runid, plan.target_runid
            ),
            root_association=lambda candidate: _fork_root_belongs_to_destination(
                candidate, plan.source_runid, plan.target_runid
            ),
            lease_checkpoint=lease.checkpoint,
        )
        prior_state = prior_result.state
        if prior_state == "terminal":
            prior_failed_terminal = _fork_workflow_has_failed_job(redis_conn, prior_result.job_ids)
        if prior_state in {"active", "mismatch"}:
            return error_response(
                "A fork to this destination is already active.",
                status_code=409,
                code="conflict",
            )
    recoverable_planned_mutation = (
        prior_state == "missing"
        and bool(prior_job_id)
        and plan.recorded.get("job_id") == str(prior_job_id)
        and plan.matches_unfinished_fork()
    )
    return (
        (prior_state == "canceled" and bool(prior_job_id))
        or prior_failed_terminal
        or recoverable_planned_mutation
    )


def _acquire_profile_fork_claim(
    new_wd: str, new_runid: str, fork_job_id: str, redis_conn: Any, lease: SubmissionLease,
    recoverable_root: tuple[str, str] | None = None,
) -> JSONResponse | None:
    parent_dir = os.path.dirname(new_wd.rstrip("/"))
    os.makedirs(parent_dir, exist_ok=True)
    claim_path = _profile_fork_claim_path(new_wd)
    with _profile_fork_claim_lock(new_wd):
        for attempt in range(2):
            try:
                claim_fd = os.open(
                    claim_path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                )
                break
            except FileExistsError:
                if attempt == 0 and _recover_stale_profile_fork_claim(
                    new_wd,
                    new_runid,
                    redis_conn=redis_conn,
                    lease_checkpoint=lease.checkpoint,
                    recoverable_root=recoverable_root,
                ):
                    continue
                return error_response(
                    "target_runid is already being prepared",
                    status_code=409,
                    code="conflict",
                )
    with os.fdopen(claim_fd, "w", encoding="utf-8") as claim_file:
        claim_file.write(fork_job_id)
        claim_file.flush()
        os.fsync(claim_file.fileno())
    return None


def _check_fork_replacement(
    plan: _ForkRecoveryPlan, new_wd: str, recoverable: bool,
    redis_conn: Any, lease: SubmissionLease,
) -> JSONResponse | None:
    # Every existing destination, including ownerless profile
    # targets, requires exact failed/canceled recovery proof.
    if not recoverable:
        return error_response(
            "target_runid already exists",
            status_code=409,
            code="conflict",
        )
    new_runid = plan.target_runid
    if _is_profile_target_runid(new_runid) and not plan.matches_principal():
        return error_response(
            "Profile fork recovery is not authorized for this principal.",
            status_code=403,
            code="forbidden",
        )
    target_locks = [
        name
        for name, locked in lock_statuses(new_runid).items()
        if locked
    ]
    if target_locks:
        return error_response(
            "Target project is currently being modified.",
            status_code=409,
            code="conflict",
        )
    target_prep = RedisPrep.getInstance(new_wd)
    reconcile_deferred_wepp_jobs(
        new_runid,
        target_prep,
        redis_conn,
        lease_checkpoint=lease.checkpoint,
    )
    ensure_no_active_wepp_job(new_runid, target_prep, redis_conn)
    if _reconcile_target_deferred_jobs(
        redis_conn,
        new_runid,
        lease_checkpoint=lease.checkpoint,
    ):
        return error_response(
            "Target project has queued or running work.",
            status_code=409,
            code="conflict",
        )
    return None


async def _prepare_requested_fork_directory(
    new_runid: str, new_wd: str, target_owners: list[Any], lease: SubmissionLease,
    replacement_lease: Any, *, profile_claimed: bool,
) -> None:
    if _exists(new_wd):
        if replacement_lease is None:
            raise RqSubmissionConflict("Target replacement fence is missing.")
        replacement_lease.checkpoint()
        current_target_owners = list(get_run_owners_lazy(new_runid) or [])
        if _owner_snapshot(current_target_owners) != _owner_snapshot(target_owners):
            raise RqSubmissionConflict(
                "Target ownership changed during fork recovery."
            )
    await run_in_threadpool(
        _delete_fork_replacement_tree,
        new_wd,
        new_runid,
        replacement_lease.checkpoint if replacement_lease is not None else lease.checkpoint,
    )
    lease.checkpoint()
    if replacement_lease is not None:
        replacement_lease.checkpoint()
    parent_dir = os.path.dirname(new_wd.rstrip("/"))
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    os.makedirs(new_wd, exist_ok=True)
    invalidate_catalog_incarnation(new_wd)
    if replacement_lease is not None:
        replacement_lease.checkpoint()
    if profile_claimed:
        with open(os.path.join(new_wd, ".redisprep-run-id"), "x", encoding="utf-8") as namespace_file:
            namespace_file.write(new_runid)


def _resolve_fork_user_in_session(user_model: Any, candidate: Any | None) -> Any | None:
    if candidate is None:
        return None

    raw_user_id = getattr(candidate, "id", None)
    if raw_user_id is not None:
        try:
            user_id = int(str(raw_user_id))
        except (TypeError, ValueError):
            user_id = None
        if user_id is not None:
            model = user_model.query.filter_by(id=user_id).first()
            if model is not None:
                return model

    email_value = getattr(candidate, "email", None)
    if email_value:
        model = user_model.query.filter_by(email=str(email_value)).first()
        if model is not None:
            return model

    return None


def _register_fork_owners(
    new_runid: str, source_config: str, owners: list[Any], token_class: str,
    resolved_user: Any, resolved_user_datastore: Any, resolved_user_flask_app: Any,
) -> JSONResponse | None:
    register_run = not new_runid.startswith("profile;;")
    is_user_token = token_class == "user"
    is_authenticated_session_token = token_class == "session" and resolved_user is not None
    should_register = register_run and (owners or is_user_token or is_authenticated_session_token)
    if not should_register:
        return None

    user = None
    user_datastore = None
    flask_app = None
    if is_user_token or is_authenticated_session_token:
        user = resolved_user
        user_datastore = resolved_user_datastore
        flask_app = resolved_user_flask_app
        if user is None or user_datastore is None or flask_app is None:
            if is_user_token:
                return error_response("Could not add run to user database", status_code=500)

    if user_datastore is None or flask_app is None:
        from wepppy.weppcloud.app import app as flask_app, user_datastore

    with flask_app.app_context():
        from wepppy.weppcloud.utils.helpers import get_user_models

        Run, User, _ = get_user_models()

        owner_models: list[Any] = []
        owner_ids: set[int] = set()
        for owner in owners:
            owner_model = _resolve_fork_user_in_session(User, owner)
            if owner_model is None:
                continue
            raw_owner_id = getattr(owner_model, "id", None)
            if raw_owner_id is None:
                continue
            try:
                owner_id = int(str(raw_owner_id))
            except (TypeError, ValueError):
                continue
            if owner_id in owner_ids:
                continue
            owner_ids.add(owner_id)
            owner_models.append(owner_model)

        user_model = _resolve_fork_user_in_session(User, user)
        if user is not None and user_model is None:
            return error_response("Could not add run to user database", status_code=500)

        run_record = Run.query.filter_by(runid=new_runid).first()
        if run_record is None and user_model is not None:
            run_record = user_datastore.create_run(new_runid, source_config, user_model)
        elif run_record is None and owner_models:
            run_record = user_datastore.create_run(new_runid, source_config, owner_models[0])

        if run_record is not None:
            for owner in owner_models:
                if run_record not in owner.runs:
                    user_datastore.add_run_to_user(owner, run_record)
            if user_model is not None and run_record not in user_model.runs:
                user_datastore.add_run_to_user(user_model, run_record)
    return None


@router.post(
    "/runs/{runid}/{config}/fork",
    summary="Fork a run",
    description=(
        "Supports optional JWT Bearer auth (`rq:enqueue`) with run access checks, or anonymous CAPTCHA flow "
        "for eligible public runs. Asynchronously enqueues fork work after preparing target run metadata."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("fork_project"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Fork job accepted and fork target metadata returned.",
        extra={
            404: "Source run was not found or not anonymously accessible. Returns the canonical error payload.",
            409: "Source tasks are active or the fork conflicts with an existing operation.",
            507: "Retained evidence accounting could not authorize target replacement. Returns the canonical error payload.",
        },
    ),
)
async def fork_project(runid: str, config: str, request: Request) -> JSONResponse:
    profile_claimed = False
    profile_claim_handed_off = False
    fork_job_id = ""
    new_wd = ""
    fork_admission = ExitStack()
    try:
        claims = _resolve_bearer_claims(request)
        if claims is not None:
            authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine fork auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    try:
        wd = get_wd(runid)
        from wepppy.declarative.policy import reject_mutation
        from wepppy.declarative.records import ProtectedProjectError
        try:
            reject_mutation(wd)
        except ProtectedProjectError as exc:
            return error_response(str(exc), status_code=409, code=exc.code)
        if not _exists(wd):
            return error_response(
                f"Error forking project, run_id={runid} does not exist",
                status_code=404,
            )

        token_class = _token_class_from_claims(claims)
        resolved_user = None
        resolved_user_datastore = None
        resolved_user_flask_app = None
        if claims is not None and token_class in {"user", "session"}:
            (
                resolved_user,
                resolved_user_datastore,
                resolved_user_flask_app,
            ) = _resolve_user_from_claims(claims)

        is_anonymous_session = token_class == "session" and resolved_user is None
        retention_actor = _fork_retention_actor(claims, resolved_user)

        anonymous = claims is None or is_anonymous_session
        if anonymous:
            _ensure_anonymous_access(runid, wd)

        options = await _parse_fork_options(request, runid, wd, anonymous=anonymous)
        if isinstance(options, JSONResponse):
            return options

        source_ron = Ron.getInstance(wd)
        source_config = source_ron.config_stem
        single_input_source = single_input_uploads_enabled(source_ron)
        owners = list(get_run_owners_lazy(runid) or [])

        if options.requested_target is not None:
            new_runid, new_wd = options.requested_target
        else:
            new_runid, new_wd = _generate_fork_destination(claims, resolved_user)

        fork_job_id = new_rq_job_id()
        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        redis_conn = fork_admission.enter_context(redis.Redis(**conn_kwargs))
        # Serialize source submissions and target replacement in a stable order.
        leases = {}
        for scoped_runid in sorted({runid, new_runid}):
            leases[scoped_runid] = fork_admission.enter_context(
                rq_submission_lock(redis_conn, f"{scoped_runid}:fork", lifecycle_key=scoped_runid)
            )
        source_lease = leases[runid]
        lease = leases[new_runid]
        receipt_key = f"{FORK_DESTINATION_RECEIPT_KEY_PREFIX}:{new_runid}"
        planned_key = f"{FORK_DESTINATION_PLANNED_KEY_PREFIX}:{new_runid}"
        planned = redis_conn.hgetall(planned_key)
        planned_values = {
            (key.decode("utf-8") if isinstance(key, bytes) else str(key)): (
                value.decode("utf-8") if isinstance(value, bytes) else str(value)
            )
            for key, value in planned.items()
        }
        claim_identity = ""
        if claims is not None:
            claim_identity = str(
                claims.get("sub")
                or claims.get("user_id")
                or claims.get("email")
                or ""
            )
        plan = _ForkRecoveryPlan(runid, new_runid, claim_identity, token_class, planned_values)
        target_owners = list(get_run_owners_lazy(new_runid) or [])
        authorization_error = _authorize_fork_destination(
            plan, new_wd, target_owners, claims, is_anonymous_session,
        )
        if authorization_error is not None:
            return authorization_error

        prep = RedisPrep.getInstance(wd)
        try:
            _require_idle_fork_source(runid, prep, redis_conn, single_input=single_input_source)
        except (NoSuchJobError, DeserializationError, ValueError) as exc:
            # Malformed RQ records can include private job data in the exception.
            raise RqSubmissionConflict("Cannot verify that the project is idle.") from exc
        source_lease.checkpoint()
        prior_job_id = _prior_fork_job_id(redis_conn, receipt_key, wd, runid, new_runid)
        recoverable = _can_recover_fork_destination(
            redis_conn, prior_job_id, plan, lease,
        )
        if isinstance(recoverable, JSONResponse):
            return recoverable

        # The guard remains outside replacement/configuration guards through admission.
        fork_admission.enter_context(catalog_lifecycle_guard(
            new_wd, allow_missing=True, reject_active_fork_writer=True,
        ))
        replacement_lease = None
        if options.requested_target is not None:
            if _exists(new_wd):
                replacement_lease = fork_admission.enter_context(
                    run_replacement_guard(new_runid)
                )
            if _is_profile_target_runid(new_runid):
                claim_error = _acquire_profile_fork_claim(
                    new_wd, new_runid, fork_job_id, redis_conn, lease,
                    recoverable_root=(prior_job_id, runid) if (
                        prior_job_id and recoverable and plan.matches_principal()
                        and plan.recorded.get("job_id") == prior_job_id
                    ) else None,
                )
                if claim_error is not None:
                    return claim_error
                profile_claimed = True
            if _exists(new_wd):
                replacement_error = _check_fork_replacement(
                    plan, new_wd, recoverable, redis_conn, lease,
                )
                if replacement_error is not None:
                    return replacement_error
        elif _exists(new_wd):
            raise RuntimeError(f"Run directory already exists: {new_wd}")

        redis_conn.hset(
            planned_key,
            mapping={
                "job_id": fork_job_id,
                "source_runid": runid,
                "target_runid": new_runid,
                "state": "planned",
                "claim_identity": claim_identity,
                "token_class": token_class,
                # Fork registration inherits this exact source-owner set.
                # A later ownership change revokes claim-based recovery.
                "owner_snapshot": _owner_snapshot(owners),
            },
        )
        redis_conn.set(receipt_key, fork_job_id)
        lease.checkpoint()
        if options.requested_target is not None:
            await _prepare_requested_fork_directory(
                new_runid, new_wd, target_owners, lease, replacement_lease,
                profile_claimed=profile_claimed,
            )

        registration_error = _register_fork_owners(
            new_runid, source_config, owners, token_class,
            resolved_user, resolved_user_datastore, resolved_user_flask_app,
        )
        if registration_error is not None:
            return registration_error

        q = Queue(FORK_ARCHIVE_QUEUE, connection=redis_conn)
        lease.checkpoint()
        if replacement_lease is not None:
            replacement_lease.checkpoint()
        source_lease.checkpoint()
        prep.set_rq_job_id("fork_rq", fork_job_id)
        redis_conn.set(receipt_key, fork_job_id)
        lease.checkpoint()
        if replacement_lease is not None:
            replacement_lease.checkpoint()
        source_lease.checkpoint()
        job = q.enqueue_call(
            fork_rq,
            (
                runid,
                new_runid,
                options.undisturbify,
                options.skip_wepp_runs_output,
                options.skip_omni_scenarios_contrasts,
            ),
            timeout=RQ_TIMEOUT,
            job_id=fork_job_id,
            meta={"vector_retention_actor": {
                "kind": retention_actor.kind,
                "identifier": retention_actor.identifier,
            }},
        )
        profile_claim_handed_off = profile_claimed
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except (ForkCopyWriterConflict, RqSubmissionConflict, WeppSingleFlightConflict) as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except VectorUploadError as exc:
        if profile_claimed and not profile_claim_handed_off:
            _release_profile_fork_claim(new_wd, fork_job_id)
        return error_response(str(exc), status_code=exc.status_code, code=exc.code)
    except RqEnqueueVerificationError:
        logger.exception("rq-engine fork enqueue commit could not be verified")
        return error_response_with_traceback(
            "Fork submission state could not be verified", status_code=503
        )
    except RequestPayloadError:
        raise
    except Exception:
        if profile_claimed and not profile_claim_handed_off:
            _release_profile_fork_claim(new_wd, fork_job_id)
        logger.exception("rq-engine fork failed")
        return error_response_with_traceback("Error forking project", status_code=500)
    finally:
        fork_admission.close()

    return JSONResponse(
        {
            "job_id": job.id,
            "new_runid": new_runid,
            "undisturbify": options.undisturbify,
            "skip_wepp_runs_output": options.skip_wepp_runs_output,
            "skip_omni_scenarios_contrasts": options.skip_omni_scenarios_contrasts,
        }
    )


@router.post(
    "/runs/{runid}/{config}/archive",
    summary="Archive a run",
    description=(
        "Requires JWT `rq:enqueue` and authorized run access. "
        "Checks locks/jobs and enqueues archive creation."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("archive_run"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Archive job accepted and `job_id` returned.",
        extra={
            400: "Archive request failed validation/business rules (locks, running archive job). Returns the canonical error payload.",
            404: "Run was not found. Returns the canonical error payload.",
        },
    ),
)
async def archive_run(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
        _authorize_private_archive(claims, runid, "private/archive")
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine archive auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        payload = await parse_request_payload(request)
        comment = payload.get("comment")
        if isinstance(comment, list):
            comment = comment[0] if comment else None
        if comment is not None:
            comment = str(comment).strip()
            if len(comment) > 40:
                comment = comment[:40]
        else:
            comment = ""

        wd = get_wd(runid)
        if not _exists(wd):
            return error_response(f"Project {runid} not found", status_code=404)

        locked = [name for name, state in lock_statuses(runid).items() if name.endswith(".nodb") and state]
        if locked:
            return error_response(
                "Cannot archive while files are locked: " + ", ".join(locked),
                status_code=400,
            )

        prep = RedisPrep.getInstance(wd)
        if _archive_job_in_progress(prep):
            return error_response(
                "An archive job is already running for this project",
                status_code=400,
            )

        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with _archive_admission_boundary(), redis.Redis(**conn_kwargs) as redis_conn, rq_submission_lock(
            redis_conn, f"{runid}:archive", lifecycle_key=runid
        ) as lease:
            if single_input_uploads_enabled(Ron.getInstance(wd)):
                require_idle(prep, redis_conn)
            queue = Queue(FORK_ARCHIVE_QUEUE, connection=redis_conn)
            state = _reconcile_archive_receipt(
                prep, redis_conn, runid, lease_checkpoint=lease.checkpoint
            )
            if state in {"active", "mismatch"}:
                return error_response(
                    "An archive job is already running for this project",
                    status_code=400,
                )
            job_id = new_rq_job_id()
            lease.checkpoint()
            prep.set_archive_job_id(job_id)
            lease.checkpoint()
            job = queue.enqueue_call(
                archive_rq,
                (runid, comment, _archive_retention_actor(claims)),
                timeout=RQ_TIMEOUT,
                job_id=job_id,
            )
        try:
            StatusMessenger.publish(f"{runid}:archive", f"rq:{job.id} ENQUEUED archive_rq({runid})")
        except redis.RedisError:
            logger.warning("Status publish failed after archive enqueue for %s", runid, exc_info=True)
        return JSONResponse({"job_id": job.id})
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except ArchiveAdmissionUnavailable:
        logger.exception("rq-engine archive admission unavailable")
        return error_response("Submission admission is temporarily unavailable", status_code=503, code="service_unavailable")
    except RequestPayloadError:
        raise
    except Exception:
        logger.exception("rq-engine archive enqueue failed")
        return error_response_with_traceback("Error enqueueing archive job", status_code=500)


@router.post(
    "/runs/{runid}/{config}/restore-archive",
    summary="Restore a run archive",
    description=(
        "Requires JWT `rq:enqueue` and authorized run access. "
        "Checks the archive and locks, then enqueues restoration."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("restore_archive"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Restore job accepted and `job_id` returned.",
        extra={
            400: "Restore request failed validation/business rules (missing params, locks, running archive job). Returns the canonical error payload.",
            404: "Run or archive was not found. Returns the canonical error payload.",
        },
    ),
)
async def restore_archive(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine restore auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    webhook_error = await reject_unsupported_webhook(request)
    if webhook_error is not None:
        return webhook_error

    try:
        payload = await parse_request_payload(request)
        archive_name = payload.get("archive_name")
        if isinstance(archive_name, list):
            archive_name = archive_name[0] if archive_name else None
        if not archive_name:
            return error_response("Missing archive_name parameter", status_code=400)
        _authorize_private_archive(claims, runid, str(archive_name))

        wd = get_wd(runid)
        if not _exists(wd):
            return error_response(f"Project {runid} not found", status_code=404)

        locked = [name for name, state in lock_statuses(runid).items() if name.endswith(".nodb") and state]
        if locked:
            return error_response(
                "Cannot restore while files are locked: " + ", ".join(locked),
                status_code=400,
            )

        try:
            archive_path = _resolve_run_archive_path(wd, str(archive_name))
        except ValueError as exc:
            return error_response(str(exc), status_code=400, code="validation_error")
        if not os.path.exists(archive_path):
            return error_response(f"Archive {archive_name} not found", status_code=404)

        prep = RedisPrep.getInstance(wd)
        if _archive_job_in_progress(prep):
            return error_response(
                "An archive job is already running for this project",
                status_code=400,
            )

        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with _archive_admission_boundary(), redis.Redis(**conn_kwargs) as redis_conn, rq_submission_lock(
            redis_conn, f"{runid}:archive", lifecycle_key=runid
        ) as lease:
            if single_input_uploads_enabled(Ron.getInstance(wd)):
                require_idle(prep, redis_conn)
            queue = Queue(FORK_ARCHIVE_QUEUE, connection=redis_conn)
            state = _reconcile_archive_receipt(
                prep, redis_conn, runid, lease_checkpoint=lease.checkpoint
            )
            if state in {"active", "mismatch"}:
                return error_response(
                    "An archive job is already running for this project",
                    status_code=400,
                )
            job_id = new_rq_job_id()
            lease.checkpoint()
            prep.set_archive_job_id(job_id)
            lease.checkpoint()
            job = queue.enqueue_call(
                restore_archive_rq,
                (runid, archive_name),
                timeout=RQ_TIMEOUT,
                job_id=job_id,
            )
        try:
            StatusMessenger.publish(
                f"{runid}:archive",
                f"rq:{job.id} ENQUEUED restore_archive_rq({runid}, {archive_name})",
            )
        except redis.RedisError:
            logger.warning("Status publish failed after restore enqueue for %s", runid, exc_info=True)

        return JSONResponse({"job_id": job.id})
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except ArchiveAdmissionUnavailable:
        logger.exception("rq-engine restore admission unavailable")
        return error_response("Submission admission is temporarily unavailable", status_code=503, code="service_unavailable")
    except RequestPayloadError:
        raise
    except Exception:
        logger.exception("rq-engine restore enqueue failed")
        return error_response_with_traceback("Error enqueueing restore job", status_code=500)


@router.post(
    "/runs/{runid}/{config}/delete-archive",
    summary="Delete a run archive",
    description=(
        "Requires JWT `rq:enqueue` and authorized run access. "
        "Checks the archive and locks, then deletes it synchronously."
    ),
    tags=["rq-engine", "runs"],
    operation_id=rq_operation_id("delete_archive"),
    responses=agent_route_responses(
        success_code=200,
        success_description="Archive deleted.",
        extra={
            400: "Delete request failed validation/business rules (missing params, locks, running archive job). Returns the canonical error payload.",
            404: "Run or archive was not found. Returns the canonical error payload.",
        },
    ),
)
async def delete_archive(runid: str, config: str, request: Request) -> JSONResponse:
    try:
        claims = require_jwt(request, required_scopes=RQ_ENQUEUE_SCOPES)
        authorize_run_access(claims, runid)
    except AuthError as exc:
        return error_response(exc.message, status_code=exc.status_code, code=exc.code)
    except Exception:
        logger.exception("rq-engine delete-archive auth failed")
        return error_response_with_traceback("Failed to authorize request", status_code=401)

    try:
        payload = await parse_request_payload(request)
        archive_name = payload.get("archive_name")
        if isinstance(archive_name, list):
            archive_name = archive_name[0] if archive_name else None
        if not archive_name:
            return error_response("Missing archive_name parameter", status_code=400)
        _authorize_private_archive(claims, runid, str(archive_name))

        wd = get_wd(runid)
        if not _exists(wd):
            return error_response(f"Project {runid} not found", status_code=404)

        locked = [name for name, state in lock_statuses(runid).items() if name.endswith(".nodb") and state]
        if locked:
            return error_response(
                "Cannot delete while files are locked: " + ", ".join(locked),
                status_code=400,
            )

        try:
            archive_path = _resolve_run_archive_path(
                wd,
                str(archive_name),
                verify_private=False,
            )
        except ValueError as exc:
            return error_response(str(exc), status_code=400, code="validation_error")
        relative_archive = Path(archive_path).relative_to(Path(wd).resolve())
        is_private = relative_archive.parts[:2] == ("archives", "private")
        if not os.path.exists(archive_path):
            if is_private:
                await run_in_threadpool(
                    _repair_private_archive_deletion,
                    wd=wd,
                    runid=runid,
                    archive_path=archive_path,
                    relative_archive=relative_archive,
                    remove_bundle=False,
                )
            return error_response(f"Archive {archive_name} not found", status_code=404)

        prep = RedisPrep.getInstance(wd)
        if _archive_job_in_progress(prep):
            return error_response(
                "An archive job is already running for this project",
                status_code=400,
            )

        conn_kwargs = redis_connection_kwargs(RedisDB.RQ)
        with _archive_admission_boundary(), redis.Redis(**conn_kwargs) as redis_conn, rq_submission_lock(
            redis_conn, f"{runid}:archive", lifecycle_key=runid
        ) as lease:
            state = _reconcile_archive_receipt(
                prep, redis_conn, runid, lease_checkpoint=lease.checkpoint
            )
            if state in {"active", "mismatch"}:
                return error_response(
                    "An archive job is already running for this project",
                    status_code=400,
                )
            lease.checkpoint()
            if is_private:
                await run_in_threadpool(
                    _repair_private_archive_deletion,
                    wd=wd,
                    runid=runid,
                    archive_path=archive_path,
                    relative_archive=relative_archive,
                    remove_bundle=True,
                )
            else:
                os.remove(archive_path)
            prep.clear_archive_job_id()
        StatusMessenger.publish(f"{runid}:archive", f"Archive deleted: {archive_name}")

        return JSONResponse({})
    except RqSubmissionConflict as exc:
        return error_response(str(exc), status_code=409, code="conflict")
    except ArchiveAdmissionUnavailable:
        logger.exception("rq-engine delete-archive admission unavailable")
        return error_response(
            "Submission admission is temporarily unavailable",
            status_code=503,
            code="service_unavailable",
        )
    except RequestPayloadError:
        raise
    except Exception:
        logger.exception("rq-engine delete-archive failed")
        return error_response_with_traceback("Error deleting archive", status_code=500)

FORK_ARCHIVE_QUEUE = "fork-archive"

__all__ = ["router"]
