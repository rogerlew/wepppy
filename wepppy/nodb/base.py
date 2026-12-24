# Copyright (c) 2016-2025, University of Idaho
# All rights reserved.
#
# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

"""NoDb base implementation and distributed locking infrastructure.

This module provides the foundational NoDbBase class and distributed locking
mechanisms for WEPPpy's "NoDb" architecture. Instead of a traditional database,
run state is serialized to JSON files on disk and cached in Redis with a 72-hour
TTL.

Core Philosophy:
    - State persisted as human-readable JSON files
    - Fast access via Redis cache (DB 13)
    - Distributed locks via Redis (DB 0) for concurrent safety
    - Singleton pattern per working directory
    - Automatic telemetry pipeline integration

Key Components:
    NoDbBase: Base class for all NoDb controllers
    TriggerEvents: Event registration system
    LogLevel: Log level configuration
    
Redis Integration:
    - DB 0: Distributed locks and run metadata
    - DB 2: Status message pub/sub streaming
    - DB 13: NoDb JSON cache (72-hour TTL)
    - DB 15: Log level configuration

Locking Mechanism:
    - Atomic lock acquisition via Redis SET NX EX
    - Lock ownership tokens (UUID)
    - Configurable TTL (default 300s)
    - Automatic lock release on context exit
    - Lock ownership tracking (hostname:pid)

Serialization:
    - jsonpickle for Python object serialization
    - Legacy module path redirects for backward compatibility
    - Automatic `__all__` discovery for clean imports

Example:
    >>> from wepppy.nodb.base import NoDbBase
    >>> 
    >>> class MyController(NoDbBase):
    ...     def __init__(self, wd):
    ...         super().__init__(wd)
    ...         self.data = {}
    ... 
    >>> controller = MyController.getInstance('/wc1/runs/my-run')
    >>> with controller.locked():
    ...     controller.data['key'] = 'value'
    ...     controller.dump_and_unlock()

See Also:
    - wepppy.nodb.redis_prep: RedisPrep for working directory setup
    - wepppy.nodb.status_messenger: StatusMessengerHandler for logging
    - wepppy.nodb.core: Core NoDb controllers (Climate, Wepp, etc.)
    - wepppy.nodb.mods: Optional NoDb extensions

Note:
    All NoDb controllers inherit from NoDbBase and must:
    - Use getInstance() instead of direct __init__
    - Acquire locks before mutations via with self.locked()
    - Call dump_and_unlock() after state changes
    - Update module __all__ exports

Warning:
    Never call __init__ directly - always use getInstance()
    Never mutate state without acquiring lock first
    Always call dump_and_unlock() before context exit
"""

from __future__ import annotations

from wepppy.observability.safe_logging import SafeFormatter, current_profile, install as install_safe_logging
from wepppy.observability.secret_profiles import WORKER

import functools
import hashlib
import importlib
import inspect
import multiprocessing as mp
import socket
import re
import stat
import sys
import tempfile
import uuid
import threading
from concurrent.futures import ProcessPoolExecutor
from os.path import join as _join
from os.path import split as _split
from os.path import exists as _exists

import os

__all__ = [
    'NoDbAlreadyLockedError',
    'NoDbStaleWriteError',
    'NoDbRunReplacingError',
    'run_replacement_guard',
    'redis_nodb_cache_client',
    'redis_status_client',
    'redis_log_level_client',
    'REDIS_HOST',
    'REDIS_PORT',
    'REDIS_NODB_CACHE_DB',
    'REDIS_STATUS_DB',
    'REDIS_LOCK_DB',
    'REDIS_NODB_EXPIRY',
    'REDIS_LOG_LEVEL_DB',
    'LogLevel',
    'try_redis_get_log_level',
    'try_redis_set_log_level',
    'createProcessPoolExecutor',
    'get_config_dir',
    'get_default_config_path',
    'resolve_defaults_path',
    'CaseSensitiveRawConfigParser',
    'get_configs',
    'get_legacy_configs',
    'nodb_setter',
    'nodb_timed',
    'TriggerEvents',
    'NoDbBase',
    'iter_nodb_mods_subclasses',
    'clear_locks',
    'lock_statuses',
    'clear_nodb_file_cache',
]

import ast
from time import time, time_ns
from enum import Enum, IntEnum
from glob import glob
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, ClassVar, Concatenate, Generator, Iterator, Optional, ParamSpec, TypeVar, cast
from weakref import WeakKeyDictionary
from collections import defaultdict

import json

# nonstandard
import jsonpickle

from wepppy.nodb import _read_retry

from configparser import (
    RawConfigParser,
    NoOptionError,
    NoSectionError
)

import logging
import queue
from logging.handlers import QueueHandler, QueueListener
import atexit
from logging import StreamHandler
from wepppy.observability.run_logging import RunFileHandler
from wepppy.nodb.status_messenger import StatusMessengerHandler
from wepppy.nodb.project_config_reader import (
    ProjectConfigStatus,
    load_project_config,
    log_project_config_warning,
    project_config_reader_enabled,
)


class NoDbAlreadyLockedError(Exception):
    """Raised when attempting to lock a NoDb instance that is already locked."""
    pass


class NoDbStaleWriteError(RuntimeError):
    """Raised when dump() would overwrite a newer on-disk NoDb payload."""
    pass


class NoDbRunReplacingError(NoDbAlreadyLockedError):
    """Raised when a destructive run replacement fences new mutations."""


def _run_replacement_lock_key(runid: str) -> str:
    digest = hashlib.sha256(f"run\0{runid}".encode("utf-8")).hexdigest()
    return f"nodb:run-replacement:{digest}"


@contextmanager
def run_replacement_guard(runid: str) -> Generator[Any, None, None]:
    """Fence new NoDb mutations while a partial run is replaced."""
    lock_client = _ensure_redis_lock_client()
    replacement_lock = lock_client.lock(
        _run_replacement_lock_key(runid),
        timeout=120,
        blocking_timeout=10,
        thread_local=False,
    )
    if not replacement_lock.acquire(blocking=True, blocking_timeout=10):
        raise NoDbRunReplacingError("Run replacement is already in progress.")
    stop_renewal = threading.Event()
    lost = threading.Event()

    class ReplacementLease:
        def checkpoint(self) -> None:
            if lost.is_set():
                raise NoDbRunReplacingError("Run replacement lock expired.")
            try:
                renewed = replacement_lock.extend(120, replace_ttl=True)
            except (redis.exceptions.LockError, redis.exceptions.RedisError) as exc:
                lost.set()
                raise NoDbRunReplacingError("Run replacement lock expired.") from exc
            if not renewed:
                lost.set()
                raise NoDbRunReplacingError("Run replacement lock expired.")

    def renew() -> None:
        while not stop_renewal.wait(30):
            try:
                if not replacement_lock.extend(120, replace_ttl=True):
                    lost.set()
                    return
            except (redis.exceptions.LockError, redis.exceptions.RedisError):
                lost.set()
                return

    renewer = threading.Thread(
        target=renew,
        name=f"run-replacement-{runid}",
        daemon=True,
    )
    renewer.start()
    try:
        yield ReplacementLease()
    finally:
        stop_renewal.set()
        renewer.join(timeout=1)
        try:
            replacement_lock.release()
        except (redis.exceptions.LockError, redis.exceptions.RedisError):
            # Redis locks use owner-token compare-and-delete on release.
            pass

from wepppy.all_your_base import isfloat, isint, isbool
from .redis_prep import RedisPrep
# Configure redis
import redis
from wepppy.config.redis_settings import (
    RedisDB,
    redis_connection_kwargs,
    redis_host,
    redis_port,
)
from .version import CURRENT_VERSION, ensure_version, write_version


def _discover_legacy_module_redirects() -> dict[str, str]:
    """Build lookup of legacy module stems to their relocated modules."""
    base_dir = Path(__file__).resolve().parent
    redirects: dict[str, str] = {}

    def register(stem: str, module_path: str) -> None:
        if stem in ('', '__init__'):
            return
        redirects.setdefault(stem, module_path)

    # Prefer package-level modules when available.
    for init_path in base_dir.rglob('__init__.py'):
        rel = init_path.relative_to(base_dir)
        parts = rel.with_suffix('').parts[:-1]
        if not parts:
            continue
        module_path = 'wepppy.nodb.' + '.'.join(parts)
        register(init_path.parent.name, module_path)

    for py_path in base_dir.rglob('*.py'):
        if py_path.name == '__init__.py':
            continue
        rel = py_path.relative_to(base_dir)
        module_path = 'wepppy.nodb.' + '.'.join(rel.with_suffix('').parts)
        register(py_path.stem, module_path)

    return redirects


_LEGACY_MODULE_REDIRECTS = _discover_legacy_module_redirects()

redis_nodb_cache_client = None
redis_status_client = None
redis_log_level_client = None
redis_nodb_cache_pool = None
redis_status_pool = None
redis_lock_pool = None
redis_log_level_pool = None
REDIS_HOST = redis_host()
REDIS_PORT = redis_port()
REDIS_NODB_CACHE_DB = int(RedisDB.NODB_CACHE)
REDIS_STATUS_DB = int(RedisDB.STATUS)
REDIS_LOCK_DB = int(RedisDB.LOCK)
REDIS_NODB_EXPIRY = 72 * 3600  # 72 hours
REDIS_LOG_LEVEL_DB = int(RedisDB.LOG_LEVEL)
# See docs/work-packages/20260424_rq_worker_nodb_cache_hardening/package.md
# section "## Redis NoDb Cache Connection Configuration Strategy".
NODB_CACHE_POOL_EXTRA_KWARGS = {
    "max_connections": 50,
    "socket_timeout": 5,
    "socket_connect_timeout": 5,
    "socket_keepalive": True,
    "health_check_interval": 30,
    "retry_on_timeout": True,
}
_CACHE_SIGNATURE_MTIME_EPSILON_SECONDS = 1e-6


def _default_lock_ttl() -> int:
    """Return the configured lock TTL in seconds, falling back to six hours."""

    try:
        return int(os.getenv('WEPPPY_LOCK_TTL_SECONDS', 6 * 3600))
    except (TypeError, ValueError):
        return 6 * 3600


LOCK_KEY_PREFIX = 'nodb-lock'
LOCK_DEFAULT_TTL = max(1, _default_lock_ttl())
_ACTIVE_LOCK_TOKENS: WeakKeyDictionary['NoDbBase', str] = WeakKeyDictionary()
_LOCK_OWNER_THREADS: WeakKeyDictionary['NoDbBase', int] = WeakKeyDictionary()
_MUTATION_SCOPES: WeakKeyDictionary['NoDbBase', tuple[str, int, dict[str, Any]]] = WeakKeyDictionary()
_LOCK_IDENTITIES: WeakKeyDictionary['NoDbBase', dict[str, Any]] = WeakKeyDictionary()
_FAILED_IDENTITIES: WeakKeyDictionary['NoDbBase', dict[str, Any]] = WeakKeyDictionary()
_RECOVERING_THREADS: WeakKeyDictionary['NoDbBase', int] = WeakKeyDictionary()
_RECOVERY_ACCESS = threading.local()
_LOGGING_STATE = (
    'runid_logger', 'logger', '_queue_handler', '_log_queue', '_queue_listener',
    '_redis_handler', '_run_file_handler', '_console_handler',
)
_FAILED_STATE_ACCESS = frozenset((
    '__dict__', '__class__', 'recover_mutation_state', '_abort_mutation',
    '_safe_stop_queue_listener', 'islocked', 'unlock',
)) | frozenset(_LOGGING_STATE)


@contextmanager
def _failed_state_access(instance):
    previous = getattr(_RECOVERY_ACCESS, 'instances', ())
    _RECOVERY_ACCESS.instances = (*previous, id(instance))
    try:
        yield
    finally:
        _RECOVERY_ACCESS.instances = previous



def _normalize_lock_relpath(relpath: str) -> str:
    """Normalize lock-relative paths to forward-slash separators."""

    return relpath.replace('\\', '/')


def _lock_key_for(runid: str, relpath: str) -> str:
    """Return the Redis key for a distributed lock."""

    norm_rel = _normalize_lock_relpath(relpath)
    return f'{LOCK_KEY_PREFIX}:{runid}:{norm_rel}'


def _lock_owner_id() -> str:
    """Return a string identifier for the current process (host:pid)."""

    return f'{socket.gethostname()}:{os.getpid()}'


def _serialize_lock_payload(token: str, ttl: int) -> str:
    """Serialize lock metadata so it can be stored alongside the token."""

    now = int(time())
    payload = {
        'token': token,
        'owner': _lock_owner_id(),
        'acquired_at': now,
        'expires_at': now + ttl,
        'ttl': ttl,
    }
    return json.dumps(payload, separators=(',', ':'))


def _parse_lock_payload(raw: str) -> dict[str, Any]:
    """Deserialize a payload stored for a distributed lock."""

    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    # Legacy payloads may simply be the token string.
    return {'token': raw}


def _extract_token(raw: Optional[str]) -> Optional[str]:
    """Extract the lock token from a serialized payload string."""

    if raw is None:
        return None
    data = _parse_lock_payload(raw)
    token = data.get('token')
    if token is None and raw:
        return raw
    return token


def _set_local_lock_token(instance: 'NoDbBase', token: Optional[str]) -> None:
    """Remember a distributed lock token on the instance for re-entrancy."""

    if token is None:
        _ACTIVE_LOCK_TOKENS.pop(instance, None)
        _LOCK_OWNER_THREADS.pop(instance, None)
    else:
        _ACTIVE_LOCK_TOKENS[instance] = token


