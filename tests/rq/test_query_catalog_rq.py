"""Real disposable Redis admission and filesystem refresh recovery."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from uuid import uuid4

import pytest
from rq import Queue, SimpleWorker
from rq.job import JobStatus

from tests.rq.test_batch_task_boundary import isolated_rq
from wepppy.rq import query_catalog_rq as tasks
from wepppy.query_engine import catalog_refresh as core

pytestmark = pytest.mark.integration


class CatalogWorker(SimpleWorker):
    def register_birth(self):
        super().register_birth()
        self.connection.hset(self.key, tasks.WORKER_FIELD, json.dumps(tasks.catalog_worker_configuration()))


@pytest.fixture
def catalog_queue(tmp_path, monkeypatch, isolated_rq):
    root = tmp_path / "runs"
    root.mkdir()
    monkeypatch.setenv("QUERY_CATALOG_ROOTS_JSON", json.dumps([{
        "path": str(root), "namespace": "test-" + uuid4().hex,
        "coordination": str(tmp_path / "coordination"), "layout": "flat",
    }]))
    monkeypatch.setenv("QUERY_CATALOG_REFRESH_ENABLED", "true")
    queue = Queue("query-catalog", connection=isolated_rq)
    worker = CatalogWorker([queue], connection=isolated_rq, name="query-catalog-test-" + uuid4().hex)
    worker.register_birth()
    worker.set_state("idle")
    companions = [CatalogWorker([queue], connection=isolated_rq, name="query-catalog-companion-" + uuid4().hex) for _ in range(11)]
    for companion in companions:
        companion.register_birth()
        companion.set_state("idle")
    from wepppy.rq._query_catalog_admission import initialize_admission, LEDGER_KEY, PAUSE_KEY
    # This fixture owns the disposable Redis server; prior test jobs are deleted.
    isolated_rq.delete(LEDGER_KEY, PAUSE_KEY)
    for owned_key in isolated_rq.scan_iter("query-catalog:pilot:*"):
        isolated_rq.delete(owned_key)
    initialize_admission(isolated_rq, queue)
    worker._catalog_test_companions = companions
    try:
        yield root, queue, worker
    finally:
        worker.register_death()
        for companion in companions:
            companion.register_death()
        queue.delete(delete_jobs=True)


def project(root, name="sample"):
    path = root / name
    path.mkdir()
    (path / "ron.nodb").write_text("{}")
    (path / "values.csv").write_text("value\n1\n")
    return path


def drain(queue, worker):
    worker.register_death()
    worker.work(burst=True)


def discover(queue, worker):
    """Exercise the real asynchronous inventory job before scope admission."""
    tasks.reconcile_query_catalogs(queue=queue)
    drain(queue, worker)
    worker.register_birth()
    worker.set_state("idle")


def test_catalog_dispatch_and_inventory_ignore_batch_backlog(catalog_queue, monkeypatch):
    from datetime import datetime, timezone
    from rq.job import Job
    from wepppy.rq.job_info import recursive_get_job_details

    root, queue, worker = catalog_queue
    # Redirect only the connection: exercise the actual production queue factory.
    monkeypatch.setattr(tasks, "redis_connection_kwargs", lambda _: {"unix_socket_path": queue.connection.connection_pool.connection_kwargs["path"]})
    batch = Queue("batch", connection=queue.connection)
    ordinary = batch.enqueue_call("builtins.str", args=("long batch backlog",))
    # A legacy batch-only consumer must not veto default admission.
    old_worker = SimpleWorker([batch], connection=queue.connection, name="old-batch-" + uuid4().hex)
    old_worker.register_birth()
    try:
        path = project(root)
        core.record_catalog_refresh(path, "values.csv")
        result = tasks.enqueue_catalog_refresh(path)
        job = Job.fetch(result["job_id"], connection=queue.connection)
        assert job.origin == "query-catalog"
        assert recursive_get_job_details(job, queue.connection, datetime.now(timezone.utc))["status"] == "queued"
        drain(queue, worker)
        assert not core.pending_catalog_requests(path)
        assert "values.csv" in {item["path"] for item in json.loads((path / "_query_engine/catalog.json").read_text())["files"]}
        worker.register_birth()
        worker.set_state("idle")
        discovery = tasks.reconcile_query_catalogs()
        inventory_job = Job.fetch(discovery["inventory_job_id"], connection=queue.connection)
        assert inventory_job.origin == "query-catalog"
        drain(queue, worker)
        inventory_job.refresh()
        assert inventory_job.get_status() == JobStatus.FINISHED
        assert batch.get_job_ids() == [ordinary.id]
    finally:
        old_worker.register_death()
        batch.delete(delete_jobs=True)


def test_default_ordinary_backlog_defers_refresh(catalog_queue):
    root, queue, _ = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    default = Queue("default", connection=queue.connection)
    ordinary = default.enqueue_call("builtins.str", args=("ordinary",))
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert result["error_code"] == "query_catalog_ordinary_backlog"
    assert default.get_job_ids() == [ordinary.id]
    assert not queue.count
    ordinary.cancel()
    assert core.pending_catalog_requests(path)


def test_legacy_catalog_subscription_blocks_admission(catalog_queue):
    root, queue, worker = catalog_queue
    legacy = tasks.catalog_worker_configuration()
    legacy["queue"] = "default"
    queue.connection.hset(worker.key, tasks.WORKER_FIELD, json.dumps(legacy))
    path = project(root)
    core.record_catalog_refresh(path)
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert result["error_code"] == "query_catalog_workers_unavailable"
    assert queue.count == 0
    assert core.pending_catalog_requests(path)


@pytest.mark.parametrize("legacy_configuration", [False, True])
def test_catalog_worker_rejects_legacy_execution_authority(catalog_queue, legacy_configuration):
    from rq.job import Job
    from wepppy.rq import _query_catalog_admission as guard

    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    ledger = json.loads(queue.connection.get(guard.LEDGER_KEY))
    if legacy_configuration:
        ledger['jobs'][result['job_id']]['configuration'].pop('queue')
    else:
        queue.connection.hset(Job.key_for(result['job_id']), 'origin', 'batch')
    retained = json.dumps(ledger).encode()
    queue.connection.set(guard.LEDGER_KEY, retained)
    drain(queue, worker)
    job = Job.fetch(result['job_id'], connection=queue.connection)
    assert job.get_status() == JobStatus.FAILED
    assert not (path / '_query_engine/catalog.json').exists()
    assert core.pending_catalog_requests(path)
    assert queue.connection.get(guard.LEDGER_KEY) == retained


@pytest.mark.parametrize("origin", ["default", "batch", "query-catalog"])
@pytest.mark.parametrize("registry", [None, "intermediate", "wip", "deferred", "scheduled"])
def test_missing_ledger_checks_all_queue_histories(catalog_queue, origin, registry):
    from wepppy.rq import _query_catalog_admission as guard

    _, queue, _ = catalog_queue
    queue.connection.delete(guard.LEDGER_KEY)
    identifier = tasks.PREFIX + str(uuid4())
    key = "rq:queue:" + origin if registry is None else "rq:" + registry + ":" + origin
    if registry == "intermediate":
        origin_queue = Queue(origin, connection=queue.connection)
        queue.connection.rpush(origin_queue.key, identifier)
        queue.connection.lmove(origin_queue.key, origin_queue.intermediate_queue_key)
        key = origin_queue.intermediate_queue_key
    elif registry is None:
        queue.connection.rpush(key, identifier)
    else:
        queue.connection.zadd(key, {identifier: 1})
    try:
        with pytest.raises(guard.AdmissionDenied, match="Existing maintenance"):
            guard.initialize_admission(queue.connection, queue)
        assert not queue.connection.exists(guard.LEDGER_KEY)
    finally:
        queue.connection.delete(key)


def test_new_configuration_inventory_rediscovers_legacy_receipts(catalog_queue):
    import hashlib

    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    legacy = tasks.catalog_worker_configuration()
    legacy["queue"] = "default"
    old_id = hashlib.sha256(json.dumps(legacy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    old_key = "query-catalog:inventory:" + old_id
    retained = b'{"legacy_evidence":true}'
    queue.connection.set(old_key, retained)
    assert old_id != tasks._configuration_id()
    discover(queue, worker)
    assert tasks.reconcile_query_catalogs(queue=queue)["admitted"] == 1
    drain(queue, worker)
    assert not core.pending_catalog_requests(path)
    assert (path / "_query_engine/catalog.json").exists()
    assert queue.connection.get(old_key) == retained


def test_concurrent_admission_coalesces_one_job(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path, "values.csv")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: tasks.enqueue_catalog_refresh(path, queue=queue), range(8)))
    assert queue.count == 1
    identifiers = {result["job_id"] for result in results if result.get("job_id")}
    assert identifiers == {queue.get_job_ids()[0]}
    assert identifiers.pop().startswith(tasks.PREFIX)
    drain(queue, worker)
    catalog = json.loads((path / "_query_engine/catalog.json").read_text())
    assert "values.csv" in {item["path"] for item in catalog["files"]}
    assert core.pending_catalog_requests(path) == []


def test_incompatible_worker_blocks_without_losing_request(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    request = core.record_catalog_refresh(path, "values.csv")
    worker.connection.hset(worker.key, tasks.WORKER_FIELD, "{}")
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert result["state"] == "pending"
    assert "job_id" not in result
    assert queue.count == 0
    assert core.pending_catalog_requests(path)[0]["request_id"] == request["request_id"]


def test_existing_started_job_retained_until_terminal(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    first = tasks.enqueue_catalog_refresh(path, queue=queue)
    job = queue.fetch_job(first["job_id"])
    queue.connection.lrem(queue.key, 0, job.id)  # Real workers dequeue before STARTED.
    job.set_status(JobStatus.STARTED)
    core.record_catalog_refresh(path, "values.csv")
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"] == first["job_id"]
    assert queue.count == 0
    job.set_status(JobStatus.FAILED)
    replacement = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert replacement["job_id"] != first["job_id"]


def test_scope_incarnation_separates_old_queued_work(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    first = tasks.enqueue_catalog_refresh(path, queue=queue)
    core.invalidate_catalog_incarnation(path)
    core.record_catalog_refresh(path)
    second = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert first["job_id"] != second["job_id"]


def test_receipt_free_crash_gap_recovered_by_inventory(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    # Models the durable artifact left by death before receipt creation.
    assert not (path / "_query_engine/refresh").exists()
    discover(queue, worker)
    outcome = tasks.reconcile_query_catalogs(queue=queue)
    assert outcome["admitted"] == 1
    assert core.pending_catalog_requests(path)
    identifier = queue.get_job_ids()[0]
    drain(queue, worker)
    assert queue.fetch_job(identifier).get_status() == JobStatus.FINISHED
    assert "values.csv" in {item["path"] for item in json.loads((path / "_query_engine/catalog.json").read_text())["files"]}


def test_redis_discovery_loss_recovers_filesystem_receipts(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path, "values.csv")
    # No Redis index or admission entry exists, as after Redis restart.
    discover(queue, worker)
    assert tasks.reconcile_query_catalogs(queue=queue)["admitted"] == 1
    assert queue.count == 1


def test_explicit_suspension_is_not_retried(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    scope = core.resolve_scope(path)
    tasks.suspend_catalog_refresh(queue.connection, scope.scope_id)
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["error_code"] == "query_catalog_refresh_suspended"
    assert queue.count == 0
    tasks.resume_catalog_refresh(queue.connection, scope.scope_id)
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"]


def test_nested_inventory_scopes_and_bounded_resume(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    parent = project(root)
    child = parent / "_pups/omni/scenarios/child"
    child.mkdir(parents=True)
    (child / "wepp.nodb").write_text("{}")
    monkeypatch.setenv("QUERY_CATALOG_INVENTORY_LIMIT", "1")
    discover(queue, worker)
    for _ in range(8):
        tasks.reconcile_query_catalogs(queue=queue)
    assert queue.count == 2
    assert core.resolve_scope(parent).scope_id != core.resolve_scope(child).scope_id


def test_worker_does_not_publish_old_incarnation(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    core.invalidate_catalog_incarnation(path)
    drain(queue, worker)
    assert queue.fetch_job(result["job_id"]).get_status() == JobStatus.FAILED
    assert not (path / "_query_engine/catalog.json").exists()


def test_arrival_after_worker_snapshot_gets_successor(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path, "values.csv")
    first = tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"]
    original = core.refresh_catalog
    late = []

    def finish_then_invalidate(*args, **kwargs):
        result = original(*args, **kwargs)
        if not late:
            (path / "later.csv").write_text("changed\n2\n")
            late.append(core.record_catalog_refresh(path, "later.csv"))
        return result

    monkeypatch.setattr(core, "refresh_catalog", finish_then_invalidate)
    drain(queue, worker)
    assert queue.fetch_job(first).get_status() == JobStatus.FINISHED
    assert len(core.pending_catalog_requests(path)) == 1
    worker.register_birth()
    worker.set_state("idle")
    tasks.reconcile_query_catalogs(queue=queue)
    second = queue.get_job_ids()[0]
    assert second != first
    drain(queue, worker)
    assert core.pending_catalog_requests(path) == []
    assert "later.csv" in {e["path"] for e in json.loads((path / "_query_engine/catalog.json").read_text())["files"]}


def test_failed_attempt_retains_request_and_backoff(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    path = project(root)
    (path / "broken.parquet").write_bytes(b"not parquet")
    core.record_catalog_refresh(path, "broken.parquet")
    first = tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"]
    drain(queue, worker)
    assert queue.fetch_job(first).get_status() == JobStatus.FAILED
    assert core.pending_catalog_requests(path)
    worker.register_birth()
    worker.set_state("idle")
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["error_code"] == "query_catalog_retry_pending"
    assert queue.count == 0


def test_no_repeat_request_after_clean_tick(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    discover(queue, worker)
    tasks.reconcile_query_catalogs(queue=queue)
    drain(queue, worker)
    worker.register_birth()
    worker.set_state("idle")
    assert core.pending_catalog_requests(path) == []
    outcome = tasks.reconcile_query_catalogs(queue=queue)
    assert outcome["admitted"] == 0
    assert core.pending_catalog_requests(path) == []


@pytest.mark.parametrize("nested", ["rhessys/scenarios/scenario", "runs/child", "_base/runs/child"])
def test_receipt_free_nested_source_inventory(catalog_queue, nested):
    root, queue, worker = catalog_queue
    parent = project(root)
    location = parent / nested
    location.parent.mkdir(parents=True, exist_ok=True)
    child = project(location.parent, location.name)
    discover(queue, worker)
    tasks.reconcile_query_catalogs(queue=queue)
    assert queue.count == 2
    drain(queue, worker)
    assert (child / "_query_engine/catalog.json").is_file()
    assert core.pending_catalog_requests(child) == []


def test_disabled_consumer_configuration_blocks_admission(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    monkeypatch.setenv("QUERY_CATALOG_REFRESH_ENABLED", "false")
    worker.connection.hset(worker.key, tasks.WORKER_FIELD, json.dumps(tasks.catalog_worker_configuration()))
    monkeypatch.setenv("QUERY_CATALOG_REFRESH_ENABLED", "true")
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["error_code"] == "query_catalog_workers_unavailable"
    assert queue.count == 0


def test_cycle_completion_waits_for_acknowledgment(catalog_queue):
    root, queue, worker = catalog_queue
    project(root)
    discover(queue, worker)
    first = tasks.reconcile_query_catalogs(queue=queue)
    assert first["completed_at"] is None
    assert first["state"] == "pending"
    drain(queue, worker)
    second = tasks.reconcile_query_catalogs(queue=queue)
    assert second["completed_at"] is not None
    assert second["state"] == "completed"


def test_new_cycle_resets_errors_and_retains_previous_evidence(catalog_queue):
    root, queue, worker = catalog_queue
    key = "query-catalog:inventory:" + tasks._configuration_id()
    errors = [{"root": "0", "relative": ".", "error": "PermissionError"}]
    queue.connection.set(key, json.dumps({
        "initialized": False, "completed_at": 1,
        "discovery_completed_at": 1, "cycle_errors": errors,
    }))
    tasks.reconcile_query_catalogs(queue=queue)
    state = json.loads(queue.connection.get(key))
    assert state["cycle_errors"] == []
    assert state["previous_cycle_errors"] == errors


def test_missing_namespace_degrades_and_retries_on_next_tick(catalog_queue):
    root, queue, worker = catalog_queue
    root.rmdir()
    discover(queue, worker)
    missing = tasks.reconcile_query_catalogs(queue=queue)
    assert missing["state"] == "degraded"
    assert missing["completed_at"] is None
    root.mkdir()
    path = project(root)
    discover(queue, worker)
    recovered = tasks.reconcile_query_catalogs(queue=queue)
    assert recovered["admitted"] == 1
    drain(queue, worker)
    assert (path / "_query_engine/catalog.json").is_file()


def test_missing_redundant_alias_does_not_degrade(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    from dataclasses import replace
    roots = core.configured_roots()
    monkeypatch.setattr(core, "configured_roots", lambda: roots + [replace(roots[0], path=root / "missing-alias")])
    # Worker advertisements must describe the same configured roots.
    for consumer in [worker, *worker._catalog_test_companions]:
        consumer.register_death()
        consumer.register_birth()
        consumer.set_state("idle")
    discover(queue, worker)
    result = tasks.reconcile_query_catalogs(queue=queue)
    assert result["state"] == "completed"


def test_ambiguous_transaction_commit_coalesces_on_retry(catalog_queue, monkeypatch):
    import redis
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    original_pipeline = queue.connection.pipeline
    injected = []

    def pipeline_with_lost_reply(*args, **kwargs):
        pipeline = original_pipeline(*args, **kwargs)
        execute = pipeline.execute

        def commit_then_disconnect(*args, **kwargs):
            result = execute(*args, **kwargs)
            if not injected:
                injected.append(True)
                raise redis.ConnectionError("test lost reply after real Redis commit")
            return result

        pipeline.execute = commit_then_disconnect
        return pipeline

    monkeypatch.setattr(queue.connection, "pipeline", pipeline_with_lost_reply)
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert result["error_code"] == "query_catalog_dispatch_unavailable"
    assert queue.count == 1
    retry = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert retry["job_id"] == queue.get_job_ids()[0]
    assert queue.count == 1
    drain(queue, worker)
    assert core.pending_catalog_requests(path) == []


def test_killed_worker_recovers_after_rq_abandonment(catalog_queue, monkeypatch):
    import multiprocessing
    import time
    from rq.registry import StartedJobRegistry

    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path, "values.csv")
    first = tasks.enqueue_catalog_refresh(path, queue=queue, timeout=10)["job_id"]
    context = multiprocessing.get_context("fork")
    entered = context.Event()
    original = core.refresh_catalog

    def pause_before_scan(*args, **kwargs):
        entered.set()
        time.sleep(60)
        return original(*args, **kwargs)

    monkeypatch.setattr(core, "refresh_catalog", pause_before_scan)
    worker.register_death()
    process = context.Process(target=worker.work, kwargs={"burst": True})
    process.start()
    try:
        assert entered.wait(10), "worker did not enter refresh boundary"
        process.kill()
        process.join(10)
        assert not process.is_alive()
    finally:
        if process.is_alive():
            process.kill()
            process.join(10)
    assert core.pending_catalog_requests(path)
    # Real RQ abandonment cleanup, advancing its cutoff to avoid waiting TTL.
    StartedJobRegistry(queue=queue).cleanup(timestamp=time.time() + 7200)
    assert queue.fetch_job(first).get_status() == JobStatus.FAILED
    monkeypatch.setattr(core, "refresh_catalog", original)
    worker.register_death()
    worker.register_birth()
    worker.set_state("idle")
    tasks.reconcile_query_catalogs(queue=queue)
    successor = queue.get_job_ids()[0]
    assert successor != first
    drain(queue, worker)
    assert core.pending_catalog_requests(path) == []
    assert (path / "_query_engine/catalog.json").is_file()


@pytest.fixture
def enqueue_metadata(monkeypatch):
    from wepppy.rq import auth_actor
    from wepppy.observability.correlation import set_correlation_id, reset_correlation_id

    # Restore any hook installation after this test, while supporting suites
    # that installed the real production hook before reaching this module.
    monkeypatch.setattr(Queue, "enqueue", Queue.enqueue)
    monkeypatch.setattr(Queue, "enqueue_call", Queue.enqueue_call)
    monkeypatch.setattr(Queue, "_auth_actor_wrapped", getattr(Queue, "_auth_actor_wrapped", False), raising=False)
    auth_actor.install_rq_auth_actor_hook()
    actor = {"token_class": "session", "session_id": "catalog-test-session"}
    actor_token = auth_actor.set_auth_actor(actor)
    correlation = "cid-catalog-transaction-test"
    correlation_token = set_correlation_id(correlation)
    try:
        yield actor, correlation
    finally:
        reset_correlation_id(correlation_token)
        auth_actor.reset_auth_actor(actor_token)


def test_real_watch_conflict_keeps_durable_request(catalog_queue, monkeypatch, enqueue_metadata):
    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    scope = core.resolve_scope(path)
    key = tasks._admission_key(scope.scope_id, scope.incarnation)
    original_pipeline = queue.connection.pipeline
    conflicted = []

    def pipeline_with_competing_writer(*args, **kwargs):
        pipeline = original_pipeline(*args, **kwargs)
        execute = pipeline.execute

        def competing_commit(*args, **kwargs):
            if not conflicted:
                conflicted.append(True)
                queue.connection.set(key, "test-competing-admission")
            return execute(*args, **kwargs)

        pipeline.execute = competing_commit
        return pipeline

    monkeypatch.setattr(queue.connection, "pipeline", pipeline_with_competing_writer)
    before = set(queue.connection.scan_iter("rq:job:*"))
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["error_code"] == "query_catalog_admission_contended"
    assert queue.count == 0
    assert core.pending_catalog_requests(path)
    assert set(queue.connection.scan_iter("rq:job:*")) == before
    identifier = tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"]
    assert queue.count == 1
    job = queue.fetch_job(identifier)
    actor, correlation = enqueue_metadata
    assert job.meta["auth_actor"] == actor
    assert job.meta["correlation_id"] == correlation
    assert job.meta["query_catalog_maintenance"] is True


def test_enabled_default_host_requires_explicit_roots(monkeypatch):
    monkeypatch.delenv("QUERY_CATALOG_ROOTS_JSON", raising=False)
    monkeypatch.setenv("QUERY_CATALOG_REFRESH_ENABLED", "true")
    with pytest.raises(ValueError, match="QUERY_CATALOG_ROOTS_JSON"):
        tasks.catalog_worker_configuration()
    with pytest.raises(ValueError, match="QUERY_CATALOG_ROOTS_JSON"):
        tasks.reconcile_query_catalogs()
    monkeypatch.setenv("QUERY_CATALOG_REFRESH_ENABLED", "false")
    configuration = tasks.catalog_worker_configuration()
    assert configuration["enabled"] is False
    assert any(root["namespace"] == "legacy:runs" for root in configuration["roots"])


def test_queued_child_fails_after_owner_freeze(catalog_queue):
    root, queue, worker = catalog_queue
    parent = project(root)
    child_root = parent / "_pups/omni/scenarios"
    child_root.mkdir(parents=True)
    child = project(child_root, "child")
    core.record_catalog_refresh(child, "values.csv")
    identifier = tasks.enqueue_catalog_refresh(child, queue=queue)["job_id"]
    (parent / "READONLY").write_text("frozen")
    drain(queue, worker)
    assert queue.fetch_job(identifier).get_status() == JobStatus.FAILED
    assert not (child / "_query_engine/catalog.json").exists()
    assert core.pending_catalog_requests(child)
    worker.register_birth()
    worker.set_state("idle")
    assert tasks.reconcile_query_catalogs(queue=queue)["admitted"] == 0
    assert queue.count == 1
    drain(queue, worker)
    assert tasks.reconcile_query_catalogs(queue=queue)["admitted"] == 0
    assert core.pending_catalog_requests(child)


def test_shipped_scheduler_admits_inventory_and_refresh_on_catalog(catalog_queue):
    """Exercise shipped YAML through dispatch, real admission and artifact readback."""
    from wepppy.tools import scheduler

    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path, "values.csv")
    config = scheduler._load_config(str(Path(__file__).resolve().parents[2] / "docker/scheduled-tasks.yml"))
    spec = next(item for item in scheduler._normalize_tasks(config["tasks"], config)
                if item.name == "query_catalog_refresh")
    scheduled_queue = Queue(spec.queue, connection=queue.connection)
    state = scheduler.TaskState(spec, None, 0)

    assert scheduler._enqueue_task(scheduled_queue, state)
    admitted = queue.get_jobs()
    assert admitted, "Scheduled reconciliation must admit work to the consumer queue"
    assert all(job.origin == "query-catalog" for job in admitted)
    drain(queue, worker)
    worker.register_birth()
    worker.set_state("idle")
    assert scheduler._enqueue_task(scheduled_queue, state)
    drain(queue, worker)

    assert not core.pending_catalog_requests(path)
    entries = json.loads((path / "_query_engine/catalog.json").read_text())["files"]
    assert "values.csv" in {entry["path"] for entry in entries}
    assert Queue("batch", connection=queue.connection).count == 0


def test_browser_preparation_registers_one_work_item_and_runs_sql(catalog_queue, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from starlette.testclient import TestClient
    import pyarrow as pa
    import pyarrow.parquet as pq

    from wepppy.query_engine.app import server
    from wepppy.query_engine.app import access
    from wepppy.query_engine.app.helpers import QueryTarget

    root, queue, worker = catalog_queue
    path = project(root, 'ab-run')
    (path / 'PUBLIC').touch()
    dataset = path / 'result.parquet'
    pq.write_table(pa.table({'value': [17]}), dataset)
    monkeypatch.setattr(access, 'resolve_http_target', lambda _: QueryTarget(
        'ab-run', 'cfg', path, 'ab-run', path,
    ))
    monkeypatch.setattr(tasks, 'redis_connection_kwargs', lambda _: {
        'unix_socket_path': queue.connection.connection_pool.connection_kwargs['path'],
    })
    # The HTTP fork-readiness check must use this test's disposable Redis too.
    monkeypatch.setattr(access.rq_auth, 'redis_connection_kwargs', tasks.redis_connection_kwargs)
    headers = {'Sec-Fetch-Site': 'same-origin'}
    prefix = '/runs/ab-run/cfg'
    with TestClient(server.create_app()) as client:
        assert client.get(prefix + '/catalog/status').status_code == 503
        assert not (path / core.REFRESH_PATH).exists()
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(lambda _: client.post(
                prefix + '/catalog/prepare', json={}, headers=headers), range(2)))
        assert all(response.status_code == 202 or (
            response.status_code == 503 and response.headers['Retry-After'] == '2'
        ) for response in responses)
        assert len(core.pending_catalog_requests(path)) == 1
        status = client.get(prefix + '/catalog/status')
        assert status.status_code == 202
        assert status.json() == {'state': 'preparing', 'code': 'catalog_preparing'}
        assert not queue.get_job_ids()
        scheduled = tasks.reconcile_query_catalogs(queue=queue)
        assert scheduled['admitted'] == 1
        assert len(set(queue.get_job_ids()) - {scheduled['inventory_job_id']}) == 1
        drain(queue, worker)
        assert client.get(prefix + '/catalog/status').json() == {'state': 'ready'}

        query = {'catalog_mode': 'wait', 'datasets': ['result.parquet']}
        result = client.post(prefix + '/query', json=query, headers=headers)
        assert result.status_code == 200
        assert result.json()['records'] == [{'value': 17}]

        # Change a required source without recording producer intent. SQL must
        # return a typed wait and leave publication to background maintenance.
        pq.write_table(pa.table({'value': [23, 24]}), dataset)
        stale = client.post(prefix + '/query', json=query, headers=headers)
        assert stale.status_code == 202
        assert core.pending_catalog_requests(path)[0]['asset_path'] == 'result.parquet'
        worker.register_birth()
        worker.set_state('idle')
        tasks.reconcile_query_catalogs(queue=queue)
        drain(queue, worker)
        result = client.post(prefix + '/query', json=query, headers=headers)
        assert result.status_code == 200
        assert result.json()['records'] == [{'value': 23}, {'value': 24}]


def test_browser_prepare_worker_must_advertise_source_containment(catalog_queue):
    root, queue, worker = catalog_queue
    path = project(root)
    assert core.prepare_catalog_intent(path) == 'pending'
    config = tasks.catalog_worker_configuration()
    config.pop('browser_prepare_protocol')
    queue.connection.hset(worker.key, tasks.WORKER_FIELD, json.dumps(config))
    result = tasks.enqueue_catalog_refresh(path, queue=queue)
    assert result['error_code'] == 'query_catalog_workers_unavailable'
    assert queue.get_job_ids() == []
    assert len(core.pending_catalog_requests(path)) == 1


def test_catalog_dirty_cleanup_preserves_a_racing_receipt(catalog_queue, monkeypatch):
    root, queue, _worker = catalog_queue
    path = project(root)
    key = 'query-catalog:dirty:' + tasks._configuration_id()
    queue.connection.sadd(key, str(path))
    original = queue.connection.srem

    def racing_removal(name, *items):
        if name == key and str(path) in items:
            core.record_catalog_refresh(path, 'values.csv')
            queue.connection.sadd(name, str(path))
        return original(name, *items)

    monkeypatch.setattr(queue.connection, 'srem', racing_removal)
    tasks.reconcile_query_catalogs(queue=queue)
    assert len(core.pending_catalog_requests(path)) == 1
    assert queue.connection.sismember(key, str(path))


@pytest.mark.parametrize('source_dir,should_publish', [('watershed', True), ('private', False)])
def test_browser_worker_keeps_exact_omni_parent_source_policy(catalog_queue, source_dir, should_publish):
    root, queue, worker = catalog_queue
    parent = project(root)
    source = parent / source_dir / 'values.csv'
    source.parent.mkdir()
    source.write_text('value\n9\n')
    child = parent / '_pups/omni/scenarios/child'
    child.mkdir(parents=True)
    (child / 'inherit.csv').symlink_to(source)
    assert core.browser_catalog_parent(child) == parent
    assert core.prepare_catalog_intent(child) == 'pending'
    admission = tasks.enqueue_catalog_refresh(child, queue=queue)
    assert admission['state'] == 'queued'
    drain(queue, worker)
    job = queue.fetch_job(admission['job_id'])
    if should_publish:
        assert job.get_status() == JobStatus.FINISHED
        catalog = json.loads((child / '_query_engine/catalog.json').read_text())
        assert any(entry['path'] == 'inherit.csv' for entry in catalog['files'])
    else:
        assert job.get_status() == JobStatus.FAILED
        assert not (child / '_query_engine/catalog.json').exists()
        assert len(core.pending_catalog_requests(child)) == 1


def test_admin_catalog_panels_expose_pause_and_expired_claim_without_mutation(catalog_queue):
    from wepppy.rq import _query_catalog_admission as admission
    from wepppy.rq.query_catalog_monitor import catalog_panels

    _, queue, _ = catalog_queue
    conn = queue.connection
    ledger = admission._ledger(conn)
    ledger['jobs']['query_catalog_refresh_' + str(uuid4())] = {
        'kind': 'refresh', 'configuration': {}, 'claimed': True, 'reserved_at': 1,
    }
    before = json.dumps(ledger)
    conn.set(admission.LEDGER_KEY, before)
    conn.set(admission.PAUSE_KEY, '/private/run/secret')
    panels = dict(catalog_panels(conn))
    panel = panels['Catalog admission']
    rows = dict(panel['rows'])
    assert rows['Pause expires'] == 'No expiry'
    assert rows['Uncertain reservations'] == 1
    assert rows['Default workers'] == '0 compatible, 0 incompatible'
    assert 'secret' not in str(panels)
    assert 'Catalog admission is paused.' in panel['messages']
    assert conn.get(admission.LEDGER_KEY) == before.encode()
    assert 'No scheduler summary' in panels['Catalog health']['messages'][0]


def test_admin_health_reads_committed_tick_and_isolates_malformed_summary(catalog_queue):
    from wepppy.rq.query_catalog_monitor import catalog_panels

    _, queue, _ = catalog_queue
    conn = queue.connection
    tasks.reconcile_query_catalogs(queue=queue)
    panels = dict(catalog_panels(conn))
    rows = dict(panels['Catalog health']['rows'])
    assert rows['Last committed scheduler tick'].endswith(' UTC')
    assert rows['Pending locators'] == 0
    assert rows['Reconciliation errors'] == 0
    key = 'query-catalog:inventory:' + tasks._configuration_id()
    oversized = conn.get(key + ':health') + b' ' * 4100 + b'private-value'
    conn.set(key + ':health', oversized)
    assert dict(catalog_panels(conn))['Catalog health']['messages'] == ['Monitoring data unavailable.']
    conn.set(key + ':health', '{"tick": "private-value"}')
    panels = dict(catalog_panels(conn))
    assert panels['Catalog health']['messages'] == ['Monitoring data unavailable.']
    assert panels['Catalog admission']['messages'] == ['Worker compatibility blocks admission.']
    assert 'private-value' not in str(panels)


def test_batch_owner_cap_counts_legacy_bindings_and_releases_slots(catalog_queue, monkeypatch):
    from rq.job import Job
    from wepppy.rq import _query_catalog_admission as admission

    root, queue, worker = catalog_queue
    conn = queue.connection
    config = tasks.catalog_worker_configuration()
    batch = dict(config['roots'][0], layout='batch')
    monkeypatch.setenv('QUERY_CATALOG_ROOTS_JSON', json.dumps([batch]))
    for consumer in [worker, *worker._catalog_test_companions]:
        conn.hset(consumer.key, tasks.WORKER_FIELD, json.dumps(tasks.catalog_worker_configuration()))
    children = []
    for owner in ('first', 'second'):
        runs = root / owner / 'runs'
        runs.mkdir(parents=True)
        for n in range(4):
            child = project(runs, str(n))
            core.record_catalog_refresh(child, 'values.csv')
            children.append(child)

    def enqueue(path):
        return tasks.enqueue_catalog_refresh(path, queue=queue)

    first = enqueue(children[0])['job_id']
    conn.set(admission.OWNER_POLICY_KEY, batch['namespace'])
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(enqueue, children[1:4]))
        # Competing writers can all contend. Retry sequentially to converge.
        results = [enqueue(child) for child in children[1:4]]
        assert len(queue.get_job_ids()) == 2
        deferred = [child for child, result in zip(children[1:4], results)
                    if result.get('error_code') == admission.OWNER_PENDING]
        assert len(deferred) == 2
        assert core.pending_catalog_requests(deferred[0])
        assert enqueue(children[4])['job_id']
        Job.fetch(first, connection=conn).cancel()
        assert enqueue(deferred[0])['job_id']
        conn.delete(admission.OWNER_POLICY_KEY)
        assert enqueue(deferred[1])['job_id']
        drain(queue, worker)
        for child in [*children[1:4], children[4]]:
            assert not core.pending_catalog_requests(child)
            assert any(row['path'] == 'values.csv' for row in
                       json.loads((child / '_query_engine/catalog.json').read_text())['files'])
    finally:
        conn.delete(admission.OWNER_POLICY_KEY)

@pytest.mark.parametrize("registration", ["mixed", "dead", "expired"])
def test_execution_rechecks_live_exclusive_consumer_after_enqueue(catalog_queue, registration):
    from rq.job import Job
    from wepppy.rq import _query_catalog_admission as guard

    root, queue, worker = catalog_queue
    path = project(root)
    core.record_catalog_refresh(path)
    job = Job.fetch(tasks.enqueue_catalog_refresh(path, queue=queue)["job_id"], connection=queue.connection)
    job.worker_name = worker.name
    job.set_status(JobStatus.STARTED)
    if registration == "mixed":
        queue.connection.hset(worker.key, "queues", "query-catalog,fork-archive")
    elif registration == "dead":
        queue.connection.hset(worker.key, "death", "2026-01-01T00:00:00Z")
    else:
        queue.connection.delete(worker.key)
    with pytest.raises(ValueError, match="worker did not advertise"):
        guard.authorize_job(queue.connection, job, kind="refresh", pilot_id=None,
                            scope_id=core.resolve_scope(path, create=False).scope_id, wd=str(path))
    assert not guard._ledger(queue.connection)["jobs"][job.id]["claimed"]
    assert core.pending_catalog_requests(path)
    assert not (path / "_query_engine/catalog.json").exists()


def test_single_catalog_slot_alternates_contended_inventory_and_refresh(catalog_queue, monkeypatch):
    root, queue, worker = catalog_queue
    for companion in worker._catalog_test_companions:
        companion.register_death()
    monkeypatch.setenv("QUERY_CATALOG_INVENTORY_LIMIT", "1")
    paths = [project(root, name) for name in ("a", "b", "c")]
    tasks.reconcile_query_catalogs(queue=queue)
    for path in paths:
        core.record_catalog_refresh(path)
        result = tasks.enqueue_catalog_refresh(path, queue=queue)
        assert result["error_code"] == "query_catalog_capacity_pending"

    kinds = []
    for _ in range(24):
        jobs = queue.get_jobs()
        assert len(jobs) <= 1
        if jobs:
            kinds.append(jobs[0].func_name.split(".")[-1])
            drain(queue, worker)
            worker.register_birth()
            worker.set_state("idle")
        state = tasks.reconcile_query_catalogs(queue=queue)
        if state["state"] == "completed":
            break
    assert state["state"] == "completed"
    assert kinds[:3] == ["inventory_query_catalog_rq", "refresh_query_catalog_rq", "inventory_query_catalog_rq"]
    for path in paths:
        assert not core.pending_catalog_requests(path)
        assert "values.csv" in {entry["path"] for entry in json.loads((path / "_query_engine/catalog.json").read_text())["files"]}


def test_return_period_producer_finishes_during_competing_catalog_publication(catalog_queue, monkeypatch):
    from contextvars import Context
    import pyarrow.parquet as pq
    from tests.wepp.reports.test_return_periods_dataset import _prepare_run_directory
    from wepppy.query_engine import activate_query_engine, update_catalog_entry
    from wepppy.wepp.reports.return_periods import ReturnPeriodDataset, refresh_return_period_events

    root, queue, worker = catalog_queue
    path = _prepare_run_directory(root)
    interchange = path / "wepp/output/interchange"
    tot = interchange / "totalwatsed3.parquet"
    staged = root / "staged.parquet"
    tot.rename(staged)
    activate_query_engine(path, run_interchange=False)
    monkeypatch.setattr(tasks, "_catalog_queue", lambda: queue)
    first = core.request_catalog_refresh(path, "wepp/output/interchange")
    collect = core._updated_catalog
    expected = set()

    def producers():
        staged.rename(tot)
        core.request_catalog_refresh(path, str(tot))
        events, ranks = refresh_return_period_events(path)
        ReturnPeriodDataset(path, auto_refresh=False)
        for artifact in (tot, events, ranks):
            assert pq.read_table(artifact).num_rows > 0
            expected.add(artifact.relative_to(path).as_posix())
        (path / "competing.csv").write_text("value\n1\n")
        update_catalog_entry(path, "competing.csv")

    def overlap(*args, **kwargs):
        candidate = collect(*args, **kwargs)
        Context().run(producers)
        return candidate

    with monkeypatch.context() as overlap_patch:
        overlap_patch.setattr(core, "_updated_catalog", overlap)
        drain(queue, worker)
    assert queue.fetch_job(first["job_id"]).get_status() == JobStatus.FINISHED
    status = core.catalog_refresh_status(path)
    assert status["state"] == "pending"
    assert status["error_code"] == "catalog_revision_conflict"
    assert {r["asset_path"] for r in core.pending_catalog_requests(path)} == expected | {first["asset_path"]}
    catalog = path / "_query_engine/catalog.json"
    assert "competing.csv" in {e["path"] for e in json.loads(catalog.read_text())["files"]}
    worker.register_birth()
    worker.set_state("idle")
    assert tasks.enqueue_catalog_refresh(path, queue=queue)["error_code"] == "query_catalog_retry_pending"
    # Advance only the Redis retry deadline, leaving admission and receipts intact.
    queue.connection.hset(tasks._retry_key(first["scope_id"]), "next_attempt_at", 0)
    tasks.reconcile_query_catalogs(queue=queue)
    drain(queue, worker)
    assert core.catalog_refresh_status(path)["state"] == "current"
    assert not core.pending_catalog_requests(path)
    published = {e["path"] for e in json.loads(catalog.read_text())["files"]}
    assert expected | {"wepp/output/interchange/ebe_pw0.parquet", "competing.csv"} <= published
