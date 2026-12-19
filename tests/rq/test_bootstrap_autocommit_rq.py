from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace

import pytest

import wepppy.rq.swat_rq as swat_rq
import wepppy.rq.wepp_rq as wepp_rq
from rq.job import JobStatus

pytestmark = pytest.mark.unit


def _stub_log_complete_dependencies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wepp_rq, "get_current_job", lambda: SimpleNamespace(id="job-1"))
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(
        wepp_rq.RedisPrep,
        "getInstance",
        lambda wd: SimpleNamespace(timestamp=lambda task: None),
    )
    monkeypatch.setattr(
        wepp_rq.Ron,
        "getInstance",
        lambda wd: SimpleNamespace(name="", scenario="", config_stem="cfg"),
    )
    monkeypatch.setattr(wepp_rq, "send_discord_message", None)


def _stub_log_complete_dependencies_via_wepp_rq(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_log_complete_dependencies(monkeypatch)


def _stub_rq_queue(monkeypatch: pytest.MonkeyPatch, module) -> list[dict[str, object]]:
    calls: list[dict[str, object]] = []

    class DummyQueue:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def enqueue_call(
            self,
            func,
            args=(),
            kwargs=None,
            timeout=None,
            depends_on=None,
            job_id=None,
            meta=None,
        ):
            job = SimpleNamespace(
                id=job_id or f"job-{len(calls) + 1}",
                get_status=lambda refresh=True: JobStatus.QUEUED,
            )
            calls.append(
                {
                    "func": func,
                    "args": args,
                    "kwargs": kwargs,
                    "timeout": timeout,
                    "depends_on": depends_on,
                    "meta": meta,
                    "job": job,
                }
            )
            return job

    class DummyRedis:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(module, "Queue", DummyQueue)
    monkeypatch.setattr(module.redis, "Redis", lambda **kwargs: DummyRedis())
    monkeypatch.setattr(module, "redis_connection_kwargs", lambda _db: {})
    return calls


def _make_parent_job() -> SimpleNamespace:
    job = SimpleNamespace(id="parent-job", meta={})
    job.save = lambda: None  # type: ignore[attr-defined]
    return job


class DummyRedis:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def test_log_complete_skips_autocommit_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_log_complete_dependencies(monkeypatch)

    def _unexpected_get_instance(_wd: str):
        raise AssertionError("Wepp.getInstance should not be called when auto-commit is disabled")

    monkeypatch.setattr(wepp_rq.Wepp, "getInstance", _unexpected_get_instance)

    wepp_rq._log_complete_rq("ab-run")


def test_log_complete_autocommits_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_log_complete_dependencies(monkeypatch)
    stages: list[str] = []
    acquire_kwargs: list[dict[str, object]] = []
    released_tokens: list[str] = []
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda stage: stages.append(stage),
            logger=SimpleNamespace(warning=lambda *args, **kwargs: None),
        ),
    )
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **kwargs: DummyRedis())
    monkeypatch.setattr(
        wepp_rq,
        "acquire_bootstrap_git_lock",
        lambda *args, **kwargs: acquire_kwargs.append(kwargs) or SimpleNamespace(token="lock-1"),
    )
    monkeypatch.setattr(
        wepp_rq,
        "release_bootstrap_git_lock",
        lambda _redis_conn, *, runid, token: released_tokens.append(token) or True,
    )

    wepp_rq._log_complete_rq(
        "ab-run",
        auto_commit_inputs=True,
        commit_stage="WEPP pipeline",
    )

    assert stages == ["WEPP pipeline"]
    assert "ttl_seconds" not in acquire_kwargs[0]
    assert released_tokens == ["lock-1"]