def _get_local_lock_token(instance: 'NoDbBase') -> Optional[str]:
    """Return the cached lock token for ``instance`` if one exists."""

    return _ACTIVE_LOCK_TOKENS.get(instance)


def _matches_scope(relpath: str, scope: Optional[str]) -> bool:
    """Return ``True`` if ``relpath`` is equal to or nested within ``scope``."""

    if scope is None:
        return True
    rel_norm = _normalize_lock_relpath(relpath)
    scope_norm = _normalize_lock_relpath(scope)
    return rel_norm == scope_norm or rel_norm.startswith(scope_norm + '/')


def _relpath_from_lock_key(runid: str, lock_key: str) -> str:
    """Convert a distributed lock key back into a relative filesystem path."""

    prefix = f'{LOCK_KEY_PREFIX}:{runid}:'
    if lock_key.startswith(prefix):
        rel = lock_key[len(prefix):]
        return rel.replace('/', os.sep)
    return lock_key


try:
    pool_kwargs = redis_connection_kwargs(
        RedisDB.NODB_CACHE, for_pool=True,
        decode_responses=True,
        extra=NODB_CACHE_POOL_EXTRA_KWARGS,
    )
    redis_nodb_cache_pool = redis.ConnectionPool(**pool_kwargs)
    redis_nodb_cache_client = redis.StrictRedis(connection_pool=redis_nodb_cache_pool)
    redis_nodb_cache_client.ping()
except (redis.exceptions.RedisError, OSError, ValueError) as exc:
    # Redis boundary: NoDb can run without Redis, but we emit a high-signal error for operators.
    logging.critical(
        "Error connecting to Redis (NODB_CACHE) with pool: %s",
        exc,
        exc_info=True,
    )
    redis_nodb_cache_client = None

try:
    pool_kwargs = redis_connection_kwargs(
        RedisDB.STATUS, for_pool=True,
        decode_responses=True,
        extra={"max_connections": 50},
    )
    redis_status_pool = redis.ConnectionPool(**pool_kwargs)
    redis_status_client = redis.StrictRedis(connection_pool=redis_status_pool)
    redis_status_client.ping()
except (redis.exceptions.RedisError, OSError, ValueError) as exc:
    # Redis boundary: status streaming is optional; disable it if Redis is unavailable.
    logging.critical(
        "Error connecting to Redis (STATUS) with pool: %s",
        exc,
        exc_info=True,
    )
    redis_status_client = None

try:
    pool_kwargs = redis_connection_kwargs(
        RedisDB.LOCK, for_pool=True,
        decode_responses=True,
        extra={"max_connections": 50},
    )
    redis_lock_pool = redis.ConnectionPool(**pool_kwargs)
    redis_lock_client = redis.StrictRedis(connection_pool=redis_lock_pool)
    redis_lock_client.ping()
except (redis.exceptions.RedisError, OSError, ValueError) as exc:
    # Redis boundary: locking requires Redis. Keep the client unset so callers fail explicitly.
    logging.critical(
        "Error connecting to Redis (LOCK) with pool: %s",
        exc,
        exc_info=True,
    )
    redis_lock_client = None

try:
    pool_kwargs = redis_connection_kwargs(
        RedisDB.LOG_LEVEL, for_pool=True,
        decode_responses=True,
        extra={"max_connections": 50},
    )
    redis_log_level_pool = redis.ConnectionPool(**pool_kwargs)
    redis_log_level_client = redis.StrictRedis(connection_pool=redis_log_level_pool)
    redis_log_level_client.ping()
except (redis.exceptions.RedisError, OSError, ValueError) as exc:
    # Redis boundary: log level overrides are optional; default to INFO when unavailable.
    logging.critical(
        "Error connecting to Redis (LOG_LEVEL) with pool: %s",
        exc,
        exc_info=True,
    )
    redis_log_level_client = None


def _ensure_redis_lock_client() -> redis.StrictRedis:
    """Return a lock Redis client, reconnecting once if startup init failed."""

    global redis_lock_client, redis_lock_pool

    if redis_lock_client is not None:
        return redis_lock_client

    try:
        pool_kwargs = redis_connection_kwargs(
            RedisDB.LOCK, for_pool=True,
            decode_responses=True,
            extra={"max_connections": 50},
        )
        pool = redis.ConnectionPool(**pool_kwargs)
        client = redis.StrictRedis(connection_pool=pool)
        client.ping()
    except (redis.exceptions.RedisError, OSError, ValueError) as exc:
        redis_lock_pool = None
        redis_lock_client = None
        logging.critical(
            "Error reconnecting to Redis (LOCK): %s",
            exc,
            exc_info=True,
        )
        raise RuntimeError('Redis lock client is unavailable') from exc

    redis_lock_pool = pool
    redis_lock_client = client

    return redis_lock_client


def _ensure_redis_nodb_cache_client() -> redis.StrictRedis:
    """Return a NoDb cache Redis client, reconnecting once if startup init failed."""

    global redis_nodb_cache_client, redis_nodb_cache_pool

    if redis_nodb_cache_client is not None:
        return redis_nodb_cache_client

    try:
        pool_kwargs = redis_connection_kwargs(
            RedisDB.NODB_CACHE, for_pool=True,
            decode_responses=True,
            extra=NODB_CACHE_POOL_EXTRA_KWARGS,
        )
        pool = redis.ConnectionPool(**pool_kwargs)
        client = redis.StrictRedis(connection_pool=pool)
        client.ping()
    except (redis.exceptions.RedisError, OSError, ValueError) as exc:
        redis_nodb_cache_pool = None
        redis_nodb_cache_client = None
        logging.critical(
            "Error reconnecting to Redis (NODB_CACHE): %s",
            exc,
            exc_info=True,
        )
        raise RuntimeError('Redis NoDb cache client is unavailable') from exc

    redis_nodb_cache_pool = pool
    redis_nodb_cache_client = client

    return redis_nodb_cache_client


class LogLevel(IntEnum):
    """Enumerate supported logging levels mirrored into Redis."""

    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL

    @staticmethod
    def parse(x: str) -> 'LogLevel':
        x = x.lower()
        if x == 'debug':
            return LogLevel.DEBUG
        elif x == 'info':
            return LogLevel.INFO
        elif x == 'warning':
            return LogLevel.WARNING
        elif x == 'error':
            return LogLevel.ERROR
        elif x == 'critical':
            return LogLevel.CRITICAL
        return LogLevel.INFO

    def __str__(self) -> str:
        return super().__str__().replace('LogLevel.', '').lower()


def try_redis_get_log_level(runid: str, default: int | LogLevel = logging.INFO) -> int:
    """Best-effort lookup of the log level configured for ``runid``."""

    if redis_log_level_client is None:
        return default
    try:
        level = redis_log_level_client.get(f'loglevel:{runid}')
        if level is None:
            return default
        try:
            level_str = str(level).strip()
        except (TypeError, ValueError):
            logging.error('Invalid log level in Redis (unstringifiable payload)')
            return default

        normalized = level_str.lower()
        if normalized in {"debug", "info", "warning", "error", "critical"}:
            return int(LogLevel.parse(normalized))

        try:
            numeric_level = int(level_str)
        except ValueError:
            logging.error(f'Invalid log level in Redis: {level}')
            return default

        if numeric_level in {
            int(LogLevel.DEBUG),
            int(LogLevel.INFO),
            int(LogLevel.WARNING),
            int(LogLevel.ERROR),
            int(LogLevel.CRITICAL),
        }:
            return numeric_level

        logging.error(f'Invalid log level in Redis: {level}')
        return default
    except redis.exceptions.RedisError as e:
        logging.error(f'Error getting log level from Redis: {e}')
        return default


def try_redis_set_log_level(runid: str, level: str | LogLevel) -> None:
    """Persist the desired log level for ``runid`` into Redis."""

    if redis_log_level_client is None:
        return

    parsed = LogLevel.INFO
    try:
        parsed = LogLevel.parse(str(level))
    except ValueError as e:
        logging.error(f'Invalid log level for Redis/logging update: {e}')
    try:
        redis_log_level_client.set(f'loglevel:{runid}', str(int(parsed)))
    except redis.exceptions.RedisError as e:
        logging.error(f'Error setting log level in Redis: {e}')
    try:
        logging.getLogger(f'wepppy.run.{runid}').setLevel(int(parsed))
    except (TypeError, ValueError) as e:
        logging.error(f'Error setting log level for logger: {e}')


def createProcessPoolExecutor(
    max_workers: int,
    logger: Optional[logging.Logger] = None,
    prefer_spawn: bool = True,
) -> ProcessPoolExecutor:
    """Create a `ProcessPoolExecutor`, preferring the spawn context when requested.

    Falls back to the default context when spawn is unavailable, restricted,
    or explicitly disabled (for example, when pickling non-spawn-safe objects).

    Args:
        max_workers (int): Required worker count for the pool.
        logger: Optional logger used for warning messages.
        prefer_spawn (bool): If True (default), attempt to use the spawn start
            method before falling back to the platform default.

    Returns:
        ProcessPoolExecutor: Configured executor instance.
    """
    if max_workers is None:
        raise ValueError('max_workers is required')

    log = logger or logging.getLogger(__name__)

    if prefer_spawn:
        ctx = None
        try:
            ctx = mp.get_context('spawn')
        except (AttributeError, ValueError, RuntimeError):
            ctx = None

        if ctx is not None:
            try:
                return ProcessPoolExecutor(max_workers=max_workers, mp_context=ctx,
                                           initializer=install_safe_logging, initargs=(current_profile(WORKER),))
            except (OSError, PermissionError) as exc:
                log.warning(
                    'Spawn start method unavailable for ProcessPoolExecutor (%s); using default context instead.',
                    exc)
            except Exception as exc:  # pragma: no cover - unexpected spawn errors
                log.warning(
                    'Spawn start method failed for ProcessPoolExecutor (%s); using default context instead.',
                    exc,
                    exc_info=True,
                )

    return ProcessPoolExecutor(max_workers=max_workers)

_thisdir = os.path.dirname(__file__)
_config_dir = _join(_thisdir, 'configs')
_default_config = _join(_config_dir, '_defaults.cfg')
_legacy_default_config = _join(_config_dir, '_defaults.toml')


def get_config_dir() -> str:
    """Return the on-disk directory that houses default NoDb configs."""

    return _config_dir


def get_default_config_path() -> str:
    """Return the canonical shared defaults path, with legacy fallback."""

    return resolve_defaults_path()


def resolve_defaults_path(wd: Optional[os.PathLike[str] | str] = None) -> str:
    """Resolve defaults using project-local then shared compatibility order."""

    candidates: list[Path] = []
    if wd is not None:
        project_root = Path(wd)
        candidates.extend(
            (project_root / '_defaults.cfg', project_root / '_defaults.toml')
        )
    candidates.extend((Path(_default_config), Path(_legacy_default_config)))

    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    # Preserve the existing explicit failure boundary: the caller opens the
    # canonical path and receives FileNotFoundError when neither shared name
    # exists.
    return _default_config


def _strip_inline_scalar_comment(value: str) -> str:
    """Drop trailing inline comments from scalar config values."""

    return re.split(r'\s+[;#]', value, maxsplit=1)[0].strip()


class CaseSensitiveRawConfigParser(RawConfigParser):
    """Config parser variant that preserves key casing."""

    def optionxform(self, optionstr: str) -> str:  # type: ignore[override]
        return optionstr


def get_configs() -> list[str]:
    """List available controller configuration basenames (``*.cfg`` files)."""

    return [
        Path(fn).stem
        for fn in glob(_join(_config_dir, '*.cfg'))
        if Path(fn).stem != '_defaults'
    ]


def get_legacy_configs() -> list[str]:
    """List available legacy configuration basenames (``legacy/*.toml`` files)."""

    return [Path(fn).stem for fn in glob(_join(_config_dir, 'legacy', '*.toml'))]


P = ParamSpec('P')
R = TypeVar('R')


def nodb_setter(
    setter_func: Callable[Concatenate['NoDbBase', P], R]
) -> Callable[Concatenate['NoDbBase', P], R]:
    """Ensure setters log the change and run inside a lock."""

    @functools.wraps(setter_func)
    def wrapper(self: 'NoDbBase', *args: P.args, **kwargs: P.kwargs) -> R:
        func_name = setter_func.__name__
        self.logger.info('%s.%s -> %s', self.class_name, func_name, args[0] if args else kwargs)

        with self.locked():
            return setter_func(self, *args, **kwargs)

    return cast(Callable[Concatenate['NoDbBase', P], R], wrapper)


def nodb_timed(
    method_func: Callable[Concatenate['NoDbBase', P], R]
) -> Callable[Concatenate['NoDbBase', P], R]:
    """Time a NoDb method using the instance ``timed`` context manager."""

    @functools.wraps(method_func)
    def wrapper(self: 'NoDbBase', *args: P.args, **kwargs: P.kwargs) -> R:
        func_name = method_func.__name__

        with self.timed(func_name):
            return method_func(self, *args, **kwargs)

    return cast(Callable[Concatenate['NoDbBase', P], R], wrapper)

class TriggerEvents(Enum):
    """Event hooks emitted by NoDb controllers during lifecycle milestones."""

    ON_INIT_FINISH = 1
    LANDUSE_DOMLC_COMPLETE = 2
    LANDUSE_BUILD_COMPLETE = 5
    SOILS_BUILD_COMPLETE = 3
    PREPPING_PHOSPHORUS = 4
    WATERSHED_ABSTRACTION_COMPLETE = 5
    CLIMATE_BUILD_COMPLETE = 6
    WEPP_PREP_WATERSHED_COMPLETE = 7
    FORK_COMPLETE = 8


