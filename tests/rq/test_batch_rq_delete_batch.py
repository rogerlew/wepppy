from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import wepppy.rq.batch_rq as batch_rq


pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def ordinary_batch_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    # These ordinary workspaces have no managed vector-retention ledger.
    monkeypatch.delenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", raising=False)
    monkeypatch.delenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", raising=False)


class DummyJob:
    def __init__(self, job_id: str) -> None:
        self.id = job_id
        self.meta: dict[str, str] = {}

    def save(self) -> None:
        return None


def test_delete_batch_rq_removes_workspace(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    batch_name = "demo"
    batch_wd = tmp_path / batch_name
    (batch_wd / "_base").mkdir(parents=True)
    (batch_wd / "runs" / "r001").mkdir(parents=True)
    (batch_wd / "runs" / "r002").mkdir(parents=True)

    runner = type("Runner", (), {"wd": str(batch_wd)})()
    cleaned_runids: list[str] = []
    cleaned_wds: list[str] = []
    published: list[str] = []

    monkeypatch.setattr(batch_rq, "get_current_job", lambda: DummyJob("job-del-1"))
    monkeypatch.setattr(
        batch_rq.BatchRunner,
        "getInstanceFromBatchName",
        lambda name: runner,
    )
    monkeypatch.setattr(
        batch_rq.BatchRunner,
        "cleanup_run_instances",
        lambda wd: 0,
    )
    monkeypatch.setattr(
        batch_rq,
        "_cleanup_batch_run_cache_and_locks",
        lambda runid: cleaned_runids.append(runid),
    )
    monkeypatch.setattr(
        batch_rq.NoDbBase,
        "cleanup_run_instances",
        lambda wd: cleaned_wds.append(wd) or 0,
    )
    monkeypatch.setattr(
        batch_rq.StatusMessenger,
        "publish",
        lambda _channel, message: published.append(message),
    )
    monkeypatch.setattr(batch_rq, "_active_batch_job_summaries", lambda *args, **kwargs: [])

    result = batch_rq.delete_batch_rq(batch_name)

    assert result == {"batch_name": batch_name, "deleted": True}
    assert not batch_wd.exists()
    assert set(cleaned_runids) == {
        "batch;;demo;;_base",
        "batch;;demo;;r001",
        "batch;;demo;;r002",
    }
    assert str(batch_wd) in cleaned_wds
    assert any("TRIGGER batch BATCH_DELETE_COMPLETED" in message for message in published)


def test_delete_batch_rq_handles_missing_workspace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    published: list[str] = []
    batch_root = tmp_path / "batch"
    batch_root.mkdir()
    locks = tmp_path / "catalog-locks"
    monkeypatch.setattr(batch_rq, "get_batch_root_dir", lambda: str(batch_root))
    monkeypatch.setenv("QUERY_CATALOG_ROOTS_JSON", json.dumps([{
        "path": str(batch_root),
        "namespace": "test:batch",
        "coordination": str(locks),
        "layout": "batch",
    }]))

    monkeypatch.setattr(batch_rq, "get_current_job", lambda: DummyJob("job-del-2"))
    monkeypatch.setattr(
        batch_rq.BatchRunner,
        "getInstanceFromBatchName",
        lambda name: (_ for _ in ()).throw(FileNotFoundError("missing")),
    )
    monkeypatch.setattr(
        batch_rq.StatusMessenger,
        "publish",
        lambda _channel, message: published.append(message),
    )
    workspace = batch_root / "missing"

    def try_lifecycle_guard() -> None:
        with batch_rq.catalog_lifecycle_guard(workspace, allow_missing=True, blocking=False):
            pass

    with ThreadPoolExecutor(max_workers=1) as contender:
        def check_active_jobs(*args, **kwargs):
            # Lifecycle guards are reentrant on the owning thread.
            with pytest.raises(BlockingIOError):
                contender.submit(try_lifecycle_guard).result()
            return []

        active_jobs = Mock(side_effect=check_active_jobs)
        monkeypatch.setattr(batch_rq, "_active_batch_job_summaries", active_jobs)
        result = batch_rq.delete_batch_rq("missing")
        active_jobs.assert_called_once()
        contender.submit(try_lifecycle_guard).result()

    assert result == {"batch_name": "missing", "deleted": False, "already_missing": True}
    assert not workspace.exists()
    assert any("TRIGGER batch BATCH_DELETE_COMPLETED" in message for message in published)


def test_delete_batch_rq_raises_when_batch_jobs_active(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    batch_name = "demo"
    batch_wd = tmp_path / batch_name
    batch_wd.mkdir(parents=True)

    runner = type("Runner", (), {"wd": str(batch_wd)})()
    published: list[str] = []

    monkeypatch.setattr(batch_rq, "get_current_job", lambda: DummyJob("job-del-3"))
    monkeypatch.setattr(
        batch_rq.BatchRunner,
        "getInstanceFromBatchName",
        lambda name: runner,
    )
    monkeypatch.setattr(
        batch_rq.BatchRunner,
        "cleanup_run_instances",
        lambda wd: 0,
    )
    monkeypatch.setattr(
        batch_rq.NoDbBase,
        "cleanup_run_instances",
        lambda wd: 0,
    )
    monkeypatch.setattr(
        batch_rq,
        "_active_batch_job_summaries",
        lambda *args, **kwargs: ["job-99:started:run_batch_watershed_rq"],
    )
    monkeypatch.setattr(
        batch_rq.StatusMessenger,
        "publish",
        lambda _channel, message: published.append(message),
    )

    with pytest.raises(RuntimeError, match="jobs are active"):
        batch_rq.delete_batch_rq(batch_name)

    assert batch_wd.exists()
    assert any("TRIGGER batch BATCH_DELETE_FAILED" in message for message in published)


@pytest.mark.parametrize("terminal", [False, True])
def test_active_batch_summaries_use_rq_status_values(monkeypatch, terminal):
    from types import SimpleNamespace
    from rq.job import JobStatus

    queue = SimpleNamespace(get_job_ids=lambda: ["batch-job"])
    monkeypatch.setattr(batch_rq, "Queue", lambda *args, **kwargs: queue)
    for registry in ("StartedJobRegistry", "DeferredJobRegistry", "ScheduledJobRegistry"):
        monkeypatch.setattr(batch_rq, registry, lambda **kwargs: SimpleNamespace(get_job_ids=lambda: []))
    job = SimpleNamespace(id="batch-job", args=("demo",), meta={}, origin="batch", func_name="wepppy.rq.batch_rq.run_batch_rq",
                          get_status=lambda refresh=False: JobStatus.FINISHED if terminal else JobStatus.STARTED)
    monkeypatch.setattr(batch_rq.Job, "fetch", lambda *args, **kwargs: job)
    assert batch_rq._active_batch_job_summaries("demo", redis_conn=object()) == (
        [] if terminal else ["batch-job:started:run_batch_rq"]
    )
