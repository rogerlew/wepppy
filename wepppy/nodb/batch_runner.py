"""NoDb scaffolding for the Batch Runner feature."""

from __future__ import annotations

from wepppy.observability.safe_traceback import safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WORKER

from datetime import datetime, timezone
import errno
from glob import escape as glob_escape, glob
import hashlib
import json
import os
import logging
from os.path import exists as _exists
from os.path import join as _join
from os.path import split as _split

import re
from copy import deepcopy
from contextlib import ExitStack
from pathlib import Path
import shutil
import tempfile
import time

import jsonpickle
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Mapping, ClassVar, Sequence, Literal

from wepppy.microservices.vector_retention_lifecycle import retained_tree_operation, retained_tree_repair_pending
from wepppy.all_your_base.geo import raster_stacker
from wepppy.topo.watershed_collection import WatershedCollection, WatershedFeature
from wepppy.weppcloud.utils.helpers import get_batch_root_dir, get_wd

from wepppy.nodb.core import (
    Climate,
    Landuse,
    Ron,
    Soils,
    Watershed,
    Wepp,
)
from wepppy.nodb.core.climate import ClimateStationMode
from wepppy.nodb.mods.openet.openet_ts import OpenET_TS
from wepppy.nodb.mods.rap.rap_ts import RAP_TS
from wepppy.nodb.mods.ash_transport import Ash
from wepppy.query_engine import request_catalog_refresh
from wepppy.nodb.wepp_nodb_post_utils import (
    ensure_hillslope_interchange,
    ensure_totalwatsed3,
    ensure_watershed_interchange,
)
from wepppy.runtime_paths.errors import NoDirError
from wepppy.runtime_paths.fs import resolve as nodir_resolve
from wepppy.runtime_paths.paths import NODIR_ROOTS
from wepppy.runtime_paths.thaw_freeze import (
    clear_runtime_locks_for_scope as nodir_clear_runtime_locks_for_scope,
    maintenance_lock as nodir_maintenance_lock,
    maintenance_lock_scope_token as nodir_maintenance_lock_scope_token,
)


from ._derived_build import finalize as finalize_derived_build
from .base import NoDbBase, TriggerEvents, nodb_setter, clear_nodb_file_cache, clear_locks, lock_statuses
from wepppy.query_engine.catalog_refresh import redisprep_snapshot_guard, invalidate_catalog_incarnation
from .redis_prep import RedisPrep, TaskEnum


__all__ = [
    'BatchRunner',
]

_SBS_UPDATE_UNSET = object()
_BATCH_LOCK_SCOPE: Literal["effective_root_path"] = "effective_root_path"
_BATCH_LOCK_RETRY_ATTEMPTS = 3
_BATCH_LOCK_RETRY_SECONDS = 1.0
_MISSING_STATE_VALUE = object()
_CLIMATE_STATION_ATTRIBUTES = frozenset({"_climatestation", "_climatestation_mode"})
_CURRENT_CLIMATE_STATION_MODE_TYPE = (
    f"{ClimateStationMode.__module__}.{ClimateStationMode.__qualname__}"
)
_LEGACY_CLIMATE_STATION_MODE_TYPE = "wepppy.nodb.climate.ClimateStationMode"


def _is_valid_batch_leaf_runid(runid: str) -> bool:
    return bool(runid) and runid not in {".", ".."} and "/" not in runid and "\\" not in runid and "\x00" not in runid


def _coerce_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes", "on"}:
            return True
        if lowered in {"false", "0", "no", "off"}:
            return False
    raise ValueError(f"Invalid boolean value: {value!r}")


def _rmtree_with_retry(
    path: str | Path,
    *,
    retries: int = 3,
    delay_seconds: float = 0.25,
) -> None:
    path_obj = Path(path)
    for attempt in range(1, max(1, retries) + 1):
        try:
            shutil.rmtree(path_obj)
            return
        except FileNotFoundError:
            return
        except OSError as exc:
            retryable = exc.errno in {errno.ENOTEMPTY, errno.EBUSY}
            if not retryable or attempt >= retries:
                raise
            time.sleep(delay_seconds * attempt)


def _reset_run_workspace(runid_wd: str | Path, logger: logging.Logger) -> None:
    """Move an existing run workspace aside, then clean it up best-effort.

    Renaming first avoids partially deleting the active target path when
    concurrent background writers recreate files during recursive cleanup.
    """

    run_dir = Path(runid_wd)
    if not run_dir.exists():
        return

    stale_dir = run_dir.with_name(
        f"{run_dir.name}.stale.{int(time.time() * 1000)}.{os.getpid()}"
    )
    try:
        os.replace(run_dir, stale_dir)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise RuntimeError(
            f"workspace reset rename failed for {run_dir}: {exc}"
        ) from exc

    try:
        _rmtree_with_retry(stale_dir)
    except OSError as exc:
        # Boundary catch: stale workspace cleanup should not fail the new run.
        logger.warning(
            "workspace reset: deferred cleanup failed for %s (%s); leaving stale dir in place",
            stale_dir,
            exc,
        )


def _clear_batch_leaf_nodb_state(runid: str, logger: logging.Logger) -> Tuple[str, ...]:
    logger.info(f'clearing NoDb cache and non-climate locks for runid: {runid}')
    clear_nodb_file_cache(runid)
    logger.info('cleared NoDb file cache')
    try:
        locks_cleared = []
        # Climate can also have a standalone/UI writer without directory-root
        # ownership. Never revoke its live token during automatic batch startup.
        for relpath, locked in lock_statuses(runid).items():
            if locked and relpath.endswith(".nodb") and Path(relpath).name != "climate.nodb":
                locks_cleared.extend(clear_locks(runid, pup_relpath=relpath))
    except RuntimeError as exc:
        logger.warning(f'failed to clear NoDb locks for {runid}: {exc}')
        return ()

    logger.info(f'cleared NoDb locks: {locks_cleared}')
    return tuple(locks_cleared) if locks_cleared else ()


def _require_directory_root(wd: str, root: str) -> None:
    resolved = nodir_resolve(wd, root, view="effective")
    if resolved is not None and getattr(resolved, "form", "dir") != "dir":
        raise NoDirError(
            http_status=409,
            code="NODIR_ARCHIVE_ACTIVE",
            message=f"{root} root is archive-backed; directory root required",
        )


def _run_with_directory_root_lock(
    wd: str,
    root: str,
    callback,
    *,
    purpose: str,
):
    retry_attempts = max(1, int(_BATCH_LOCK_RETRY_ATTEMPTS))
    retry_delay_seconds = max(0.0, float(_BATCH_LOCK_RETRY_SECONDS))

    for attempt in range(1, retry_attempts + 1):
        _require_directory_root(wd, root)
        try:
            scope_token = nodir_maintenance_lock_scope_token(
                wd,
                root,
                scope=_BATCH_LOCK_SCOPE,
            )
            with nodir_maintenance_lock(
                wd,
                root,
                purpose=purpose,
                scope=_BATCH_LOCK_SCOPE,
                scope_token=scope_token,
            ):
                _require_directory_root(wd, root)
                return callback()
        except NoDirError as exc:
            if exc.code != "NODIR_LOCKED" or attempt >= retry_attempts:
                raise
            time.sleep(retry_delay_seconds * attempt)



def _run_with_climate_leaf_lock(wd: str, callback, *, purpose: str):
    """Exclude duplicate startup and builds across a climate-root replacement.

    Retain the effective-root guard and also guard its lexical path when a
    managed projection resolves elsewhere. Reset can change the effective path.
    Retry acquisition only; a callback failure must never replay the leaf.
    """
    lexical = os.path.normcase(os.path.normpath(os.path.abspath(_join(wd, "climate"))))
    effective = nodir_maintenance_lock_scope_token(wd, "climate", scope=_BATCH_LOCK_SCOPE)
    scope_tokens = tuple(sorted({lexical, effective}))
    attempts = max(1, int(_BATCH_LOCK_RETRY_ATTEMPTS))
    delay = max(0.0, float(_BATCH_LOCK_RETRY_SECONDS))
    for attempt in range(1, attempts + 1):
        with ExitStack() as stack:
            try:
                for token in scope_tokens:
                    stack.enter_context(nodir_maintenance_lock(
                        wd, "climate", purpose=purpose, scope=_BATCH_LOCK_SCOPE,
                        scope_token=token,
                    ))
            except NoDirError as exc:
                stack.close()
                if exc.code != "NODIR_LOCKED" or attempt >= attempts:
                    raise
                time.sleep(delay * attempt)
                continue
            return callback()