def test_log_complete_skips_autocommit_when_git_lock_busy(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_log_complete_dependencies(monkeypatch)
    stages: list[str] = []
    warnings: list[str] = []
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda stage: stages.append(stage),
            logger=SimpleNamespace(warning=lambda message, *_args: warnings.append(str(message))),
        ),
    )
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **kwargs: DummyRedis())
    monkeypatch.setattr(wepp_rq, "acquire_bootstrap_git_lock", lambda *args, **kwargs: None)

    wepp_rq._log_complete_rq(
        "ab-run",
        auto_commit_inputs=True,
        commit_stage="WEPP pipeline",
    )

    assert stages == []
    assert warnings
    assert "bootstrap lock busy" in warnings[-1].lower()


def test_log_complete_autocommit_legacy_wepp_rq_patch_points_remain_compatible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_log_complete_dependencies_via_wepp_rq(monkeypatch)
    stages: list[str] = []
    released_tokens: list[str] = []
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda stage: stages.append(stage),
            logger=SimpleNamespace(warning=lambda *args, **kwargs: None),
        ),
    )
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **_kwargs: DummyRedis())
    monkeypatch.setattr(
        wepp_rq,
        "acquire_bootstrap_git_lock",
        lambda *args, **kwargs: SimpleNamespace(token="lock-1"),
    )
    monkeypatch.setattr(
        wepp_rq,
        "release_bootstrap_git_lock",
        lambda _redis_conn, *, runid, token: released_tokens.append(token) or True,
    )

    wepp_rq._log_complete_rq(
        "ab-run",
        auto_commit_inputs=True,
        commit_stage="WEPP pipeline",
    )

    assert stages == ["WEPP pipeline"]
    assert released_tokens == ["lock-1"]


def test_log_complete_logs_when_redisprep_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_log_complete_dependencies(monkeypatch)
    log_messages: list[str] = []
    monkeypatch.setattr(
        wepp_rq.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(FileNotFoundError("missing prep")),
    )
    monkeypatch.setattr(
        wepp_rq._stage_finalize._LOGGER,
        "info",
        lambda message, *_args: log_messages.append(str(message)),
    )
    monkeypatch.setattr(
        wepp_rq.Ron,
        "getInstance",
        lambda _wd: SimpleNamespace(name="", scenario="", config_stem="cfg"),
    )

    wepp_rq._log_complete_rq("ab-run")

    assert any("Skipping run_wepp_watershed prep timestamp" in msg for msg in log_messages)


def test_log_prep_complete_emits_prep_trigger_without_timestamp(monkeypatch: pytest.MonkeyPatch) -> None:
    published: list[tuple[str, str]] = []
    monkeypatch.setattr(wepp_rq, "get_current_job", lambda: SimpleNamespace(id="job-1"))
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        wepp_rq.StatusMessenger,
        "publish",
        lambda channel, message: published.append((str(channel), str(message))),
    )
    monkeypatch.setattr(
        wepp_rq.RedisPrep,
        "getInstance",
        lambda _wd: (_ for _ in ()).throw(AssertionError("prep finalize should not touch RedisPrep")),
    )
    monkeypatch.setattr(
        wepp_rq.Ron,
        "getInstance",
        lambda _wd: SimpleNamespace(name="", scenario="", config_stem="cfg"),
    )
    monkeypatch.setattr(wepp_rq, "send_discord_message", None)

    wepp_rq._log_prep_complete_rq("ab-run")

    assert any("WEPP_PREP_TASK_COMPLETED" in message for _channel, message in published)


def test_prep_autocommit_lock_ttl_tracks_long_job_timeout() -> None:
    job = SimpleNamespace(timeout=1_200)
    old_job = SimpleNamespace(timeout=180)

    assert wepp_rq._stage_finalize._prep_autocommit_lock_ttl_seconds(job) == 1_500
    assert (
        wepp_rq._stage_finalize._prep_autocommit_lock_ttl_seconds(old_job)
        == wepp_rq._stage_finalize.BOOTSTRAP_GIT_LOCK_TTL_SECONDS
    )
    assert (
        wepp_rq._stage_finalize._prep_autocommit_lock_ttl_seconds(None)
        == wepp_rq._stage_finalize.BOOTSTRAP_GIT_LOCK_TTL_SECONDS
    )