class NoDbBase(object):
    """Common runtime for NoDb controllers providing locking and persistence."""

    DEBUG = 0
    _js_decode_replacements: ClassVar[tuple[tuple[str, str], ...]] = ()
    _instances: ClassVar[dict[str, 'NoDbBase']] = {}
    _instances_lock: ClassVar[threading.RLock] = threading.RLock()

    filename: ClassVar[Optional[str]] = None  # just the basename
    _legacy_module_redirects: ClassVar[dict[str, str]] = _LEGACY_MODULE_REDIRECTS

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        if '_instances' not in cls.__dict__:
            cls._instances = {}
        if '_instances_lock' not in cls.__dict__:
            cls._instances_lock = threading.RLock()

    def __init__(
        self,
        wd: str,
        cfg_fn: str,
        run_group: Optional[str] = None,
        group_name: Optional[str] = None,
    ) -> None:
        wd = os.path.abspath(wd)
        assert _exists(wd)

        if not _exists(_join(wd, 'READONLY')):
            # Brand-new runs start with an empty working directory, so there is
            # no schema state to migrate yet. Skipping version I/O here keeps
            # run creation responsive on slower network-backed run storage.
            try:
                has_nodb_payloads = any(
                    entry.name.endswith('.nodb')
                    for entry in os.scandir(wd)
                )
            except OSError:
                has_nodb_payloads = True

            if has_nodb_payloads:
                ensure_version(wd)

        if run_group is not None:
            self._run_group = run_group

        if group_name is not None:
            self._group_name = group_name

        self.wd = wd
        self._config = cfg_fn
        self._load_mods()

        commit_hash_fn = _join(os.path.dirname(__file__), 'commit_hash')
        if _exists(commit_hash_fn):
            with open(commit_hash_fn) as fp:
                self.commit_hash = fp.read().strip()
        else:
            self.commit_hash = 'unknown'
        
        # noinspection PyUnresolvedReferences
        if _exists(self._nodb):  # absolute path to .nodb file
            raise Exception('NoDb has already been initialized')

        self._init_logging()

    @property
    def _nodb(self) -> str:
        """Absolute path to the ``.nodb`` file from the run working directory."""
        return _join(self.wd, self.filename)
    
    @property
    def _rel_nodb(self) -> str:
        """Relative path to the ``.nodb`` file from the run working directory."""
        _rel_path = self.pup_relpath
        if _rel_path is None:
            return self.filename
        return _join(_rel_path, self.filename)

    @property
    def _file_lock_key(self) -> str:
        return f'locked:{self._rel_nodb}'
    
    @property
    def _distributed_lock_key(self) -> str:
        return _lock_key_for(self.runid, self._rel_nodb)
            
    @property
    def parent_wd(self) -> Optional[str]:
        return getattr(self, '_parent_wd', None)
    
    @parent_wd.setter
    def parent_wd(self, value: str) -> None:
        self._parent_wd = value

    @property
    def is_child_run(self) -> bool:
        if self.parent_wd is None:
            return False
        
        return self.pup_relpath.startswith('_pups/')

    @property
    def pup_relpath(self) -> Optional[str]:  # relative path to the parent or None
        if self.parent_wd is None:
            return None

        parent_wd = Path(self.parent_wd).resolve()
        wd = Path(self.wd).resolve()
        try:
            relpath = wd.relative_to(parent_wd)
        except ValueError:
            return None
        if relpath == Path('.'):
            return None
        return str(relpath)

    @property
    def is_omni_run(self) -> bool:
        relpath = self.pup_relpath
        if not relpath:
            return False
        normalized = relpath.replace("\\", "/")
        if normalized.startswith("_pups/omni/"):
            return True
        return normalized.startswith("omni/")

    @property
    def _relpath_to_parent(self) -> str:
        relpath = self.pup_relpath
        if not relpath:
            return ""
        normalized = relpath.replace("\\", "/")
        if normalized.startswith("_pups/"):
            return normalized[len("_pups/"):]
        return normalized
    
        
    @property
    def _logger_base_name(self) -> str:
        _rel_path = self.pup_relpath
        if _rel_path is None:
            return f'wepppy.run.{self.runid}'
        _rel_path = _rel_path.split('/')
        return f'wepppy.run.{self.runid}' + '.' + ','.join(_rel_path)
    
    @property
    def class_name(self) -> str:
        return type(self).filename.removesuffix(".nodb")

    @property
    def _status_channel(self) -> str:
        """Redis channel name for status messages."""
        # this is a router
        _rel_path = self.pup_relpath
        if _rel_path is None:    
            return f'{self.runid}:{self.class_name}'
    
        if _rel_path.startswith('_pups/omni/'):
            return f'{self.runid}:omni'

        return f'{self.runid}:{self.class_name}'

    def _init_logging(self):
        """Initialize logging infrastructure for this NoDb controller.
        
        CRITICAL - Per-controller handler reuse:
        ---------------------------------------
        Each controller owns its own file + Redis status handlers (per mod). We
        reuse handlers stored on the component logger to avoid duplicate file
        descriptors when getInstance() re-initializes a cached controller.
        Handler reuse must not cross controller types, or log routing breaks.
        
        See also: _safe_stop_queue_listener() which closes _run_file_handler.
        """
        # Initialize loggers
        self.runid_logger = logging.getLogger(f'wepppy.run.{self.runid}')  # project logger
        self.logger = logging.getLogger(f'{self._logger_base_name}.{self.class_name}')  # project component logger

        # Reuse handlers on the component logger (per-controller).
        queue_handler = getattr(self.logger, '_queue_handler', None)

        # Define a standard log format
        log_format = '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        date_format = '%Y-%m-%d %H:%M:%S'  # Local time with milliseconds and timezone
        formatter = SafeFormatter(logging.Formatter(fmt=log_format, datefmt=date_format), current_profile(WORKER))

        if queue_handler is None:
            # Close stale instance-level handlers when rehydrating without logger metadata.
            handler = getattr(self, '_run_file_handler', None)
            if handler is not None:
                try:
                    handler.close()
                except Exception:
                    # Cleanup boundary: stale file handler close must not break controller rehydration.
                    logging.getLogger(__name__).debug(
                        "NoDbBase._init_logging: stale handler.close() failed",
                        exc_info=True,
                    )
                self._run_file_handler = None

            # Initialize queue and queue handler
            self._log_queue = queue.Queue(-1)
            self._queue_handler = QueueHandler(self._log_queue)
            self._queue_handler.setFormatter(SafeFormatter(None, current_profile(WORKER)))

            # Clear existing handlers from component logger
            for handler in list(self.logger.handlers):
                self.logger.removeHandler(handler)

            self.logger.setLevel(logging.INFO)
            self.logger.propagate = False
            self.logger.addHandler(self._queue_handler)

            # Redis handler to proxy to web clients
            self._redis_handler = StatusMessengerHandler(
                channel=self._status_channel
            )
            self._redis_handler.setLevel(logging.DEBUG)

            # File handler for run logs
            log_path = self._nodb.replace('.nodb', '.log')  # absoloute path to log file
            self._run_file_handler = RunFileHandler(log_path)
            self._run_file_handler.setLevel(try_redis_get_log_level(self.runid, logging.INFO))
            self._run_file_handler.setFormatter(formatter)
            Path(log_path).touch(exist_ok=True)

            # Console handler
            self._console_handler = StreamHandler()
            self._console_handler.setLevel(logging.ERROR)
            self._console_handler.setFormatter(formatter)

            # Initialize queue listener with all handlers
            self._queue_listener = QueueListener(
                self._log_queue,
                self._redis_handler,
                self._run_file_handler,
                self._console_handler
            )
            self._queue_listener.start()
            atexit.register(self._safe_stop_queue_listener)

            self.runid_logger.setLevel(logging.ERROR)
            self.runid_logger.propagate = True  # allow propagation to root logger

            # Store handlers on component logger for reuse on this controller.
            self.logger._log_queue = self._log_queue
            self.logger._queue_handler = self._queue_handler
            self.logger._queue_listener = self._queue_listener
            self.logger._redis_handler = self._redis_handler
            self.logger._run_file_handler = self._run_file_handler
            self.logger._console_handler = self._console_handler
        else:
            # Reuse existing handlers from component logger
            self._queue_handler = self.logger._queue_handler
            self._log_queue = self.logger._log_queue
            self._queue_listener = self.logger._queue_listener
            self._redis_handler = self.logger._redis_handler
            self._run_file_handler = self.logger._run_file_handler
            self._console_handler = self.logger._console_handler

            self.logger.setLevel(logging.INFO)
            if self._queue_handler not in self.logger.handlers:
                self.logger.addHandler(self._queue_handler)
            self.logger.propagate = False

    def __getstate__(self) -> dict[str, Any]:
        """Remove non-serializable logger attributes before pickling."""

        state = self.__dict__.copy()
        state.pop('_nodb_failed_mutation', None)
        for attr in (
            'runid_logger',
            'logger',
            '_project_config_status',
            '_project_config_warning_keys',
            '_queue_handler',
            '_log_queue',
            '_queue_listener',
            '_redis_handler',
            '_run_file_handler',
            '_console_handler',
        ):
            state.pop(attr, None)

        # Controllers may declare ephemeral caches that must never persist
        # across run loads (for example lookup dicts derived from parquet).
        transient_fields = getattr(type(self), "TRANSIENT_FIELDS", ())
        if isinstance(transient_fields, (list, tuple, set)):
            for attr in transient_fields:
                if isinstance(attr, str):
                    state.pop(attr, None)
        return state

    @contextmanager
    def timed(self, task_name: str, level: int = logging.INFO) -> Generator[None, None, None]:
        """Context manager to log the start, end, and duration of a task."""
        from time import perf_counter

        self.logger.log(level, f"{task_name}...")
        start_time = perf_counter()
        try:
            yield
        finally:
            end_time = perf_counter()
            duration = end_time - start_time
            self.logger.log(level, f"{task_name}... done. ({duration:.2f}s)")

    def _safe_stop_queue_listener(self) -> None:
        """Safely stop the queue listener and close file handlers to prevent FD leaks."""
        # if you change method you MUST verify that `wctl run-pytest` exits cleanly without hanging
        try:
            if hasattr(self, '_queue_listener') and self._queue_listener is not None:
                # Try to stop the listener gracefully
                listener = self._queue_listener
                
                # Check if the listener has a thread and if it's alive
                if hasattr(listener, '_thread') and listener._thread is not None:
                    if listener._thread.is_alive():
                        # Set a timeout for stopping to prevent hanging
                        try:
                            listener.stop()
                        except Exception:
                            # Cleanup boundary: shutdown should not fail callers or hang tests.
                            logging.getLogger(__name__).debug(
                                "NoDbBase._safe_stop_queue_listener: listener.stop() failed; forcing thread cleanup",
                                exc_info=True,
                            )
                            # If normal stop fails, try to forcibly end the thread
                            if hasattr(listener, '_thread'):
                                listener._thread = None
                
                # Clear the reference
                self._queue_listener = None

            # Close file handler to prevent FD leaks
            handler = getattr(self, '_run_file_handler', None)
            if handler is not None:
                try:
                    handler.close()
                except Exception:
                    # Cleanup boundary: closing log files must never fail the caller.
                    logging.getLogger(__name__).debug(
                        "NoDbBase._safe_stop_queue_listener: handler.close() failed during cleanup",
                        exc_info=True,
                    )
                self._run_file_handler = None
                
        except Exception:
            # Cleanup boundary: never fail the caller due to shutdown/cleanup issues.
            logging.getLogger(__name__).debug(
                "NoDbBase._safe_stop_queue_listener: cleanup failed",
                exc_info=True,
            )

    @staticmethod
    def _signature_from_stat_result(stat_result: Any) -> Optional[tuple[float, int]]:
        """Return ``(mtime_seconds, size)`` for a stat-like object when available."""

        if stat_result is None:
            return None

        st_size = getattr(stat_result, "st_size", None)
        if st_size is None:
            return None

        st_mtime = getattr(stat_result, "st_mtime", None)
        if st_mtime is None:
            st_mtime_ns = getattr(stat_result, "st_mtime_ns", None)
            if st_mtime_ns is None:
                return None
            st_mtime = float(st_mtime_ns) / 1_000_000_000.0

        return (float(st_mtime), int(st_size))

    @staticmethod
    def _signature_from_instance(instance: Any) -> Optional[tuple[float, int]]:
        """Return ``(mtime_seconds, size)`` tracked on a cached NoDb instance."""

        cached_mtime = getattr(instance, "_nodb_mtime", None)
        cached_size = getattr(instance, "_nodb_size", None)
        if cached_mtime is None or cached_size is None:
            return None

        try:
            mtime = float(cached_mtime)
            size = int(cached_size)
        except (TypeError, ValueError):
            return None

        return (mtime, size)

    @classmethod
    def _cache_instance_matches_file_signature(
        cls,
        *,
        instance: Any,
        filepath: str,
        allow_missing: bool = False,
    ) -> tuple[bool, Any]:
        """Validate that a cached instance signature matches ``filepath``."""

        try:
            stat_result = _read_retry.stat_path(filepath, allow_missing=allow_missing)
        except OSError:
            if _read_retry.read_retry_active():
                raise
            return (False, None)

        if stat_result is None:
            return (False, None)
        file_signature = cls._signature_from_stat_result(stat_result)
        cache_signature = cls._signature_from_instance(instance)
        if file_signature is None or cache_signature is None:
            return (False, stat_result)

        file_mtime, file_size = file_signature
        cache_mtime, cache_size = cache_signature

        if cache_size != file_size:
            return (False, stat_result)

        return (
            abs(cache_mtime - file_mtime) <= _CACHE_SIGNATURE_MTIME_EPSILON_SECONDS,
            stat_result,
        )

    @classmethod
    def _hydrate_instance(
        cls,
        abs_wd: str,
        allow_nonexistent: bool,
        ignore_lock: bool,
        readonly: bool,
        use_redis_cache: bool = True,
    ) -> Optional['NoDbBase']:
        """Load a controller instance from Redis cache or disk."""
        global redis_nodb_cache_client

        filepath = cls._get_nodb_path(abs_wd)

        if not readonly and _exists(filepath):
            ensure_version(abs_wd)

        if use_redis_cache and redis_nodb_cache_client is not None:
            cached_data = redis_nodb_cache_client.get(filepath)
            if cached_data is not None:
                try:
                    db = cls._decode_jsonpickle(cached_data)
                    if isinstance(db, cls):
                        db = cls._post_instance_loaded(db)
                        db.wd = abs_wd
                        cache_matches, stat_result = cls._cache_instance_matches_file_signature(
                            instance=db,
                            filepath=filepath,
                            allow_missing=allow_nonexistent,
                        )
                        if cache_matches and stat_result is not None:
                            db._nodb_mtime = stat_result.st_mtime
                            db._nodb_size = stat_result.st_size
                            db._init_logging()
                            cache_logger = getattr(db, "logger", logging.getLogger(__name__))
                            cache_logger.debug(
                                'Loaded NoDb instance from redis://%s/%s%s',
                                REDIS_HOST,
                                REDIS_NODB_CACHE_DB,
                                filepath,
                            )
                            return db

                        logging.getLogger(__name__).debug(
                            "Ignoring stale NoDb Redis cache entry due signature mismatch",
                            extra={"filepath": filepath},
                        )
                except OSError:
                    # Disk signature errors must retain their errno, not be
                    # misclassified as corrupt Redis payloads.
                    raise
                except Exception:
                    # Cache boundary: corrupt Redis payloads must not block loading from disk.
                    logging.getLogger(__name__).warning(
                        "Error decoding cached NoDb data; dropping cache entry",
                        extra={"filepath": filepath, "runid": getattr(cls, "runid", None)},
                        exc_info=True,
                    )
                    try:
                        redis_nodb_cache_client.delete(filepath)
                    except redis.exceptions.RedisError:
                        logging.getLogger(__name__).debug(
                            "Failed deleting corrupt NoDb cache entry",
                            extra={"filepath": filepath},
                            exc_info=True,
                        )

        snapshot = _read_retry.read_text_snapshot(filepath, allow_missing=allow_nonexistent)
        if snapshot is None:
            return None
        json_text, stat_result = snapshot

        json_text = cls._preprocess_json_for_decode(json_text)
        cls._ensure_legacy_module_imports(json_text)
        db = cls._decode_jsonpickle(json_text)

        if not isinstance(db, cls):
            decoded_type = type(db)
            types_match_by_name = (
                decoded_type.__module__ == cls.__module__
                and decoded_type.__name__ == cls.__name__
            )

            if types_match_by_name:
                try:
                    db.__class__ = cls
                    logging.getLogger(__name__).debug(
                        "Rebound decoded NoDb instance from %r to %r for %s",
                        decoded_type,
                        cls,
                        filepath,
                    )
                except TypeError:
                    pass

        if not isinstance(db, cls):
            raise TypeError(
                "Decoded object type "
                f"{type(db)} (id={id(type(db))}) does not match expected "
                f"{cls} (id={id(cls)})"
            )

        db = cls._post_instance_loaded(db)

        db_wd = db.wd
        if abs_wd != os.path.abspath(db_wd):
            logging.error(f"Warning: working directory mismatch: {abs_wd} != {db_wd}")
            db.wd = abs_wd
        else:
            db.wd = abs_wd

        db._init_logging()
        db._nodb_mtime = stat_result.st_mtime
        db._nodb_size = stat_result.st_size

        if redis_nodb_cache_client:
            try:
                encoded = jsonpickle.encode(db)
            except (TypeError, ValueError):
                # Cache boundary: Redis cache updates are best-effort; never block instance hydration.
                logging.getLogger(__name__).debug(
                    "Could not encode NoDb instance for Redis cache",
                    extra={"filepath": filepath},
                    exc_info=True,
                )
            else:
                try:
                    redis_nodb_cache_client.set(filepath, encoded, ex=REDIS_NODB_EXPIRY)
                except Exception:
                    # Cache boundary: Redis cache updates are best-effort; never block instance hydration.
                    logging.getLogger(__name__).debug(
                        "Warning: Could not update Redis cache for NoDb instance",
                        extra={"filepath": filepath},
                        exc_info=True,
                    )
        return db

    @classmethod
    def getInstance(
        cls,
        wd: str = '.',
        allow_nonexistent: bool = False,
        ignore_lock: bool = False,
    ) -> 'NoDbBase':
        """Return the singleton controller for ``wd``, hydrating from disk or cache."""
        abs_wd = os.path.abspath(wd)
        filepath = cls._get_nodb_path(abs_wd)
        readonly = _exists(_join(abs_wd, 'READONLY'))


        stale_cached_instance: Optional['NoDbBase'] = None
        with cls._instances_lock:
            cached = cls._instances.get(abs_wd)

        if cached is not None and not ignore_lock:
            if object.__getattribute__(cached, '__dict__').get('_nodb_failed_mutation'):
                cached.recover_mutation_state()
            refresh_needed = False
            if not readonly or _read_retry.read_retry_active():
                file_mtime = None
                file_size = None
                try:
                    stat_result = _read_retry.stat_path(filepath, allow_missing=allow_nonexistent)
                except OSError:
                    if _read_retry.read_retry_active():
                        raise
                    stat_result = None
                if stat_result is None and allow_nonexistent and _read_retry.read_retry_active():
                    return None
                if stat_result is not None:
                    file_mtime = stat_result.st_mtime
                    file_size = stat_result.st_size
                cached_mtime = getattr(cached, '_nodb_mtime', None)
                cached_size = getattr(cached, '_nodb_size', None)
                if file_mtime is not None and (cached_mtime != file_mtime or cached_size != file_size):
                    refresh_needed = True
            if not refresh_needed:
                cached._init_logging()
                return cached
            if (cached in _MUTATION_SCOPES or cached in _LOCK_OWNER_THREADS or _get_local_lock_token(cached) is not None) and not cached._owns_mutation_scope():
                raise NoDbAlreadyLockedError('Cannot refresh a controller during an active mutation')
            stale_cached_instance = cached

        instance = cls._hydrate_instance(
            abs_wd,
            allow_nonexistent,
            ignore_lock,
            readonly,
            use_redis_cache=stale_cached_instance is None,
        )
        if instance is None:
            return None

        if readonly or ignore_lock:
            return instance

        with cls._instances_lock:
            cached = cls._instances.get(abs_wd)
            if cached is not None:
                if stale_cached_instance is cached:
                    if object.__getattribute__(cached, '__dict__').get('_nodb_failed_mutation'):
                        raise RuntimeError('Cannot install previously hydrated state over a failed mutation')
                    if (cached in _MUTATION_SCOPES or cached in _LOCK_OWNER_THREADS or _get_local_lock_token(cached) is not None) and not cached._owns_mutation_scope():
                        raise NoDbAlreadyLockedError('Cannot install refreshed state during an active mutation')
                    object.__setattr__(cached, '__dict__', instance.__dict__)
                    cached._init_logging()
                    return cached
                cached._init_logging()
                return cached
            cls._instances[abs_wd] = instance

        instance._init_logging()
        return instance

    @classmethod
    def load_detached(
        cls,
        wd: str = '.',
        allow_nonexistent: bool = False,
    ) -> Optional['NoDbBase']:
        """Load a NoDb instance without caching or logging initialization."""
        global redis_nodb_cache_client

        abs_wd = os.path.abspath(wd)
        filepath = cls._get_nodb_path(abs_wd)
        readonly = _exists(_join(abs_wd, 'READONLY'))

        if not readonly and _exists(filepath):
            ensure_version(abs_wd)

        if redis_nodb_cache_client is not None:
            cached_data = redis_nodb_cache_client.get(filepath)
            if cached_data is not None:
                try:
                    db = cls._decode_jsonpickle(cached_data)
                    if isinstance(db, cls):
                        db = cls._post_instance_loaded(db)
                        db.wd = abs_wd
                        cache_matches, stat_result = cls._cache_instance_matches_file_signature(
                            instance=db,
                            filepath=filepath,
                            allow_missing=allow_nonexistent,
                        )
                        if cache_matches and stat_result is not None:
                            db._nodb_mtime = stat_result.st_mtime
                            db._nodb_size = stat_result.st_size
                            return db

                        logging.getLogger(__name__).debug(
                            "Ignoring stale NoDb Redis cache entry in load_detached due signature mismatch",
                            extra={"filepath": filepath},
                        )
                except OSError:
                    # Disk signature errors must retain their errno, not be
                    # misclassified as corrupt Redis payloads.
                    raise
                except Exception:
                    # Cache boundary: corrupt Redis payloads must not block loading from disk.
                    logging.getLogger(__name__).debug(
                        "Error decoding cached NoDb data in load_detached; dropping cache entry",
                        extra={"filepath": filepath},
                        exc_info=True,
                    )
                    try:
                        redis_nodb_cache_client.delete(filepath)
                    except redis.exceptions.RedisError:
                        logging.getLogger(__name__).debug(
                            "Failed deleting corrupt NoDb cache entry in load_detached",
                            extra={"filepath": filepath},
                            exc_info=True,
                        )

        snapshot = _read_retry.read_text_snapshot(filepath, allow_missing=allow_nonexistent)
        if snapshot is None:
            return None
        json_text, stat_result = snapshot

        json_text = cls._preprocess_json_for_decode(json_text)
        cls._ensure_legacy_module_imports(json_text)
        db = cls._decode_jsonpickle(json_text)

        if not isinstance(db, cls):
            decoded_type = type(db)
            types_match_by_name = (
                decoded_type.__module__ == cls.__module__
                and decoded_type.__name__ == cls.__name__
            )

            if types_match_by_name:
                try:
                    db.__class__ = cls
                except TypeError:
                    pass

        if not isinstance(db, cls):
            raise TypeError(
                "Decoded object type "
                f"{type(db)} (id={id(type(db))}) does not match expected "
                f"{cls} (id={id(cls)})"
            )

        db = cls._post_instance_loaded(db)
        db.wd = abs_wd
        db._nodb_mtime = stat_result.st_mtime
        db._nodb_size = stat_result.st_size
        return db

    @classmethod
    def load_detached_from_runid(
        cls,
        runid: str,
        allow_nonexistent: bool = False,
    ) -> Optional['NoDbBase']:
        from wepppy.weppcloud.utils.helpers import get_wd

        return cls.load_detached(get_wd(runid), allow_nonexistent=allow_nonexistent)
    
    @classmethod
    def cleanup_all_instances(cls) -> None:
        """Clean up all instances and their QueueListeners. Useful for test cleanup."""
        with cls._instances_lock:
            for instance in cls._instances.values():
                try:
                    instance._safe_stop_queue_listener()
                except Exception:
                    # Cleanup boundary: never fail test cleanup due to shutdown/close errors.
                    logging.getLogger(__name__).debug(
                        "NoDbBase.cleanup_all_instances: _safe_stop_queue_listener failed",
                        extra={"class_name": getattr(instance, "class_name", type(instance).__name__)},
                        exc_info=True,
                    )
            # Clear the instances dict
            cls._instances.clear()

    @classmethod
    def cleanup_run_instances(cls, wd: str) -> int:
        """
        Clean up all NoDb instances associated with a specific working directory.
        
        This closes file handlers and removes cached instances for a run, freeing
        file descriptors. Useful for long-running services like profile-playback
        that create many transient runs.
        
        Args:
            wd: Working directory path to clean up
            
        Returns:
            Number of instances cleaned up
        """
        from wepppy.nodb.core import __all__ as core_all
        from wepppy.nodb.mods import __all__ as mods_all
        import importlib
        
        abs_wd = os.path.abspath(wd)
        cleaned = 0
        
        # Collect all NoDbBase subclasses from core and mods
        nodb_classes: list[type['NoDbBase']] = [cls]
        
        for module_path in ('wepppy.nodb.core', 'wepppy.nodb.mods'):
            try:
                module = importlib.import_module(module_path)
                for name in getattr(module, '__all__', []):
                    obj = getattr(module, name, None)
                    if isinstance(obj, type) and issubclass(obj, NoDbBase) and obj is not NoDbBase:
                        nodb_classes.append(obj)
            except ImportError:
                pass
        
        # Clean up instances from each class
        for nodb_cls in nodb_classes:
            with nodb_cls._instances_lock:
                if abs_wd in nodb_cls._instances:
                    instance = nodb_cls._instances.pop(abs_wd)
                    try:
                        instance._safe_stop_queue_listener()
                        cleaned += 1
                    except Exception:
                        logging.getLogger(__name__).debug(
                            "cleanup_instances_for_wd: _safe_stop_queue_listener failed for %s",
                            nodb_cls.__name__,
                            exc_info=True,
                        )
        
        return cleaned
    
    @classmethod
    def tryGetInstance(
        cls,
        wd: str = '.',
        allow_nonexistent: bool = True,
        ignore_lock: bool = False,
    ) -> Optional['NoDbBase']:
        try:
            return cls.getInstance(wd, allow_nonexistent=allow_nonexistent, ignore_lock=ignore_lock)
        except FileNotFoundError:
            return None

    @classmethod
    def getInstanceFromRunID(
        cls,
        runid: str,
        allow_nonexistent: bool = False,
        ignore_lock: bool = False,
    ) -> 'NoDbBase':
        from wepppy.weppcloud.utils.helpers import get_wd

        return cls.getInstance(
            get_wd(runid), allow_nonexistent=allow_nonexistent, ignore_lock=ignore_lock
        )

    def __getattribute__(self, name: str) -> Any:
        # A failed recovery must fence held references, not only loader/cache reads.
        state = object.__getattribute__(self, '__dict__')
        if state.get('_nodb_failed_mutation') and name not in _FAILED_STATE_ACCESS:
            if id(self) not in getattr(_RECOVERY_ACCESS, 'instances', ()):
                raise RuntimeError(
                    'NoDb state is unavailable after a failed mutation; '
                    'call recover_mutation_state() after correcting the recovery failure'
                )
        return object.__getattribute__(self, name)

    def __setattr__(self, name: str, value: Any) -> None:
        state = object.__getattribute__(self, '__dict__')
        if state.get('_nodb_failed_mutation') and name not in _LOGGING_STATE:
            if id(self) not in getattr(_RECOVERY_ACCESS, 'instances', ()):
                raise RuntimeError('Cannot mutate NoDb state until recover_mutation_state() succeeds')
        object.__setattr__(self, name, value)

    def __delattr__(self, name: str) -> None:
        state = object.__getattribute__(self, '__dict__')
        if state.get('_nodb_failed_mutation') and id(self) not in getattr(_RECOVERY_ACCESS, 'instances', ()):
            raise RuntimeError('Cannot mutate NoDb state until recover_mutation_state() succeeds')
        object.__delattr__(self, name)

    def _owns_mutation_scope(self) -> bool:
        """Whether this thread owns this object's acquired mutation lock."""
        return (
            _get_local_lock_token(self) is not None
            and _LOCK_OWNER_THREADS.get(self) == threading.get_ident()
        )

    @contextmanager
    def mutation_state(self, release_lock: bool = False) -> Generator[None, None, None]:
        """Guard an already-acquired manual mutation; do not implicitly dump.

        On failure restore authoritative disk state before releasing ownership.
        Callers using ``release_lock=True`` delegate token-safe cleanup here.
        """
        token = _get_local_lock_token(self)
        if token is None:
            raise RuntimeError('mutation_state requires an acquired NoDb lock')
        if not self._owns_mutation_scope():
            raise RuntimeError('mutation_state requires this thread to own the NoDb lock')
        previous_scope = _MUTATION_SCOPES.get(self)
        scope = (token, threading.get_ident(), _LOCK_IDENTITIES[self])
        _MUTATION_SCOPES[self] = scope
        primary = None
        try:
            yield
        except BaseException as exc:  # broad-except: owned mutation cleanup must include cancellation
            # Deliberate mutation cleanup boundary: cancellation must also discard
            # rejected state, while the original failure always propagates.
            primary = exc
            self._abort_mutation(exc, token)
            raise
        finally:
            try:
                if release_lock:
                    with _failed_state_access(self):
                        current = _get_local_lock_token(self)
                        if current is not None and current == token:
                            try:
                                self.unlock()
                            except BaseException as cleanup:  # broad-except: token cleanup preserves primary errors and cancellation
                                # Cleanup boundary: preserve primary cancellation/error.
                                if primary is not None:
                                    if not isinstance(cleanup, Exception):
                                        raise cleanup from primary
                                    primary.add_note(f'NoDb lock cleanup failed: {cleanup!r}')
                                    logging.getLogger(__name__).warning(
                                        'NoDb mutation lock cleanup failed', exc_info=True
                                    )
                                else:
                                    self._abort_mutation(cleanup, token)
                                    raise
            finally:
                if previous_scope is None:
                    _MUTATION_SCOPES.pop(self, None)
                else:
                    _MUTATION_SCOPES[self] = previous_scope

    def _abort_mutation(self, primary: BaseException, token: str) -> None:
        with _failed_state_access(self):
            # A different local token belongs to a different transaction. The
            # scope fence normally prevents this, but never alter its object.
            local_token = _get_local_lock_token(self)
            if local_token is not None and local_token != token:
                primary.add_note('NoDb recovery deferred: local lock ownership changed')
                return
            scope = _MUTATION_SCOPES.get(self)
            identity = scope[2] if scope else _LOCK_IDENTITIES.get(self)
            if identity is not None:
                _FAILED_IDENTITIES[self] = identity
            self.__dict__['_nodb_failed_mutation'] = True
            try:
                self.recover_mutation_state()
            except BaseException as recovery:  # broad-except: quarantine on failed recovery while preserving primary errors
                # Minimal recovery boundary: retain primary errors/cancellation
                # and leave the instance fenced until explicit recovery succeeds.
                if not isinstance(recovery, Exception):
                    raise recovery from primary
                primary.add_note(f'NoDb state recovery failed: {recovery!r}')
                logging.getLogger(__name__).warning(
                    'NoDb mutation recovery failed for %s',
                    self.__dict__.get('wd'), exc_info=True,
                )

    def recover_mutation_state(self) -> None:
        """Refresh this object from disk under ownership, preserving identity.

        This is also the explicit retry after a failed recovery. It does not
        retry the rejected mutation or depend on Redis payload cache contents.
        """
        with type(self)._instances_lock:
            if self in _RECOVERING_THREADS:
                raise NoDbAlreadyLockedError('NoDb state recovery is already in progress')
            _RECOVERING_THREADS[self] = threading.get_ident()
        try:
            with _failed_state_access(self):
                self._recover_mutation_state()
        finally:
            with type(self)._instances_lock:
                _RECOVERING_THREADS.pop(self, None)

    def _recover_mutation_state(self) -> None:
        with _failed_state_access(self):
            state = self.__dict__
            was_failed = bool(state.get('_nodb_failed_mutation'))
            owner_thread = _LOCK_OWNER_THREADS.get(self)
            scope = _MUTATION_SCOPES.get(self)
            if ((owner_thread is not None and owner_thread != threading.get_ident() and not was_failed)
                    or (scope is not None and scope[1] != threading.get_ident())):
                raise RuntimeError('cannot recover another thread\'s NoDb mutation')
            release_aborted_lock = was_failed and self not in _MUTATION_SCOPES
            identity = _FAILED_IDENTITIES.get(self) or _LOCK_IDENTITIES.get(self)
            state['_nodb_failed_mutation'] = True
            if identity is not None:
                for key in ('wd', '_parent_wd', '_run_group', '_group_name'):
                    if key in identity['attrs']:
                        state[key] = identity['attrs'][key]
                    else:
                        state.pop(key, None)
            acquired_here = False
            recovery_token = None
            recovery_error = None
            try:
                local_token = _get_local_lock_token(self)
                payload = _ensure_redis_lock_client().get(self._distributed_lock_key)
                if local_token is None or _extract_token(payload) != local_token:
                    self.lock()
                    acquired_here = True
                    if identity is None:
                        identity = _LOCK_IDENTITIES[self]
                else:
                    # A failed scope may leave its token after a Redis outage;
                    # with no live scope, explicit recovery can adopt cleanup.
                    _LOCK_OWNER_THREADS[self] = threading.get_ident()
                recovery_token = _get_local_lock_token(self)
                cls = type(self)
                snapshot = _read_retry.read_text_snapshot(self._nodb, allow_missing=False)
                json_text, stat_result = snapshot
                json_text = cls._preprocess_json_for_decode(json_text)
                cls._ensure_legacy_module_imports(json_text)
                restored = cls._decode_jsonpickle(json_text)
                if not isinstance(restored, cls):
                    decoded_type = type(restored)
                    if decoded_type.__module__ == cls.__module__ and decoded_type.__name__ == cls.__name__:
                        try:
                            restored.__class__ = cls
                        except TypeError:
                            pass
                    if not isinstance(restored, cls):
                        raise TypeError('Recovered NoDb payload has an unexpected controller type')
                restored = cls._post_instance_loaded(restored)
                restored.wd = self.wd
                if identity is not None and (
                    restored._nodb != identity['path']
                    or restored._distributed_lock_key != identity['key']
                ):
                    raise RuntimeError('Recovered NoDb payload changes the acquired controller identity')
                restored._nodb_mtime = stat_result.st_mtime
                restored._nodb_size = stat_result.st_size
                # Verify ownership again after decoding; never install state if
                # TTL expiry transferred the mutation lock during the disk read.
                self._assert_lock_owned_for_dump()
                resources = {key: state[key] for key in _LOGGING_STATE if key in state}
                restored_state = restored.__dict__.copy()
                restored_state.update(resources)
                restored_state.pop('_nodb_failed_mutation', None)
                # Install the complete generation in one pointer assignment so
                # other readers never observe an empty or partly replaced dict.
                object.__setattr__(self, '__dict__', restored_state)
                _FAILED_IDENTITIES.pop(self, None)
            except BaseException as exc:  # broad-except: quarantine incomplete recovery including cancellation
                # State installation/recovery boundary, including cancellation.
                recovery_error = exc
                state['_nodb_failed_mutation'] = True
                raise
            finally:
                if acquired_here or release_aborted_lock:
                    try:
                        if _get_local_lock_token(self) == recovery_token:
                            self.unlock()
                        else:
                            raise RuntimeError('NoDb recovery lock ownership changed before cleanup')
                    except BaseException as cleanup:  # broad-except: recovery cleanup preserves active failure and cancellation
                        # Recovery cleanup boundary: do not mask read/decode errors
                        # or cancellation with an ordinary lock-service failure.
                        if recovery_error is None:
                            raise
                        if not isinstance(cleanup, Exception):
                            raise cleanup from recovery_error
                        recovery_error.add_note(f'NoDb recovery unlock failed: {cleanup!r}')
                        logging.getLogger(__name__).warning(
                            'NoDb recovery unlock failed', exc_info=True
                        )

    @contextmanager
    def locked(self, validate_on_success: bool = True) -> Generator[None, None, None]:
        """Acquire, mutate and persist; failed mutations recover durable state."""
        if self.readonly:
            raise Exception('Cannot use locked context on a readonly project.')
        self.lock()
        with self.mutation_state(release_lock=True):
            yield
            self.dump_and_unlock(validate=validate_on_success)

    def dump_and_unlock(self, validate: bool = True) -> None:
        """Persist the controller and release its lock."""

        if self not in _MUTATION_SCOPES:
            with self.mutation_state(release_lock=True):
                self.dump_and_unlock(validate=validate)
            return

        self.dump()
        self.unlock()

        if validate:
            nodb = type(self)

            # Rely on getInstance() to sanity-check serialization while preserving
            # the cached singleton. This avoids an unnecessary full rehydrate on
            # every setter while still surfacing decode errors when they occur.
            cached = nodb._instances.get(os.path.abspath(self.wd))
            if cached is not None and cached is not self and cached in _MUTATION_SCOPES:
                nodb.load_detached(self.wd)
            else:
                nodb.getInstance(self.wd)

        self = type(self)._post_dump_and_unlock(self)
                
    @classmethod
    def _post_dump_and_unlock(cls, instance: 'NoDbBase') -> 'NoDbBase':
        # hook for subclasses needing to mutate the decoded instance
        return instance

    def _assert_lock_owned_for_dump(self) -> None:
        """Fail when this instance no longer owns the distributed lock."""

        owner_thread = _LOCK_OWNER_THREADS.get(self)
        if owner_thread is not None and owner_thread != threading.get_ident():
            raise RuntimeError('cannot dump another thread\'s NoDb mutation')
        identity = _LOCK_IDENTITIES.get(self)
        if identity is not None and (
            self._nodb != identity['path'] or self._distributed_lock_key != identity['key']
        ):
            raise RuntimeError('cannot dump after changing acquired NoDb controller identity')
        lock_client = _ensure_redis_lock_client()
        lock_key = self._distributed_lock_key
        stored_payload = lock_client.get(lock_key)
        if stored_payload is None:
            # Keep legacy compatibility hash fields aligned with distributed lock truth.
            lock_client.hset(self.runid, self._file_lock_key, 'false')
            _set_local_lock_token(self, None)
            raise RuntimeError("cannot dump to unlocked db")

        local_token = _get_local_lock_token(self)
        if local_token is None:
            raise RuntimeError("cannot dump without owning the lock")

        stored_token = _extract_token(stored_payload)
        if stored_token is not None and stored_token != local_token:
            raise RuntimeError("cannot dump with non-matching lock token")

    @staticmethod
    def _fsync_parent_directory(path: str) -> None:
        """Fsync the parent directory for ``path`` so rename metadata is durable."""

        parent_dir = os.path.dirname(path) or "."
        flags = os.O_RDONLY
        if hasattr(os, "O_DIRECTORY"):
            flags |= os.O_DIRECTORY

        dir_fd = os.open(parent_dir, flags)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    @staticmethod
    def _read_process_umask() -> int:
        """Return the current process umask as an integer."""

        try:
            with open("/proc/self/status", "r", encoding="utf-8") as fp:
                for line in fp:
                    if line.startswith("Umask:"):
                        return int(line.split(":", 1)[1].strip(), 8)
        except (OSError, ValueError):
            pass

        # Conservative fallback for environments without /proc support.
        # Avoid toggling process umask at runtime because this path can be
        # executed concurrently in worker processes.
        return 0o022

    def dump(self) -> None:
        global redis_nodb_cache_client, REDIS_NODB_EXPIRY

        from wepppy.declarative.policy import require_controller_mutation
        require_controller_mutation(self.wd)

        self._assert_lock_owned_for_dump()

        expected_mtime = getattr(self, "_nodb_mtime", None)
        expected_size = getattr(self, "_nodb_size", None)
        if expected_mtime is not None or expected_size is not None:
            try:
                on_disk_stat = os.stat(self._nodb)
            except OSError as exc:
                raise NoDbStaleWriteError(
                    "cannot persist NoDb state because expected prior payload is missing on disk "
                    f"({self._nodb})"
                ) from exc

            if (
                on_disk_stat.st_mtime != expected_mtime
                or on_disk_stat.st_size != expected_size
            ):
                raise NoDbStaleWriteError(
                    "stale NoDb write rejected for "
                    f"{self._nodb}: expected (mtime={expected_mtime}, size={expected_size}), "
                    f"observed (mtime={on_disk_stat.st_mtime}, size={on_disk_stat.st_size})"
                )

        js = jsonpickle.encode(self)

        # Write-then-sync via temp file + atomic replace so readers never observe
        # truncated payload windows.
        nodb_dir = os.path.dirname(self._nodb) or "."
        target_mode: Optional[int] = None
        try:
            target_mode = stat.S_IMODE(os.stat(self._nodb, follow_symlinks=False).st_mode)
        except OSError:
            target_mode = 0o666 & ~self._read_process_umask()

        post_write_mtime: Optional[float] = None
        post_write_size: Optional[int] = None
        temp_fd: Optional[int] = None
        temp_path: Optional[str] = None
        replaced = False
        try:
            temp_fd, temp_path = tempfile.mkstemp(
                prefix=f".{os.path.basename(self._nodb)}.",
                suffix=".tmp",
                dir=nodb_dir,
                text=True,
            )
            with os.fdopen(temp_fd, "w") as fp:  # absolute path to temp nodb file
                temp_fd = None
                os.fchmod(fp.fileno(), target_mode)
                fp.write(js)
                fp.flush()  # flush Python userspace buffer
                os.fsync(fp.fileno())  # persist temp file data to disk
                try:
                    stat_result = os.fstat(fp.fileno())
                    post_write_mtime = stat_result.st_mtime
                    post_write_size = stat_result.st_size
                except OSError:
                    post_write_mtime = None
                    post_write_size = None

                os.replace(temp_path, self._nodb)
                replaced = True
                temp_path = None

                try:
                    self._fsync_parent_directory(self._nodb)
                except OSError:
                    logging.getLogger(__name__).warning(
                        "NoDbBase.dump: parent directory fsync failed after atomic replace for %s",
                        self._nodb,
                        exc_info=True,
                    )

                if (
                    expected_mtime is not None
                    and expected_size is not None
                    and post_write_size == expected_size
                ):
                    if post_write_mtime is None:
                        raise NoDbStaleWriteError(
                            "cannot persist NoDb state because post-write signature could not be read "
                            f"({self._nodb})"
                        )

                    # Some filesystems can report unchanged or regressed mtime across
                    # rapid rewrites of same-sized payloads. Enforce a monotonic
                    # post-write mtime so stale detached writers are rejected.
                    if post_write_mtime <= expected_mtime:
                        expected_mtime_ns = int(round(expected_mtime * 1_000_000_000))
                        forced_mtime_ns = max(time_ns(), expected_mtime_ns + 1_000_000_000)
                        try:
                            current_stat = os.stat(self._nodb, follow_symlinks=False)
                            current_fd_stat = os.fstat(fp.fileno())
                            if (
                                current_stat.st_ino != current_fd_stat.st_ino
                                or current_stat.st_dev != current_fd_stat.st_dev
                            ):
                                raise NoDbStaleWriteError(
                                    "cannot persist NoDb state because file target changed during mtime advance "
                                    f"({self._nodb})"
                                )
                            os.utime(
                                self._nodb,
                                ns=(
                                    getattr(current_stat, "st_atime_ns", forced_mtime_ns),
                                    forced_mtime_ns,
                                ),
                                follow_symlinks=False,
                            )
                            os.fsync(fp.fileno())
                            try:
                                self._fsync_parent_directory(self._nodb)
                            except OSError:
                                logging.getLogger(__name__).warning(
                                    "NoDbBase.dump: parent directory fsync failed after mtime advance for %s",
                                    self._nodb,
                                    exc_info=True,
                                )
                            refreshed_stat = os.stat(self._nodb, follow_symlinks=False)
                            refreshed_fd_stat = os.fstat(fp.fileno())
                            if (
                                refreshed_stat.st_ino != refreshed_fd_stat.st_ino
                                or refreshed_stat.st_dev != refreshed_fd_stat.st_dev
                            ):
                                raise NoDbStaleWriteError(
                                    "cannot persist NoDb state because file target changed after mtime advance "
                                    f"({self._nodb})"
                                )
                            post_write_mtime = refreshed_stat.st_mtime
                            post_write_size = refreshed_stat.st_size
                        except OSError as exc:
                            raise NoDbStaleWriteError(
                                "cannot persist NoDb state because deterministic mtime advance failed "
                                f"({self._nodb})"
                            ) from exc

                        if (
                            post_write_size == expected_size
                            and (
                                post_write_mtime is None
                                or post_write_mtime <= expected_mtime
                            )
                        ):
                            raise NoDbStaleWriteError(
                                "cannot persist NoDb state because post-write signature did not advance "
                                f"({self._nodb})"
                            )
            self._nodb_mtime = post_write_mtime
            self._nodb_size = post_write_size
        finally:
            if temp_fd is not None:
                try:
                    os.close(temp_fd)
                except OSError:
                    pass
            if not replaced and temp_path and _exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            if replaced:
                from wepppy.nodb.persistence_events import notify_committed
                notify_committed(self.wd, self.runid, "nodb", self.filename)

        write_version(self.wd, CURRENT_VERSION)

        if redis_nodb_cache_client is not None:
            try:
                # Re-encode after final signature updates so Redis mirrors the
                # exact post-write state (including _nodb_mtime/_nodb_size).
                cache_payload = jsonpickle.encode(self)
                redis_nodb_cache_client.set(self._nodb, cache_payload, ex=REDIS_NODB_EXPIRY)
            except Exception:
                # Cache mirror writes are best-effort and must not block dump/unlock.
                logging.getLogger(__name__).warning(
                    "NoDbBase.dump: cache mirror write failed for %s",
                    self._nodb,
                    exc_info=True,
                )

        try:
            if redis_lock_client is not None:
                ts = self._nodb_mtime if self._nodb_mtime is not None else time()
                rounded_ts = int(round(ts))
                redis_lock_client.hset(self.runid, "last_modified", str(rounded_ts))
        except Exception:
            # last_modified mirror is best-effort and must not block dump/unlock.
            logging.getLogger(__name__).debug(
                "NoDbBase.dump: redis last_modified mirror failed for runid=%s",
                self.runid,
                exc_info=True,
            )

    @classmethod
    def _get_nodb_path(cls, wd: str) -> str:
        if cls.filename is None:
            raise AttributeError(f"{cls.__name__} must define a class attribute 'filename'")
        return _join(wd, cls.filename)

    @classmethod
    def _preprocess_json_for_decode(cls, json_text: str) -> str:
        for old, new in getattr(cls, '_js_decode_replacements', ()):  # type: ignore[attr-defined]
            json_text = json_text.replace(old, new)
        return json_text

    @classmethod
    def _decode_jsonpickle(cls, json_text: str) -> Any:
        return jsonpickle.decode(json_text)

    @classmethod
    def _ensure_legacy_module_imports(cls, json_text: str) -> None:
        """Ensure jsonpickle can resolve legacy module paths during decode."""

        if 'wepppy.nodb.' not in json_text:
            return

        legacy_modules = {
            token.rsplit('.', 1)[0]
            for token in re.findall(r'"py/(?:object|class)":\s*"(wepppy\.nodb\.[^"]+)"', json_text)
        }

        for legacy_module in legacy_modules:
            if legacy_module in sys.modules:
                continue

            simple_name = legacy_module.rsplit('.', 1)[-1]
            target_module = cls._legacy_module_redirects.get(simple_name)
            if not target_module:
                continue

            try:
                module = importlib.import_module(target_module)
            except ModuleNotFoundError:
                continue

            sys.modules.setdefault(legacy_module, module)

    @classmethod
    def _import_mod_module(cls, mod_name: str):
        """Ensure the NoDb mod module that defines ``mod_name`` is imported."""
        target_module = cls._legacy_module_redirects.get(mod_name)
        if not target_module:
            return

        if target_module in sys.modules:
            return

        try:
            importlib.import_module(target_module)
        except ModuleNotFoundError:
            logging.getLogger(__name__).warning(
                "NoDb mod '%s' module '%s' not found during import", mod_name, target_module
            )

    @classmethod
    def _post_instance_loaded(cls, instance):
        # hook for subclasses needing to mutate the decoded instance
        return instance

    @property
    def watershed_instance(self):
        from .core.watershed import Watershed
        return Watershed.getInstance(self.wd)
    
    @property
    def wepp_instance(self):
        from .core.wepp import Wepp
        return Wepp.getInstance(self.wd)
    
    @property
    def climate_instance(self):
        from .core.climate import Climate
        return Climate.getInstance(self.wd)
    
    @property
    def soils_instance(self):
        from .core.soils import Soils
        return Soils.getInstance(self.wd)
    
    @property
    def landuse_instance(self):
        from .core.landuse import Landuse
        return Landuse.getInstance(self.wd)
    
    @property
    def ron_instance(self):
        from .core.ron import Ron
        return Ron.getInstance(self.wd)
    
    @property
    def redis_prep_instance(self):
        return RedisPrep.getInstance(self.wd)
    
    @property
    def disturbed_instance(self):
        from .mods.disturbed import Disturbed
        return Disturbed.getInstance(self.wd)
    
    @property
    def has_sbs(self):
        from wepppy.nodb.mods.disturbed import Disturbed
        from wepppy.nodb.mods.baer import Baer

        try:
            disturbed = Disturbed.getInstance(self.wd)
            if disturbed.has_map:
                return True
        except FileNotFoundError:
            pass
        except Exception:
            # Feature-detection boundary: inability to load a sub-controller should not fail the caller.
            self._init_logging()
            self.logger.debug("has_sbs: failed to load disturbed instance", exc_info=True)

        try:
            baer = Baer.getInstance(self.wd)
            if baer.has_map:
                return True
        except FileNotFoundError:
            pass
        except Exception:
            # Feature-detection boundary: inability to load a sub-controller should not fail the caller.
            self._init_logging()
            self.logger.debug("has_sbs: failed to load baer instance", exc_info=True)

        return False

    @property
    def config_stem(self):
        return self._config.split('.cfg')[0]

    @property
    def delete_after_interchange(self) -> bool:
        return bool(self.config_get_bool("interchange", "delete_after_interchange", False))

    @property
    def single_user_defined_uploads(self) -> bool:
        """Whether creation enabled independent single-file landuse/soil sources."""
        from wepppy.nodb.single_input_policy import single_input_uploads_enabled
        return single_input_uploads_enabled(self)

    def config_get_bool(self, section: str, option: str, default=None):
        assert default is None or isbool(default)
        try:

            val = self._configparser.get(section, option).lower()
            if val.startswith('none') or val == '' or val.startswith('null'):
                return default
            return val.startswith('true')
        except (NoSectionError, NoOptionError):
            return default

    def config_get_float(self, section: str, option: str, default=None):
        assert default is None or isfloat(default)

        try:
            val = self._configparser.get(section, option).lower().strip()
            val = _strip_inline_scalar_comment(val)
            if val.startswith('none') or val == '' or val.startswith('null'):
                return default
            return float(val)
        except (NoSectionError, NoOptionError):
            return default

    def config_get_int(self, section: str, option: str, default=None):
        assert default is None or isint(default)

        try:
            val = self._configparser.get(section, option).lower().strip()
            val = _strip_inline_scalar_comment(val)
            if val.startswith('none') or val == '' or val.startswith('null'):
                return default
            return int(val)
        except (NoSectionError, NoOptionError):
            return default

    def config_iter_section(self, section):
        try:
            options = self._configparser.options(section)
            for option in options:
                yield option, self.config_get_str(section, option)
        except NoSectionError:
            return

    def config_get_str(self, section: str, option: str, default=None):

        try:
            val = self._configparser.get(section, option)
            val = val.replace("'", '').replace('"', '')
            if val.lower().startswith('none') or val == '' or val.startswith('null'):
                return default

            if val.startswith("'") and val.endswith("'"):
                val = val[1:-1]

            elif val.startswith('"') and val.endswith("'"):
                val = val[1:-1]

            return val
        except (NoSectionError, NoOptionError):
            return default

    def _expand_config_path_tokens(self, path: Optional[str]) -> Optional[str]:
        from .mods import MODS_DIR, EXTENDED_MODS_DATA
        if path is None:
            return None
        locales_dir = _join(os.path.dirname(os.path.dirname(__file__)), 'locales')
        path = path.replace('LOCALES_DIR', locales_dir)
        path = path.replace('MODS_DIR', MODS_DIR)
        path = path.replace('EXTENDED_MODS_DATA', EXTENDED_MODS_DATA)
        return path

    def config_get_path(self, section: str, option: str, default=None):
        path = self.config_get_str(section, option, default)
        return self._expand_config_path_tokens(path)

    def config_get_raw(self, section: str, option: str, default=None):
        val = self._configparser.get(section, option, fallback=default)
        return val

    def config_get_list(self, section: str, option: str, default=None):
        val = self._configparser.get(section, option, fallback=default)

        if val is not None:
            # if val is a list return val
            if isinstance(val, list):
                return val
            
            # if val is a string, try to convert it to a list
            if isinstance(val, str):
                val = ast.literal_eval(val)

        if val is None:
            val = []
        return val

    def set_attrs(self, attrs):
        from wepppy.cligen_selection import reject_overrides

        reject_overrides(attrs)
        if attrs is None:
            return

        if len(attrs) == 0:
            return

        if self._owns_mutation_scope():
            self._assert_lock_owned_for_dump()
            with self.mutation_state():
                for k, v in attrs.items():
                    setattr(self, k, v)
        else:
            with self.locked():
                for k, v in attrs.items():
                    setattr(self, k, v)

    @property
    def locales(self):
        ron = self.ron_instance

        if hasattr(ron, '_locales'):
            return ron._locales

        config_stem = self.config_stem

        if config_stem in ('au', 'au-fire'):
            return 'au',
        elif config_stem in ('eu', 'eu-75', 'eu-fire', 'eu-fire2'):
            return 'eu',
        elif config_stem in ('lt', 'lt-fire-future-snow', 'lt-wepp_347f3bd', 'lt-wepp_bd16b69-snow'):
            return 'us', 'lt',
        elif config_stem in ('portland', 'portland-simfire-eagle-snow', 'portland-simfire-norse-snow',
                             'portland-snow', 'portland-wepp_64bf5aa_snow', 'portland-wepp_347f3bd',
                             'portland-wepp_bd16b69'):
            return 'us', 'portland'
        elif config_stem in ('seattle-simfire-eagle-snow', 'seattle-simfire-norse-snow', 'seattle-snow'):
            return 'us', 'seattle'
        else:
            return 'us',

    @property
    def stub(self):

        js = jsonpickle.encode(self)
        obj = json.loads(js)
        del js

        exclude = getattr(self, '__exclude__', None)

        if exclude is not None:
            for attr in exclude:
                if attr in obj:
                    del obj[attr]
        return obj

    def islocked(self):
        with _failed_state_access(self):
            return self._islocked()

    def _islocked(self):
        lock_client = _ensure_redis_lock_client()

        lock_key = self._distributed_lock_key
        payload = lock_client.get(lock_key)
        if payload is not None:
            return True

        # No active distributed lock—normalize legacy flags if needed.
        v = lock_client.hget(self.runid, self._file_lock_key)
        if v is None:
            return False

        if v != 'false':
            lock_client.hset(self.runid, self._file_lock_key, 'false')
        return False

    def lock(self, ttl: Optional[int] = None):
        from wepppy.declarative.policy import require_controller_mutation
        require_controller_mutation(self.wd)
        recovery = id(self) in getattr(_RECOVERY_ACCESS, 'instances', ())
        with type(self)._instances_lock:
            if not recovery and (self in _MUTATION_SCOPES or self in _LOCK_OWNER_THREADS
                                 or self in _RECOVERING_THREADS
                                 or _get_local_lock_token(self) is not None):
                raise NoDbAlreadyLockedError('lock() called during an active local mutation')
            prior_thread = _LOCK_OWNER_THREADS.get(self)
            _LOCK_OWNER_THREADS[self] = threading.get_ident()
        try:
            return self._acquire_lock(ttl)
        except BaseException:  # broad-except: clear local acquisition bookkeeping on cancellation
            # Acquisition boundary: an unsuccessful attempt owns no new state.
            with type(self)._instances_lock:
                if prior_thread is None and _get_local_lock_token(self) is None:
                    _LOCK_OWNER_THREADS.pop(self, None)
                elif prior_thread is None:
                    _LOCK_OWNER_THREADS[self] = threading.get_ident()
                else:
                    _LOCK_OWNER_THREADS[self] = prior_thread
            raise

    def _acquire_lock(self, ttl: Optional[int] = None):
        if self.readonly:
            raise Exception('lock() called on readonly project')

        lock_client = _ensure_redis_lock_client()

        replacement_key = _run_replacement_lock_key(self.runid)
        if lock_client.get(replacement_key) is not None:
            raise NoDbRunReplacingError('Run replacement is in progress.')

        ttl_seconds = LOCK_DEFAULT_TTL if ttl is None else max(1, int(ttl))
        lock_key = self._distributed_lock_key

        identity = {
            'path': self._nodb, 'key': lock_key, 'runid': self.runid,
            'file_key': self._file_lock_key,
            'attrs': {key: self.__dict__[key] for key in ('wd', '_parent_wd', '_run_group', '_group_name')
                      if key in self.__dict__},
        }
        token = uuid.uuid4().hex
        payload = _serialize_lock_payload(token, ttl_seconds)
        acquired = lock_client.set(lock_key, payload, nx=True, ex=ttl_seconds)
        if not acquired:
            existing_payload = lock_client.get(lock_key)
            existing_data = _parse_lock_payload(existing_payload) if existing_payload else {}
            message = 'lock() called on an already locked nodb'
            owner = existing_data.get('owner')
            if owner:
                message += f' (owner={owner})'
            else:
                existing_token = existing_data.get('token')
                if existing_token:
                    message += f' (token={existing_token})'
            raise NoDbAlreadyLockedError(message)

        with type(self)._instances_lock:
            _set_local_lock_token(self, token)
            _LOCK_OWNER_THREADS[self] = threading.get_ident()
            _LOCK_IDENTITIES[self] = identity
        try:
            # A replacement either sees this lock or acquisition backs out
            # before exposing a mutation scope to the caller.
            if lock_client.get(replacement_key) is not None:
                raise NoDbRunReplacingError('Run replacement is in progress.')
            lock_client.hset(self.runid, self._file_lock_key, 'true')
        except BaseException as primary:  # broad-except: release only this acquired token before returning acquisition failure
            try:
                lock_client.eval(
                    "if redis.call('get', KEYS[1]) == ARGV[1] then "
                    "return redis.call('del', KEYS[1]) else return 0 end",
                    1, lock_key, payload,
                )
                _set_local_lock_token(self, None)
            except BaseException as cleanup:  # broad-except: preserve acquisition errors and propagate cancellation during cleanup
                if not isinstance(cleanup, Exception):
                    raise cleanup from primary
                primary.add_note(f'NoDb acquisition cleanup failed: {cleanup!r}')
                logging.getLogger(__name__).warning('NoDb acquisition cleanup failed', exc_info=True)
            raise

    def unlock(self, flag=None):
        with _failed_state_access(self):
            return self._unlock_owned(flag)

    def _unlock_owned(self, flag=None):
        lock_client = _ensure_redis_lock_client()
        identity = _LOCK_IDENTITIES.get(self)
        lock_key = identity['key'] if identity is not None else self._distributed_lock_key
        runid = identity['runid'] if identity is not None else self.runid
        file_key = identity['file_key'] if identity is not None else self._file_lock_key
        stored_payload = lock_client.get(lock_key)
        stored_token = _extract_token(stored_payload)
        local_token = _get_local_lock_token(self)

        force = flag in ('-f', '--force')
        owner_thread = _LOCK_OWNER_THREADS.get(self)
        if not force and owner_thread is not None and owner_thread != threading.get_ident():
            raise RuntimeError('cannot unlock another thread\'s NoDb mutation')

        if stored_payload is None:
            lock_client.hset(runid, file_key, 'false')
            _set_local_lock_token(self, None)
            return

        if not force:
            if local_token is None:
                raise RuntimeError('unlock() called without owning the lock; use flag "-f" to force release')
            if stored_token is not None and stored_token != local_token:
                raise RuntimeError('unlock() called with non-matching token; use flag "-f" to force release')

        if force:
            lock_client.delete(lock_key)
        else:
            removed = lock_client.eval(
                "if redis.call('get', KEYS[1]) == ARGV[1] then "
                "return redis.call('del', KEYS[1]) else return 0 end",
                1,
                lock_key,
                stored_payload,
            )
            if not removed:
                raise RuntimeError('unlock() lost ownership before release')
        lock_client.hset(runid, file_key, 'false')
        _set_local_lock_token(self, None)

    @property
    def run_group(self):  # e.g. batch
        return getattr(self, '_run_group', None)
    
    @run_group.setter
    @nodb_setter
    def run_group(self, value: str):
        self._run_group = value

    @property
    def group_name(self):  # e.g. my_batch_01
        return getattr(self, '_group_name', None)
    
    @group_name.setter
    @nodb_setter
    def group_name(self, value: str):
        self._group_name = value

    @property
    def runid(self):
        group_prefix = ''
        if self.run_group is not None:
            if self.group_name is None:
                raise ValueError('run_group is set but group_name is None')
            group_prefix = f'{self.run_group};;{self.group_name};;'

        if self.parent_wd:
            parent_name = os.path.basename(self.parent_wd.rstrip(os.sep))
            return group_prefix + parent_name

        wd = self.wd
        split_wd = wd.split(os.sep)
        if '_pups' in split_wd:
            return group_prefix + split_wd[split_wd.index('_pups') -1]
        return group_prefix + split_wd[-1]

    @property
    def multi_ofe(self):
        return getattr(self.wepp_instance, '_multi_ofe', False)

    @property
    def readonly(self):
        return _exists(_join(self.wd, 'READONLY'))

    @readonly.setter
    def readonly(self, value):
        assert value in [False, True]

        if not value:
            from wepppy.declarative.policy import reject_mutation
            reject_mutation(self.wd)
        else:
            from wepppy.declarative.policy import require_controller_mutation
            require_controller_mutation(self.wd)

        path = _join(self.wd, 'READONLY')
        if value:
            with open(path, 'w') as fp:
                fp.write('')

            assert self.readonly

        else:
            if self.readonly:
                os.remove(path)

            assert not self.readonly

        from wepppy.nodb.persistence_events import notify_committed
        notify_committed(self.wd, self.runid, "readonly")

    @staticmethod
    def ispublic(wd):
        return _exists(_join(wd, 'PUBLIC'))

    @property
    def public(self):
        return _exists(_join(self.wd, 'PUBLIC'))

    @public.setter
    def public(self, value):
        assert value in [False, True]

        from wepppy.declarative.policy import require_controller_mutation
        require_controller_mutation(self.wd)

        path = _join(self.wd, 'PUBLIC')
        if value:
            with open(path, 'w') as fp:
                fp.write('')

            assert self.public

        else:
            if self.public:
                os.remove(path)

            assert not self.public

    @property
    def DEBUG(self):
        return _exists(_join(self.wd, 'DEBUG'))

    @DEBUG.setter
    def DEBUG(self, value):
        assert value in [False, True]

        path = _join(self.wd, 'DEBUG')
        if value:
            with open(path, 'w') as fp:
                fp.write('')

            assert self.DEBUG

        else:
            if self.readonly:
                os.remove(path)

            assert not self.DEBUG

    @property
    def VERBOSE(self):
        return _exists(_join(self.wd, 'VERBOSE'))

    @VERBOSE.setter
    def VERBOSE(self, value):
        assert value in [False, True]

        path = _join(self.wd, 'VERBOSE')
        if value:
            with open(path, 'w') as fp:
                fp.write('')

            assert self.VERBOSE

        else:
            if self.VERBOSE:
                os.remove(path)

            assert not self.VERBOSE

    @property
    def _configparser(self):
        if project_config_reader_enabled():
            result = load_project_config(
                wd=self.wd,
                config_token=self._config,
                parent_wd=self.parent_wd,
                config_dir=_config_dir,
                defaults_resolver=resolve_defaults_path,
                parser_factory=CaseSensitiveRawConfigParser,
                run_id=self.runid,
            )
            self._project_config_status = result.status
            emitted = getattr(self, '_project_config_warning_keys', set())
            for warning in result.status.warnings:
                key = (
                    warning.code,
                    warning.config_filename,
                    warning.declared_digest,
                    warning.observed_digest,
                )
                if key not in emitted:
                    log_project_config_warning(warning)
                    emitted.add(key)
            self._project_config_warning_keys = emitted
            return result.parser

        _config = self._config.split('?')

        cfg = self._resolve_config_path(_config[0])

        parser = CaseSensitiveRawConfigParser(allow_no_value=True)
        from wepppy.nodb.project_config_reader import read_legacy_config_files
        read_legacy_config_files(parser, self._resolve_defaults_path(), cfg, wd=self.wd)

        if len(_config) == 2:
            overrides = _config[1].split('&')
            overrides_d = {}
            for override in overrides:
                key, value = override.split('=')
                section, name = key.split(':')
                from wepppy.cligen_selection import reject_overrides
                reject_overrides((key,))

                if section not in overrides_d:
                    overrides_d[section] = {}
                overrides_d[section][name] = value

            parser.read_dict(overrides_d)

        return parser

    @property
    def project_config_status(self) -> ProjectConfigStatus:
        """Return read-only status from the latest project-config resolution."""

        return getattr(
            self,
            '_project_config_status',
            ProjectConfigStatus('legacy', self.wd, None, False, False),
        )

    def _resolve_config_path(self, filename: str) -> str:
        path = Path(filename)
        if not path.suffix:
            path = path.with_suffix('.cfg')
        if path.is_absolute():
            return str(path)

        candidate = Path(self.wd) / path.name
        if candidate.exists():
            return str(candidate)

        nested = Path(_config_dir) / path
        if nested.exists():
            return str(nested)

        fallback = Path(_config_dir) / path.name
        return str(fallback)

    def _resolve_defaults_path(self) -> str:
        return resolve_defaults_path(self.wd)

    def _load_mods(self):
        config_parser = self._configparser
        mods = self.config_get_raw('nodb', 'mods')

        if mods is not None:
            mods = ast.literal_eval(mods)

        self._mods = mods

    def trigger(self, evt):
        # TODO: refactor to use reflection to get NoDbBase subclasses in wepppy.nodb.mods
        # and call on(evt) if the subclass name is in self.mods
        assert isinstance(evt, TriggerEvents)
        import wepppy.nodb.mods

        from wepppy.nodb.mods.baer import Baer
        from wepppy.nodb.mods.disturbed import Disturbed
        from wepppy.nodb.mods.revegetation import Revegetation
        from wepppy.nodb.mods.rred import Rred
        from wepppy.nodb.mods.shrubland import Shrubland

        if 'lt' in self.mods:
            from wepppy.nodb.mods.locations import LakeTahoe
            lt = LakeTahoe.getInstance(self.wd)
            lt.on(evt)

        if 'general' in self.mods:
            from wepppy.nodb.mods.locations import GeneralMod
            general = GeneralMod.getInstance(self.wd)
            general.on(evt)

        if 'baer' in self.mods:
            baer = Baer.getInstance(self.wd)
            baer.on(evt)

        if 'disturbed' in self.mods:
            disturbed = Disturbed.getInstance(self.wd)
            disturbed.on(evt)

        if 'revegetation' in self.mods:
            reveg = Revegetation.getInstance(self.wd)
            reveg.on(evt)

        if 'rred' in self.mods:
            rred = Rred.getInstance(self.wd)
            rred.on(evt)

        if 'shrubland' in self.mods:
            shrubland = Shrubland.getInstance(self.wd)
            shrubland.on(evt)

    @property
    def mods(self):
        return self._mods

    @property
    def dem_dir(self):
        return _join(self.wd, 'dem')

    @property
    def topaz_wd(self):
        return _join(self.wd, 'dem', 'topaz')

    @property
    def taudem_wd(self):
        return _join(self.wd, 'dem', 'taudem')

    @property
    def wbt_wd(self):
        return _join(self.wd, 'dem', 'wbt')

    @property
    def wat_dir(self):
        return _join(self.wd, 'watershed')

    @property
    def wat_js(self):
        return _join(self.wd, 'watershed', 'wat.json')

    @property
    def cli_dir(self):
        return _join(self.wd, 'climate')

    @property
    def wepp_dir(self):
        return _join(self.wd, 'wepp')

    @property
    def runs_dir(self):
        return _join(self.wd, 'wepp', 'runs')
    
    @property
    def output_dir(self):
        return _join(self.wd, 'wepp', 'output')

    @property
    def wepp_interchange_dir(self):
        return _join(self.wd, 'wepp', 'output', 'interchange')
    
    @property
    def fp_runs_dir(self):
        return _join(self.wd, 'wepp', 'flowpaths', 'runs')

    @property
    def fp_output_dir(self):
        return _join(self.wd, 'wepp', 'flowpaths', 'output')

    @property
    def plot_dir(self):
        return _join(self.wd, 'wepp', 'plots')

    @property
    def stats_dir(self):
        return _join(self.wd, 'wepp', 'stats')

    @property
    def export_dir(self):
        return _join(self.wd, 'export')

    @property
    def export_winwepp_dir(self):
        return _join(self.wd, 'export', 'winwepp')

    @property
    def export_arc_dir(self):
        return _join(self.wd, 'export', 'arcmap')

    @property
    def export_legacy_arc_dir(self):
        return _join(self.wd, 'export', 'legacy_arcmap')

    @property
    def observed_dir(self):
        return _join(self.wd, 'observed')

    @property
    def observed_fn(self):
        return _join(self.observed_dir, 'observed.csv')

    @property
    def ash_dir(self):
        return _join(self.wd, 'ash')

    @property
    def wmesque_version(self) -> int:
        return self.config_get_int('wmesque', 'version', 1)

    @property
    def wmesque_endpoint(self) -> None|str:
        return self.config_get_str('wmesque', 'endpoint', None)


