"""Operator-only Forest qualification on a private copy of the default queue.

The ordinary application and workers never import this entry point.
"""

import logging
import time
from functools import lru_cache

from redis import Redis
from rq import Queue, get_current_job

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.microservices.rq_engine.auth import authorize_run_mutation
from wepppy.nodb.config_builder.disturbed_oss import installed
from wepppy.nodb.core import Climate, Soils, forest_inputs
from wepppy.weppcloud.utils.helpers import get_wd

_runtime = lru_cache(maxsize=1)(installed)


def application():
    """Serve the normal RQ Engine with the optional descriptor attached."""
    from wepppy.microservices.rq_engine import app

    try:
        app.state.disturbed_oss = _runtime()
    except (ValueError, ImportError, OSError, RuntimeError):
        logging.exception("Forest qualification is unavailable")
        app.state.disturbed_oss = None
    return app


def _controllers(runid, owner_id):
    from wepppy.weppcloud.user_preferences import resolve_creation_actor

    claims = {"token_class": "user", "sub": str(int(owner_id))}
    resolve_creation_actor(claims)
    authorize_run_mutation(claims, runid)
    wd = get_wd(runid)
    climate = Climate.getInstance(wd)
    if climate.config_get_str("forest", "recipe") != "disturbed-oss":
        raise ValueError("Expected a Disturbed OSS project")
    return climate, Soils.getInstance(wd)


def submit(runid, owner_id):
    """Trusted operator dispatch only. No browser or API accepts an owner ID."""
    from wepppy.forest_inventory import pinned

    climate, soils = _controllers(runid, owner_id)
    admission = forest_inputs.admit(climate, soils, pinned())
    with Redis(**redis_connection_kwargs(RedisDB.RQ)) as conn:
        return Queue(connection=conn).enqueue(
            execute, runid, owner_id, admission, job_timeout=1800
        ).id


def execute(runid, owner_id, admission):
    job = get_current_job()
    if not job:
        raise RuntimeError("An RQ worker must execute qualification")
    climate, soils = _controllers(runid, owner_id)
    runtime = _runtime()
    forest_inputs.run(
        climate,
        soils,
        runtime.inventory,
        runtime.catalog,
        admission,
        threads=1,
        deadline=time.monotonic() + job.timeout,
        cancelled=lambda: job.is_canceled,
    )
    report = forest_inputs.report(climate, soils, runtime.inventory)
    return {k: report[k] for k in ("generation", "days", "gauge_m3", "sediment_kg")}