def test_log_prep_complete_uses_timeout_aligned_lock_and_releases_on_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    acquired_ttls: list[int] = []
    released_tokens: list[str] = []
    commit_stages: list[str] = []
    monkeypatch.setattr(
        wepp_rq,
        "get_current_job",
        lambda: SimpleNamespace(id="job-1", timeout=1_200),
    )
    monkeypatch.setattr(wepp_rq, "get_wd", lambda _runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda _channel, _message: None)
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda stage: commit_stages.append(stage),
            logger=SimpleNamespace(warning=lambda *args, **kwargs: None),
        ),
    )
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **_kwargs: DummyRedis())

    def _acquire(*_args, **kwargs):
        acquired_ttls.append(kwargs["ttl_seconds"])
        return SimpleNamespace(token="lock-1")

    monkeypatch.setattr(wepp_rq, "acquire_bootstrap_git_lock", _acquire)
    monkeypatch.setattr(
        wepp_rq,
        "release_bootstrap_git_lock",
        lambda _redis_conn, *, runid, token: released_tokens.append(token) or True,
    )

    wepp_rq._log_prep_complete_rq("ab-run", auto_commit_inputs=True)

    assert acquired_ttls == [1_500]
    assert commit_stages == ["WEPP prep-only pipeline"]
    assert released_tokens == ["lock-1"]


def test_log_prep_complete_uses_timeout_aligned_lock_and_releases_on_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    published: list[str] = []
    acquired_ttls: list[int] = []
    released_tokens: list[str] = []
    monkeypatch.setattr(
        wepp_rq,
        "get_current_job",
        lambda: SimpleNamespace(id="job-1", timeout=1_200),
    )
    monkeypatch.setattr(wepp_rq, "get_wd", lambda _runid: "/tmp/run")
    monkeypatch.setattr(
        wepp_rq.StatusMessenger,
        "publish",
        lambda _channel, message: published.append(str(message)),
    )
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda _stage: (_ for _ in ()).throw(RuntimeError("git failed")),
            logger=SimpleNamespace(warning=lambda *args, **kwargs: None),
        ),
    )
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **_kwargs: DummyRedis())

    def _acquire(*_args, **kwargs):
        acquired_ttls.append(kwargs["ttl_seconds"])
        return SimpleNamespace(token="lock-1")

    monkeypatch.setattr(wepp_rq, "acquire_bootstrap_git_lock", _acquire)
    monkeypatch.setattr(
        wepp_rq,
        "release_bootstrap_git_lock",
        lambda _redis_conn, *, runid, token: released_tokens.append(token) or True,
    )

    with pytest.raises(RuntimeError, match="git failed"):
        wepp_rq._log_prep_complete_rq("ab-run", auto_commit_inputs=True)

    assert acquired_ttls == [1_500]
    assert released_tokens == ["lock-1"]
    assert not any("WEPP_PREP_TASK_COMPLETED" in message for message in published)
    assert any("EXCEPTION" in message for message in published)


