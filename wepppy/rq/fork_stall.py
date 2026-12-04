"""Execution-local observation of the three processes in a local fork rsync."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import logging
import mmap
import multiprocessing
import os
from pathlib import Path
import select
import signal
import struct
import time

# The forked workhorse publishes its Popen PID and inherited guard identity.
# This anonymous mapping never crosses a worker replacement or job boundary.
_PHASE = struct.Struct("=qqQQ")
_active: ForkStallMonitor | None = None


@dataclass(frozen=True)
class CopySample:
    receiver_pid: int
    counters: tuple[int, ...]
    wait: str


def _fd_identity(path: Path) -> tuple[int, int]:
    fields = dict(line.split(":", 1) for line in path.read_text().splitlines())
    return int(fields["mnt_id"]), int(fields["ino"])


def _sample_family(horse_pid: int, root_pid: int, writer_fd: int,
                   fence_identity: tuple[int, int]) -> CopySample | None:
    """Read procfs only. An unfamiliar topology or an inaccessible counter is unknown."""
    parent = horse_pid
    pid = root_pid
    activity: list[int] = []
    try:
        for level in range(3):
            process = Path("/proc") / str(pid)
            name, _, fields = (process / "stat").read_text().rpartition(") ")
            stat = fields.split()
            if name != f"{pid} (rsync" or int(stat[1]) != parent or int(stat[2]) != horse_pid:
                return None
            children = (process / f"task/{pid}/children").read_text().split()
            io = dict(line.split(": ", 1) for line in (process / "io").read_text().splitlines())
            # Identity, faults and CPU cover scanning; I/O measures actual copy activity.
            activity.extend((pid, int(stat[19]), int(stat[7]), int(stat[9]), int(stat[11]), int(stat[12])))
            activity.extend(int(io[key]) for key in ("rchar", "wchar", "syscr", "syscw", "read_bytes", "write_bytes"))
            if writer_fd >= 0 and _fd_identity(process / f"fdinfo/{writer_fd}") != fence_identity:
                return None
            if level == 2:
                if children:
                    return None
                wait = (process / "wchan").read_text().strip() if stat[0] == "D" else ""
                if stat[0] == "D" and wait in {"", "0", "-"}:
                    return None
                return CopySample(pid, tuple(activity), wait)
            if len(children) != 1:
                return None
            parent, pid = pid, int(children[0])
    except (OSError, KeyError, ValueError, IndexError):
        # /proc races with process exit and may restrict same-UID observation.
        return None
    return None


def monitor_policy() -> tuple[str, int]:
    mode = os.environ.get("WEPP_FORK_STALL_MODE", "observe")
    if mode not in {"off", "observe", "enforce"}:
        raise ValueError("WEPP_FORK_STALL_MODE must be off, observe or enforce")
    if mode == "off":
        return mode, 0
    value = os.environ.get("WEPP_FORK_STALL_SECONDS")
    if mode == "enforce" and not value:
        raise ValueError("Fork stall enforcement requires WEPP_FORK_STALL_SECONDS")
    seconds = int(value) if value is not None else 600
    if seconds < 60:
        raise ValueError("WEPP_FORK_STALL_SECONDS must be at least 60")
    return mode, seconds


class ForkStallMonitor:
    """One monitor per fork execution. check() runs in the RQ supervisor."""

    def __init__(self, policy: tuple[str, int] | None = None) -> None:
        global _active
        self.mode, self.seconds = monitor_policy() if policy is None else policy
        self._phase = mmap.mmap(-1, _PHASE.size + 1)
        self._lock = multiprocessing.get_context("fork").Lock()
        self._locked = False
        self._last: CopySample | None = None
        self._since = self._last_at = 0.0
        self._count = 0
        self._previous_activity: tuple[int, ...] | None = None
        self._last_progress_at: float | None = None
        self._reported = False
        self._horse_pid = 0
        self._pidfd: int | None = None
        _active = self

    def _reset(self) -> None:
        if self._pidfd is not None:
            os.close(self._pidfd)
            self._pidfd = None
        self._last = None
        self._reported = False
        self._count = 0

    def check(self, horse_pid: int) -> str | None:
        if self.mode == "off" or not self._lock.acquire(False):
            self._reset()
            return None
        self._locked = True
        keep_lock = False
        try:
            root, guard, mount, inode = _PHASE.unpack_from(self._phase)
            sample = _sample_family(horse_pid, root, guard, (mount, inode)) if root else None
            now = time.monotonic()
            if sample is None:
                self._previous_activity = None
                self._last_progress_at = None
            else:
                if self._previous_activity is not None and self._previous_activity != sample.counters:
                    self._last_progress_at = now
                self._previous_activity = sample.counters
            if root:
                logging.getLogger(__name__).debug(
                    "Fork copy sampled observable=%s in_commit_wait=%s seconds_since_progress=%s",
                    sample is not None, sample is not None and sample.wait == "wait_on_commit",
                    int(now - self._last_progress_at) if self._last_progress_at is not None else None,
                )
            if sample is None or sample.wait != "wait_on_commit":
                self._reset()
                return None
            if sample != self._last or now - self._last_at > self.seconds * 0.75:
                self._reset()
                try:
                    self._pidfd = os.pidfd_open(sample.receiver_pid)
                except (OSError, OverflowError):
                    return None
                self._since = now
                self._last = sample
            self._last_at = now
            self._count += 1
            if self._count < 3 or now - self._since < self.seconds or self._reported:
                return None
            if select.select([self._pidfd], [], [], 0)[0]:
                self._reset()
                return None
            if self.mode == "enforce" and guard >= 0:
                # Serialize the signal with the workhorse leaving the rsync phase.
                self._horse_pid = horse_pid
                keep_lock = True
                return "stop"
            self._reported = True
            return "observed"
        finally:
            if not keep_lock:
                self.release_decision()

    def evidence(self) -> dict[str, int | str]:
        return {"phase": "rsync_copy", "samples": self._count,
                "stationary_seconds": int(self._last_at - self._since)}

    def stop_receiver(self) -> bool:
        """Signal only the pinned receiver; let the task unwind its retention leases."""
        if not self._locked or self._pidfd is None:
            return False
        root, guard, mount, inode = _PHASE.unpack_from(self._phase)
        if _sample_family(self._horse_pid, root, guard, (mount, inode)) != self._last:
            self._reset()
            return False
        self._phase[_PHASE.size] = 1
        try:
            signal.pidfd_send_signal(self._pidfd, signal.SIGKILL)
        except ProcessLookupError:
            self._phase[_PHASE.size] = 0
            self._reset()
            return False
        except OSError:
            self._phase[_PHASE.size] = 0
            raise
        self._reported = True
        return True

    def release_decision(self) -> None:
        if self._locked:
            self._locked = False
            self._lock.release()

    def close(self) -> None:
        global _active
        self.release_decision()
        self._reset()
        self._phase.close()
        if _active is self:
            _active = None


def copy_stop_requested() -> bool:
    return _active is not None and bool(_active._phase[_PHASE.size])


@contextmanager
def writer_guards(source: str, destination: str) -> Iterator[tuple[int, ...]]:
    """Return fds for both catalog owners while the rsync family may survive."""
    monitor = _active
    if monitor is None or monitor.mode != "enforce":
        yield ()
        return
    from wepppy.query_engine.catalog_refresh import catalog_guard_identity, fork_copy_writer_guard

    with ExitStack() as guards:
        paths = [destination]
        if catalog_guard_identity(source) != catalog_guard_identity(destination):
            paths.append(source)
        fds = []
        for path in paths:
            fd = guards.enter_context(fork_copy_writer_guard(path))
            if fd is None:
                guards.close()
                yield ()
                return
            fds.append(fd)
        yield tuple(fds)


@contextmanager
def copy_phase(pid: int, fd: int | None) -> Iterator[None]:
    monitor = _active
    if monitor is None or monitor.mode == "off":
        yield
        return
    try:
        identity = (0, 0) if fd is None else _fd_identity(Path(f"/proc/self/fdinfo/{fd}"))
    except (OSError, KeyError, ValueError):
        # Keep waiting for the launched process if procfs cannot attest its fd.
        fd, identity = None, (0, 0)
    with monitor._lock:
        monitor._phase[:_PHASE.size] = _PHASE.pack(pid, -1 if fd is None else fd, *identity)
    try:
        yield
    finally:
        with monitor._lock:
            monitor._phase[:_PHASE.size] = bytes(_PHASE.size)
