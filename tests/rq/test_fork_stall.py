"""Deterministic supervisor windows plus real local rsync process identity."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from unittest.mock import Mock

import pytest

from wepppy.rq import fork_stall


@pytest.fixture
def monitor(monkeypatch):
    monkeypatch.setenv("WEPP_FORK_STALL_MODE", "enforce")
    monkeypatch.setenv("WEPP_FORK_STALL_SECONDS", "60")
    watcher = fork_stall.ForkStallMonitor()
    try:
        yield watcher
    finally:
        watcher.close()


def test_stall_window_requires_contiguous_positive_evidence(monkeypatch, monitor, tmp_path):
    now = Mock()
    sample = Mock()
    monkeypatch.setattr(fork_stall, "time", type("Clock", (), {"monotonic": now}))
    monkeypatch.setattr(fork_stall, "_sample_family", sample)
    pid = os.getpid()
    stuck = fork_stall.CopySample(pid, (1,), "wait_on_commit")
    moving = fork_stall.CopySample(pid, (2,), "wait_on_commit")
    healthy = fork_stall.CopySample(pid, (2,), "rpc_wait_bit_killable")
    with (tmp_path / "fence").open("w") as fd, fork_stall.copy_phase(pid, fd.fileno()):
        for t, observation, expected in [
            (0, stuck, None), (30, stuck, None), (60, moving, None),
            (90, healthy, None), (120, moving, None), (150, None, None),
            (180, moving, None), (210, moving, None), (290, moving, None),
            (320, moving, None), (350, moving, "stop"),
        ]:
            now.return_value = t
            sample.return_value = observation
            assert monitor.check(pid) == expected
        monitor.release_decision()
        assert monitor.check(pid) == "stop"  # an aborted decision can be revalidated
        monitor.release_decision()
    assert monitor.check(pid) is None


def test_unfenced_execution_can_only_report(monkeypatch, monitor):
    pid = os.getpid()
    monkeypatch.setattr(fork_stall, "_sample_family", lambda *args: fork_stall.CopySample(pid, (0,), "wait_on_commit"))
    clock = iter((0, 30, 60))
    monkeypatch.setattr(fork_stall, "time", type("Clock", (), {"monotonic": lambda: next(clock)}))
    with fork_stall.copy_phase(pid, None):
        assert [monitor.check(pid) for _ in range(3)] == [None, None, "observed"]


def test_only_live_local_rsync_family_qualifies(tmp_path):
    if not shutil.which("rsync"):
        pytest.skip("requires rsync")
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    source.mkdir()
    destination.mkdir()
    (source / "payload").write_bytes(os.urandom(256 * 1024))
    # Mirror RQ's workhorse process group and exact local-copy topology.
    script = "import subprocess,sys; p=subprocess.Popen(sys.argv[1:]); print(p.pid,flush=True); sys.exit(p.wait())"
    with subprocess.Popen([sys.executable, "-c", script, "rsync", "-a", "--bwlimit=128",
                           str(source) + "/", str(destination)], stdout=subprocess.PIPE,
                          start_new_session=True, text=True) as horse:
        root = int(horse.stdout.readline())
        deadline = time.monotonic() + 5
        sample = None
        while sample is None and time.monotonic() < deadline:
            sample = fork_stall._sample_family(horse.pid, root, -1, (0, 0))
            time.sleep(0.02)
        assert sample is not None
        assert sample.receiver_pid != root
        assert fork_stall._sample_family(os.getpid(), root, -1, (0, 0)) is None
        assert horse.wait(timeout=5) == 0
    assert (destination / "payload").read_bytes() == (source / "payload").read_bytes()


def test_progress_between_decision_and_signal_aborts_stop(monkeypatch, monitor, tmp_path):
    """The worker may spend time recording intent in Redis before signaling."""
    pid = os.getpid()
    stalled = fork_stall.CopySample(pid, (7,), "wait_on_commit")
    moving = fork_stall.CopySample(pid, (8,), "")
    samples = iter((stalled, stalled, stalled, moving))
    monkeypatch.setattr(fork_stall, "_sample_family", lambda *args: next(samples))
    clock = iter((0, 30, 60))
    monkeypatch.setattr(fork_stall, "time", type("Clock", (), {"monotonic": lambda: next(clock)}))
    signal_receiver = Mock()
    monkeypatch.setattr(fork_stall.signal, "pidfd_send_signal", signal_receiver)
    with (tmp_path / "fence").open("w") as fd, fork_stall.copy_phase(pid, fd.fileno()):
        assert [monitor.check(pid) for _ in range(3)] == [None, None, "stop"]
        assert monitor.evidence() == {"phase": "rsync_copy", "samples": 3, "stationary_seconds": 60}
        assert not monitor.stop_receiver()
        assert not fork_stall.copy_stop_requested()
        monitor.release_decision()
    signal_receiver.assert_not_called()