def test_prep_watershed_enqueue_uses_prep_only_pipeline(
    monkeypatch: pytest.MonkeyPatch, wepp_cache_clear_calls: list[tuple[str, str]],
) -> None:
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", lambda wd, roots=("watershed",): ())
    monkeypatch.setattr(wepp_rq, "_check_execution_climate", lambda climate: None)

    wepp_controller = SimpleNamespace(
        islocked=lambda: False,
        ensure_bootstrap_main=lambda: None,
        clean=lambda: None,
        _check_and_set_baseflow_map=lambda: None,
        _check_and_set_phosphorus_map=lambda: None,
        wepp_bin="wepp_261010",
        logger=SimpleNamespace(info=lambda *args, **kwargs: None),
    )
    monkeypatch.setattr(wepp_rq.Wepp, "getInstance", lambda _wd: wepp_controller)
    monkeypatch.setattr(wepp_rq.Climate, "getInstance", lambda _wd: SimpleNamespace(climate_mode=wepp_rq.ClimateMode.Vanilla))

    class _DummyQueue:
        def __init__(self, *args, **kwargs) -> None:
            return None

    class _DummyRedis:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(wepp_rq, "Queue", _DummyQueue)
    monkeypatch.setattr(wepp_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(wepp_rq.redis, "Redis", lambda **_kwargs: _DummyRedis())

    called: dict[str, object] = {}

    def _fake_enqueue_prep_only_pipeline(q, parent_job, runid, *, wepp, tasks, timeout):
        called.update(
            {
                "queue_type": type(q).__name__,
                "parent_job_id": parent_job.id,
                "runid": runid,
                "wepp_is_controller": wepp is wepp_controller,
                "tasks_is_module": tasks is wepp_rq,
                "timeout": timeout,
            }
        )
        return SimpleNamespace(id="job-final", get_status=lambda refresh=True: JobStatus.QUEUED)

    monkeypatch.setattr(
        wepp_rq._pipeline,
        "enqueue_wepp_prep_only_pipeline",
        _fake_enqueue_prep_only_pipeline,
    )

    final_job = wepp_rq.prep_wepp_watershed_rq("ab-run")

    assert wepp_cache_clear_calls == [("ab-run", "wepp.nodb")]

    assert final_job.id == "job-final"
    assert called == {
        "queue_type": "_DummyQueue",
        "parent_job_id": "parent-job",
        "runid": "ab-run",
        "wepp_is_controller": True,
        "tasks_is_module": True,
        "timeout": wepp_rq.TIMEOUT,
    }


def test_standard_watershed_enqueue_sets_autocommit(
    monkeypatch: pytest.MonkeyPatch, wepp_cache_clear_calls: list[tuple[str, str]],
) -> None:
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    recovery_calls: list[tuple[str, tuple[str, ...]]] = []
    warnings: list[str] = []

    def _fake_recover(wd: str, *, roots: tuple[str, ...] = ()) -> tuple[str, ...]:
        recovery_calls.append((wd, tuple(roots)))
        return ("watershed",)

    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", _fake_recover)
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            islocked=lambda: False,
            ensure_bootstrap_main=lambda: None,
            run_wepp_watershed=False,
            logger=SimpleNamespace(
                info=lambda *args, **kwargs: None,
                warning=lambda message, *_args: warnings.append(str(message)),
            ),
        ),
    )
    calls = _stub_rq_queue(monkeypatch, wepp_rq)

    wepp_rq.run_wepp_watershed_rq("ab-run")

    assert wepp_cache_clear_calls == [("ab-run", "wepp.nodb")]
    assert recovery_calls == [("/tmp/run", ("watershed",))]
    assert warnings
    assert warnings[-1] == "Recovered mixed NoDir roots before run_wepp_watershed_rq(ab-run): watershed"
    assert len(calls) == 1
    assert calls[0]["func"] is wepp_rq._log_complete_rq
    assert calls[0]["kwargs"] == {
        "auto_commit_inputs": True,
        "commit_stage": "WEPP watershed pipeline",
    }


def test_noprep_watershed_enqueue_keeps_autocommit_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            islocked=lambda: False,
            run_wepp_watershed=False,
            logger=SimpleNamespace(info=lambda *args, **kwargs: None),
        ),
    )
    calls = _stub_rq_queue(monkeypatch, wepp_rq)

    wepp_rq.run_wepp_watershed_noprep_rq("ab-run")

    assert len(calls) == 1
    assert calls[0]["func"] is wepp_rq._log_complete_rq
    assert calls[0]["kwargs"] is None


