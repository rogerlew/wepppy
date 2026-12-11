import subprocess

import pytest

from wepp_runner import wepp_runner as wepp_runner_module

pytestmark = pytest.mark.unit


class _FakeProcess:
    def __init__(self, behavior):
        self._behavior = behavior
        self._timeout_raised = False
        self.returncode = behavior.get("returncode", 0)

    def communicate(self, timeout=None):
        if self._behavior.get("timeout") and timeout is not None and not self._timeout_raised:
            self._timeout_raised = True
            raise subprocess.TimeoutExpired(cmd=["fake_wepp"], timeout=timeout)
        return self._behavior.get("stdout", ""), ""

    def kill(self):
        self.returncode = -9


def _write_hillslope_inputs(tmp_path, wepp_id):
    for suffix in ("man", "sol", "slp", "cli", "run"):
        (tmp_path / f"p{wepp_id}.{suffix}").write_text("stub\n", encoding="ascii")
    (tmp_path / f"p{wepp_id}.sol").write_text("7778\ncomment\n1 0\n'profile' 'loam' 1 .2 .75 400000 .00008 2\n400 1.3 36 2 .3 .1 40 20 2 15 5\n1 10000 .01\n", encoding="ascii")
    (tmp_path / f"p{wepp_id}.run").write_text(f"p{wepp_id}.sol\n", encoding="ascii")


@pytest.fixture(autouse=True)
def _disable_binary_provenance_runtime_guard(monkeypatch):
    monkeypatch.setattr(wepp_runner_module, "_assert_binary_runtime_provenance", lambda *_args, **_kwargs: None)