def _iter_nodb_subclasses() -> Iterator[type['NoDbBase']]:
    seen: set[type['NoDbBase']] = set()
    stack: list[type['NoDbBase']] = [NoDbBase]
    while stack:
        cls = stack.pop()
        for subcls in cls.__subclasses__():
            if subcls not in seen:
                seen.add(subcls)
                stack.append(subcls)
                yield subcls

def iter_nodb_mods_subclasses() -> Iterator[tuple[str, type['NoDbBase']]]:
    """Yield ``(mod_name, subclass)`` pairs for all NoDb mod controllers."""

    seen: set[type['NoDbBase']] = set()
    stack: list[type['NoDbBase']] = [NoDbBase]
    while stack:
        cls = stack.pop()
        for subcls in cls.__subclasses__():
            if subcls not in seen:
                seen.add(subcls)
                stack.append(subcls)
                _module = subcls.__module__
                if 'mods' in _module:
                    yield subcls.filename.removesuffix('.nodb'), subcls


def clear_locks(runid: str, pup_relpath: Optional[str] = None) -> list[str]:
    """Clear Redis-backed locks for ``runid`` (optionally scoped to ``pup_relpath``)."""

    lock_client = _ensure_redis_lock_client()

    cleared: list[str] = []
    seen: set[str] = set()

    def _record(relpath: str):
        field_name = f'locked:{relpath}'
        if field_name not in seen:
            seen.add(field_name)
            cleared.append(field_name)

    scope = None
    if pup_relpath:
        scope = pup_relpath.rstrip(os.sep)
        if scope == '.':
            scope = None

    hashmap = lock_client.hgetall(runid)

    for lock_key, v in hashmap.items():
        if not lock_key.startswith('locked:'):
            continue

        rel_path = lock_key.split('locked:', 1)[1]
        if not _matches_scope(rel_path, scope):
            continue

        if v != 'false':
            lock_client.hset(runid, lock_key, 'false')
        lock_client.delete(_lock_key_for(runid, rel_path))
        _record(rel_path)

    pattern = f'{LOCK_KEY_PREFIX}:{runid}:*'
    for distributed_key in lock_client.scan_iter(match=pattern):
        rel_path = _relpath_from_lock_key(runid, distributed_key)
        if not _matches_scope(rel_path, scope):
            continue
        lock_client.delete(distributed_key)
        field = f'locked:{rel_path}'
        lock_client.hset(runid, field, 'false')
        _record(rel_path)

    return cleared