@pytest.mark.parametrize(('task_name', 'pipeline_name'), [
    ('run_wepp_noprep_rq', 'enqueue_wepp_noprep_pipeline'),
    ('run_wepp_watershed_noprep_rq', 'enqueue_watershed_noprep_pipeline'),
])
@pytest.mark.usefixtures("wepp_cache_clear_calls")
def test_prepared_individual_storm_queues_without_the_upstream_cli(monkeypatch, tmp_path, task_name, pipeline_name):
    prepared = tmp_path / 'wepp' / 'runs'
    prepared.mkdir(parents=True)
    monkeypatch.setattr(wepp_rq.StatusMessenger, 'publish', lambda *_args: None)
    monkeypatch.setattr(wepp_rq, 'get_current_job', _make_parent_job)
    monkeypatch.setattr(wepp_rq, 'get_wd', lambda _runid: str(tmp_path))
    monkeypatch.setattr(wepp_rq, '_recover_mixed_nodir_roots', lambda *_args, **_kwargs: ())
    climate = SimpleNamespace(is_single_storm=True, climate_mode=wepp_rq.ClimateMode.UserDefinedSingleStorm)
    monkeypatch.setattr(wepp_rq.Climate, 'getInstance', lambda _wd: climate)
    monkeypatch.setattr(wepp_rq.Wepp, 'getInstance', lambda _wd: SimpleNamespace(
        islocked=lambda: False, run_wepp_watershed=True, output_dir=str(tmp_path / 'wepp' / 'output'),
        logger=SimpleNamespace(info=lambda *_args: None),
    ))
    _stub_rq_queue(monkeypatch, wepp_rq)
    final = SimpleNamespace(id='final')
    monkeypatch.setattr(wepp_rq._pipeline, pipeline_name, lambda *_args, **_kwargs: final)

    assert getattr(wepp_rq, task_name)('ab-run') is final
    assert not (tmp_path / 'climate').exists()


def test_wepp_preparation_reloads_and_repairs_upload_under_the_climate_root(monkeypatch, tmp_path):
    def repair_mode():
        calls.append('repair')
        current.climate_mode = wepp_rq.ClimateMode.UserDefined
        current.is_single_storm = False

    def under_root(wd, root, callback, *, purpose):
        calls.append((wd, root))
        return callback()

    calls = []
    current = SimpleNamespace(climate_mode=wepp_rq.ClimateMode.UserDefinedSingleStorm,
                              is_single_storm=True, reconcile_uploaded_cli_mode=repair_mode)
    states = iter([SimpleNamespace(climate_mode=current.climate_mode), current])
    monkeypatch.setattr(wepp_rq.Climate, 'getInstance', lambda _wd: next(states))
    monkeypatch.setattr(wepp_rq, 'mutate_root', under_root)

    assert wepp_rq._climate_for_wepp_preparation(str(tmp_path)) is current
    assert calls == [(str(tmp_path), 'climate'), 'repair']
    assert current.climate_mode == wepp_rq.ClimateMode.UserDefined


def test_run_wepp_rq_locked_run_publishes_exception_status(
    monkeypatch: pytest.MonkeyPatch, wepp_cache_clear_calls: list[tuple[str, str]],
) -> None:
    published: list[tuple[str, str]] = []
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 0)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(
        wepp_rq.StatusMessenger,
        "publish",
        lambda channel, message: published.append((str(channel), str(message))),
    )
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", lambda _wd: ())
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: SimpleNamespace(
            islocked=lambda: True,
            logger=SimpleNamespace(
                info=lambda *args, **kwargs: None,
                warning=lambda *args, **kwargs: None,
            ),
        ),
    )

    with pytest.raises(RuntimeError, match="ab-run is locked"):
        wepp_rq.run_wepp_rq("ab-run")

    assert wepp_cache_clear_calls == [("ab-run", "wepp.nodb")]
    assert any(
        channel == "ab-run:wepp" and "EXCEPTION run_wepp_rq(ab-run)" in message
        for channel, message in published
    )


def test_run_wepp_rq_clears_scoped_cache_before_wepp_hydration(monkeypatch: pytest.MonkeyPatch) -> None:
    call_order: list[tuple[str, str]] = []

    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 0)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", lambda _wd: ())
    monkeypatch.setattr(
        wepp_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: call_order.append(("get_instance", "wepp.nodb")) or SimpleNamespace(
            islocked=lambda: True,
            logger=SimpleNamespace(
                info=lambda *args, **kwargs: None,
                warning=lambda *args, **kwargs: None,
            ),
        ),
    )

    with pytest.raises(RuntimeError, match="ab-run is locked"):
        wepp_rq.run_wepp_rq("ab-run")

    assert call_order == [("clear", "wepp.nodb"), ("get_instance", "wepp.nodb")]


