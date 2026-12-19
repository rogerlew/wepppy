"""Progressive, access-scoped directory counts for the Browse HTML tree."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from starlette.responses import StreamingResponse

from .auth import is_root_only_path
from .listing import _url_segment
from .security import (
    PATH_SECURITY_FORBIDDEN_RECORDER,
    is_hidden_path,
    validate_raw_subpath,
    validate_resolved_target,
)
from .sensitive_vectors import is_sensitive_vector_path

_logger = logging.getLogger(__name__)
_LIMIT = 3
# A cancelled await cannot stop a running filesystem call. Bound the actual
# threads across requests and leave the default pool free for navigation.
_pool = ThreadPoolExecutor(max_workers=_LIMIT, thread_name_prefix="browse-count")


def _count_child(wd, directory, name, runid, is_root, sensitive_access):
    path = os.path.join(directory, name)
    relative = os.path.relpath(path, wd)
    started = monotonic()

    def allowed(rel):
        violation = validate_raw_subpath(rel)
        if violation and not (is_root and violation == PATH_SECURITY_FORBIDDEN_RECORDER and not is_hidden_path(rel)):
            return False
        if not is_root and is_root_only_path(rel):
            return False
        return not is_sensitive_vector_path(rel) or sensitive_access()

    def allowed_target(target):
        violation = validate_resolved_target(wd, target)
        if violation and not (is_root and violation == PATH_SECURITY_FORBIDDEN_RECORDER):
            return False
        return allowed(os.path.relpath(os.path.realpath(target), wd))

    if not allowed(relative):
        return None
    try:
        # Entries can change after page selection. Never follow a replacement
        # symlink, and check the opened directory before reading its contents.
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            opened = os.readlink(f"/proc/self/fd/{fd}")
            if not allowed_target(opened):
                return None
            # A permitted parent alias can still lead to a protected subtree.
            resolved = os.path.relpath(opened, os.path.realpath(wd))
            total = 0
            with os.scandir(fd) as entries:
                for entry in entries:
                    if not allowed(os.path.join(relative, entry.name)):
                        continue
                    if resolved != relative and not allowed(os.path.join(resolved, entry.name)):
                        continue
                    if entry.is_symlink() and not allowed_target(os.path.join(opened, entry.name)):
                        continue
                    total += 1
            return total
        finally:
            os.close(fd)
    except OSError as exc:
        _logger.info("Browse count unavailable run=%r directory=%r errno=%s", runid, relative, exc.errno)
        return None
    finally:
        elapsed = monotonic() - started
        if elapsed > 5:
            _logger.warning("Slow Browse run=%r directory=%r phase=count elapsed=%.3fs", runid, relative, elapsed)


async def _records(names, count, *, disconnected=None):
    """Keep at most one window submitted and cancel queued work on disconnect."""
    loop = asyncio.get_running_loop()
    pending = {}
    remaining = iter(names)
    try:
        while True:
            # ASGI 2.4 streams can outlive the browser even after send()
            # succeeds. Check the receive side before refilling the window.
            if disconnected is not None and await disconnected():
                break
            while len(pending) < _LIMIT:
                name = next(remaining, None)
                if name is None:
                    break
                pending[loop.run_in_executor(_pool, count, name)] = name
            if not pending:
                break
            done, _ = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                name = pending.pop(task)
                total = task.result()
                if total is not None:
                    yield json.dumps({"name": _url_segment(name), "count": total}) + "\n"
    finally:
        for future in pending:
            future.cancel()


def count_response(*, wd, directory, entries, runid, request):
    def count(name):
        return _count_child(wd, directory, name, runid, request.is_root, request.sensitive_access)

    names = (row[0] for row in entries if row[1] and not row[4])
    return StreamingResponse(
        _records(names, count, disconnected=request.is_disconnected),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )
