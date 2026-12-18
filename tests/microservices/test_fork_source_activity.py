"""Fork admission against real RQ jobs, RedisPrep receipts and submission locks."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis.client import Redis
from rq import Queue
from rq.job import Job, JobStatus

from tests.rq.test_rq212_lifecycle import lifecycle, state, wait_for  # noqa: F401
from wepppy.microservices.rq_engine import fork_archive_routes as routes
from wepppy.nodb import redis_prep
from wepppy.rq import submission_recovery

pytestmark = [pytest.mark.integration, pytest.mark.slow]


@pytest.fixture
def fork_source(lifecycle, tmp_path, monkeypatch):
    source = tmp_path / lifecycle.prefix
    source.mkdir()
    target = tmp_path / (source.name + "-copy")
    connection = lifecycle.connection
    socket = connection.connection_pool.connection_kwargs["path"]
    metadata = Redis(unix_socket_path=socket, db=3, decode_responses=True)
    monkeypatch.setattr(redis_prep, "redis_client", lambda *a, **kw: metadata)
    monkeypatch.setattr(submission_recovery, "_LIFECYCLE_LOCK_DIR", str(tmp_path / "leases"))
    monkeypatch.setattr(routes, "redis_connection_kwargs", lambda db: {"unix_socket_path": socket, "db": 2})
    monkeypatch.setattr(routes, "redis", SimpleNamespace(Redis=Redis))
    monkeypatch.setattr(routes, "_resolve_bearer_claims", lambda request: {"token_class": "service"})
    monkeypatch.setattr(routes, "authorize_run_access", lambda *a, **kw: None)
    monkeypatch.setattr(routes, "get_wd", lambda runid, **kw: str(tmp_path / runid))
    monkeypatch.setattr(routes, "get_primary_wd", lambda runid: str(tmp_path / runid))
    monkeypatch.setattr(routes, "generate_runid", lambda email: target.name)
    monkeypatch.setattr(routes, "get_run_owners_lazy", lambda runid: [])
    monkeypatch.setattr(routes.Ron, "getInstance", lambda wd: SimpleNamespace(config_stem="cfg"))
    app = FastAPI()
    app.include_router(routes.router)
    prep = redis_prep.RedisPrep.getInstance(str(source))
    queue = Queue(routes.FORK_ARCHIVE_QUEUE, connection=connection)
    with TestClient(app) as client:
        def submit(**payload):
            return client.post(f"/runs/{source.name}/cfg/fork", json=payload)

        yield SimpleNamespace(submit=submit, prep=prep, source=source, target=target, queue=queue)
    metadata.close()


def test_finished_parent_running_child_rejects_then_allows_retry(lifecycle, fork_source):
    h, fork = lifecycle, fork_source
    parent = h.enqueue()
    child = h.enqueue(operation="hold", depends_on=parent)
    parent.meta["jobs:1,func:run_hillslopes_rq"] = child.id
    parent.save_meta()
    fork.prep.set_rq_job_id("run_wepp_rq", parent.id)
    before = fork.queue.job_ids
    with h.worker(burst=True) as worker:
        wait_for(lambda: h.connection.get(child.id + ":started"))
        assert state(parent) == "finished"
        response = fork.submit(skip_wepp_runs_output=True)
        assert response.status_code == 409, response.text
        error = response.json()["error"]
        assert error["code"] == "conflict"
        assert error["message"] == "This project has active tasks. Wait for them to finish, then try forking again."
        assert child.id not in response.text and parent.id not in response.text
        assert state(child) == "started"
        assert fork.queue.job_ids == before
        assert fork.prep.get_rq_job_ids() == {"run_wepp_rq": parent.id}
        assert not fork.target.exists()
        for prefix in (routes.FORK_DESTINATION_PLANNED_KEY_PREFIX, routes.FORK_DESTINATION_RECEIPT_KEY_PREFIX):
            assert not h.connection.exists(f"{prefix}:{fork.target.name}")
        h.connection.set(child.id + ":release", "1")
        assert worker.wait(timeout=20) == 0
    assert state(child) == "finished"
    retry = fork.submit(skip_wepp_runs_output=True)
    assert retry.status_code == 200, retry.text
    assert retry.json()["job_id"] in fork.queue.job_ids


def test_running_unrecorded_task_is_scoped_to_source(lifecycle, fork_source):
    h, fork = lifecycle, fork_source
    job = h.enqueue(operation="hold", meta={"runid": fork.source.name})
    with h.worker(burst=True) as worker:
        wait_for(lambda: h.connection.get(job.id + ":started"))
        assert fork.submit(target_runid=fork.target.name).status_code == 409
        assert not fork.target.exists()
        job.meta["runid"] = "another-project"
        job.save_meta()
        assert fork.submit().status_code == 200
        h.connection.set(job.id + ":release", "1")
        assert worker.wait(timeout=20) == 0


@pytest.mark.parametrize("receipt", ["archive", "fork_rq", "build_climate_rq"])
def test_recorded_queued_work_blocks_fork(lifecycle, fork_source, receipt):
    job = lifecycle.enqueue()
    if receipt == "archive":
        fork_source.prep.set_archive_job_id(job.id)
    else:
        fork_source.prep.set_rq_job_id(receipt, job.id)
    assert fork_source.submit().status_code == 409
    assert state(job) == "queued"


def test_failed_tree_with_deferred_remnants_keeps_single_input_protection(
    lifecycle, fork_source, monkeypatch,
):
    parent = lifecycle.enqueue()
    child = lifecycle.enqueue(depends_on=parent)
    parent.set_status(JobStatus.FAILED)
    fork_source.prep.set_rq_job_id("run_wepp_rq", parent.id)
    fork_source.prep.set_rq_job_id("expired_rq", "expired")
    monkeypatch.setattr(routes, "single_input_uploads_enabled", lambda ron: True)
    rejected = fork_source.submit()
    assert rejected.status_code == 409
    assert "fork" in rejected.json()["error"]["message"]
    monkeypatch.setattr(routes, "single_input_uploads_enabled", lambda ron: False)
    assert fork_source.submit().status_code == 200
    assert state(child) == "deferred"

def test_destination_denial_precedes_source_activity(lifecycle, fork_source, monkeypatch):
    fork_source.target.mkdir()
    fork_source.prep.set_rq_job_id("build_soils_rq", lifecycle.enqueue().id)

    def authorize(claims, runid, **kwargs):
        if runid == fork_source.target.name:
            raise routes.AuthError("Access denied", status_code=403, code="forbidden")

    monkeypatch.setattr(routes, "authorize_run_access", authorize)
    response = fork_source.submit(target_runid=fork_source.target.name)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_scheduled_task_blocks_until_canceled(lifecycle, fork_source):
    job = lifecycle.enqueue()
    job.set_status(JobStatus.SCHEDULED)
    fork_source.prep.set_rq_job_id("build_soils_rq", job.id)
    assert fork_source.submit().status_code == 409
    job.cancel()
    assert fork_source.submit().status_code == 200


@pytest.mark.parametrize("registry_only", [False, True])
def test_malformed_live_job_is_not_an_expired_receipt(lifecycle, fork_source, registry_only):
    h = lifecycle
    key = Job.key_for(h.prefix)
    h.connection.hset(key, mapping={"status": "started", "description": "private-job-detail"})
    registry = h.queue.started_job_registry
    if registry_only:
        h.connection.sadd(Queue.redis_queues_keys, h.queue.key)
        h.connection.zadd(registry.key, {h.prefix + ":execution": 1})
    else:
        fork_source.prep.set_rq_job_id("run_wepp_rq", h.prefix)
    try:
        response = fork_source.submit()
        assert response.status_code == 409, response.text
        assert "private-job-detail" not in response.text
        assert "Cannot verify" in response.json()["error"]["message"]
        assert h.connection.exists(key)
        if registry_only:
            assert h.prefix in registry.get_job_ids(cleanup=False)
    finally:
        h.connection.delete(key, registry.key)


@pytest.mark.parametrize(("function", "args", "meta", "expected"), [
    ("wepppy.rq.project_rq.fork_rq", ("source", "other"), {}, True),
    ("wepppy.rq.project_rq.fork_rq", ("other", "source"), {}, True),
    ("wepppy.rq.migrations_rq.migrations_rq", ("other", "source"), {}, True),
    ("wepppy.rq.migrations_rq.migrations_rq", ("source", "other"), {}, False),
    ("wepppy.rq.batch_rq.run_batch_hillslopes_rq", ("source",), {"runid": "batch;;source;;1"}, False),
    ("wepppy.rq.wepp_rq._run_hillslopes_rq", ("source",), {}, True),
])
def test_started_run_identity(function, args, meta, expected):
    job = SimpleNamespace(func_name=function, args=args, meta=meta, kwargs={}, get_status=lambda refresh: "started")
    assert routes._started_job_uses_source(job, "source") is expected