def test_run_wepp_watershed_rq_clears_scoped_cache_before_wepp_hydration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call_order: list[tuple[str, str]] = []

    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 0)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", lambda _wd, roots=("watershed",): ())
    monkeypatch.setattr(
        wepp_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: call_order.append(("get_instance", "wepp.nodb")) or SimpleNamespace(
            islocked=lambda: True,
            logger=SimpleNamespace(
                info=lambda *args, **kwargs: None,
                warning=lambda *args, **kwargs: None,
            ),
        ),
    )

    with pytest.raises(RuntimeError, match="ab-run is locked"):
        wepp_rq.run_wepp_watershed_rq("ab-run")

    assert call_order == [("clear", "wepp.nodb"), ("get_instance", "wepp.nodb")]


def test_prep_wepp_watershed_rq_clears_scoped_cache_before_wepp_hydration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call_order: list[tuple[str, str]] = []

    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 0)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)
    monkeypatch.setattr(wepp_rq, "get_current_job", _make_parent_job)
    monkeypatch.setattr(wepp_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(wepp_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(wepp_rq, "_recover_mixed_nodir_roots", lambda _wd, roots=(): ())
    monkeypatch.setattr(
        wepp_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )
    monkeypatch.setattr(
        wepp_rq.Wepp,
        "getInstance",
        lambda _wd: call_order.append(("get_instance", "wepp.nodb")) or SimpleNamespace(
            islocked=lambda: True,
            logger=SimpleNamespace(
                info=lambda *args, **kwargs: None,
                warning=lambda *args, **kwargs: None,
            ),
        ),
    )

    with pytest.raises(RuntimeError, match="ab-run is locked"):
        wepp_rq.prep_wepp_watershed_rq("ab-run")

    assert call_order == [("clear", "wepp.nodb"), ("get_instance", "wepp.nodb")]


def test_wait_for_wepp_unlock_allows_transient_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 3)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)

    lock_states = iter([True, True, False])
    probe_count = {"count": 0}

    class DummyWepp:
        @staticmethod
        def islocked() -> bool:
            probe_count["count"] += 1
            try:
                return next(lock_states)
            except StopIteration:
                return False

    wepp_rq._wait_for_wepp_unlock(DummyWepp(), runid="ab-run")
    assert probe_count["count"] == 3


def test_wait_for_wepp_unlock_raises_when_lock_persists(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_ATTEMPTS", 2)
    monkeypatch.setattr(wepp_rq, "WEPP_LOCK_RETRY_DELAY_SECONDS", 0.0)

    class DummyWepp:
        @staticmethod
        def islocked() -> bool:
            return True

    with pytest.raises(RuntimeError, match="ab-run is locked"):
        wepp_rq._wait_for_wepp_unlock(DummyWepp(), runid="ab-run")


def test_build_swat_inputs_autocommits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(swat_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(swat_rq, "get_current_job", lambda: SimpleNamespace(id="job-2"))
    monkeypatch.setattr(swat_rq, "get_wd", lambda runid: "/tmp/run")

    built: list[str] = []
    commit_stages: list[str] = []
    call_order: list[tuple[str, str]] = []

    swat_module = ModuleType("wepppy.nodb.mods.swat")

    class DummySwatController:
        def build_inputs(self) -> None:
            built.append("built")

    class DummySwat:
        @staticmethod
        def getInstance(wd: str) -> DummySwatController:
            call_order.append(("get_instance", "swat.nodb"))
            return DummySwatController()

    swat_module.Swat = DummySwat  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "wepppy.nodb.mods.swat", swat_module)
    monkeypatch.setattr(
        swat_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )
    released_tokens: list[str] = []
    monkeypatch.setattr(
        swat_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            bootstrap_commit_inputs=lambda stage: commit_stages.append(stage),
            logger=SimpleNamespace(warning=lambda *args, **kwargs: None),
        ),
    )
    monkeypatch.setattr(swat_rq, "redis_connection_kwargs", lambda _db: {})
    monkeypatch.setattr(swat_rq.redis, "Redis", lambda **kwargs: DummyRedis())
    monkeypatch.setattr(
        swat_rq,
        "acquire_bootstrap_git_lock",
        lambda *args, **kwargs: SimpleNamespace(token="lock-1"),
    )
    monkeypatch.setattr(
        swat_rq,
        "release_bootstrap_git_lock",
        lambda _redis_conn, *, runid, token: released_tokens.append(token) or True,
    )

    swat_rq._build_swat_inputs_rq("ab-run")

    assert built == ["built"]
    assert commit_stages == ["SWAT inputs"]
    assert released_tokens == ["lock-1"]
    assert call_order[:2] == [("clear", "swat.nodb"), ("get_instance", "swat.nodb")]


