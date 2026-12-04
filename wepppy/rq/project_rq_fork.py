from __future__ import annotations

from wepppy.rq import fork_stall
from wepppy.observability.safe_traceback import safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WORKER

from wepppy.query_engine.catalog_refresh import invalidate_catalog_incarnation, catalog_lifecycle_guard

import errno
import os
import secrets
import shutil
import stat
import threading
import time
from collections import deque
from contextlib import ExitStack
from dataclasses import dataclass
from glob import glob
import json
from pathlib import Path
from subprocess import PIPE, Popen
from typing import Any, Callable, TextIO

from wepppy.microservices.vector_retention_lifecycle import StoppedForkCopy, retained_tree_operation
from wepppy.microservices.vector_upload_normalization import RetentionActor


FORK_RSYNC_HEARTBEAT_PREFIX = "FORK_HEARTBEAT "
FORK_RSYNC_HEARTBEAT_SECONDS = 10.0
FORK_RSYNC_TAIL_LINES = 200

_OMNI_FIXED_LINK_ROLES: dict[str, dict[str, tuple[str, str]]] = {
    "scenarios": {
        "climate": ("climate", "dir"),
        "watershed": ("watershed", "dir"),
        "dem": ("dem", "dir"),
        "climate.nodb": ("climate.nodb", "file"),
        "dem.nodb": ("dem.nodb", "file"),
        "watershed.nodb": ("watershed.nodb", "file"),
        "climate.nodir": ("climate.nodir", "file"),
        "watershed.nodir": ("watershed.nodir", "file"),
    },
    "contrasts": {
        "climate": ("climate", "dir"),
        "watershed": ("watershed", "dir"),
        "climate.nodb": ("climate.nodb", "file"),
        "watershed.nodb": ("watershed.nodb", "file"),
        "landuse.nodb": ("landuse.nodb", "file"),
        "soils.nodb": ("soils.nodb", "file"),
        "unitizer.nodb": ("unitizer.nodb", "file"),
        "treatments.nodb": ("treatments.nodb", "file"),
        "climate.nodir": ("climate.nodir", "file"),
        "watershed.nodir": ("watershed.nodir", "file"),
    },
}
_OMNI_COLLECTION_METADATA = {"build_report.ndjson"}


def _open_fork_dir(name: str, *, dir_fd: int | None = None) -> int:
    flags = os.O_RDONLY | os.O_DIRECTORY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return os.open(name, flags, dir_fd=dir_fd)


def _open_optional_fork_dir(name: str, *, dir_fd: int) -> int | None:
    try:
        return _open_fork_dir(name, dir_fd=dir_fd)
    except FileNotFoundError:
        return None


def _open_or_create_fork_dir(name: str, *, dir_fd: int) -> int:
    """Create one missing reset ancestor, then open it without following links."""
    try:
        os.mkdir(name, dir_fd=dir_fd)
    except FileExistsError:
        pass
    return _open_fork_dir(name, dir_fd=dir_fd)


def _open_fork_chain(root_fd: int, parts: tuple[str, ...]) -> tuple[int, list[int]]:
    parent_fd = root_fd
    opened: list[int] = []
    try:
        for part in parts:
            parent_fd = _open_fork_dir(part, dir_fd=parent_fd)
            opened.append(parent_fd)
        return parent_fd, opened
    except OSError:
        for fd in reversed(opened):
            os.close(fd)
        raise


def _require_fork_target(root_fd: int, relpath: str, expected: str) -> None:
    parts = tuple(part for part in relpath.split(os.sep) if part)
    if not parts or any(not _valid_omni_child_name(part) for part in parts):
        raise ValueError(f"Invalid fork Omni shared-input target: {relpath!r}")
    parent_fd = root_fd
    opened: list[int] = []
    try:
        if len(parts) > 1:
            parent_fd, opened = _open_fork_chain(root_fd, parts[:-1])
        target_stat = os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
        mode = target_stat.st_mode
        valid = stat.S_ISDIR(mode) if expected == "dir" else stat.S_ISREG(mode)
        if not valid:
            raise ValueError(
                f"Fork Omni shared-input target must be a non-symlink {expected}: {relpath}"
            )
    finally:
        for fd in reversed(opened):
            os.close(fd)


def _supported_materialized_role(mode: int, expected: str) -> bool:
    return stat.S_ISDIR(mode) if expected == "dir" else stat.S_ISREG(mode)


