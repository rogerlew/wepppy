"""Test the RQ parent hooks without signaling a service worker."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from rq.serializers import DefaultSerializer

import pytest
from rq import Worker

from wepppy.rq import rq_worker

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("decision", "confirm", "exited", "expected"),
    [
        (None, True, True, ["heartbeat", "check"]),
        ("observed", True, True, ["heartbeat", "check"]),
        ("stop", False, True, ["heartbeat", "check", "pin", "persist", "unlock", "close"]),
        ("stop", True, True, ["heartbeat", "check", "pin", "persist", "receiver", "unlock", "wait", "close"]),
        ("stop", True, False, ["heartbeat", "check", "pin", "persist", "receiver", "unlock", "wait", "heartbeat", "stop", "wait", "close"]),
    ],
)
def test_parent_heartbeat_decision(monkeypatch, decision, confirm, exited, expected):
    actions = []
    worker = object.__new__(rq_worker.WepppyRqWorker)
    worker._stopped_job_id = None
    worker._horse_pid = 821
    worker._directory_lock_execution_id = "execution"
    worker._directory_lock_containment_error = None
    worker.job_monitoring_interval = 1
    job = SimpleNamespace(id="fork")

    def check(pid):
        assert pid == worker.horse_pid
        actions.append("check")
        return decision

    worker._fork_stall_monitor = SimpleNamespace(
        check=check, release_decision=lambda: actions.append("unlock"),
        evidence=lambda: {"samples": 3, "stationary_seconds": 63},
        stop_receiver=lambda: actions.append("receiver") or True,
    )
    monkeypatch.setattr(worker, "get_current_job_id", lambda: job.id)
    monkeypatch.setattr(Worker, "maintain_heartbeats", lambda *_: actions.append("heartbeat"))
    monkeypatch.setattr(rq_worker.os, "pidfd_open", lambda pid: actions.append("pin") or 7)
    monkeypatch.setattr(rq_worker.os, "close", lambda fd: actions.append("close"))
    monkeypatch.setattr(rq_worker, "_record_fork_stall", lambda *_: actions.append("persist") or confirm)

    def stop(current, payload):
        assert payload == {"job_id": job.id}
        current._stopped_job_id = job.id
        actions.append("stop")

    monkeypatch.setattr(rq_worker, "handle_stop_job_command", stop)
    monkeypatch.setattr(rq_worker.select, "select",
                        lambda *args: actions.append("wait") or ([7] if exited else [], [], []))
    if exited:
        worker.maintain_heartbeats(job)
    else:
        with pytest.raises(rq_worker._ForkHorseStillRunning):
            worker.maintain_heartbeats(job)
    assert expected == actions


def test_residual_horse_retires_supervisor_after_stopped_terminal(monkeypatch):
    worker = object.__new__(rq_worker.WepppyRqWorker)
    worker._horse_pid = 821
    worker._directory_lock_protected_children = {}
    worker._stop_requested = False
    actions = []
    worker._fork_stall_monitor = SimpleNamespace(close=lambda: actions.append("close"))

    def pending(*_):
        raise rq_worker._ForkHorseStillRunning()

    job = SimpleNamespace(id="fork", meta={}, stopped_callback=None)
    monkeypatch.setattr(Worker, "monitor_work_horse", pending)
    monkeypatch.setattr(worker, "handle_job_failure", lambda *_a, **_kw: actions.append("failed"))
    monkeypatch.setattr(worker, "_cleanup_canceled_directory_locks", lambda *_: actions.append("cleanup"))
    monkeypatch.setattr(worker, "_retire_if_writers_remain", lambda *_: actions.append("inspect") or False)
    monkeypatch.setattr(rq_worker.webhook_hooks, "execution_started", lambda *_: None)
    monkeypatch.setattr(rq_worker.webhook_hooks, "supervisor_finished", lambda *_: None)
    worker.monitor_work_horse(job, object())
    assert actions == ["failed", "cleanup", "inspect", "close"]
    assert worker._stop_requested and worker.horse_pid == 821
    assert worker._fork_stall_monitor is None


@pytest.mark.parametrize(
    ("queues", "mode", "invalid"),
    [
        (["fork-archive"], "enforce", True),
        (["default", "fork-archive"], "enforce", True),
        (["query-catalog"], "enforce", False),
        (["fork-archive"], "off", False),
    ],
)
def test_policy_validation_precedes_dequeue(monkeypatch, queues, mode, invalid):
    def init(worker, *_a, **_kw):
        worker.queues = [SimpleNamespace(name=name) for name in queues]

    monkeypatch.setattr(Worker, "__init__", init)
    monkeypatch.setattr(rq_worker.signal, "signal", lambda *_: None)
    monkeypatch.setattr("wepppy.nodb.persistence_events.initialize_project_commits", lambda: None)
    monkeypatch.setenv("WEPP_FORK_STALL_MODE", mode)
    monkeypatch.setenv("WEPP_FORK_STALL_SECONDS", "invalid")
    if invalid:
        with pytest.raises(ValueError):
            rq_worker.WepppyRqWorker(queues)
    else:
        rq_worker.WepppyRqWorker(queues)


@pytest.mark.parametrize("stopped", [False, True])
def test_receipt_records_allowlisted_copy_evidence(stopped):
    connection = MagicMock()
    pipe = connection.pipeline.return_value.__enter__.return_value
    pipe.hmget.return_value = (DefaultSerializer.dumps({"directory_lock_execution_id": "attempt"}), b"started")
    job = SimpleNamespace(key="job", connection=connection, serializer=DefaultSerializer)
    evidence = {"samples": 8, "stationary_seconds": 217, "path": "private-run-location"}

    assert rq_worker._record_fork_stall(job, "attempt", evidence, stopped=stopped)
    assert job.meta["fork_stall"] == {
        "code": "fork_copy_stalled", "execution_id": "attempt", "phase": "rsync_copy",
        "samples": 8, "stationary_seconds": 217, "state": "stopped" if stopped else "detected",
    }
    assert ("exc_string" in job.meta) == stopped