def test_run_swat_rq_clears_scoped_cache_before_hydration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(swat_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(swat_rq, "get_current_job", lambda: SimpleNamespace(id="job-3"))
    monkeypatch.setattr(swat_rq, "get_wd", lambda runid: "/tmp/run")

    call_order: list[tuple[str, str]] = []
    run_calls: list[str] = []

    swat_module = ModuleType("wepppy.nodb.mods.swat")

    class DummySwatController:
        def run_swat(self) -> None:
            run_calls.append("run")

    class DummySwat:
        @staticmethod
        def getInstance(wd: str) -> DummySwatController:
            call_order.append(("get_instance", "swat.nodb"))
            return DummySwatController()

    swat_module.Swat = DummySwat  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "wepppy.nodb.mods.swat", swat_module)
    monkeypatch.setattr(
        swat_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )

    swat_rq._run_swat_rq("ab-run")

    assert run_calls == ["run"]
    assert call_order == [("clear", "swat.nodb"), ("get_instance", "swat.nodb")]


def test_run_swat_rq_keeps_execution_dependency_strict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _stub_rq_queue(monkeypatch, swat_rq)
    parent = SimpleNamespace(id="parent", meta={}, save=lambda: None)
    monkeypatch.setattr(swat_rq, "get_current_job", lambda: parent)
    monkeypatch.setattr(swat_rq, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(swat_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(
        swat_rq.Wepp,
        "getInstance",
        lambda wd: SimpleNamespace(
            islocked=lambda: False,
            ensure_bootstrap_main=lambda: None,
            mods=["swat"],
        ),
    )

    final_job = swat_rq.run_swat_rq("ab-run")

    assert len(calls) == 2
    assert calls[1]["depends_on"] is calls[0]["job"]
    assert final_job is calls[1]["job"]


def test_run_swat_interchange_rq_clears_scoped_cache_before_hydration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(swat_rq.StatusMessenger, "publish", lambda channel, message: None)
    monkeypatch.setattr(swat_rq, "get_current_job", lambda: SimpleNamespace(id="job-4"))
    monkeypatch.setattr(swat_rq, "get_wd", lambda runid: "/tmp/run")

    call_order: list[tuple[str, str]] = []
    interchange_calls: list[str] = []

    swat_module = ModuleType("wepppy.nodb.mods.swat")

    class DummySwatController:
        def run_swat_interchange(self, *, status_channel: str) -> None:
            interchange_calls.append(status_channel)

    class DummySwat:
        @staticmethod
        def getInstance(wd: str) -> DummySwatController:
            call_order.append(("get_instance", "swat.nodb"))
            return DummySwatController()

    swat_module.Swat = DummySwat  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "wepppy.nodb.mods.swat", swat_module)
    monkeypatch.setattr(
        swat_rq,
        "clear_nodb_file_cache",
        lambda runid, *, pup_relpath: call_order.append(("clear", str(pup_relpath))),
    )

    swat_rq.run_swat_interchange_rq("ab-run")

    assert interchange_calls == ["ab-run:swat"]
    assert call_order == [("clear", "swat.nodb"), ("get_instance", "swat.nodb")]
