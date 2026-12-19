from __future__ import annotations

from wepppy.declarative.policy import require_task

import inspect
import logging
from typing import Callable

import redis
from rq import get_current_job
from rq.job import Job

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.nodb.core import Ron, Wepp
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.nodb.status_messenger import StatusMessenger
from wepppy.weppcloud.bootstrap.git_lock import (
    BOOTSTRAP_GIT_LOCK_TTL_SECONDS,
    acquire_bootstrap_git_lock,
    release_bootstrap_git_lock,
)
from wepppy.weppcloud.utils.helpers import get_wd

try:
    from weppcloud2.discord_bot.discord_client import send_discord_message
except (ModuleNotFoundError, ImportError):
    send_discord_message = None
except (FileNotFoundError, PermissionError) as exc:
    logging.getLogger(__name__).warning("Discord notifications disabled (%s)", exc)
    send_discord_message = None

_LOGGER = logging.getLogger(__name__)
_BOOTSTRAP_GIT_LOCK_CLEANUP_MARGIN_SECONDS = 300


def _bootstrap_autocommit_actor(job: Job | None) -> str:
    job_id = str(getattr(job, "id", "") or "").strip()
    if job_id:
        return f"rq:{job_id}:wepp:auto_commit"
    return "rq:unknown:wepp:auto_commit"


def _prep_autocommit_lock_ttl_seconds(job: Job | None) -> int:
    timeout = getattr(job, "timeout", None)
    if not isinstance(timeout, int):
        return BOOTSTRAP_GIT_LOCK_TTL_SECONDS
    return max(
        BOOTSTRAP_GIT_LOCK_TTL_SECONDS,
        timeout + _BOOTSTRAP_GIT_LOCK_CLEANUP_MARGIN_SECONDS,
    )


def _bootstrap_autocommit_with_lock(
    runid: str,
    wepp: Wepp,
    stage: str,
    *,
    actor: str,
    lock_ttl_seconds: int | None = None,
) -> str | None:
    conn_kwargs = redis_connection_kwargs(RedisDB.LOCK)
    with redis.Redis(**conn_kwargs) as redis_conn:
        lock_kwargs = {} if lock_ttl_seconds is None else {"ttl_seconds": lock_ttl_seconds}
        lock = acquire_bootstrap_git_lock(
            redis_conn,
            runid=runid,
            operation="auto_commit",
            actor=actor,
            **lock_kwargs,
        )
        if lock is None:
            wepp.logger.warning("Skipped bootstrap auto-commit for %s: bootstrap lock busy", stage)
            return None
        try:
            from wepppy.nodb.core import pollutant_bootstrap
            pollutant_bootstrap.check_autocommit(wepp, getattr(get_current_job(), "meta", {}))
            return wepp.bootstrap_commit_inputs(stage)
        finally:
            release_bootstrap_git_lock(redis_conn, runid=runid, token=lock.token)


def _log_complete_rq(
    runid: str,
    auto_commit_inputs: bool = False,
    commit_stage: str = "WEPP pipeline",
    *,
    send_message: Callable[[str], None] | None = send_discord_message,
) -> None:
    """Record final completion metadata and emit notifications for the run."""
    require_task(get_wd(runid), "_log_complete_rq")
    try:
        job = get_current_job()
        wd = get_wd(runid)
        func_name = inspect.currentframe().f_code.co_name
        status_channel = f'{runid}:wepp'
        StatusMessenger.publish(status_channel, f'rq:{job.id} STARTED {func_name}({runid})')

        if auto_commit_inputs:
            wepp = Wepp.getInstance(wd)
            _bootstrap_autocommit_with_lock(
                runid,
                wepp,
                commit_stage,
                actor=_bootstrap_autocommit_actor(job),
            )

        from pathlib import Path
        if (getattr(job, "meta", {}).get("forest")
                or (Path(wd) / "wepp/output/interchange/H.reporting.json").exists()):
            from wepppy.nodb.core import forest
            forest.complete(Wepp.getInstance(wd))

        try:
            prep = RedisPrep.getInstance(wd)
            prep.timestamp(TaskEnum.run_wepp_watershed)
        except FileNotFoundError:
            _LOGGER.info(
                "Skipping run_wepp_watershed prep timestamp for %s: RedisPrep is unavailable",
                runid,
            )

        ron = Ron.getInstance(wd)
        name = ron.name
        scenario = ron.scenario
        config = ron.config_stem

        link = runid
        if name or scenario:
            if name and scenario:
                link = f'{name} - {scenario} _{runid}_'
            elif name:
                link = f'{name} _{runid}_'
            else:
                link = f'{scenario} _{runid}_'

        if send_message is not None:
            send_message(f':fireworks: [{link}](https://wepp.cloud/weppcloud/runs/{runid}/{config}/)')

        StatusMessenger.publish(status_channel, f'rq:{job.id} COMPLETED {func_name}({runid})')
        StatusMessenger.publish(status_channel, f'rq:{job.id} TRIGGER   wepp WEPP_RUN_TASK_COMPLETED')

    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception in _log_complete_rq", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        StatusMessenger.publish(status_channel, f'rq:{job.id} EXCEPTION {func_name}({runid})')
        raise


def _log_prep_complete_rq(
    runid: str,
    auto_commit_inputs: bool = False,
    commit_stage: str = "WEPP prep-only pipeline",
    *,
    send_message: Callable[[str], None] | None = None,
) -> None:
    """Record prep-only completion metadata and emit prep completion trigger."""
    require_task(get_wd(runid), "_log_prep_complete_rq")
    try:
        job = get_current_job()
        wd = get_wd(runid)
        func_name = inspect.currentframe().f_code.co_name
        status_channel = f'{runid}:wepp'
        StatusMessenger.publish(status_channel, f'rq:{job.id} STARTED {func_name}({runid})')

        if auto_commit_inputs:
            wepp = Wepp.getInstance(wd)
            _bootstrap_autocommit_with_lock(
                runid,
                wepp,
                commit_stage,
                actor=_bootstrap_autocommit_actor(job),
                lock_ttl_seconds=_prep_autocommit_lock_ttl_seconds(job),
            )

        if send_message is not None:
            send_message(f":construction: WEPP prep-only complete for {runid}")

        StatusMessenger.publish(status_channel, f'rq:{job.id} COMPLETED {func_name}({runid})')
        StatusMessenger.publish(status_channel, f'rq:{job.id} TRIGGER   wepp WEPP_PREP_TASK_COMPLETED')

    except Exception:
        # Boundary catch: preserve contract behavior while logging unexpected failures.
        __import__("logging").getLogger(__name__).exception("Boundary exception in _log_prep_complete_rq", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
        StatusMessenger.publish(status_channel, f'rq:{job.id} EXCEPTION {func_name}({runid})')
        raise