def _build_climate_at_mutation_boundary(runid: str, wd: str) -> Climate:
    clear_nodb_file_cache(runid, pup_relpath="climate.nodb")
    current_climate = Climate.getInstance(wd)
    current_climate.build()
    return current_climate


def _run_with_directory_roots_lock(
    wd: str,
    roots: Sequence[str],
    callback,
    *,
    purpose: str,
):
    lock_roots = tuple(sorted({str(root) for root in roots}))
    retry_attempts = max(1, int(_BATCH_LOCK_RETRY_ATTEMPTS))
    retry_delay_seconds = max(0.0, float(_BATCH_LOCK_RETRY_SECONDS))

    for attempt in range(1, retry_attempts + 1):
        for root in lock_roots:
            _require_directory_root(wd, root)
        try:
            with ExitStack() as stack:
                for root in lock_roots:
                    scope_token = nodir_maintenance_lock_scope_token(
                        wd,
                        root,
                        scope=_BATCH_LOCK_SCOPE,
                    )
                    stack.enter_context(
                        nodir_maintenance_lock(
                            wd,
                            root,
                            purpose=f"{purpose}/{root}",
                            scope=_BATCH_LOCK_SCOPE,
                            scope_token=scope_token,
                        )
                    )
                for root in lock_roots:
                    _require_directory_root(wd, root)
                return callback()
        except NoDirError as exc:
            if exc.code != "NODIR_LOCKED" or attempt >= retry_attempts:
                raise
            if retry_delay_seconds > 0:
                time.sleep(retry_delay_seconds * attempt)


def _nodb_state_payload(document: Dict[str, Any]) -> Dict[str, Any]:
    state = document.get("py/state")
    if isinstance(state, dict):
        return state
    return document