def lock_statuses(runid: str) -> defaultdict[str, bool]:
    """
    Return the lock status for each known `.nodb` file under the run.
    Distributed locks (SETNX keys) are considered the source of truth; legacy
    `locked:*` hash fields are normalized as needed for compatibility.
    """
    lock_client = _ensure_redis_lock_client()

    statuses = defaultdict(bool)

    # distributed locks are authoritative
    active_norm_paths: dict[str, str] = {}
    pattern = f'{LOCK_KEY_PREFIX}:{runid}:*'
    for distributed_key in lock_client.scan_iter(match=pattern):
        rel_path = _relpath_from_lock_key(runid, distributed_key)
        statuses[rel_path] = True
        active_norm_paths[_normalize_lock_relpath(rel_path)] = rel_path

    # legacy hash flags are kept for UI compatibility
    hashmap = lock_client.hgetall(runid)
    for lock_key, v in hashmap.items():
        if lock_key.startswith('locked:'):
            filename = lock_key.split('locked:')[1]
            norm = _normalize_lock_relpath(filename)
            if norm in active_norm_paths:
                # already marked as active from the distributed lock
                continue

            locked = False
            if v == 'true':
                locked = True
            elif v not in (None, 'false'):
                payload = _parse_lock_payload(v)
                if payload.get('expires_at'):
                    try:
                        locked = int(payload['expires_at']) > int(time())
                    except (TypeError, ValueError):
                        locked = bool(payload.get('token'))
                else:
                    locked = bool(payload.get('token'))

            if locked:
                # Mirror authoritative state; if distributed lock is gone, clear stale flag.
                if norm not in active_norm_paths:
                    lock_client.hset(runid, lock_key, 'false')
                    locked = False

            statuses[filename] = locked

    return statuses


