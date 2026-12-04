"""Retained-byte readback after a positively drained fork copy."""

from __future__ import annotations

import errno
import os
from pathlib import Path
import shutil

import pytest

from tests.rq.test_vector_fork_retention import _evidence, _size, fork_retention
from wepppy.microservices import vector_retention_lifecycle as lifecycle
from wepppy.microservices import vector_upload_normalization as retention

pytestmark = pytest.mark.integration


def _copy_operation(target, source, env):
    return lifecycle.retained_tree_operation(
        target, source=source, project_keys=(env.source_id, env.target_id),
        actor=retention.RetentionActor("human", 77), operation="fork_copy",
    )


def _assert_marker(root, env, *, pending):
    markers = list((root / ".vector-upload-rebuild-pending").glob("*.json"))
    tokens = env.connection.smembers(env.prefix + ":rebuild-pending")
    assert len(markers) == len(tokens) == int(pending)


@pytest.mark.parametrize("location", ["source", "destination", "ledger"])
def test_stopped_fork_keeps_obligation_when_subtree_cannot_be_listed(
    tmp_path, monkeypatch, fork_retention, location,
):
    env = fork_retention
    source, target = tmp_path / "source", tmp_path / "target"
    attempt = _evidence(source)
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    env.rebuild()
    blocked = {"source": attempt, "destination": target / attempt.relative_to(source), "ledger": sibling}[location]
    actual_scandir = os.scandir

    def reject_listing(path):
        if isinstance(path, (str, os.PathLike)) and Path(path) == blocked:
            raise OSError(errno.EIO, "injected NFS directory read error")
        return actual_scandir(path)

    with pytest.raises((OSError, retention.VectorUploadError), match="injected NFS|failed closed"):
        with _copy_operation(target, source, env):
            shutil.copytree(source, target)
            monkeypatch.setattr(os, "scandir", reject_listing)
            raise lifecycle.StoppedForkCopy("stopped")
    _assert_marker(tmp_path, env, pending=True)


@pytest.mark.parametrize("incomplete", ["temporary", "unreceipted_empty", "missing_payload"])
def test_stopped_fork_keeps_obligation_for_incomplete_attempt(tmp_path, fork_retention, incomplete):
    env = fork_retention
    source, target = tmp_path / "source", tmp_path / "target"
    attempt = _evidence(source)
    copied = target / attempt.relative_to(source)
    env.rebuild()
    with pytest.raises(retention.VectorUploadError, match="incomplete|complete receipt"):
        with _copy_operation(target, source, env):
            shutil.copytree(source, target)
            if incomplete == "temporary":
                (copied / ".rsync-partial").write_bytes(b"part")
            elif incomplete == "unreceipted_empty":
                orphan = copied.parent / "other-attempt"
                orphan.mkdir()
                (orphan / "partial.upload").touch()
            else:
                (copied / "payload.upload").unlink()
            raise lifecycle.StoppedForkCopy("stopped")
    _assert_marker(tmp_path, env, pending=True)


@pytest.mark.parametrize("copied_evidence", [True, False])
def test_stopped_fork_reconciles_its_verified_bytes_only(tmp_path, fork_retention, copied_evidence):
    env = fork_retention
    source, target = tmp_path / "source", tmp_path / "target"
    original = _evidence(source)
    raw_receipt = (original / "normalization.json").read_bytes()
    env.rebuild()
    with pytest.raises(lifecycle.StoppedForkCopy):
        with _copy_operation(target, source, env):
            if copied_evidence:
                shutil.copytree(source, target)
            else:
                target.mkdir()
            raise lifecycle.StoppedForkCopy("stopped")
    _assert_marker(tmp_path, env, pending=False)
    copied_size = 0
    if copied_evidence:
        copy = target / original.relative_to(source)
        assert (copy / "copy-source-receipt.json").read_bytes() == raw_receipt
        assert (copy / "payload.upload").read_bytes() == (original / "payload.upload").read_bytes()
        copied_size = _size(copy)
    assert (original / "normalization.json").read_bytes() == raw_receipt
    assert int(env.connection.hget(env.prefix + ":totals", "committed")) == _size(original) + copied_size
    assert int(env.connection.hget(env.principal("human:77"), "committed") or 0) == copied_size


def test_stopped_fork_keeps_obligation_on_wrong_provenance(tmp_path, monkeypatch, fork_retention):
    env = fork_retention
    source, target = tmp_path / "source", tmp_path / "target"
    _evidence(source)
    env.rebuild()
    write_raw = lifecycle._write_raw
    monkeypatch.setattr(lifecycle, "_write_raw", lambda path, _raw: write_raw(path, b"wrong receipt"))
    with pytest.raises(retention.VectorUploadError, match="provenance readback failed"):
        with _copy_operation(target, source, env):
            shutil.copytree(source, target)
            raise lifecycle.StoppedForkCopy("stopped")
    _assert_marker(tmp_path, env, pending=True)


def test_stopped_fork_requires_original_lease_after_ledger_readback(tmp_path, monkeypatch, fork_retention):
    env = fork_retention
    source, target = tmp_path / "source", tmp_path / "target"
    _evidence(source)
    env.rebuild()
    reconcile = retention.reconcile_retention

    def expire_after_rebuild(root, **kwargs):
        result = reconcile(root, **kwargs)
        env.connection.delete(kwargs["maintenance_lease"].key)
        return result

    monkeypatch.setattr(retention, "reconcile_retention", expire_after_rebuild)
    with pytest.raises(retention.VectorUploadError, match="ownership was lost"):
        with _copy_operation(target, source, env):
            shutil.copytree(source, target)
            raise lifecycle.StoppedForkCopy("stopped")
    _assert_marker(tmp_path, env, pending=True)