def _load_nodb_document(path: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fp:
        document = json.load(fp)
    if not isinstance(document, dict):
        raise ValueError(f"NoDb payload must be an object: {path}")
    state = _nodb_state_payload(document)
    if not isinstance(state, dict):
        raise ValueError(f"NoDb state payload must be an object: {path}")
    return document, state


def _write_nodb_document(path: Path, document: Dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as fp:
        json.dump(document, fp)
        fp.flush()
        os.fsync(fp.fileno())


def _json_clone(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _serialized_climate_station_mode_value(value: Any) -> Optional[int]:
    if type(value) is int:
        return value
    if not isinstance(value, dict):
        return None

    reduce_payload = value.get("py/reduce")
    if not isinstance(reduce_payload, list) or len(reduce_payload) not in {2, 5}:
        return None
    enum_constructor = reduce_payload[0]
    if not isinstance(enum_constructor, dict) or set(enum_constructor) != {"py/type"}:
        return None
    enum_type = enum_constructor["py/type"]
    supported_shape = (
        enum_type == _CURRENT_CLIMATE_STATION_MODE_TYPE
        and len(reduce_payload) == 2
    ) or (
        enum_type == _LEGACY_CLIMATE_STATION_MODE_TYPE
        and len(reduce_payload) == 5
        and all(item is None for item in reduce_payload[2:])
    )
    if not supported_shape:
        return None
    enum_args = reduce_payload[1]
    if not isinstance(enum_args, dict) or set(enum_args) != {"py/tuple"}:
        return None
    tuple_payload = enum_args.get("py/tuple")
    if not isinstance(tuple_payload, list) or len(tuple_payload) != 1:
        return None
    enum_value = tuple_payload[0]
    return enum_value if type(enum_value) is int else None


def _base_project_resync_attributes(
    filename: str,
    attributes: Sequence[str],
    base_state: Mapping[str, Any],
    run_state: Mapping[str, Any],
) -> Tuple[str, ...]:
    if filename != Climate.filename:
        return tuple(attributes)

    base_station = base_state.get("_climatestation", _MISSING_STATE_VALUE)
    run_station = run_state.get("_climatestation", _MISSING_STATE_VALUE)
    base_station_mode = _serialized_climate_station_mode_value(
        base_state.get("_climatestation_mode", _MISSING_STATE_VALUE)
    )
    run_station_mode = _serialized_climate_station_mode_value(
        run_state.get("_climatestation_mode", _MISSING_STATE_VALUE)
    )
    runtime_station_resolved = (
        base_station is None
        and base_station_mode == ClimateStationMode.FindClosestAtRuntime.value
        and isinstance(run_station, str)
        and bool(run_station.strip())
        and run_station_mode == ClimateStationMode.Closest.value
    )
    if not runtime_station_resolved:
        return tuple(attributes)

    return tuple(attr for attr in attributes if attr not in _CLIMATE_STATION_ATTRIBUTES)


class BatchRunner(NoDbBase):
    """NoDb controller for batch runner state."""

    __name__ = "BatchRunner"
    filename = "batch_runner.nodb"

    RESOURCE_WATERSHED: ClassVar[str] = "watershed_geojson"

    DEFAULT_TASKS: ClassVar[Tuple[TaskEnum, ...]] = (
        TaskEnum.if_exists_rmtree,
        TaskEnum.fetch_dem,
        TaskEnum.build_channels,
        TaskEnum.find_outlet,
        TaskEnum.build_subcatchments,
        TaskEnum.abstract_watershed,
        TaskEnum.build_landuse,
        TaskEnum.build_soils,
        TaskEnum.build_climate,
        TaskEnum.fetch_rap_ts,
        TaskEnum.fetch_openet_ts,
        TaskEnum.run_wepp_hillslopes,
        TaskEnum.run_wepp_watershed,
        TaskEnum.run_watar,
        TaskEnum.run_omni_scenarios,
        TaskEnum.run_omni_contrasts,
    )

    def __init__(self, wd: str, batch_config: str, base_config: str):
        super().__init__(wd, batch_config)
        with self.locked():
            self._base_config = base_config
            self._geojson_state = None
            self._runid_template_state = None
            self._base_wd = os.path.join(self.wd, "_base")
            self._sbs_map: Optional[str] = None
            self._sbs_map_metadata: Optional[Dict[str, Any]] = None
            self._run_directives = {task: True for task in self.DEFAULT_TASKS}
            self._run_directives[TaskEnum.if_exists_rmtree] = False
            self._rq_job_ids: Dict[str, str] = {}

        self._init_base_project()

        os.makedirs(self.batch_runs_dir, exist_ok=True)
        os.makedirs(self.resources_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)

    def __getstate__(self):
        """
        serialize _run_directives keys to strings to make deserialization easier
        """

        state = super().__getstate__()
        directives = state.get('_run_directives')

        if directives:
            storable_directives = {
                (k.value if isinstance(k, TaskEnum) else str(k)): v
                for k, v in directives.items()
            }
            state['_run_directives'] = storable_directives
            
        return state

    @classmethod
    def _post_instance_loaded(cls, instance):
        """
        deserialize _run_directives keys from strings to TaskEnum
        """
        instance = super()._post_instance_loaded(instance)
        if not hasattr(instance, "_rq_job_ids") or instance._rq_job_ids is None:
            instance._rq_job_ids = {}
        if instance._run_directives:
            instance._run_directives = {
                TaskEnum(k): v for k, v in instance._run_directives.items()
            }
        else:
            instance._run_directives = {}
        for task in cls.DEFAULT_TASKS:
            instance._run_directives.setdefault(task, True)
        return instance

    # ------------------------------------------------------------------
    # run directives
    # ------------------------------------------------------------------
    @property
    def run_directives(self) -> Dict[TaskEnum, bool]:
        return self._run_directives

    def is_task_enabled(self, task: TaskEnum) -> bool:
        return bool(self._run_directives.get(task, True))

    @property
    def rq_job_ids(self) -> Dict[str, str]:
        return deepcopy(self._rq_job_ids) if self._rq_job_ids else {}

    def set_rq_job_id(self, key: str, job_id: Optional[str]) -> None:
        if not key:
            return
        with self.locked():
            if not self._rq_job_ids:
                self._rq_job_ids = {}
            if job_id:
                self._rq_job_ids[key] = job_id
            else:
                self._rq_job_ids.pop(key, None)

    def set_rq_job_id_fresh(self, key: str, job_id: Optional[str]) -> None:
        """Publish one receipt from current durable state under the NoDb lock."""
        if not key:
            return
        with self.locked(validate_on_success=False):
            self.recover_mutation_state()
            if not self._rq_job_ids:
                self._rq_job_ids = {}
            if job_id:
                self._rq_job_ids[key] = job_id
            else:
                self._rq_job_ids.pop(key, None)

    def update_run_directives(self, directives: Mapping[str, Any]) -> Dict[TaskEnum, bool]:
        
        if not isinstance(directives, Mapping):
            self.logger.warning(f"Invalid directives type: {type(directives)}")
            
        with self.locked():
            for raw_key, value in directives.items():
                try:
                    task = TaskEnum(raw_key)
                except ValueError:
                    self.logger.warning(f"Unrecognized task directive key: {raw_key}: {value}")
                    continue

                try:
                    coerced_value = _coerce_bool(value)
                except ValueError:
                    self.logger.warning(f"Invalid task directive value: {raw_key}: {value}")
                    continue

                if task in self._run_directives:
                    self._run_directives[task] = coerced_value
                    self.logger.info(f"Updated task directive: {task} = {coerced_value}")

        return deepcopy(self._run_directives)

    # ------------------------------------------------------------------
    # project runner
    # ------------------------------------------------------------------
    def _get_run_logger(self, _runid):
        log_path = os.path.join(self.logs_dir, f"batch_runner_{_runid}.log")
        logger = logging.getLogger(f"batch.{self.batch_name}.{_runid}")
        logger.setLevel(logging.DEBUG)
        if logger.hasHandlers():
            logger.handlers.clear()
        handler = logging.FileHandler(log_path, mode='a')
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.info(f"Logger initialized for runid: {_runid}")
        return logger

    def run_batch_hillslopes(
        self,
        watershed_feature: WatershedFeature,
        job_id: Optional[str] = None,
    ) -> Tuple[str, ...]:
        wd = get_wd(f'batch;;{self.batch_name};;{watershed_feature.runid}')
        return _run_with_climate_leaf_lock(
            wd,
            lambda: self._run_batch_hillslopes_owned(watershed_feature, job_id=job_id),
            purpose="batch-run-hillslopes",
        )

    def _run_batch_hillslopes_owned(
        self,
        watershed_feature: WatershedFeature,
        job_id: Optional[str] = None,
    ) -> Tuple[str, ...]:
        runid = f'batch;;{self.batch_name};;{watershed_feature.runid}'
        runid_wd = get_wd(runid)

        # setup file logger for this run
        logger = self._get_run_logger(watershed_feature.runid)
        logger.info(f"Starting batch run for runid: {runid}")
        if job_id:
            logger.info(f"RQ jobid: {job_id}")

        base_wd = self.base_wd
        logger.info(f'base_wd: {base_wd}')
        with redisprep_snapshot_guard(runid_wd):
            reset_requested = self.is_task_enabled(TaskEnum.if_exists_rmtree)
            target_path = Path(runid_wd)
            stale_workspaces = tuple(target_path.parent.glob(f"{glob_escape(target_path.name)}.stale.*"))
            repair_pending = retained_tree_repair_pending(
                target_path, "batch_leaf_copy", recovery_paths=stale_workspaces,
            )
            init_required = reset_requested or repair_pending or not os.path.exists(runid_wd)
            if init_required:
                with retained_tree_operation(
                    target_path, source=Path(base_wd),
                    project_keys=(f"run:batch;;{self.batch_name};;_base", f"run:{runid}"),
                    operation="batch_leaf_copy", recovery_paths=stale_workspaces,
                ) as retention_operation:
                    retention_operation.checkpoint()
                    if os.path.exists(runid_wd):
                        logger.info(f'removing existing runid_wd: {runid_wd}')
                        if retention_operation.repair_pending:
                            # An interrupted copy has not completed attribution;
                            # retaining it as stale would create unadmitted bytes.
                            shutil.rmtree(runid_wd)
                        else:
                            _reset_run_workspace(runid_wd, logger)
                            retention_operation.sync_paths += tuple(
                                target_path.parent.glob(f"{glob_escape(target_path.name)}.stale.*")
                            )
                    retention_operation.checkpoint()
                    logger.info(f'copying base project to runid_wd: {runid_wd}')
                    shutil.copytree(base_wd, runid_wd)

            logger.info(f'init_required: {init_required}')
            prep = None
            locks_cleared = None
            if init_required:
                invalidate_catalog_incarnation(runid_wd)

                logger
                for nodb_fn in glob(_join(runid_wd, '*.nodb')):
                    with open(nodb_fn, 'r') as fp:
                        state = json.load(fp)
                    # Handle both old (flat) and new (py/state) jsonpickle formats
                    if 'py/state' in state:
                        state['py/state']['wd'] = runid_wd
                    else:
                        state['wd'] = runid_wd
                    with open(nodb_fn, 'w') as fp:
                        json.dump(state, fp)
                        fp.flush()
                        os.fsync(fp.fileno())

                locks_cleared = _clear_batch_leaf_nodb_state(runid, logger)

                try:
                    watershed_feature.save_geojson(_join(runid_wd, 'dem','target_watershed.geojson'))
                    if _exists(_join(runid_wd, 'dem','target_watershed.geojson')):
                        logger.info('saved watershed GeoJSON to dem/target_watershed.geojson')
                        ron = Ron.getInstance(runid_wd)
                        with ron.locked():
                            ron._boundary = f'/weppcloud/runs/batch;;{self.batch_name};;{watershed_feature.runid}/browse/dem/target_watershed.geojson'
                            ron._boundary_color = 'blue'
                            ron._boundary_name = 'target_watershed'

                except (OSError, ValueError, RuntimeError) as e:
                    logger.error(f"Failed to save GeoJSON: {e}")
            else:
                locks_cleared = _clear_batch_leaf_nodb_state(runid, logger)

            logger.info('getting RedisPrep instance')
            prep = RedisPrep.getInstance(runid_wd)
            logger.info(prep.timestamps_report())

            if init_required:
                logger.info(f'init_required: {init_required} removing all RedisPrep timestamps')
                prep.remove_all_timestamp()
                logger.info(prep.timestamps_report())

        self._resync_base_project_attributes_owned(runid_wd, prep, logger)

        logger.info('getting NoDb instances')
        ron = Ron.getInstance(runid_wd)
        watershed = Watershed.getInstance(runid_wd)
        landuse = Landuse.getInstance(runid_wd)
        soils = Soils.getInstance(runid_wd)
        wepp = Wepp.getInstance(runid_wd)
        
        if self.is_task_enabled(TaskEnum.fetch_dem) and prep[str(TaskEnum.fetch_dem)] is None:
            logger.info('fetching DEM')
            pad = 0.02
            bbox = watershed_feature.get_padded_bbox(pad=pad, output_crs="EPSG:4326")
            map_center = ((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)
            ron.set_map(bbox, center=map_center, zoom=11)
            ron.fetch_dem()
            self._maybe_init_sbs_map(ron, prep, logger)

        if self.is_task_enabled(TaskEnum.build_channels) and prep[str(TaskEnum.build_channels)] is None:
            logger.info(f'building channels')
            _run_with_directory_root_lock(
                runid_wd,
                "watershed",
                lambda: watershed.build_channels(),
                purpose="batch-run-build-channels",
            )

        if self.is_task_enabled(TaskEnum.find_outlet) and prep[str(TaskEnum.find_outlet)] is None:
            logger.info(f'finding outlet')
            _run_with_directory_root_lock(
                runid_wd,
                "watershed",
                lambda: watershed.find_outlet(watershed_feature),
                purpose="batch-run-find-outlet",
            )

        if self.is_task_enabled(TaskEnum.build_subcatchments) and prep[str(TaskEnum.build_subcatchments)] is None:
            logger.info(f'building subcatchments')
            _run_with_directory_root_lock(
                runid_wd,
                "watershed",
                lambda: watershed.build_subcatchments(),
                purpose="batch-run-build-subcatchments",
            )

        if self.is_task_enabled(TaskEnum.abstract_watershed) and prep[str(TaskEnum.abstract_watershed)] is None:
            logger.info(f'abstracting watershed')
            _run_with_directory_root_lock(
                runid_wd,
                "watershed",
                lambda: watershed.abstract_watershed(),
                purpose="batch-run-abstract-watershed",
            )

        if self.is_task_enabled(TaskEnum.build_landuse) and prep[str(TaskEnum.build_landuse)] is None:
            logger.info('building landuse')

            def build_landuse():
                if getattr(landuse, "_batch_user_defined_raw_digest", None):
                    _run_with_directory_root_lock(
                        runid_wd, "watershed", landuse.build,
                        purpose="batch-run-build-uploaded-landuse",
                    )
                else:
                    landuse.build()

            _run_with_directory_root_lock(
                runid_wd, "landuse", build_landuse, purpose="batch-run-build-landuse",
            )

        if self.is_task_enabled(TaskEnum.build_soils) and prep[str(TaskEnum.build_soils)] is None:
            logger.info(f'building soils')
            _run_with_directory_root_lock(
                runid_wd,
                "soils",
                lambda: soils.build(),
                purpose="batch-run-build-soils",
            )

        if self.is_task_enabled(TaskEnum.build_climate) and prep[str(TaskEnum.build_climate)] is None:
            logger.info(f'building climate')
            _require_directory_root(runid_wd, "climate")
            climate = _build_climate_at_mutation_boundary(runid, runid_wd)
        else:
            climate = Climate.getInstance(runid_wd)

        rap_ts = RAP_TS.tryGetInstance(runid_wd)
        logger.info(f'rap_ts: {rap_ts}')
        if rap_ts and self.is_task_enabled(TaskEnum.fetch_rap_ts) \
            and prep[str(TaskEnum.fetch_rap_ts)] is None:
            logger.info(f'fetching RAP TS')
            rap_ts.acquire_rasters(
                start_year=climate.observed_start_year,
                end_year=climate.observed_end_year,
            )
            logger.info(f'analyzing RAP TS')
            rap_ts.analyze()

        openet_ts = OpenET_TS.tryGetInstance(runid_wd)
        logger.info(f'openet_ts: {openet_ts}')
        if openet_ts and self.is_task_enabled(TaskEnum.fetch_openet_ts) \
            and prep[str(TaskEnum.fetch_openet_ts)] is None:
            logger.info('fetching OpenET TS')
            openet_ts.acquire_timeseries(
                start_year=climate.observed_start_year,
                end_year=climate.observed_end_year,
            )
            logger.info('analyzing OpenET TS')
            openet_ts.analyze()

        run_hillslopes = self.is_task_enabled(TaskEnum.run_wepp_hillslopes) \
            and prep[str(TaskEnum.run_wepp_hillslopes)] is None
        run_watershed = self.is_task_enabled(TaskEnum.run_wepp_watershed) \
            and prep[str(TaskEnum.run_wepp_watershed)] is None

        logger.info(f'run_hillslopes: {run_hillslopes}')
        logger.info(f'run_watershed: {run_watershed}')

        if run_hillslopes or run_watershed:
            from wepppy.nodb.core import forest
            forest.check_before_preparation(wepp)

        if run_hillslopes:
            logger.info('calling wepp.clean()')
            wepp.clean()

        if run_hillslopes or run_watershed:
            logger.info('calling wepp._check_and_set_baseflow_map()')
            wepp._check_and_set_baseflow_map()
            logger.info('calling wepp._check_and_set_phosphorus_map()')
            wepp._check_and_set_phosphorus_map()

        if run_hillslopes:
            logger.info('calling wepp.prep_hillslopes()')
            wepp.prep_hillslopes()
            logger.info('calling wepp.run_hillslopes()')
            wepp.run_hillslopes()

        if run_hillslopes or run_watershed:
            ensure_hillslope_interchange(
                wepp,
                climate,
                logger,
                watershed_pending=run_watershed,
            )

        return tuple(locks_cleared) if locks_cleared else ()

    def run_batch_watershed(
        self,
        watershed_feature: WatershedFeature,
        job_id: Optional[str] = None,
    ) -> None:
        """Resume watershed/downstream work using freshly hydrated leaf state."""
        runid = f'batch;;{self.batch_name};;{watershed_feature.runid}'
        runid_wd = get_wd(runid)
        logger = self._get_run_logger(watershed_feature.runid)
        logger.info("Starting watershed stage for %s (RQ %s)", runid, job_id)
        NoDbBase.cleanup_run_instances(runid_wd)
        prep = RedisPrep.getInstance(runid_wd)
        clear_nodb_file_cache(runid, pup_relpath="wepp.nodb")
        wepp = Wepp.getInstance(runid_wd)
        climate = Climate.getInstance(runid_wd)
        run_watershed = self.is_task_enabled(TaskEnum.run_wepp_watershed) \
            and prep[str(TaskEnum.run_wepp_watershed)] is None

        if run_watershed:
            logger.info('calling wepp.prep_watershed()')
            wepp.prep_watershed()
            logger.info('calling wepp.run_watershed()')
            wepp.run_watershed()  # also triggers post wepp processing
            ensure_totalwatsed3(wepp, climate, logger)
            ensure_watershed_interchange(
                wepp,
                climate,
                logger,
                cleanup_deferred_hillslope_sources=True,
            )
            request_catalog_refresh(runid_wd)

        clear_nodb_file_cache(runid, pup_relpath="ash.nodb")
        ash = Ash.tryGetInstance(runid_wd)
        if ash is not None and self.is_task_enabled(TaskEnum.run_watar) \
            and prep[str(TaskEnum.run_watar)] is None:
            self._run_watar_stage(runid_wd, prep, ash, wepp, climate, logger)


    def run_batch_project(
        self,
        watershed_feature: WatershedFeature,
        job_id: Optional[str] = None,
    ) -> Tuple[str, ...]:
        """Compatibility entry point for standalone scientific evidence scripts."""
        locks_cleared = self.run_batch_hillslopes(watershed_feature, job_id=job_id)
        self.run_batch_watershed(watershed_feature, job_id=job_id)
        return locks_cleared

    def _run_watar_stage(
        self,
        runid_wd: str,
        prep: RedisPrep,
        ash: Ash,
        wepp: Wepp,
        climate: Climate,
        logger: logging.Logger,
    ) -> None:
        required_tasks = (
            TaskEnum.run_wepp_hillslopes,
            TaskEnum.run_wepp_watershed,
        )
        missing_tasks = [task.value for task in required_tasks if prep[str(task)] is None]
        if missing_tasks:
            raise RuntimeError(
                "WATAR requires completed WEPP tasks: " + ", ".join(missing_tasks)
            )
        if climate.is_single_storm:
            raise RuntimeError("WATAR does not support single-storm climate runs")

        def _run() -> None:
            logger.info("ensuring WEPP interchange outputs before WATAR")
            ensure_hillslope_interchange(wepp, climate, logger)
            ensure_totalwatsed3(wepp, climate, logger)
            ensure_watershed_interchange(wepp, climate, logger)

            interchange_dir = Path(wepp.wepp_interchange_dir)
            required_files = (
                interchange_dir / "H.pass.parquet",
                interchange_dir / "H.wat.parquet",
                interchange_dir / "totalwatsed3.parquet",
            )
            missing_files = [str(path) for path in required_files if not path.exists()]
            if missing_files:
                raise RuntimeError(
                    "WATAR requires completed WEPP interchange artifacts: "
                    + ", ".join(missing_files)
                )

            logger.info("running WATAR and AshPost")
            ash.run_ash(
                str(ash.fire_date),
                float(ash.ini_white_ash_depth_mm),
                float(ash.ini_black_ash_depth_mm),
            )

        _run_with_directory_roots_lock(
            runid_wd,
            ("climate", "landuse", "watershed"),
            _run,
            purpose="batch-run-watar",
        )

    def clear_retry_runtime_locks(
        self,
        watershed_features: Iterable[WatershedFeature],
    ) -> List[Dict[str, Any]]:
        cleared: List[Dict[str, Any]] = []
        for watershed_feature in watershed_features:
            leaf_runid = str(watershed_feature.runid)
            if not _is_valid_batch_leaf_runid(leaf_runid):
                continue

            runid = f'batch;;{self.batch_name};;{leaf_runid}'
            runid_wd = get_wd(runid)
            for root in NODIR_ROOTS:
                try:
                    scope_token = nodir_maintenance_lock_scope_token(
                        runid_wd,
                        root,
                        scope=_BATCH_LOCK_SCOPE,
                    )
                    root_cleared = nodir_clear_runtime_locks_for_scope(
                        runid_wd,
                        root,
                        scope=_BATCH_LOCK_SCOPE,
                        scope_token=scope_token,
                    )
                except (RuntimeError, ValueError) as exc:
                    self.logger.warning(
                        "failed to clear runtime locks for %s/%s: %s",
                        runid,
                        root,
                        exc,
                    )
                    continue

                for status in root_cleared:
                    cleared.append(
                        {
                            **status,
                            "batch_leaf_runid": leaf_runid,
                            "composite_runid": runid,
                        }
                    )

        return cleared

    @property
    def batch_name(self) -> str:
        return os.path.basename(self.wd)

    @classmethod
    def getInstanceFromRunID(cls, runid, allow_nonexistent=False, ignore_lock=False):
        raise NotImplementedError("BatchRunner does not support getInstanceFromRunID")

    @classmethod
    def getInstanceFromBatchName(cls, batch_name: str) -> BatchRunner:
        batch_root_dir = get_batch_root_dir()
        batch_wd = _join(batch_root_dir, batch_name)
        if not _exists(batch_wd):
            raise FileNotFoundError(f"Batch '{batch_name}' does not exist. wd: {batch_wd}")
        return cls.getInstance(batch_wd)

    # ------------------------------------------------------------------
    # properties
    # ------------------------------------------------------------------
    def _maybe_init_sbs_map(self, ron: Ron, prep: RedisPrep, logger: logging.Logger) -> None:
        """
        If a configured SBS map exists, crop it to the DEM grid for this batch run
        and re-validate the mod so we avoid carrying the full raster in every run.
        """
        sbs_map = self._resolve_sbs_map_path(self.sbs_map) if self.sbs_map else ron.config_get_path('landuse', 'sbs_map')
        if not sbs_map:
            logger.info('No sbs_map configured; skipping SBS initialization')
            return

        logger.info(f'Initializing SBS map from {"batch override" if self.sbs_map else "config"}: {sbs_map}')

        mods = ron.mods or []
        mod_instance = None
        mod_label = None

        if 'disturbed' in mods:
            from wepppy.nodb.mods.disturbed import Disturbed
            mod_instance = Disturbed.getInstance(ron.wd)
            mod_label = 'disturbed'
        elif 'baer' in mods:
            from wepppy.nodb.mods.baer import Baer
            mod_instance = Baer.getInstance(ron.wd)
            mod_label = 'baer'
        else:
            logger.warning('sbs_map configured but no baer/disturbed mod enabled; skipping SBS initialization')
            return

        os.makedirs(mod_instance.baer_dir, exist_ok=True)
        sbs_basename = _split(sbs_map)[1]
        dest_path = _join(mod_instance.baer_dir, sbs_basename)

        tmp_download: Optional[str] = None
        source_path = sbs_map
        if sbs_map.startswith('http'):
            import requests

            tmp_dir = _join(mod_instance.baer_dir, '_tmp')
            os.makedirs(tmp_dir, exist_ok=True)
            tmp_download = _join(tmp_dir, sbs_basename)
            logger.info(f'Downloading SBS map from URL for cropping: {sbs_map}')

            with requests.get(sbs_map, stream=True, timeout=120) as resp:
                resp.raise_for_status()
                with open(tmp_download, 'wb') as fh:
                    for chunk in resp.iter_content(chunk_size=8192):
                        if chunk:
                            fh.write(chunk)
            source_path = tmp_download
        elif not _exists(source_path):
            raise FileNotFoundError(f"sbs_map path does not exist: {source_path}")

        source_equals_dest = os.path.abspath(source_path) == os.path.abspath(dest_path)
        crop_target = dest_path if not source_equals_dest else dest_path + '.cropped'

        if _exists(dest_path) and not source_equals_dest:
            try:
                os.remove(dest_path)
            except OSError as exc:
                logger.warning(f'Unable to remove existing SBS map before cropping ({dest_path}): {exc}')

        logger.info(f'Cropping SBS map to DEM grid: {source_path} -> {crop_target}')
        raster_stacker(source_path, ron.dem_fn, crop_target, resample='near')

        if source_equals_dest:
            os.replace(crop_target, dest_path)

        if tmp_download and _exists(tmp_download):
            try:
                os.remove(tmp_download)
            except OSError:
                pass

        if mod_label == 'disturbed':
            breaks = getattr(mod_instance, '_breaks', None)
            nodata_vals = getattr(mod_instance, '_nodata_vals', None)
            color_map = getattr(mod_instance, '_color_map', None)
            mode = getattr(mod_instance, '_sbs_mode', None)
            uniform_severity = getattr(mod_instance, '_uniform_severity', None)
            mod_instance.validate(
                sbs_basename,
                breaks=breaks,
                nodata_vals=nodata_vals,
                color_map=color_map,
                mode=mode,
                uniform_severity=uniform_severity,
            )
        else:
            mode = getattr(mod_instance, '_sbs_mode', None)
            uniform_severity = getattr(mod_instance, '_uniform_severity', None)
            mod_instance.validate(sbs_basename, mode=mode, uniform_severity=uniform_severity)

        prep.timestamp(TaskEnum.init_sbs_map)
        prep.has_sbs = True

    def _resolve_sbs_map_path(self, path: Optional[str]) -> Optional[str]:
        if path is None:
            return None
        if os.path.isabs(path):
            return path
        return os.path.join(self.wd, path)

    @property
    def sbs_map(self) -> Optional[str]:
        return getattr(self, '_sbs_map', None)

    @sbs_map.setter
    @nodb_setter
    def sbs_map(self, value: Optional[str]) -> None:
        self._sbs_map = value

    @property
    def sbs_map_metadata(self) -> Optional[Dict[str, Any]]:
        if getattr(self, '_sbs_map_metadata', None) is None:
            return None
        return deepcopy(self._sbs_map_metadata)

    @sbs_map_metadata.setter
    @nodb_setter
    def sbs_map_metadata(self, value: Optional[Dict[str, Any]]) -> None:
        self._sbs_map_metadata = deepcopy(value) if value is not None else None

    def apply_sbs_resource_update(
        self,
        *,
        sbs_map: Any = _SBS_UPDATE_UNSET,
        metadata: Any = _SBS_UPDATE_UNSET,
    ) -> None:
        """Apply SBS map path + metadata in one lock scope."""
        if sbs_map is _SBS_UPDATE_UNSET and metadata is _SBS_UPDATE_UNSET:
            return

        with self.locked():
            if sbs_map is not _SBS_UPDATE_UNSET:
                self._sbs_map = sbs_map
            if metadata is not _SBS_UPDATE_UNSET:
                self._sbs_map_metadata = deepcopy(metadata) if metadata is not None else None

    @property
    def base_wd(self) -> str:
        return os.path.join(self.wd, "_base")
    
    @property
    def base_config(self) -> Optional[str]:
        return self._base_config

    @base_config.setter
    def base_config(self, value: Optional[str]) -> None:
        self._base_config = value

    @property
    def batch_runs_dir(self) -> str:
        return os.path.join(self.wd, "runs")

    @property
    def resources_dir(self) -> str:
        return os.path.join(self.wd, "resources")
    
    @property
    def logs_dir(self) -> str:
        return os.path.join(self.wd, "logs")

    # ------------------------------------------------------------------
    # lifecycle helpers
    # ------------------------------------------------------------------
    def _init_base_project(self) -> None:
        from wepppy.nodb.core import Ron

        batch_name = self.batch_name
        if not batch_name:
            raise ValueError("Batch name cannot be empty")
        with redisprep_snapshot_guard(self._base_wd):
            with retained_tree_operation(
                Path(self._base_wd),
                project_keys=(f"run:batch;;{batch_name};;_base",),
                operation="batch_base_reset",
            ) as retention_operation:
                retention_operation.checkpoint()
                if os.path.exists(self._base_wd):
                    shutil.rmtree(self._base_wd)
                os.makedirs(self._base_wd)
            Ron(self._base_wd, self._base_config, run_group='batch', group_name=self.batch_name)

    # ------------------------------------------------------------------
    # Watershed GeoJSON
    # ------------------------------------------------------------------
    def register_geojson(self, watershed_collection: WatershedCollection, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Register a GeoJSON file as the watershed definition for this batch.

        Fail fast, this is model code.

        Args:
            filepath: Path to the GeoJSON file to register.
        Returns:
            None. Registration stores the analysis in ``geojson_state``.
        """
        from wepppy.topo.watershed_collection.watershed_collection import WatershedCollection

        analysis_results = watershed_collection.analysis_results   # lazy runs analysis

        if analysis_results["feature_count"] == 0:
            os.remove(watershed_collection.geojson_filepath)
            raise ValueError("GeoJSON contains no features.")

        if metadata:
            enriched_results = deepcopy(analysis_results)
            enriched_results.update(metadata)
        else:
            enriched_results = analysis_results
        
        # Update state
        with self.locked():
            self._geojson_state = enriched_results
            if self._runid_template_state:
                stale_state = deepcopy(self._runid_template_state)
                stale_state["status"] = "stale"
                summary = stale_state.get("summary") or {}
                summary["is_valid"] = False
                stale_state["summary"] = summary
                self._runid_template_state = stale_state

    def register_geojson_transactional(
        self,
        watershed_collection: WatershedCollection,
        *,
        metadata: Optional[Dict[str, Any]] = None,
        publication_commit: Callable[[], None],
    ) -> None:
        """Register a watershed and its publication receipt under one NoDb lock."""
        analysis_results = watershed_collection.analysis_results
        if analysis_results["feature_count"] == 0:
            os.remove(watershed_collection.geojson_filepath)
            raise ValueError("GeoJSON contains no features.")
        enriched_results = deepcopy(analysis_results)
        if metadata:
            enriched_results.update(metadata)

        with self.locked():
            prior_geojson_state = deepcopy(self._geojson_state)
            prior_template_state = deepcopy(self._runid_template_state)
            try:
                self._geojson_state = enriched_results
                if self._runid_template_state:
                    stale_state = deepcopy(self._runid_template_state)
                    stale_state["status"] = "stale"
                    summary = stale_state.get("summary") or {}
                    summary["is_valid"] = False
                    stale_state["summary"] = summary
                    self._runid_template_state = stale_state
                publication_commit()
            except BaseException:  # broad-except: transaction rollback includes cancellation
                self._geojson_state = prior_geojson_state
                self._runid_template_state = prior_template_state
                raise

    def publish_geojson_transactional(
        self,
        candidate_path: Path,
        destination_path: Path,
        *,
        metadata: Optional[Dict[str, Any]] = None,
        publication_commit: Callable[[], None],
    ) -> None:
        """Publish watershed bytes, state and receipt under one NoDb lock."""
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        backup_path: Path | None = None
        staged_path: Path | None = None
        with self.locked():
            prior_geojson_state = deepcopy(self._geojson_state)
            prior_template_state = deepcopy(self._runid_template_state)
            try:
                if destination_path.exists():
                    descriptor, backup_name = tempfile.mkstemp(
                        prefix=f".{destination_path.name}.",
                        suffix=".backup",
                        dir=destination_path.parent,
                    )
                    os.close(descriptor)
                    backup_path = Path(backup_name)
                    shutil.copy2(destination_path, backup_path)
                descriptor, staged_name = tempfile.mkstemp(
                    prefix=f".{destination_path.name}.",
                    suffix=".tmp",
                    dir=destination_path.parent,
                )
                os.close(descriptor)
                staged_path = Path(staged_name)
                shutil.copy2(candidate_path, staged_path)
                os.replace(staged_path, destination_path)
                staged_path = None

                collection = WatershedCollection(str(destination_path))
                analysis_results = collection.analysis_results
                if analysis_results["feature_count"] == 0:
                    raise ValueError("GeoJSON contains no features.")
                enriched_results = deepcopy(analysis_results)
                if metadata:
                    enriched_results.update(metadata)
                self._geojson_state = enriched_results
                if self._runid_template_state:
                    stale_state = deepcopy(self._runid_template_state)
                    stale_state["status"] = "stale"
                    summary = stale_state.get("summary") or {}
                    summary["is_valid"] = False
                    stale_state["summary"] = summary
                    self._runid_template_state = stale_state
                publication_commit()
            except BaseException:  # broad-except: transaction rollback includes cancellation
                if backup_path is not None:
                    os.replace(backup_path, destination_path)
                    backup_path = None
                else:
                    destination_path.unlink(missing_ok=True)
                self._geojson_state = prior_geojson_state
                self._runid_template_state = prior_template_state
                raise
            finally:
                if staged_path is not None:
                    staged_path.unlink(missing_ok=True)
                if backup_path is not None:
                    backup_path.unlink(missing_ok=True)

    def get_watershed_collection(self) -> WatershedCollection:
        """Get the registered watershed collection, if any."""
        if not self._geojson_state:
            raise ValueError("Upload a GeoJSON resource before validating.")
        
        return WatershedCollection.load_from_analysis_results(
            self._geojson_state, self._runid_template_state)

    def get_watershed_features_lpt(self) -> List[WatershedFeature]:
        watershed_features = list(self.get_watershed_collection())
        watershed_features.sort(
            key=lambda feature: feature.area_m2,
            reverse=True,
        )
        return watershed_features

    @property
    def geojson_state(self) -> Optional[Dict[str, Any]]:
        if not self._geojson_state:
            return None
        return deepcopy(self._geojson_state)
    
    @property
    def runid_template_state(self) -> Optional[Dict[str, Any]]:
        return self._runid_template_state

    @runid_template_state.setter
    @nodb_setter
    def runid_template_state(self, value: Optional[Dict[str, Any]]) -> None:
        self._runid_template_state = value

    # ------------------------------------------------------------------
    # Report
    # ------------------------------------------------------------------
    RUN_METADATA_FILENAME: ClassVar[str] = "run_metadata.json"
    OPTIONAL_TASK_NODB_FILENAMES: ClassVar[Dict[TaskEnum, str]] = {
        TaskEnum.fetch_rap_ts: RAP_TS.filename,
        TaskEnum.fetch_openet_ts: OpenET_TS.filename,
        TaskEnum.run_watar: Ash.filename,
    }
    BASE_PROJECT_RESYNC_RULES: ClassVar[Dict[str, Dict[str, Any]]] = {
        Climate.filename: {
            "attributes": (
                "_catalog_id",
                "_climate_daily_temp_ds",
                "_climate_mode",
                "_climate_spatialmode",
                "_cligen_db",
                "_cligen_seed_override",
                "_climatestation",
                "_climatestation_mode",
                "_future_clis_wc",
                "_future_end_year",
                "_future_start_year",
                "_input_years",
                "_observed_clis_wc",
                "_observed_end_year",
                "_observed_start_year",
                "_orig_cli_fn",
                "_precip_monthly_scale_factors",
                "_precip_scale_factor",
                "_precip_scale_factor_map",
                "_precip_scaling_mode",
                "_precip_scaling_reference",
                "_silent_pass_observed_quality_guard",
                "_use_gridmet_wind_when_applicable",
                "_user_station_meta",
            ),
            "invalidate_tasks": (
                TaskEnum.build_climate,
                TaskEnum.fetch_rap_ts,
                TaskEnum.fetch_openet_ts,
                TaskEnum.run_wepp_hillslopes,
                TaskEnum.run_wepp_watershed,
                TaskEnum.run_watar,
                TaskEnum.run_omni_scenarios,
            ),
        },
    }

    def _completion_tasks(self, run_wd: Optional[str] = None) -> List[TaskEnum]:
        """Return tasks that prove a leaf run is complete for retry selection."""
        non_completion_tasks = {
            TaskEnum.if_exists_rmtree,
            TaskEnum.run_omni_contrasts,
        }
        tasks: List[TaskEnum] = []
        for task in self.DEFAULT_TASKS:
            if task in non_completion_tasks or not self.is_task_enabled(task):
                continue
            optional_filename = self.OPTIONAL_TASK_NODB_FILENAMES.get(task)
            if optional_filename is not None and run_wd is not None and not _exists(_join(run_wd, optional_filename)):
                continue
            tasks.append(task)
        return tasks

    def _read_run_metadata(self, run_wd: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        metadata_path = _join(run_wd, self.RUN_METADATA_FILENAME)
        if not _exists(metadata_path):
            return None, None
        try:
            with open(metadata_path, "r", encoding="utf-8") as fp:
                payload = json.load(fp)
        except OSError as exc:
            return None, safe_text(f"{type(exc).__name__}: {exc}", source_profile=current_profile(WORKER))
        except json.JSONDecodeError as exc:
            return None, safe_text(f"{type(exc).__name__}: {exc}", source_profile=current_profile(WORKER))

        if not isinstance(payload, dict):
            return None, f"metadata payload must be an object, got {type(payload).__name__}"
        return payload, None

    def _base_project_attribute_drift(self, run_wd: str) -> Tuple[List[Dict[str, Any]], List[str], List[TaskEnum]]:
        changes: List[Dict[str, Any]] = []
        errors: List[str] = []
        invalidate_tasks: List[TaskEnum] = []

        for filename, rule in self.BASE_PROJECT_RESYNC_RULES.items():
            base_path = Path(self.base_wd) / filename
            run_path = Path(run_wd) / filename
            if not base_path.exists() and not run_path.exists():
                continue
            if not base_path.exists():
                errors.append(f"{filename}: base NoDb file is missing")
                continue
            if not run_path.exists():
                errors.append(f"{filename}: leaf NoDb file is missing")
                continue

            try:
                _base_document, base_state = _load_nodb_document(base_path)
                _run_document, run_state = _load_nodb_document(run_path)
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(safe_text(f"{filename}: {type(exc).__name__}: {exc}", source_profile=current_profile(WORKER)))
                continue

            file_changed = False
            attributes = _base_project_resync_attributes(
                filename,
                rule["attributes"],
                base_state,
                run_state,
            )
            for attr in attributes:
                if attr not in base_state:
                    continue
                base_value = base_state.get(attr)
                run_value = run_state.get(attr, _MISSING_STATE_VALUE)
                if run_value is _MISSING_STATE_VALUE or run_value != base_value:
                    changes.append(
                        {
                            "file": filename,
                            "attribute": attr,
                            "current": None if run_value is _MISSING_STATE_VALUE else _json_clone(run_value),
                            "base": _json_clone(base_value),
                        }
                    )
                    file_changed = True

            if file_changed:
                for task in rule["invalidate_tasks"]:
                    if task not in invalidate_tasks:
                        invalidate_tasks.append(task)

        return changes, errors, invalidate_tasks

    def resync_base_project_attributes(
        self,
        run_wd: str,
        prep: RedisPrep,
        logger: logging.Logger,
    ) -> Dict[str, Any]:
        return _run_with_climate_leaf_lock(
            run_wd,
            lambda: self._resync_base_project_attributes_owned(run_wd, prep, logger),
            purpose="batch-run-base-resync",
        )

    def _resync_base_project_attributes_owned(
        self,
        run_wd: str,
        prep: RedisPrep,
        logger: logging.Logger,
    ) -> Dict[str, Any]:
        changes: List[Dict[str, Any]] = []
        errors: List[str] = []
        invalidate_tasks: List[TaskEnum] = []

        for filename, rule in self.BASE_PROJECT_RESYNC_RULES.items():
            base_path = Path(self.base_wd) / filename
            run_path = Path(run_wd) / filename
            if not base_path.exists() and not run_path.exists():
                continue
            if not base_path.exists():
                errors.append(f"{filename}: base NoDb file is missing")
                continue
            if not run_path.exists():
                errors.append(f"{filename}: leaf NoDb file is missing")
                continue

            try:
                base_document, base_state = _load_nodb_document(base_path)
                run_document, run_state = _load_nodb_document(run_path)
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(safe_text(f"{filename}: {type(exc).__name__}: {exc}", source_profile=current_profile(WORKER)))
                continue

            file_changed = False
            attributes = _base_project_resync_attributes(
                filename,
                rule["attributes"],
                base_state,
                run_state,
            )
            for attr in attributes:
                if attr not in base_state:
                    continue
                base_value = base_state.get(attr)
                run_value = run_state.get(attr, _MISSING_STATE_VALUE)
                if run_value is _MISSING_STATE_VALUE or run_value != base_value:
                    changes.append(
                        {
                            "file": filename,
                            "attribute": attr,
                            "current": None if run_value is _MISSING_STATE_VALUE else _json_clone(run_value),
                            "base": _json_clone(base_value),
                        }
                    )
                    run_state[attr] = _json_clone(base_value)
                    file_changed = True

            if file_changed:
                if filename == "climate.nodb":
                    # Initial comparison is advisory; establish the mutation
                    # base again inside the short controller transaction.
                    changes[:] = [change for change in changes if change["file"] != filename]
                    # Apply the normal reader's legacy-module admission before
                    # decoding allowlisted enum values from the base document.
                    Climate._ensure_legacy_module_imports(json.dumps(base_document))
                    controller = Climate.getInstance(run_wd)
                    with finalize_derived_build(controller):
                        _fresh_document, fresh_state = _load_nodb_document(run_path)
                        attributes = _base_project_resync_attributes(
                            filename, rule["attributes"], base_state, fresh_state,
                        )
                        file_changed = False
                        for attr in attributes:
                            if attr not in base_state:
                                continue
                            value = base_state[attr]
                            previous = fresh_state.get(attr, _MISSING_STATE_VALUE)
                            if previous is not _MISSING_STATE_VALUE and previous == value:
                                continue
                            changes.append({
                                "file": filename, "attribute": attr,
                                "current": None if previous is _MISSING_STATE_VALUE else _json_clone(previous),
                                "base": _json_clone(value),
                            })
                            setattr(controller, attr, jsonpickle.decode(json.dumps(value)))
                            file_changed = True
                else:
                    _write_nodb_document(run_path, run_document)
                if file_changed:
                    for task in rule["invalidate_tasks"]:
                        if task not in invalidate_tasks:
                            invalidate_tasks.append(task)

        invalidated_task_values: List[str] = []
        for task in invalidate_tasks:
            prep.remove_timestamp(task)
            invalidated_task_values.append(task.value)

        if changes:
            logger.info(
                "resynced base project attributes changed=%s invalidated_tasks=%s",
                [(change["file"], change["attribute"]) for change in changes],
                invalidated_task_values,
            )
        for error in errors:
            logger.warning("base project attribute resync check failed: %s", error)
        if errors:
            raise RuntimeError(
                "base project attribute resync failed: " + "; ".join(errors)
            )

        return {
            "changed_attributes": changes,
            "errors": errors,
            "invalidated_tasks": invalidated_task_values,
        }

    def classify_batch_run_state(self, watershed_feature: WatershedFeature) -> Dict[str, Any]:
        leaf_runid = str(watershed_feature.runid)
        composite_runid = f"batch;;{self.batch_name};;{leaf_runid}"
        if not _is_valid_batch_leaf_runid(leaf_runid):
            run_states = {task.value: None for task in self.DEFAULT_TASKS}
            return {
                "runid": leaf_runid,
                "composite_runid": composite_runid,
                "run_wd": None,
                "run_exists": False,
                "status": "invalid",
                "retry_eligible": False,
                "retry_reason": "invalid_runid",
                "enabled_tasks": [],
                "missing_tasks": [],
                "run_state": run_states,
                "metadata_status": None,
                "metadata_error": f"Invalid batch leaf run id: {leaf_runid}",
                "metadata_stale": False,
                "prep_missing": False,
                "prep_error": None,
                "base_sync_changed_attributes": [],
                "base_sync_error": None,
                "stale_tasks": [],
            }

        run_wd = _join(self.wd, "runs", leaf_runid)
        runs_root = Path(self.batch_runs_dir).resolve()
        resolved_run_wd = Path(run_wd).resolve()
        if not resolved_run_wd.is_relative_to(runs_root):
            run_states = {task.value: None for task in self.DEFAULT_TASKS}
            return {
                "runid": leaf_runid,
                "composite_runid": composite_runid,
                "run_wd": str(resolved_run_wd),
                "run_exists": False,
                "status": "invalid",
                "retry_eligible": False,
                "retry_reason": "run_path_outside_batch",
                "enabled_tasks": [],
                "missing_tasks": [],
                "run_state": run_states,
                "metadata_status": None,
                "metadata_error": f"Resolved run path is outside batch runs dir: {resolved_run_wd}",
                "metadata_stale": False,
                "prep_missing": False,
                "prep_error": None,
                "base_sync_changed_attributes": [],
                "base_sync_error": None,
                "stale_tasks": [],
            }

        run_exists = _exists(run_wd)
        base_sync_changes: List[Dict[str, Any]] = []
        base_sync_errors: List[str] = []
        base_sync_invalidate_tasks: List[TaskEnum] = []
        if run_exists:
            (
                base_sync_changes,
                base_sync_errors,
                base_sync_invalidate_tasks,
            ) = self._base_project_attribute_drift(run_wd)
        completion_tasks = self._completion_tasks(run_wd if run_exists else None)
        run_states = {task.value: None for task in self.DEFAULT_TASKS}
        enabled_tasks = [task.value for task in completion_tasks]
        prep_missing = False
        prep_error = None

        if run_exists:
            try:
                prep = RedisPrep.getInstance(run_wd)
            except FileNotFoundError:
                prep = None
                prep_missing = True
            except (OSError, TypeError, ValueError) as exc:
                prep = None
                prep_error = safe_text(f"{type(exc).__name__}: {exc}", source_profile=current_profile(WORKER))
            if prep is not None:
                for task in self.DEFAULT_TASKS:
                    try:
                        run_states[task.value] = prep[task]
                    except (TypeError, ValueError) as exc:
                        run_states[task.value] = None
                        run_states[f"{task.value}_error"] = safe_text(f"{type(exc).__name__}: {exc}", source_profile=current_profile(WORKER))

        metadata, metadata_error = self._read_run_metadata(run_wd) if run_exists else (None, None)
        metadata_status = None
        if metadata is not None:
            raw_status = metadata.get("status")
            metadata_status = str(raw_status).strip().lower() if raw_status is not None else None
            metadata_task_status = metadata.get("task_status")
            if isinstance(metadata_task_status, Mapping):
                for task in self.DEFAULT_TASKS:
                    task_value = task.value
                    if run_states.get(task_value) is None and metadata_task_status.get(task_value) is not None:
                        run_states[task_value] = metadata_task_status.get(task_value)

        missing_tasks = [
            task.value for task in completion_tasks
            if run_states.get(task.value) is None
        ]
        metadata_stale = False
        retry_eligible = True
        retry_reason = "missing_run_directory"

        if not run_exists:
            status = "missing"
        elif base_sync_errors:
            status = "incomplete"
            retry_reason = "base_project_attribute_check_failed"
        elif base_sync_changes:
            status = "incomplete"
            retry_reason = "base_project_attributes_changed"
        elif not missing_tasks:
            status = "complete"
            retry_eligible = False
            retry_reason = None
            metadata_stale = metadata_status == "failed"
        elif metadata_status == "failed":
            status = "failed"
            retry_reason = "failed_metadata"
        else:
            status = "incomplete"
            retry_reason = "missing_enabled_tasks"

        return {
            "runid": leaf_runid,
            "composite_runid": composite_runid,
            "run_wd": run_wd,
            "run_exists": run_exists,
            "status": status,
            "retry_eligible": retry_eligible,
            "retry_reason": retry_reason,
            "enabled_tasks": enabled_tasks,
            "missing_tasks": missing_tasks,
            "run_state": run_states,
            "metadata_status": metadata_status,
            "metadata_error": metadata_error,
            "metadata_stale": metadata_stale,
            "prep_missing": prep_missing,
            "prep_error": prep_error,
            "base_sync_changed_attributes": base_sync_changes,
            "base_sync_error": "; ".join(base_sync_errors) if base_sync_errors else None,
            "stale_tasks": [task.value for task in base_sync_invalidate_tasks],
        }

    def classify_batch_run_states(
        self,
        watershed_features: Optional[Iterable[WatershedFeature]] = None,
    ) -> Dict[str, Dict[str, Any]]:
        features = list(watershed_features) if watershed_features is not None else self.get_watershed_features_lpt()
        return {
            str(feature.runid): self.classify_batch_run_state(feature)
            for feature in features
        }

    def retry_eligible_watershed_features(
        self,
        watershed_features: Optional[Iterable[WatershedFeature]] = None,
    ) -> List[WatershedFeature]:
        features = list(watershed_features) if watershed_features is not None else self.get_watershed_features_lpt()
        states = self.classify_batch_run_states(features)
        return [
            feature for feature in features
            if states.get(str(feature.runid), {}).get("retry_eligible")
        ]

    def summarize_batch_run_states(self, states: Mapping[str, Mapping[str, Any]]) -> Dict[str, int]:
        summary = {
            "total": len(states),
            "complete": 0,
            "failed": 0,
            "incomplete": 0,
            "missing": 0,
            "invalid": 0,
            "retry_eligible": 0,
            "metadata_stale": 0,
            "metadata_error": 0,
            "prep_error": 0,
            "base_stale": 0,
            "base_sync_error": 0,
        }
        for state in states.values():
            status = str(state.get("status") or "")
            if status in {"complete", "failed", "incomplete", "missing", "invalid"}:
                summary[status] += 1
            if state.get("retry_eligible"):
                summary["retry_eligible"] += 1
            if state.get("metadata_stale"):
                summary["metadata_stale"] += 1
            if state.get("metadata_error"):
                summary["metadata_error"] += 1
            if state.get("prep_error"):
                summary["prep_error"] += 1
            if state.get("base_sync_changed_attributes"):
                summary["base_stale"] += 1
            if state.get("base_sync_error"):
                summary["base_sync_error"] += 1
        return summary

    def generate_runstate_report(self) -> Dict[str, Any]:
        return self.classify_batch_run_states()

    def state_dict(self) -> Dict[str, Any]:
        snapshot: Dict[str, Any] = {
            "batch_name": self.batch_name,
            "base_config": self.base_config,
            "resources": {},
            "metadata": {},
            "runid_template": None,
            "run_directives": [],
        }

        if self._geojson_state:
            snapshot["resources"][self.RESOURCE_WATERSHED] = deepcopy(self._geojson_state)

        sbs_state = self.sbs_resource_state()
        if sbs_state:
            snapshot["resources"]["sbs_map"] = sbs_state

        if self._runid_template_state:
            snapshot["metadata"]["template_validation"] = deepcopy(self._runid_template_state)
            snapshot["runid_template"] = self._runid_template_state.get("template")

        if self._rq_job_ids:
            snapshot["metadata"]["rq_job_ids"] = deepcopy(self._rq_job_ids)

        for task in self.DEFAULT_TASKS:
            snapshot["run_directives"].append({
                "slug": task.value,
                "label": task.label(),
                "enabled": bool(self._run_directives.get(task, True)),
            })

        return snapshot

    def sbs_resource_state(self) -> Optional[Dict[str, Any]]:
        sbs_map = self._resolve_sbs_map_path(self.sbs_map)
        if not sbs_map:
            return None

        resource: Dict[str, Any] = deepcopy(self.sbs_map_metadata) or {}
        resource.setdefault("filename", _split(sbs_map)[1])
        try:
            resource.setdefault("relative_path", os.path.relpath(sbs_map, self.wd))
        except ValueError:
            resource.setdefault("relative_path", sbs_map)

        try:
            resource["size_bytes"] = os.path.getsize(sbs_map)
            resource["missing"] = False
        except OSError:
            resource["missing"] = True

        return resource

    def generate_runstate_cli_report(self) -> str:
        s = []
        states = self.classify_batch_run_states()
        for _runid, state in states.items():
            run_states = state["run_state"]
            _checked_states = ''.join(
                TaskEnum(k).emoji() if v is not None else ' ' for k, v in run_states.items())
            s.append(f'{_runid} {_checked_states}')

        if not s:
            return ""

        return '\n'.join(s)
