"""Queue and storage qualification for independent forks after consecutive stalls."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

import pytest

from tests.rq.test_rq212_lifecycle import lifecycle

pytestmark = [pytest.mark.integration, pytest.mark.slow]


def _run_dispatch(lifecycle, scratch_root: Path):
    socket_path = lifecycle.connection.connection_pool.connection_kwargs["path"]
    env = os.environ.copy()
    for key in ("REDIS_PASSWORD", "REDIS_PASSWORD_FILE", "RQ_REDIS_URL", "SESSION_REDIS_URL"):
        env.pop(key, None)
    env.update(REDIS_URL=f"unix://{socket_path}", WEPPPY_PROJECT_COMMIT_MODE="disabled",
               ENABLE_PROFILE_COVERAGE="false", WEPP_FORK_STALL_MODE="enforce", WEPP_FORK_STALL_SECONDS="60")
    with tempfile.TemporaryDirectory(prefix="fork-stall-", dir=scratch_root) as parent:
        result = subprocess.run(
            [sys.executable, "-m", "tests.rq.fork_stall_dispatch_probe", parent],
            env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150,
        )
        assert result.returncode == 0, result.stdout
        print(result.stdout)


def test_consecutive_fork_stalls_continue_dispatch(lifecycle, tmp_path):
    if os.getenv("WEPPPY_NFS_TEST_ROOT"):
        pytest.skip("Explicit NFS qualification exercises this dispatch sequence")
    _run_dispatch(lifecycle, tmp_path)


def test_fork_stall_continues_dispatch_on_nfs(lifecycle):
    root = os.getenv("WEPPPY_NFS_TEST_ROOT")
    if not root:
        pytest.skip("Set WEPPPY_NFS_TEST_ROOT to a disposable NFS qualification directory")
    mount = subprocess.check_output(["findmnt", "-n", "-T", root, "-o", "FSTYPE"], text=True)
    assert mount.strip() in {"nfs", "nfs4"}, f"Expected NFS at {root}, found {mount}"
    _run_dispatch(lifecycle, Path(root))


def test_surviving_copy_protects_shared_source_across_different_targets(tmp_path, monkeypatch):
    from wepppy.query_engine.catalog_refresh import catalog_lifecycle_guard, ForkCopyWriterConflict
    from wepppy.rq import fork_stall

    root = tmp_path / "runs"
    source, target, other = (root / "ab" / name for name in ("ab-source", "ab-first", "ab-second"))
    for path in (source, target, other):
        path.mkdir(parents=True)
    monkeypatch.setenv("QUERY_CATALOG_ROOTS_JSON", json.dumps([
        dict(path=str(root), namespace="probe", coordination=str(tmp_path / "locks"), layout="sharded")
    ]))
    monkeypatch.setattr(fork_stall, "_active", SimpleNamespace(mode="enforce"))
    with catalog_lifecycle_guard(source), catalog_lifecycle_guard(target):
        with fork_stall.writer_guards(str(source), str(target)) as fds:
            assert len(fds) == 2
            holder = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"],
                                      pass_fds=fds, stdin=subprocess.PIPE)
    try:
        with catalog_lifecycle_guard(other, reject_active_fork_writer=True):
            with pytest.raises(ForkCopyWriterConflict):
                with catalog_lifecycle_guard(source, reject_active_fork_writer=True):
                    pytest.fail("A second target acquired the live copy's source")
    finally:
        holder.communicate(timeout=5)
    with catalog_lifecycle_guard(source), catalog_lifecycle_guard(other):
        with fork_stall.writer_guards(str(source), str(other)) as fds:
            assert len(fds) == 2