def test_run_hillslope_retries_timeout_and_logs_flake(monkeypatch, tmp_path):
    wepp_id = 101
    _write_hillslope_inputs(tmp_path, wepp_id)

    attempts = [
        {"timeout": True, "stdout": "Year 34 of 46\n"},
        {"stdout": "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY\n"},
    ]
    popen_calls = []
    sleep_calls = []
    metric_events = []

    def _fake_popen(*args, **kwargs):
        popen_calls.append((args, kwargs))
        assert attempts, "Unexpected extra subprocess launch"
        return _FakeProcess(attempts.pop(0))

    monkeypatch.setattr(wepp_runner_module.random, "uniform", lambda _a, _b: 0.25)
    monkeypatch.setattr(wepp_runner_module, "sleep", lambda delay: sleep_calls.append(delay))
    monkeypatch.setattr(wepp_runner_module.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(
        wepp_runner_module.StatusMessenger,
        "publish",
        lambda channel, message: metric_events.append((channel, message)),
    )

    success, returned_id, elapsed = wepp_runner_module.run_hillslope(
        wepp_id=wepp_id,
        runs_dir=str(tmp_path),
        timeout=0.01,
        timeout_retries=3,
        status_channel="unit:test",
    )

    assert success is True
    assert returned_id == wepp_id
    assert elapsed >= 0.0
    assert len(popen_calls) == 2
    assert attempts == []
    assert sleep_calls == [0.75]
    assert metric_events == [
        (
            "unit:test",
            "metric:run_hillslope wepp_id=101 timeout_attempts=1 success_on_retry=1 final_state=success",
        )
    ]

    err_text = (tmp_path / f"p{wepp_id}.err").read_text(encoding="ascii")
    assert "retrying after timeout" in err_text
    assert "flake_detected" in err_text
    assert "Year 34 of 46" in err_text
    assert "metric:run_hillslope wepp_id=101 timeout_attempts=1 success_on_retry=1 final_state=success" in err_text


def test_run_hillslope_exhausts_timeouts_with_context(monkeypatch, tmp_path):
    wepp_id = 202
    _write_hillslope_inputs(tmp_path, wepp_id)

    attempts = [{"timeout": True, "stdout": "Year 34 of 46\n"} for _ in range(4)]
    popen_calls = []
    sleep_calls = []
    metric_events = []

    def _fake_popen(*args, **kwargs):
        popen_calls.append((args, kwargs))
        assert attempts, "Unexpected extra subprocess launch"
        return _FakeProcess(attempts.pop(0))

    monkeypatch.setattr(wepp_runner_module.random, "uniform", lambda _a, _b: 0.2)
    monkeypatch.setattr(wepp_runner_module, "sleep", lambda delay: sleep_calls.append(delay))
    monkeypatch.setattr(wepp_runner_module.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(
        wepp_runner_module.StatusMessenger,
        "publish",
        lambda channel, message: metric_events.append((channel, message)),
    )

    with pytest.raises(TimeoutError) as exc:
        wepp_runner_module.run_hillslope(
            wepp_id=wepp_id,
            runs_dir=str(tmp_path),
            timeout=0.01,
            timeout_retries=3,
            status_channel="unit:test",
        )

    assert len(popen_calls) == 4
    assert attempts == []
    assert sleep_calls == [0.7, 1.2, 2.2]
    assert metric_events == [
        (
            "unit:test",
            "metric:run_hillslope wepp_id=202 timeout_attempts=4 success_on_retry=0 final_state=timeout",
        )
    ]

    err_path = tmp_path / f"p{wepp_id}.err"
    run_path = tmp_path / f"p{wepp_id}.run"
    msg = str(exc.value)
    assert f"wepp_id={wepp_id}" in msg
    assert f"runs_dir={tmp_path}" in msg
    assert f"run_file={run_path}" in msg
    assert f"err_file={err_path}" in msg
    assert "attempts=4" in msg

    err_text = err_path.read_text(encoding="ascii")
    assert "timeout attempt=4/4" in err_text
    assert "retrying after timeout" in err_text
    assert "metric:run_hillslope wepp_id=202 timeout_attempts=4 success_on_retry=0 final_state=timeout" in err_text


@pytest.mark.parametrize("raw_value", ["nan", "inf", "-inf"])
def test_env_float_or_default_rejects_non_finite(monkeypatch, raw_value):
    monkeypatch.setenv("UNIT_WAIT", raw_value)
    result = wepp_runner_module._env_float_or_default("UNIT_WAIT", 30.0, min_value=0.0)
    assert result == 30.0


def test_run_hillslope_waits_for_missing_input_then_succeeds(monkeypatch, tmp_path):
    wepp_id = 303
    _write_hillslope_inputs(tmp_path, wepp_id)
    sol_path = tmp_path / f"p{wepp_id}.sol"
    sol_path.unlink()

    attempts = [{"stdout": "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY\n"}]
    popen_calls = []
    sleep_calls = []

    def _fake_popen(*args, **kwargs):
        popen_calls.append((args, kwargs))
        assert attempts, "Unexpected extra subprocess launch"
        return _FakeProcess(attempts.pop(0))

    def _fake_sleep(delay):
        sleep_calls.append(delay)
        if not sol_path.exists():
            sol_path.write_text("7778\ncomment\n1 0\n'profile' 'loam' 1 .2 .75 400000 .00008 2\n400 1.3 36 2 .3 .1 40 20 2 15 5\n1 10000 .01\n", encoding="ascii")

    monkeypatch.setattr(wepp_runner_module, "sleep", _fake_sleep)
    monkeypatch.setattr(wepp_runner_module.subprocess, "Popen", _fake_popen)
    monkeypatch.setenv("WEPP_RUNNER_HILLSLOPE_INPUT_WAIT_S", "1")
    monkeypatch.setenv("WEPP_RUNNER_HILLSLOPE_INPUT_WAIT_POLL_S", "0.01")

    success, returned_id, elapsed = wepp_runner_module.run_hillslope(
        wepp_id=wepp_id,
        runs_dir=str(tmp_path),
        timeout=0.01,
        timeout_retries=0,
    )

    assert success is True
    assert returned_id == wepp_id
    assert elapsed >= 0.0
    assert len(popen_calls) == 1
    assert sleep_calls == [0.01]


def test_run_hillslope_missing_input_uses_defaults_when_env_non_finite(monkeypatch, tmp_path):
    wepp_id = 304
    _write_hillslope_inputs(tmp_path, wepp_id)
    (tmp_path / f"p{wepp_id}.sol").unlink()

    monkeypatch.setenv("WEPP_RUNNER_HILLSLOPE_INPUT_WAIT_S", "nan")
    monkeypatch.setenv("WEPP_RUNNER_HILLSLOPE_INPUT_WAIT_POLL_S", "nan")
    monkeypatch.setattr(wepp_runner_module, "_HILLSLOPE_INPUT_WAIT_S_DEFAULT", 0.01)
    monkeypatch.setattr(wepp_runner_module, "_HILLSLOPE_INPUT_WAIT_POLL_S_DEFAULT", 0.001)

    with pytest.raises(FileNotFoundError) as exc:
        wepp_runner_module.run_hillslope(
            wepp_id=wepp_id,
            runs_dir=str(tmp_path),
            timeout=0.01,
            timeout_retries=0,
        )

    msg = str(exc.value)
    assert "Required WEPP hillslope input file was not available within 0.01s" in msg
    assert f"p{wepp_id}.sol" in msg


def test_wq_selection_is_per_invocation(monkeypatch, tmp_path):
    module = wepp_runner_module
    monkeypatch.setenv("WEPP_WQ_CONFIG", "another-scenario")
    monkeypatch.setenv("WEPP_WQ_BUDGET_FILE", "another-budget")
    assert "WEPP_WQ_BUDGET_FILE" not in module._wepp_child_environment()
    manifest = tmp_path / "p1.wq"
    manifest.write_text("control data")
    deck = tmp_path / "p1.run"
    deck.write_text("m\nYes\n1 # continuous\n1 # hillslope\n")
    binary = tmp_path / "model"
    binary.write_bytes(b"test executable")
    command = [str(binary)]
    assert "WEPP_WQ_CONFIG" not in module._hillslope_environment(command, tmp_path, deck, None)
    with pytest.raises(ValueError, match="lacks WEPP WQ support"):
        module._hillslope_environment(command, tmp_path, deck, manifest)

    digest = module._collect_binary_identity(str(binary))["binary_sha256"]
    metadata = {"features": {"wq_supported": True}, "sha256": digest}
    monkeypatch.setattr(module, "_load_binary_release_metadata", lambda _: metadata)
    with pytest.raises(ValueError, match="lacks WEPP WQ support"):
        module._hillslope_environment(command, tmp_path, deck, manifest.name)
    metadata["features"].update(wq_manifest_schema_version=1, wq_soil_chemistry_schema_version=1)
    env = module._hillslope_environment(command, tmp_path, deck, manifest.name)
    assert env["WEPP_WQ_CONFIG"] == str(manifest)
    assert "WEPP_WQ_BUDGET_FILE" not in env
    assert module.os.environ["WEPP_WQ_CONFIG"] == "another-scenario"
    with pytest.raises(FileNotFoundError):
        module._hillslope_environment(command, tmp_path, deck, "missing")
    deck.write_text("m\nYes\n2\n1\n")
    with pytest.raises(ValueError, match="continuous hillslope"):
        module._hillslope_environment(command, tmp_path, deck, manifest)