def clear_nodb_file_cache(
    runid: str,
    pup_relpath: Optional[str] = None,
    *,
    wd_override: str | os.PathLike[str] | None = None,
) -> list[Path]:
    """Clear Redis cache entries for `.nodb` files under a run (optionally scoped)."""
    redis_cache_client = _ensure_redis_nodb_cache_client()

    if wd_override is None:
        from wepppy.weppcloud.utils.helpers import get_wd

        wd = Path(get_wd(runid)).resolve()
    else:
        wd = Path(wd_override).resolve()
    if not wd.exists():
        raise FileNotFoundError(f'Working directory not found for runid {runid}: {wd}')

    def _validate_relpath(relpath: str) -> Path:
        candidate = Path(relpath)
        if candidate.is_absolute():
            raise ValueError(f"pup_relpath must be relative to the run root: {relpath}")
        if any(part == '..' for part in candidate.parts):
            raise ValueError(f"pup_relpath cannot traverse outside the run root: {relpath}")
        target = (wd / candidate).resolve()
        if target != wd and wd not in target.parents:
            raise ValueError(f"pup_relpath resolves outside the run root: {relpath}")
        return target

    def _gather_filesystem_nodbs(root: Path) -> set[Path]:
        paths: set[Path] = set()
        if root.is_file() and root.suffix == '.nodb':
            paths.add(root)
            return paths

        if not root.exists():
            return paths

        if root.is_dir():
            for path in root.rglob('*.nodb'):
                paths.add(path)

        return paths

    def _gather_cached_paths(prefix_root: Path) -> set[Path]:
        paths: set[Path] = set()
        prefix = str(prefix_root)
        raw_keys: set[str] = set()

        # include keys that match the directory prefix as well as a direct file
        patterns = [prefix, f"{prefix}{os.sep}*"]
        for pattern in patterns:
            try:
                for key in redis_cache_client.scan_iter(match=f"{pattern}"):
                    if isinstance(key, bytes):
                        key = key.decode('utf-8')
                    raw_keys.add(key)
            except redis.exceptions.RedisError as exc:
                logging.error(f'Error scanning NoDb cache keys with pattern {pattern}: {exc}')
                return paths

        for key in raw_keys:
            path = Path(key)
            # only keep entries that remain within the run root
            try:
                path.relative_to(wd)
            except ValueError:
                continue
            if path.suffix == '.nodb':
                paths.add(path)

        return paths

    nodb_paths: set[Path] = set()

    if pup_relpath:
        scoped_root = _validate_relpath(pup_relpath)
        nodb_paths.update(_gather_filesystem_nodbs(scoped_root))
        nodb_paths.update(_gather_cached_paths(scoped_root))
    else:
        # Top-level `.nodb` files (e.g., wepp.nodb, soils.nodb)
        nodb_paths.update(wd.glob('*.nodb'))

        # Immediate subdirectories (excluding `_pups`, handled below)
        for child in wd.glob('*/*.nodb'):
            if '_pups' in child.parts:
                continue
            nodb_paths.add(child.resolve())

        # Recursive search within `_pups` hierarchy, tracking relative paths
        pups_dir = wd / '_pups'
        if pups_dir.is_dir():
            nodb_paths.update(path.resolve() for path in pups_dir.rglob('*.nodb'))

        # Also include any cached entries that might remain for deleted nodb files
        nodb_paths.update(_gather_cached_paths(wd))

    cleared = []
    for nodb_path in sorted(nodb_paths):
        cache_key = str(nodb_path)
        try:
            removed = redis_cache_client.delete(cache_key)
        except redis.exceptions.RedisError as exc:
            logging.error(f'Error clearing NoDb cache for {cache_key}: {exc}')
            continue

        if removed:
            try:
                cleared.append(nodb_path.relative_to(wd))
            except ValueError:
                cleared.append(nodb_path)

    return cleared


def cleanup_all_nodb_instances() -> None:
    """Global cleanup function for all NoDb instances and their QueueListeners."""
    try:
        # Import all NoDb controller classes and clean them up
        from wepppy.nodb.core import Climate, Wepp, Watershed, Landuse, Soils
        from wepppy.nodb.mods import Disturbed
        
        # Clean up all controller types
        for controller_class in [NoDbBase, Climate, Wepp, Watershed, Landuse, Soils, Disturbed]:
            try:
                controller_class.cleanup_all_instances()
            except Exception:
                # Cleanup boundary: ignore errors, but keep a breadcrumb for debugging.
                logging.getLogger(__name__).debug(
                    "cleanup_all_nodb_instances: cleanup failed for %s",
                    getattr(controller_class, "__name__", str(controller_class)),
                    exc_info=True,
                )
    except Exception:
        # Cleanup boundary: ignore errors, but keep a breadcrumb for debugging.
        logging.getLogger(__name__).debug(
            "cleanup_all_nodb_instances: cleanup failed",
            exc_info=True,
        )


# Register global cleanup with atexit (runs after individual instance cleanups)
atexit.register(cleanup_all_nodb_instances)