def _capture_to_quarantine(
    source_fd: int, source: str, destination_fd: int, destination: str
) -> None:
    """Move one entry into the newly-created private quarantine."""
    try:
        os.stat(destination, dir_fd=destination_fd, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError(destination)
    os.rename(
        source,
        destination,
        src_dir_fd=source_fd,
        dst_dir_fd=destination_fd,
    )


def _valid_omni_child_name(name: str) -> bool:
    return bool(name) and name not in {".", ".."} and "/" not in name and "\\" not in name and "\x00" not in name


@dataclass(frozen=True)
class _OmniLinkAction:
    collection: str
    child: str
    subdirs: tuple[str, ...]
    name: str
    canonical: str | None
    original: str
    device: int
    inode: int
    target: str | None
    expected: str | None


@dataclass
class _PublishedOmniAction:
    action: _OmniLinkAction
    quarantine: str
    canonical_device: int | None = None
    canonical_inode: int | None = None


def _open_action_dir(root_fd: int, action: _OmniLinkAction) -> tuple[int, list[int]]:
    return _open_fork_chain(
        root_fd,
        ("_pups", "omni", action.collection, action.child, *action.subdirs),
    )


def _same_inventoried_link(dir_fd: int, action: _OmniLinkAction) -> bool:
    current = os.stat(action.name, dir_fd=dir_fd, follow_symlinks=False)
    return (
        stat.S_ISLNK(current.st_mode)
        and current.st_dev == action.device
        and current.st_ino == action.inode
        and os.readlink(action.name, dir_fd=dir_fd) == action.original
    )


def _quarantined_link_matches(dir_fd: int, quarantine: str, action: _OmniLinkAction) -> bool:
    moved = os.stat(quarantine, dir_fd=dir_fd, follow_symlinks=False)
    return (
        stat.S_ISLNK(moved.st_mode)
        and moved.st_dev == action.device
        and moved.st_ino == action.inode
        and os.readlink(quarantine, dir_fd=dir_fd) == action.original
    )


def _restore_quarantined_link(
    quarantine_fd: int,
    quarantine: str,
    action_fd: int,
    name: str,
    *,
    expected_device: int,
    expected_inode: int,
    expected_link: str | None,
) -> None:
    os.link(
        quarantine,
        name,
        src_dir_fd=quarantine_fd,
        dst_dir_fd=action_fd,
        follow_symlinks=False,
    )
    restored = os.stat(name, dir_fd=action_fd, follow_symlinks=False)
    matches = restored.st_dev == expected_device and restored.st_ino == expected_inode
    if expected_link is not None:
        matches = (
            matches
            and stat.S_ISLNK(restored.st_mode)
            and os.readlink(name, dir_fd=action_fd) == expected_link
        )
    if not matches:
        raise RuntimeError(f"Restored fork Omni entry identity mismatch: {name}")
    os.unlink(quarantine, dir_fd=quarantine_fd)


def _quarantine_link_at(
    action_fd: int, quarantine_fd: int, action: _OmniLinkAction
) -> str:
    quarantine = secrets.token_hex(16)
    _capture_to_quarantine(action_fd, action.name, quarantine_fd, quarantine)
    try:
        if not _quarantined_link_matches(quarantine_fd, quarantine, action):
            captured = os.stat(
                quarantine, dir_fd=quarantine_fd, follow_symlinks=False
            )
            captured_link = (
                os.readlink(quarantine, dir_fd=quarantine_fd)
                if stat.S_ISLNK(captured.st_mode)
                else None
            )
            _restore_quarantined_link(
                quarantine_fd,
                quarantine,
                action_fd,
                action.name,
                expected_device=captured.st_dev,
                expected_inode=captured.st_ino,
                expected_link=captured_link,
            )
            raise RuntimeError(f"Fork Omni link changed before quarantine: {action.name}")
    except (OSError, RuntimeError):
        try:
            os.stat(quarantine, dir_fd=quarantine_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            try:
                os.stat(action.name, dir_fd=action_fd, follow_symlinks=False)
            except FileNotFoundError:
                _restore_quarantined_link(
                    quarantine_fd,
                    quarantine,
                    action_fd,
                    action.name,
                    expected_device=action.device,
                    expected_inode=action.inode,
                    expected_link=action.original,
                )
        raise
    return quarantine


def _normalize_fork_omni_links(new_wd: str, *, skip_wepp_runs_output: bool = False) -> int:
    """Retarget recognized copied Omni links into *new_wd* without following old targets."""
    root_fd = _open_fork_dir(new_wd)
    held_fds: list[int] = [root_fd]
    actions: list[_OmniLinkAction] = []
    published: list[_PublishedOmniAction] = []
    quarantine_dir: str | None = None
    quarantine_fd: int | None = None
    try:
        pups_fd = _open_optional_fork_dir("_pups", dir_fd=root_fd)
        if pups_fd is None:
            return 0
        held_fds.append(pups_fd)
        omni_fd = _open_optional_fork_dir("omni", dir_fd=pups_fd)
        if omni_fd is None:
            return 0
        held_fds.append(omni_fd)

        for collection, roles in _OMNI_FIXED_LINK_ROLES.items():
            collection_fd = _open_optional_fork_dir(collection, dir_fd=omni_fd)
            if collection_fd is None:
                continue
            held_fds.append(collection_fd)
            for child_name in os.listdir(collection_fd):
                if not _valid_omni_child_name(child_name):
                    raise ValueError(f"Invalid Omni {collection} child name: {child_name!r}")
                child_stat = os.stat(child_name, dir_fd=collection_fd, follow_symlinks=False)
                if stat.S_ISREG(child_stat.st_mode) and child_name in _OMNI_COLLECTION_METADATA:
                    continue
                if child_name.startswith("."):
                    continue
                if not stat.S_ISDIR(child_stat.st_mode):
                    raise NotADirectoryError(
                        f"Unsupported Omni {collection} child entry: {child_name}"
                    )
                child_fd = _open_fork_dir(child_name, dir_fd=collection_fd)
                try:
                    for role, (root_target, expected) in roles.items():
                        try:
                            role_stat = os.stat(role, dir_fd=child_fd, follow_symlinks=False)
                        except FileNotFoundError:
                            continue
                        if stat.S_ISLNK(role_stat.st_mode):
                            _require_fork_target(root_fd, root_target, expected)
                            canonical = os.path.relpath(root_target, os.path.join("_pups", "omni", collection, child_name))
                            actions.append(
                                _OmniLinkAction(
                                    collection, child_name, (), role, canonical,
                                    os.readlink(role, dir_fd=child_fd), role_stat.st_dev,
                                    role_stat.st_ino, root_target, expected,
                                )
                            )
                        elif not _supported_materialized_role(role_stat.st_mode, expected):
                            raise ValueError(f"Unsupported Omni fork entry type: {collection}/{child_name}/{role}")

                    if collection == "contrasts":
                        wepp_fd = _open_optional_fork_dir("wepp", dir_fd=child_fd)
                        if wepp_fd is not None:
                            try:
                                runs_fd = _open_optional_fork_dir("runs", dir_fd=wepp_fd)
                                if runs_fd is not None:
                                    try:
                                        for basename in os.listdir(runs_fd):
                                            if not _valid_omni_child_name(basename):
                                                raise ValueError(f"Invalid contrast WEPP run entry: {basename!r}")
                                            entry_stat = os.stat(basename, dir_fd=runs_fd, follow_symlinks=False)
                                            if stat.S_ISLNK(entry_stat.st_mode):
                                                root_target = os.path.join("wepp", "runs", basename)
                                                canonical = None
                                                expected = None
                                                if not skip_wepp_runs_output:
                                                    _require_fork_target(root_fd, root_target, "file")
                                                    canonical = os.path.relpath(
                                                        root_target,
                                                        os.path.join("_pups", "omni", collection, child_name, "wepp", "runs"),
                                                    )
                                                    expected = "file"
                                                actions.append(
                                                    _OmniLinkAction(
                                                        collection, child_name, ("wepp", "runs"), basename,
                                                        canonical, os.readlink(basename, dir_fd=runs_fd),
                                                        entry_stat.st_dev, entry_stat.st_ino,
                                                        None if skip_wepp_runs_output else root_target, expected,
                                                    )
                                                )
                                            elif not stat.S_ISREG(entry_stat.st_mode):
                                                raise ValueError(f"Unsupported contrast WEPP run entry type: {basename}")
                                    finally:
                                        os.close(runs_fd)
                            finally:
                                os.close(wepp_fd)
                finally:
                    os.close(child_fd)

        if any(action.original != action.canonical for action in actions):
            quarantine_dir = f".fork-omni-quarantine-{secrets.token_hex(16)}"
            os.mkdir(quarantine_dir, mode=0o700, dir_fd=root_fd)
            quarantine_fd = _open_fork_dir(quarantine_dir, dir_fd=root_fd)
            held_fds.append(quarantine_fd)

        for action in actions:
            if action.original == action.canonical:
                continue
            action_fd, opened = _open_action_dir(root_fd, action)
            try:
                if not _same_inventoried_link(action_fd, action):
                    raise RuntimeError(f"Fork Omni link changed after preflight: {action.name}")
                if quarantine_fd is None:
                    raise RuntimeError("Fork Omni quarantine was not initialized")
                quarantine = _quarantine_link_at(action_fd, quarantine_fd, action)
                publication = _PublishedOmniAction(action, quarantine)
                published.append(publication)
                if action.target is not None and action.expected is not None:
                    _require_fork_target(root_fd, action.target, action.expected)
                    os.symlink(action.canonical or "", action.name, dir_fd=action_fd)
                    canonical_stat = os.stat(
                        action.name, dir_fd=action_fd, follow_symlinks=False
                    )
                    publication.canonical_device = canonical_stat.st_dev
                    publication.canonical_inode = canonical_stat.st_ino
            finally:
                for fd in reversed(opened):
                    os.close(fd)

        quarantines = {
            publication.action: publication.quarantine
            for publication in published
        }
        for action in actions:
            action_fd, opened = _open_action_dir(root_fd, action)
            try:
                if action.canonical is None:
                    try:
                        os.stat(action.name, dir_fd=action_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        quarantine = quarantines.get(action)
                        if quarantine is None:
                            continue
                        if quarantine_fd is None or not _quarantined_link_matches(
                            quarantine_fd, quarantine, action
                        ):
                            raise RuntimeError(
                                f"Skipped fork artifact quarantine changed: {action.name}"
                            )
                        continue
                    raise RuntimeError(f"Skipped fork artifact was not removed: {action.name}")
                entry_stat = os.stat(action.name, dir_fd=action_fd, follow_symlinks=False)
                if not stat.S_ISLNK(entry_stat.st_mode) or os.readlink(action.name, dir_fd=action_fd) != action.canonical:
                    raise RuntimeError(f"Fork Omni link validation failed: {action.name}")
                if action.target is not None and action.expected is not None:
                    _require_fork_target(root_fd, action.target, action.expected)
            finally:
                for fd in reversed(opened):
                    os.close(fd)
        for publication in published:
            action = publication.action
            quarantine = publication.quarantine
            action_fd, opened = _open_action_dir(root_fd, action)
            try:
                if quarantine_fd is None or not _quarantined_link_matches(
                    quarantine_fd, quarantine, action
                ):
                    raise RuntimeError(
                        f"Skipped fork artifact quarantine changed before cleanup: {action.name}"
                    )
                if action.canonical is None:
                    try:
                        os.stat(action.name, dir_fd=action_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        pass
                    else:
                        raise RuntimeError(
                            f"Skipped fork artifact recreated before commit: {action.name}"
                        )
                else:
                    canonical_stat = os.stat(
                        action.name, dir_fd=action_fd, follow_symlinks=False
                    )
                    if (
                        not stat.S_ISLNK(canonical_stat.st_mode)
                        or canonical_stat.st_dev != publication.canonical_device
                        or canonical_stat.st_ino != publication.canonical_inode
                        or os.readlink(action.name, dir_fd=action_fd) != action.canonical
                    ):
                        raise RuntimeError(
                            f"Fork Omni link changed before commit: {action.name}"
                        )
                    if action.target is not None and action.expected is not None:
                        _require_fork_target(root_fd, action.target, action.expected)
                os.unlink(quarantine, dir_fd=quarantine_fd)
            finally:
                for fd in reversed(opened):
                    os.close(fd)
        if quarantine_dir is not None:
            os.rmdir(quarantine_dir, dir_fd=root_fd)
            quarantine_dir = None
        return len(published)
    except (OSError, RuntimeError, ValueError) as exc:
        rollback_errors: list[str] = []
        for publication in reversed(published):
            action = publication.action
            quarantine = publication.quarantine
            try:
                action_fd, opened = _open_action_dir(root_fd, action)
                try:
                    if action.canonical is None:
                        try:
                            os.stat(action.name, dir_fd=action_fd, follow_symlinks=False)
                        except FileNotFoundError:
                            try:
                                if quarantine_fd is None:
                                    raise RuntimeError("Fork Omni quarantine unavailable")
                                _restore_quarantined_link(
                                    quarantine_fd,
                                    quarantine,
                                    action_fd,
                                    action.name,
                                    expected_device=action.device,
                                    expected_inode=action.inode,
                                    expected_link=action.original,
                                )
                            except FileNotFoundError:
                                os.symlink(action.original, action.name, dir_fd=action_fd)
                        else:
                            raise RuntimeError("entry recreated after normalization")
                    else:
                        if publication.canonical_inode is None:
                            if quarantine_fd is None:
                                raise RuntimeError("Fork Omni quarantine unavailable")
                            _restore_quarantined_link(
                                quarantine_fd,
                                quarantine,
                                action_fd,
                                action.name,
                                expected_device=action.device,
                                expected_inode=action.inode,
                                expected_link=action.original,
                            )
                            continue
                        canonical_quarantine = (
                            f".{action.name}.fork-canonical-{secrets.token_hex(8)}.tmp"
                        )
                        if quarantine_fd is None:
                            raise RuntimeError("Fork Omni quarantine unavailable")
                        _capture_to_quarantine(
                            action_fd,
                            action.name,
                            quarantine_fd,
                            canonical_quarantine,
                        )
                        current = os.stat(
                            canonical_quarantine,
                            dir_fd=quarantine_fd,
                            follow_symlinks=False,
                        )
                        matches = (
                            stat.S_ISLNK(current.st_mode)
                            and current.st_dev == publication.canonical_device
                            and current.st_ino == publication.canonical_inode
                            and os.readlink(canonical_quarantine, dir_fd=quarantine_fd)
                            == action.canonical
                        )
                        if not matches:
                            _restore_quarantined_link(
                                quarantine_fd,
                                canonical_quarantine,
                                action_fd,
                                action.name,
                                expected_device=publication.canonical_device,
                                expected_inode=publication.canonical_inode,
                                expected_link=action.canonical,
                            )
                            raise RuntimeError("entry changed after normalization")
                        try:
                            _restore_quarantined_link(
                                quarantine_fd,
                                quarantine,
                                action_fd,
                                action.name,
                                expected_device=action.device,
                                expected_inode=action.inode,
                                expected_link=action.original,
                            )
                        except FileNotFoundError:
                            os.symlink(action.original, action.name, dir_fd=action_fd)
                        os.unlink(canonical_quarantine, dir_fd=quarantine_fd)
                finally:
                    for fd in reversed(opened):
                        os.close(fd)
            except (OSError, RuntimeError) as rollback_exc:
                rollback_errors.append(f"{action.name}: {rollback_exc}")
        if not rollback_errors and quarantine_dir is not None:
            try:
                os.rmdir(quarantine_dir, dir_fd=root_fd)
                quarantine_dir = None
            except OSError as cleanup_exc:
                rollback_errors.append(f"quarantine directory: {cleanup_exc}")
        if rollback_errors:
            raise RuntimeError(f"{exc}; fork Omni link rollback failed: {rollback_errors}") from exc
        raise
    finally:
        for fd in reversed(held_fds):
            os.close(fd)


def _clean_env_for_system_tools() -> dict[str, str]:
    """Return a sanitized environment for invoking system binaries."""
    return {
        "PATH": "/usr/sbin:/usr/bin:/bin",
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
    }


def _build_fork_rsync_cmd(
    run_right: str,
    *,
    undisturbify: bool,
    skip_wepp_runs_output: bool = False,
    skip_omni_scenarios_contrasts: bool = False,
) -> list[str]:
    cmd = ["rsync", "-a", "--stats", "--exclude", "/.redisprep-run-id"]
    skip_wepp_copy = undisturbify or skip_wepp_runs_output
    # Archive staging artifacts are ephemeral and should not be synced into forked runs.
    if skip_wepp_copy:
        cmd.extend(["--exclude", "wepp/runs", "--exclude", "wepp/output"])
    if skip_omni_scenarios_contrasts:
        cmd.extend(
            [
                "--exclude",
                "/_pups/omni/scenarios",
                "--exclude",
                "/_pups/omni/contrasts",
            ]
        )
    cmd.extend([".", run_right])
    return cmd


def _ensure_wepp_run_and_output_dirs(new_wd: str) -> None:
    os.makedirs(os.path.join(new_wd, "wepp", "runs"), exist_ok=True)
    os.makedirs(os.path.join(new_wd, "wepp", "output"), exist_ok=True)


def _write_fork_redisprep_namespace(new_wd: str, new_runid: str) -> None:
    """Atomically persist a destination-owned profile Redis namespace marker."""
    if not new_runid.startswith("profile;;"):
        return
    parts = new_runid.split(";;")
    if len(parts) != 3 or parts[:2] != ["profile", "fork"] or not parts[2]:
        raise ValueError(f"Invalid profile fork target: {new_runid}")
    root_fd = os.open(new_wd, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    temp_name = f".redisprep-run-id.tmp-{os.getpid()}"
    try:
        temp_fd = os.open(
            temp_name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=root_fd,
        )
        try:
            payload = new_runid.encode("utf-8")
            written = 0
            while written < len(payload):
                count = os.write(temp_fd, payload[written:])
                if count <= 0:
                    raise OSError("Short write while persisting RedisPrep namespace")
                written += count
            os.fsync(temp_fd)
        finally:
            os.close(temp_fd)
        os.replace(temp_name, ".redisprep-run-id", src_dir_fd=root_fd, dst_dir_fd=root_fd)
        os.fsync(root_fd)
    finally:
        try:
            os.unlink(temp_name, dir_fd=root_fd)
        except FileNotFoundError:
            pass
        os.close(root_fd)


def _normalize_interactive_fork_nodb_identity(
    text: str,
    *,
    path: str,
) -> tuple[str, str | None]:
    """Clear copied grouped-run identity in one root NoDb JSON payload."""
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid NoDb JSON after fork copy: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in forked NoDb payload: {path}")

    state = payload.get("py/state", payload)
    if not isinstance(state, dict):
        raise ValueError(f"Expected object-valued py/state in forked NoDb payload: {path}")

    run_group = state.get("_run_group")
    group_name = state.get("_group_name")
    if run_group is None and group_name in (None, ""):
        return text, None

    if run_group is None:
        raise ValueError(
            f"Inconsistent grouped-run identity in forked NoDb payload: {path}"
        )
    if run_group != "batch":
        raise ValueError(
            f"Refusing to normalize non-batch run_group {run_group!r} in {path}"
        )
    if not isinstance(group_name, str) or not group_name.strip():
        raise ValueError(f"Batch controller lacks a valid group_name in {path}")

    state["_run_group"] = None
    state["_group_name"] = None

    normalized = json.dumps(payload, ensure_ascii=False)
    if text.endswith("\n"):
        normalized += "\n"
    return normalized, group_name


def _require_regular_fork_root_nodb(path: str) -> None:
    """Reject root NoDb symlinks and irregular files before any rewrite."""
    if os.path.islink(path) or not os.path.isfile(path):
        raise ValueError(
            f"Forked root NoDb path must be a regular non-symlink file: {path}"
        )


def _atomic_write_fork_text(path: str, text: str) -> None:
    """Publish one regular file without following a swapped final entry."""
    parent = os.path.dirname(path)
    root_fd = _open_fork_dir(parent)
    try:
        dir_fd, name, original_text, identity, mode = _open_fork_nodb_for_rewrite(
            root_fd,
            parent,
            path,
        )
        try:
            rewrite = _ForkNodbRewrite(
                path=path,
                dir_fd=dir_fd,
                name=name,
                original_text=original_text,
                rewritten_text=text,
                identity_normalized=None,
                source_identity=identity,
                source_mode=mode,
            )
            _atomic_write_bound_fork_nodb(
                rewrite,
                text,
                expected_identity=identity,
            )
        finally:
            os.close(dir_fd)
    finally:
        os.close(root_fd)


@dataclass
class _ForkNodbRewrite:
    path: str
    dir_fd: int
    name: str
    original_text: str
    rewritten_text: str
    identity_normalized: str | None
    source_identity: tuple[int, int]
    source_mode: int
    published_identity: tuple[int, int] | None = None


def _open_fork_nodb_for_rewrite(
    root_fd: int,
    root_path: str,
    path: str,
) -> tuple[int, str, str, tuple[int, int], int]:
    """Open one copied NoDb through no-follow directory descriptors."""
    relpath = os.path.relpath(path, root_path)
    parts = tuple(part for part in relpath.split(os.sep) if part)
    if (
        not parts
        or any(not _valid_omni_child_name(part) for part in parts)
        or relpath.startswith(f"..{os.sep}")
    ):
        raise ValueError(f"Invalid forked NoDb path: {path}")

    if len(parts) == 1:
        parent_fd = os.dup(root_fd)
        opened: list[int] = []
    else:
        parent_fd, opened = _open_fork_chain(root_fd, parts[:-1])
        for fd in opened[:-1]:
            os.close(fd)
    name = parts[-1]
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    succeeded = False
    try:
        file_fd = os.open(name, flags, dir_fd=parent_fd)
        try:
            entry = os.fstat(file_fd)
            if not stat.S_ISREG(entry.st_mode):
                raise ValueError(
                    f"Forked NoDb path must be a regular non-symlink file: {path}"
                )
            with os.fdopen(file_fd, encoding="utf-8") as stream:
                file_fd = -1
                original_text = stream.read()
        finally:
            if file_fd >= 0:
                os.close(file_fd)
        succeeded = True
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError(
                f"Forked NoDb path must be a regular non-symlink file: {path}"
            ) from exc
        raise
    finally:
        if not succeeded:
            os.close(parent_fd)
    return (
        parent_fd,
        name,
        original_text,
        (entry.st_dev, entry.st_ino),
        entry.st_mode,
    )


def _read_bound_fork_nodb(
    rewrite: _ForkNodbRewrite,
    *,
    expected_identity: tuple[int, int],
) -> str:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    file_fd = os.open(rewrite.name, flags, dir_fd=rewrite.dir_fd)
    try:
        entry = os.fstat(file_fd)
        if (
            not stat.S_ISREG(entry.st_mode)
            or (entry.st_dev, entry.st_ino) != expected_identity
        ):
            raise RuntimeError(f"Forked NoDb identity changed after preflight: {rewrite.path}")
        with os.fdopen(file_fd, encoding="utf-8") as stream:
            file_fd = -1
            return stream.read()
    finally:
        if file_fd >= 0:
            os.close(file_fd)


def _atomic_write_bound_fork_nodb(
    rewrite: _ForkNodbRewrite,
    text: str,
    *,
    expected_identity: tuple[int, int],
) -> tuple[int, int]:
    """Replace one preflighted NoDb without following swapped path entries."""
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    current_fd = os.open(rewrite.name, flags, dir_fd=rewrite.dir_fd)
    try:
        current = os.fstat(current_fd)
        if (
            not stat.S_ISREG(current.st_mode)
            or (current.st_dev, current.st_ino) != expected_identity
        ):
            raise RuntimeError(f"Forked NoDb identity changed before publish: {rewrite.path}")
    finally:
        os.close(current_fd)

    temp_name = f".{rewrite.name}.tmp-{secrets.token_hex(12)}"
    temp_fd = os.open(
        temp_name,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
        rewrite.source_mode & 0o7777,
        dir_fd=rewrite.dir_fd,
    )
    try:
        with os.fdopen(temp_fd, "w", encoding="utf-8") as stream:
            temp_fd = -1
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
            temp_entry = os.fstat(stream.fileno())
        current = os.stat(rewrite.name, dir_fd=rewrite.dir_fd, follow_symlinks=False)
        if (
            not stat.S_ISREG(current.st_mode)
            or (current.st_dev, current.st_ino) != expected_identity
        ):
            raise RuntimeError(f"Forked NoDb identity changed before replace: {rewrite.path}")
        os.replace(
            temp_name,
            rewrite.name,
            src_dir_fd=rewrite.dir_fd,
            dst_dir_fd=rewrite.dir_fd,
        )
        rewrite.published_identity = (temp_entry.st_dev, temp_entry.st_ino)
        os.fsync(rewrite.dir_fd)
        return rewrite.published_identity
    finally:
        if temp_fd >= 0:
            os.close(temp_fd)
        try:
            os.unlink(temp_name, dir_fd=rewrite.dir_fd)
        except FileNotFoundError:
            pass


def _batch_name_from_runid(runid: str, *, context: str) -> str | None:
    """Return a validated batch name encoded in a run ID, when present."""
    if not runid.startswith("batch;;"):
        return None
    parts = runid.split(";;")
    if len(parts) != 3 or not parts[1] or not parts[2]:
        raise ValueError(f"Malformed batch runid in {context}: {runid!r}")
    return parts[1]


def _copied_batch_run_metadata_plan(
    new_wd: str,
    source_runid: str,
) -> tuple[str, str, str] | None:
    """Preflight copied execution metadata and identify validated batch metadata."""
    source_batch_name = _batch_name_from_runid(
        source_runid,
        context="fork source",
    )
    metadata_path = os.path.join(new_wd, "run_metadata.json")
    if not os.path.lexists(metadata_path):
        return None
    if os.path.islink(metadata_path) or not os.path.isfile(metadata_path):
        raise ValueError(
            f"Copied run metadata must be a regular non-symlink file: {metadata_path}"
        )

    try:
        with open(metadata_path, encoding="utf-8") as stream:
            original_text = stream.read()
        payload = json.loads(original_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid copied run metadata JSON: {metadata_path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Expected an object in copied run metadata: {metadata_path}")

    metadata_runid = payload.get("runid")
    if metadata_runid is not None and not isinstance(metadata_runid, str):
        raise ValueError(f"Invalid runid in copied run metadata: {metadata_path}")
    metadata_batch_name = payload.get("batch_name")
    if metadata_batch_name is not None and (
        not isinstance(metadata_batch_name, str) or not metadata_batch_name.strip()
    ):
        raise ValueError(f"Invalid batch_name in copied run metadata: {metadata_path}")

    encoded_batch_name = (
        _batch_name_from_runid(metadata_runid, context=metadata_path)
        if isinstance(metadata_runid, str)
        else None
    )
    has_batch_marker = encoded_batch_name is not None or metadata_batch_name is not None
    if has_batch_marker and (
        encoded_batch_name is None or metadata_batch_name is None
    ):
        raise ValueError(
            f"Incomplete batch identity in copied run metadata: {metadata_path}"
        )
    if (
        encoded_batch_name is not None
        and encoded_batch_name != metadata_batch_name
    ):
        raise ValueError(
            f"Conflicting batch names in copied run metadata: {metadata_path}"
        )
    if (
        source_batch_name is not None
        and encoded_batch_name is not None
        and source_batch_name != encoded_batch_name
    ):
        raise ValueError(
            f"Copied batch metadata does not match fork source: {metadata_path}"
        )
    if source_batch_name is not None and encoded_batch_name is None:
        raise ValueError(
            f"Batch fork source has non-batch copied run metadata: {metadata_path}"
        )

    if encoded_batch_name is None:
        return None
    return metadata_path, original_text, encoded_batch_name


def _remove_copied_batch_run_metadata(new_wd: str, source_runid: str) -> bool:
    """Remove source execution metadata when the fork source is a batch leaf."""
    plan = _copied_batch_run_metadata_plan(new_wd, source_runid)
    if plan is None:
        return False
    metadata_path, original_text, _batch_name = plan
    with open(metadata_path, encoding="utf-8") as stream:
        if stream.read() != original_text:
            raise RuntimeError(
                f"Copied run metadata changed after fork preflight: {metadata_path}"
            )
    os.unlink(metadata_path)
    return True


def _rollback_fork_nodb_rewrites(
    written: list[_ForkNodbRewrite],
) -> None:
    """Restore already-published fork rewrites unless another writer intervened."""
    conflicts: list[str] = []
    for rewrite in reversed(written):
        published_identity = rewrite.published_identity
        if published_identity is None:
            conflicts.append(f"{rewrite.path}: published identity is missing")
            continue
        try:
            current_text = _read_bound_fork_nodb(
                rewrite,
                expected_identity=published_identity,
            )
        except (OSError, RuntimeError) as exc:
            conflicts.append(
                f"{rewrite.path}: cannot verify rollback target ({exc})"
            )
            continue
        if current_text != rewrite.rewritten_text:
            conflicts.append(f"{rewrite.path}: changed after fork rewrite")
            continue
        try:
            _atomic_write_bound_fork_nodb(
                rewrite,
                rewrite.original_text,
                expected_identity=published_identity,
            )
        except (OSError, RuntimeError) as exc:
            conflicts.append(f"{rewrite.path}: restore failed ({exc})")

    if conflicts:
        raise RuntimeError(
            "Fork NoDb rollback requires manual recovery: " + "; ".join(conflicts)
        )


def _fork_omni_child_nodbs(new_wd: str) -> list[str]:
    """Return regular copied Omni child NoDb files without following links."""
    paths: list[str] = []
    omni_root = os.path.join(new_wd, "_pups", "omni")
    for collection in _OMNI_FIXED_LINK_ROLES:
        collection_root = os.path.join(omni_root, collection)
        if not os.path.isdir(collection_root) or os.path.islink(collection_root):
            continue
        for root, dirs, files in os.walk(collection_root, followlinks=False):
            dirs[:] = sorted(
                name
                for name in dirs
                if not os.path.islink(os.path.join(root, name))
            )
            for name in sorted(files):
                if not name.endswith(".nodb"):
                    continue
                path = os.path.join(root, name)
                entry = os.lstat(path)
                if stat.S_ISLNK(entry.st_mode):
                    continue
                if not stat.S_ISREG(entry.st_mode):
                    raise ValueError(
                        "Forked Omni child NoDb path must be a regular file or "
                        f"symlink: {path}"
                    )
                paths.append(path)
    return sorted(paths)


def _rebase_fork_nodb_text(
    text: str,
    *,
    source_wd: str,
    destination_wd: str,
    source_runid: str,
    destination_runid: str,
) -> str:
    """Rebase copied NoDb paths and legacy run-root aliases."""
    rewritten = text.replace(source_wd, destination_wd).replace(
        source_runid, destination_runid
    )
    for source_prefix, destination_prefix in (
        ("/geodata/wc1/runs/", "/wc1/runs/"),
        ("/geodata/weppcloud_runs/", "/wc1/runs/"),
    ):
        rewritten = rewritten.replace(source_prefix, destination_prefix)
    return rewritten


def _preflight_fork_nodb_rewrites(
    new_wd: str,
    root_nodbs: list[str],
    child_nodbs: list[str],
    *,
    source_wd: str,
    source_runid: str,
    destination_runid: str,
) -> tuple[ExitStack, list[_ForkNodbRewrite], set[str], int]:
    """Bind every copied NoDb to no-follow descriptors before publication."""
    plan: list[_ForkNodbRewrite] = []
    observed_batch_names: set[str] = set()
    normalized_identity_count = 0
    with ExitStack() as stack:
        root_fd = _open_fork_dir(new_wd)
        stack.callback(os.close, root_fd)
        for path in (*root_nodbs, *child_nodbs):
            parent_fd, name, original_text, identity, mode = (
                _open_fork_nodb_for_rewrite(root_fd, new_wd, path)
            )
            stack.callback(os.close, parent_fd)
            rewritten_text = _rebase_fork_nodb_text(
                original_text,
                source_wd=source_wd,
                destination_wd=new_wd,
                source_runid=source_runid,
                destination_runid=destination_runid,
            )
            normalized_batch_name = None
            if path in root_nodbs:
                rewritten_text, normalized_batch_name = (
                    _normalize_interactive_fork_nodb_identity(
                        rewritten_text,
                        path=path,
                    )
                )
                if normalized_batch_name is not None:
                    normalized_identity_count += 1
                    observed_batch_names.add(normalized_batch_name)
            plan.append(
                _ForkNodbRewrite(
                    path=path,
                    dir_fd=parent_fd,
                    name=name,
                    original_text=original_text,
                    rewritten_text=rewritten_text,
                    identity_normalized=normalized_batch_name,
                    source_identity=identity,
                    source_mode=mode,
                )
            )
        retained_stack = stack.pop_all()
    return retained_stack, plan, observed_batch_names, normalized_identity_count


def _clear_reports_cache(
    run_wd: str,
    *,
    status_channel: str,
    publish_status: Callable[[str, str], None],
) -> None:
    cache_root = os.path.join(run_wd, "wepp", "reports", "cache")
    publish_status(status_channel, "Clearing WEPP reports cache...\n")
    if os.path.isdir(cache_root):
        shutil.rmtree(cache_root)
        publish_status(status_channel, "Clearing WEPP reports cache... done.\n")
        return
    publish_status(status_channel, "No WEPP reports cache directory to clear.\n")


def _clear_export_dir(
    run_wd: str,
    *,
    status_channel: str,
    publish_status: Callable[[str, str], None],
) -> None:
    export_root = os.path.join(run_wd, "export")
    publish_status(status_channel, "Clearing export directory...\n")
    if os.path.isdir(export_root):
        shutil.rmtree(export_root)
    os.makedirs(export_root, exist_ok=True)
    publish_status(status_channel, "Clearing export directory... done.\n")


def _clear_query_engine_catalog_cache(
    run_wd: str,
    *,
    status_channel: str,
    publish_status: Callable[[str, str], None],
) -> None:
    publish_status(status_channel, "Clearing query engine catalog cache...\n")
    removed = False
    root_fd = _open_fork_dir(run_wd)
    query_fd = None
    try:
        query_fd = _open_optional_fork_dir("_query_engine", dir_fd=root_fd)
        if query_fd is not None:
            for name, expected in (("cache", "dir"), ("catalog.json", "file")):
                try:
                    entry_stat = os.stat(name, dir_fd=query_fd, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                is_expected = (
                    stat.S_ISDIR(entry_stat.st_mode)
                    if expected == "dir"
                    else stat.S_ISREG(entry_stat.st_mode)
                )
                if not is_expected:
                    raise ValueError(
                        f"Fork query-engine {name} must be a regular non-symlink {expected}"
                    )
                if expected == "dir":
                    shutil.rmtree(name, dir_fd=query_fd)
                else:
                    os.unlink(name, dir_fd=query_fd)
                removed = True
    finally:
        if query_fd is not None:
            os.close(query_fd)
        os.close(root_fd)

    if removed:
        publish_status(status_channel, "Clearing query engine catalog cache... done.\n")
        return
    publish_status(status_channel, "No query engine catalog cache artifacts to clear.\n")


def _has_regular_fork_file(run_wd: str, name: str) -> bool:
    root_fd = _open_fork_dir(run_wd)
    try:
        try:
            entry_stat = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
        except FileNotFoundError:
            return False
        if not stat.S_ISREG(entry_stat.st_mode):
            raise ValueError(f"Fork destination {name} must be a regular non-symlink file")
        return True
    finally:
        os.close(root_fd)


def _require_regular_fork_file(run_wd: str, name: str) -> None:
    if not _has_regular_fork_file(run_wd, name):
        raise FileNotFoundError(os.path.join(run_wd, name))


def _rewrite_fork_redisprep_dump(run_wd: str) -> dict[str, Any]:
    """Atomically reset copied RedisPrep metadata without following paths."""
    from wepppy.nodb._redis_prep_snapshot import read_snapshot, publish_snapshot

    root_fd = _open_fork_dir(run_wd)
    try:
        with catalog_lifecycle_guard(run_wd, blocking=False):
            payload = read_snapshot(root_fd)
            payload.pop('timestamps:run_omni_scenarios', None)
            payload.pop('timestamps:run_omni_contrasts', None)
            payload.pop('archive:job_id', None)
            for key in tuple(payload):
                if key.startswith('rq:'):
                    payload.pop(key)
            payload['attrs:loaded'] = 'true'
            publish_snapshot(root_fd, payload, target_mode=0o600)
            return payload
    finally:
        os.close(root_fd)


def _replace_fork_dir_with_empty(parent_fd: int, name: str) -> None:
    try:
        entry_stat = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        os.mkdir(name, dir_fd=parent_fd)
        return
    if not stat.S_ISDIR(entry_stat.st_mode):
        raise ValueError(f"Fork Omni reset target {name} must be a real directory")
    shutil.rmtree(name, dir_fd=parent_fd)
    os.mkdir(name, dir_fd=parent_fd)


def _reset_fork_omni_directories(run_wd: str) -> None:
    root_fd = _open_fork_dir(run_wd)
    opened: list[int] = []
    try:
        pups_fd = _open_or_create_fork_dir("_pups", dir_fd=root_fd)
        opened.append(pups_fd)
        omni_fd = _open_or_create_fork_dir("omni", dir_fd=pups_fd)
        opened.append(omni_fd)
        _replace_fork_dir_with_empty(omni_fd, "scenarios")
        _replace_fork_dir_with_empty(omni_fd, "contrasts")
        _replace_fork_dir_with_empty(root_fd, "omni")
    finally:
        for fd in reversed(opened):
            os.close(fd)
        os.close(root_fd)


def _stream_reader(stream: TextIO, output_tail: deque[str]) -> None:
    try:
        for line in iter(stream.readline, ""):
            output_tail.append(line)
    finally:
        stream.close()


def _format_elapsed(elapsed_seconds: float) -> str:
    total_seconds = max(0, int(elapsed_seconds))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def _format_output_tail(output_tail: deque[str]) -> str:
    lines = [line.strip() for line in output_tail if line.strip()]
    return "\n".join(lines)


def _run_rsync_with_bounded_output(
    *,
    cmd: list[str],
    run_left: str,
    status_channel: str,
    publish_status: Callable[[str, str], None],
    env: dict[str, str],
) -> None:
    with fork_stall.writer_guards(run_left, cmd[-1]) as guard_fds:
        p = Popen(
            cmd,
            stdout=PIPE,
            stderr=PIPE,
            cwd=run_left,
            text=True,
            bufsize=1,
            env=env,
            pass_fds=guard_fds,
        )
        with fork_stall.copy_phase(p.pid, guard_fds[0] if guard_fds else None):
            _wait_for_rsync(p, status_channel, publish_status)
    if fork_stall.copy_stop_requested():
        # Re-acquire on a distinct open description inside the owning lifecycle
        # guard. Success proves the inherited writer fds closed, including orphans.
        with fork_stall.writer_guards(run_left, cmd[-1]) as drained:
            if not drained:
                raise RuntimeError("Cannot verify stopped fork writer exit")
            raise StoppedForkCopy("Fork copy stopped after sustained NFS writeback inactivity")


def _wait_for_rsync(
    p: Popen[str], status_channel: str, publish_status: Callable[[str, str], None]
) -> None:
    assert p.stdout is not None
    assert p.stderr is not None
    stdout_tail: deque[str] = deque(maxlen=FORK_RSYNC_TAIL_LINES)
    stderr_tail: deque[str] = deque(maxlen=FORK_RSYNC_TAIL_LINES)
    stdout_thread = threading.Thread(target=_stream_reader, args=(p.stdout, stdout_tail))
    stderr_thread = threading.Thread(target=_stream_reader, args=(p.stderr, stderr_tail))
    stdout_thread.start()
    stderr_thread.start()

    started_at = time.monotonic()
    next_heartbeat_at = started_at + FORK_RSYNC_HEARTBEAT_SECONDS

    while p.poll() is None:
        now = time.monotonic()
        if now >= next_heartbeat_at:
            elapsed = _format_elapsed(now - started_at)
            publish_status(
                status_channel,
                f"{FORK_RSYNC_HEARTBEAT_PREFIX}Copy process running - elapsed {elapsed}",
            )
            next_heartbeat_at = now + FORK_RSYNC_HEARTBEAT_SECONDS
        time.sleep(0.1)

    p.wait()
    stdout_thread.join()
    stderr_thread.join()

    stdout_summary = _format_output_tail(stdout_tail)
    stderr_summary = _format_output_tail(stderr_tail)

    if fork_stall.copy_stop_requested():
        return

    if p.returncode != 0:
        error_msg = (
            f"ERROR: rsync failed with return code {p.returncode}:\n"
            f"stdout tail:\n---\n{stdout_summary or '<no stdout captured>'}\n---\n"
            f"stderr tail:\n---\n{stderr_summary or '<no stderr captured>'}\n---"
        )
        publish_status(status_channel, error_msg)
        raise RuntimeError(error_msg)

    if stdout_summary:
        publish_status(status_channel, f"rsync summary:\n{stdout_summary}")
    if stderr_summary:
        publish_status(status_channel, f"rsync stderr summary:\n{stderr_summary}")


def prepare_fork_run(
    runid: str,
    new_runid: str,
    *,
    undisturbify: bool,
    skip_wepp_runs_output: bool = False,
    skip_omni_scenarios_contrasts: bool = False,
    status_channel: str,
    publish_status: Callable[[str, str], None],
    get_wd: Callable[[str], str],
    get_primary_wd: Callable[[str], str],
    wait_for_paths: Callable[..., Any],
    ron_cls: Any,
    disturbed_cls: Any,
    landuse_cls: Any,
    soils_cls: Any,
    initialize_ttl: Callable[[str], None] | None,
    format_ttl_failure: Callable[[Exception], str] | None = None,
    mutate_root_fn: Callable[..., Any] | None = None,
    clear_nodb_cache_fn: Callable[..., Any] | None = None,
    build_rsync_cmd: Callable[[str, bool, bool, bool], list[str]] = (
        lambda run_right, undisturbify, skip_wepp_runs_output, skip_omni: _build_fork_rsync_cmd(
            run_right,
            undisturbify=undisturbify,
            skip_wepp_runs_output=skip_wepp_runs_output,
            skip_omni_scenarios_contrasts=skip_omni,
        )
    ),
    clean_env_for_system_tools: Callable[[], dict[str, str]] = _clean_env_for_system_tools,
    retention_actor: RetentionActor | None = None,
) -> str:
    if mutate_root_fn is None:
        from wepppy.runtime_paths.mutations import mutate_root as mutate_root_fn
    if clear_nodb_cache_fn is None:
        from wepppy.nodb.base import clear_nodb_file_cache as clear_nodb_cache_fn

    # 1. Verify rsync exists
    rsync_path = shutil.which("rsync")
    publish_status(status_channel, "Checking for rsync...")
    if not rsync_path:
        error_msg = "ERROR: 'rsync' command not found in PATH for rqworker user."
        publish_status(status_channel, error_msg)
        raise FileNotFoundError(error_msg)
    publish_status(status_channel, f"Found rsync at: {rsync_path}")

    wd = get_wd(runid)
    new_wd = get_primary_wd(new_runid)

    run_left = wd if wd.endswith("/") else f"{wd}/"
    run_right = new_wd if new_wd.endswith("/") else f"{new_wd}/"

    # 2. Verify destination directory can be created
    right_parent = os.path.dirname(run_right.rstrip("/"))
    publish_status(status_channel, f"Destination parent directory: {right_parent}")
    if not os.path.exists(right_parent):
        publish_status(status_channel, "Parent does not exist. Creating...")
        os.makedirs(right_parent)
    else:
        publish_status(status_channel, "Parent already exists.")

    if not os.path.exists(right_parent):
        error_msg = f"FATAL: Failed to create parent directory: {right_parent}"
        publish_status(status_channel, error_msg)
        raise FileNotFoundError(error_msg)

    skip_wepp_copy = undisturbify or skip_wepp_runs_output
    cmd = build_rsync_cmd(
        run_right,
        undisturbify,
        skip_wepp_runs_output,
        skip_omni_scenarios_contrasts,
    )

    _cmd = " ".join(cmd)
    publish_status(status_channel, f"Running cmd: {_cmd}")
    publish_status(status_channel, f"In directory: {run_left}")

    env = clean_env_for_system_tools()
    publish_status(status_channel, "Copying project files...")
    with retained_tree_operation(
        target=Path(new_wd),
        source=Path(wd),
        project_keys=(f"run:{runid}", f"run:{new_runid}"),
        actor=retention_actor,
        operation="fork_copy",
    ) as retention:
        retention.checkpoint()
        _run_rsync_with_bounded_output(
            cmd=cmd,
            run_left=run_left,
            status_channel=status_channel,
            publish_status=publish_status,
            env=env,
        )
        retention.checkpoint()
    publish_status(status_channel, "Copying project files... done.")

    invalidate_catalog_incarnation(new_wd)

    _write_fork_redisprep_namespace(new_wd, new_runid)

    normalize_started_at = time.monotonic()
    normalized_omni_links = _normalize_fork_omni_links(
        new_wd,
        skip_wepp_runs_output=skip_wepp_copy,
    )
    normalize_elapsed = time.monotonic() - normalize_started_at
    publish_status(
        status_channel,
        f"Normalized {normalized_omni_links} Omni shared-input links in {normalize_elapsed:.3f}s.",
    )

    if skip_wepp_copy:
        _ensure_wepp_run_and_output_dirs(new_wd)
        publish_status(
            status_channel,
            "Ensured empty directories exist: wepp/runs and wepp/output.\n",
        )

    publish_status(status_channel, "rsync successful. Setting wd in .nodbs...\n")

    root_nodbs = sorted(glob(os.path.join(new_wd, "*.nodb")))
    child_nodbs = _fork_omni_child_nodbs(new_wd)
    for fn in (*root_nodbs, *child_nodbs):
        publish_status(status_channel, f"  {fn}")

    rewrite_stack, rewrite_plan, observed_batch_names, normalized_identity_count = (
        _preflight_fork_nodb_rewrites(
            new_wd,
            root_nodbs,
            child_nodbs,
            source_wd=wd,
            source_runid=runid,
            destination_runid=new_runid,
        )
    )
    source_batch_name = _batch_name_from_runid(runid, context="fork source")
    if source_batch_name is not None:
        observed_batch_names.add(source_batch_name)
    try:
        metadata_plan = _copied_batch_run_metadata_plan(new_wd, runid)
        if metadata_plan is not None:
            observed_batch_names.add(metadata_plan[2])
        if len(observed_batch_names) > 1:
            raise ValueError(
                "Conflicting batch names across fork source state: "
                f"{sorted(observed_batch_names)!r}"
            )
        written: list[_ForkNodbRewrite] = []
        try:
            for rewrite in rewrite_plan:
                if _read_bound_fork_nodb(
                    rewrite,
                    expected_identity=rewrite.source_identity,
                ) != rewrite.original_text:
                    raise RuntimeError(
                        f"Forked NoDb changed after preflight: {rewrite.path}"
                    )
                try:
                    rewrite.published_identity = _atomic_write_bound_fork_nodb(
                        rewrite,
                        rewrite.rewritten_text,
                        expected_identity=rewrite.source_identity,
                    )
                except (OSError, RuntimeError):
                    if rewrite.published_identity is not None:
                        written.append(rewrite)
                    raise
                written.append(rewrite)

            if metadata_plan is not None:
                metadata_path, original_metadata, _metadata_batch_name = metadata_plan
                with open(metadata_path, encoding="utf-8") as stream:
                    if stream.read() != original_metadata:
                        raise RuntimeError(
                            "Copied run metadata changed after preflight: "
                            f"{metadata_path}"
                        )
                os.unlink(metadata_path)
        except (OSError, RuntimeError) as exc:
            try:
                _rollback_fork_nodb_rewrites(written)
            except RuntimeError as rollback_exc:
                raise RuntimeError(f"{exc}; {rollback_exc}") from rollback_exc
            raise
    finally:
        rewrite_stack.close()

    publish_status(status_channel, "Setting wd in .nodbs... done.\n")
    publish_status(
        status_channel,
        f"Normalized grouped-run identity in {normalized_identity_count} root .nodb files.\n",
    )
    publish_status(
        status_channel,
        f"Rebased paths in {len(child_nodbs)} Omni child .nodb files.\n",
    )

    if metadata_plan is not None:
        publish_status(status_channel, "Removed copied batch run_metadata.json.\n")

    publish_status(status_channel, "Cleanup locks, READONLY, PUBLIC...\n")

    for lock_file in glob(os.path.join(new_wd, "*.lock")):
        os.remove(lock_file)

    for special_file in ["READONLY", "PUBLIC"]:
        fn = os.path.join(new_wd, special_file)
        if os.path.exists(fn):
            os.remove(fn)

    from wepppy.weppcloud.run_catalog import notify_path_commit
    notify_path_commit(new_wd, "readonly")

    publish_status(status_channel, "Cleanup locks, READONLY, PUBLIC... done.\n")

    if skip_omni_scenarios_contrasts:
        _has_regular_fork_file(new_wd, "omni.nodb")
        _require_regular_fork_file(new_wd, "redisprep.dump")

    if initialize_ttl is not None:
        try:
            initialize_ttl(new_wd)
        except Exception as exc:
            # Boundary catch: preserve contract behavior while logging unexpected failures.
            __import__("logging").getLogger(__name__).exception("Boundary exception at wepppy/rq/project_rq_fork.py:217", extra={"runid": locals().get("runid"), "config": locals().get("config"), "job_id": locals().get("job_id")})
            if format_ttl_failure is not None:
                message = format_ttl_failure(exc)
            else:
                message = safe_text(f"STATUS TTL initialization failed ({exc})", source_profile=current_profile(WORKER))
            publish_status(
                status_channel,
                message,
            )

    if undisturbify:
        publish_status(status_channel, "Waiting for forked .nodb files to settle...\n")
        required_nodbs = [
            os.path.join(new_wd, "ron.nodb"),
            os.path.join(new_wd, "wepp.nodb"),
            os.path.join(new_wd, "landuse.nodb"),
            os.path.join(new_wd, "soils.nodb"),
            os.path.join(new_wd, "disturbed.nodb"),
        ]
        wait_for_paths(required_nodbs, timeout_s=60.0)
        publish_status(status_channel, "Forked .nodb files ready.\n")
        _clear_reports_cache(
            new_wd,
            status_channel=status_channel,
            publish_status=publish_status,
        )
        _clear_export_dir(
            new_wd,
            status_channel=status_channel,
            publish_status=publish_status,
        )
        if not skip_omni_scenarios_contrasts:
            _clear_query_engine_catalog_cache(
                new_wd,
                status_channel=status_channel,
                publish_status=publish_status,
            )

        publish_status(status_channel, "Undisturbifying Project...\n")
        clear_nodb_cache_fn(new_runid, pup_relpath="ron.nodb")
        ron = ron_cls.getInstance(new_wd)
        ron.scenario = "Undisturbed"

        publish_status(status_channel, "Removing SBS...\n")
        clear_nodb_cache_fn(new_runid, pup_relpath="disturbed.nodb")
        disturbed = disturbed_cls.getInstance(new_wd)
        disturbed.remove_sbs()
        publish_status(status_channel, "Removing SBS... done.\n")

        publish_status(status_channel, "Rebuilding Landuse...\n")
        clear_nodb_cache_fn(new_runid, pup_relpath="landuse.nodb")
        landuse = landuse_cls.getInstance(new_wd)
        mutate_root_fn(
            new_wd,
            "landuse",
            lambda: landuse.build(),
            purpose="fork-undisturbify-build-landuse",
        )
        publish_status(status_channel, "Rebuilding Landuse... done.\n")

        publish_status(status_channel, "Rebuilding Soils...\n")
        clear_nodb_cache_fn(new_runid, pup_relpath="soils.nodb")
        soils = soils_cls.getInstance(new_wd)
        mutate_root_fn(
            new_wd,
            "soils",
            lambda: soils.build(),
            purpose="fork-undisturbify-build-soils",
        )
        publish_status(status_channel, "Rebuilding Soils... done.\n")

    notify_path_commit(new_wd, "lifecycle")
    return new_wd
