# Copyright (c) 2016-2018, University of Idaho
# All rights reserved.
#
# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

"""Land cover and management assignment for WEPP simulations.

This module provides the Landuse NoDb controller for managing land cover data,
vegetation classifications, and WEPP management file (.man) assignment to
subcatchments. It supports multiple land cover data sources and management
database systems.

Key Components:
    Landuse: NoDb controller for land cover management
    LanduseMode: Enum defining land cover data sources
    
Land Cover Sources:
    - NLCD: National Land Cover Database (US)
    - RAP: Rangeland Analysis Platform
    - TreeCanopy: Tree canopy cover data
    - Single: Uniform management across watershed
    - Gridded: Custom gridded land cover
    
Management Databases:
    - Default WEPP management database
    - Custom management rotations
    - Disturbance scenarios (fire, logging, etc.)

Example:
    >>> from wepppy.nodb.core import Landuse, LanduseMode
    >>> landuse = Landuse.getInstance('/wc1/runs/my-run')
    >>> landuse.mode = LanduseMode.NLCD
    >>> landuse.build_managements()
    >>> print(landuse.domlc_d)  # Dominant land cover by subcatchment

See Also:
    - wepppy.landcover: Land cover classification and mapping
    - wepppy.wepp.management: WEPP management file handling
    - wepppy.nodb.mods.disturbed: Disturbance modeling

Note:
    Management files (.man) are generated per hillslope as p{wepp_id}.man
    in the {wd}/wepp/runs/ directory.
    
Warning:
    Land cover assignment requires completed watershed abstraction.
"""

# standard library
import csv
import errno
from wepppy.nodb.single_input_policy import single_input_uploads_enabled, require_single_input_policy, SingleInputPolicyError
from wepppy.nodb.single_input_sources import source_metadata, write_generated_source
from wepppy.all_your_base.raster_freshness import observe_raster_dependencies
import hashlib
import json
from concurrent.futures import FIRST_COMPLETED, wait
from concurrent.futures.process import BrokenProcessPool

import logging
import os
from pathlib import Path
from os.path import join as _join
from os.path import split as _split
from os.path import exists as _exists
from typing import Optional, Dict, List, Any, Tuple, Mapping, Callable, Collection
import shutil
from enum import IntEnum
import time

from copy import deepcopy

import numpy as np
import pandas as pd

from deprecated import deprecated

from wepppy.landcover import LandcoverMap
from wepppy.query_engine import request_catalog_refresh
from wepppy.wepp.management import (
    InvalidManagementKey,
    ManagementMapLoadError,
    get_management_summary,
    load_map,
)
from wepppy.topo.watershed_abstraction.support import is_channel
from wepppy.all_your_base import NCPU, isfloat
from wepppy.all_your_base.geo.webclients import wmesque_retrieve
from wepppy.all_your_base.geo.vrt import build_windowed_vrt_from_window
from wepppy.all_your_base.geo import read_raster
    
from wepppy.nodb.base import (
    NoDbBase,
    TriggerEvents,
    createProcessPoolExecutor,
    nodb_setter,
)

from wepppy.nodb.duckdb_agents import (
    get_landuse_subs_summary,
    get_landuse_sub_summary
)
from wepppy.runtime_paths.parquet_sidecars import pick_existing_parquet_path
from wepppy.runtime_paths.paths import normalize_relpath

from wepppy.nodb.redis_prep import RedisPrep, TaskEnum
from wepppy.nodb.core.management_overrides import (
    apply_disturbed_management_overrides,
    is_forest_cover_disturbed_class,
    is_unburned_forest_disturbed_class,
    resolve_disturbed_scalar_replacements,
)

from wepppy.landcover.rap import RAP_Band

from wepppy.nodb.locales import (
    LanduseDataset,
    available_landuse_datasets,
    get_landcover_entry,
    landcover_catalog_id,
)
from wepppy.io_wait import get_peridot_input_wait_s, get_peridot_input_poll_s

__all__ = [
    'LanduseNoDbLockedException',
    'LanduseCustomMappingError',
    'UserDefinedLanduseIncompatible',
    'LanduseMode',
    'read_cover_defaults',
    'Landuse',
]

import wepppyo3
from wepppyo3.raster_characteristics import identify_mode_single_raster_key
from wepppyo3.raster_characteristics import identify_mode_intersecting_raster_keys
from wepppyo3.raster_characteristics import count_intersecting_raster_key_pairs

_GDAL_OPEN_PROBE: Optional[Callable[[str], bool]] = None
_GDAL_OPEN_PROBE_INIT = False
_MOFE_MAN_SYNTH_MAX_WORKERS = 4
MOFE_SINGLE_LANDUSE_MESSAGE = (
    "MOFE projects require a gridded landuse map; Single landuse for watershed is disabled."
)
_AUTO_CLEARABLE_CUSTOM_MAPPING_RELPATHS = frozenset(
    {"landuse/landuse_user_defined_mapping.json"}
)


def _materialize_mofe_management_segment(segment_plan: Mapping[str, Any]) -> Any:
    preloaded_management = segment_plan.get('preloaded_management')
    if preloaded_management is not None:
        return preloaded_management

    from wepppy.wepp.management.managements import Management

    missing = [
        key for key in ('key', 'man_fn', 'man_dir', 'desc', 'color') if key not in segment_plan
    ]
    if missing:
        raise ValueError(
            f"MOFE management segment plan missing required keys {missing}: {sorted(segment_plan.keys())}"
        )

    management = Management.load(
        key=segment_plan['key'],
        man_fn=segment_plan['man_fn'],
        man_dir=segment_plan['man_dir'],
        desc=segment_plan['desc'],
        color=segment_plan['color'],
        native_scenario_references=bool(segment_plan.get('single_input_policy')),
    )

    replacements = segment_plan.get('replacements')
    if replacements is not None:
        apply_disturbed_management_overrides(management, replacements)

    cancov_override = segment_plan.get('cancov_override')
    if cancov_override is not None:
        management.set_cancov(float(cancov_override))
    for cover in ('inrcov', 'rilcov'):
        override = segment_plan.get(f'{cover}_override')
        if override is not None:
            management[f'ini.data.{cover}'] = float(override)

    rdmax = segment_plan.get('rdmax')
    if rdmax is not None and isfloat(rdmax):
        management.set_rdmax(float(rdmax))

    xmxlai = segment_plan.get('xmxlai')
    if xmxlai is not None and isfloat(xmxlai):
        management.set_xmxlai(float(xmxlai))

    return management


def _write_mofe_management_file_task(
    task_args: Tuple[str, str, int, List[Dict[str, Any]]]
) -> Tuple[str, float]:
    from wepppy.wepp.management.utils import ManagementMultipleOfeSynth

    topaz_id, mofe_lc_fn, expected_nsegments, segment_plans = task_args
    topaz_id_s = str(topaz_id)
    expected_name = f'hill_{topaz_id_s}.mofe.man'

    if os.path.basename(mofe_lc_fn) != expected_name:
        raise ValueError(
            f"MOFE management output path mismatch for topaz_id={topaz_id_s}: "
            f"expected basename '{expected_name}', got '{os.path.basename(mofe_lc_fn)}'."
        )

    if not segment_plans:
        raise ValueError(f'MOFE management stack cannot be empty for topaz_id={topaz_id_s}.')

    if len(segment_plans) != int(expected_nsegments):
        raise ValueError(
            f'MOFE management stack length mismatch for topaz_id={topaz_id_s}: '
            f'expected {int(expected_nsegments)}, got {len(segment_plans)}.'
        )

    start = time.perf_counter()
    stack = [_materialize_mofe_management_segment(segment_plan) for segment_plan in segment_plans]
    if len(stack) == 1:
        with open(mofe_lc_fn, 'w') as pf:
            pf.write(str(stack[0]))
    else:
        mofe_synth = ManagementMultipleOfeSynth(stack=stack, deduplicate_scenarios=any(plan.get("single_input_policy") or plan.get("palouse_ag") for plan in segment_plans))
        mofe_synth.write(mofe_lc_fn)

    elapsed = time.perf_counter() - start
    return topaz_id_s, round(elapsed, 3)


def _write_mofe_management_file_batch_task(
    task_batch: List[Tuple[str, str, int, List[Dict[str, Any]]]]
) -> List[Tuple[str, float]]:
    return [_write_mofe_management_file_task(task_args) for task_args in task_batch]


def _chunk_mofe_management_tasks(
    task_args_list: List[Tuple[str, str, int, List[Dict[str, Any]]]],
    max_workers: int,
) -> List[List[Tuple[str, str, int, List[Dict[str, Any]]]]]:
    if not task_args_list:
        return []

    batch_count = min(max(1, max_workers), len(task_args_list))
    batch_size = max(1, (len(task_args_list) + batch_count - 1) // batch_count)
    return [
        task_args_list[idx: idx + batch_size]
        for idx in range(0, len(task_args_list), batch_size)
    ]

def _get_gdal_open_probe(logger: Optional[logging.Logger]) -> Optional[Callable[[str], bool]]:
    global _GDAL_OPEN_PROBE
    global _GDAL_OPEN_PROBE_INIT

    if _GDAL_OPEN_PROBE_INIT:
        return _GDAL_OPEN_PROBE

    _GDAL_OPEN_PROBE_INIT = True

    try:
        from osgeo import gdal  # type: ignore[import-not-found]

        def _probe(path: str) -> bool:
            ds = gdal.OpenEx(path, gdal.OF_RASTER | gdal.OF_READONLY)
            if ds is None:
                return False
            ds = None
            return True

        _GDAL_OPEN_PROBE = _probe
        return _GDAL_OPEN_PROBE
    except (ImportError, ModuleNotFoundError, OSError):
        pass

    try:
        import ctypes
        import ctypes.util

        libname = ctypes.util.find_library('gdal')
        if libname is None:
            raise FileNotFoundError('libgdal not found')

        libgdal = ctypes.CDLL(libname)
        libgdal.GDALOpen.argtypes = [ctypes.c_char_p, ctypes.c_int]
        libgdal.GDALOpen.restype = ctypes.c_void_p
        libgdal.GDALClose.argtypes = [ctypes.c_void_p]
        libgdal.GDALClose.restype = None

        def _probe(path: str) -> bool:
            ds = libgdal.GDALOpen(path.encode('utf-8'), 0)
            if not ds:
                return False
            libgdal.GDALClose(ds)
            return True

        _GDAL_OPEN_PROBE = _probe
        return _GDAL_OPEN_PROBE
    except (FileNotFoundError, OSError, AttributeError, ImportError, ModuleNotFoundError) as exc:
        if logger is not None:
            logger.warning(
                'GDAL open probe unavailable (%s); waiting only for filesystem visibility for %s',
                exc,
                __name__,
            )
        _GDAL_OPEN_PROBE = None
        return None


def _wait_for_gdal_openable_raster(
    path: str,
    *,
    timeout_s: float,
    poll_s: float,
    logger: Optional[logging.Logger] = None,
) -> None:
    """
    Wait for a raster to exist and be GDAL-openable.

    This guards against NFS latency and asynchronous writers leaving a target
    path present but temporarily unreadable, which can trigger a fatal panic in
    wepppyo3 (GDALOpenEx returning null).
    """
    probe = _get_gdal_open_probe(logger)

    def _try_open() -> bool:
        if not _exists(path):
            return False
        if probe is None:
            return True
        return bool(probe(path))

    if _exists(path):
        try:
            size0 = os.stat(path).st_size
        except FileNotFoundError:
            size0 = None
        if size0 is not None and _try_open():
            time.sleep(min(poll_s, max(0.0, timeout_s)))
            try:
                size1 = os.stat(path).st_size
            except FileNotFoundError:
                size1 = None
            if size1 is not None and size1 == size0 and _try_open():
                return

    if timeout_s <= 0:
        raise FileNotFoundError(f'Expected GDAL-openable raster {path}')

    if logger is not None:
        logger.info('Waiting up to %.2fs for GDAL-openable raster %s', timeout_s, path)

    last_size: Optional[int] = None
    deadline = time.monotonic() + timeout_s
    while True:
        if _exists(path):
            try:
                size = os.stat(path).st_size
            except FileNotFoundError:
                size = None
            if _try_open() and size is not None:
                if last_size is not None and size == last_size:
                    return
                last_size = size
            else:
                last_size = None
        if time.monotonic() >= deadline:
            raise FileNotFoundError(f'Expected GDAL-openable raster {path} to be available within {timeout_s:.2f}s')
        time.sleep(poll_s)

class LanduseNoDbLockedException(Exception):
    pass


class UserDefinedLanduseIncompatible(ValueError):
    """An aligned upload cannot supply the current watershed and mapping."""


class LanduseCustomMappingError(ValueError):
    """Raised when a configured run-scoped custom mapping is invalid."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


class LanduseMode(IntEnum):
    Undefined = -1
    Gridded = 0
    Single = 1
    Vanilla = 1  # Backward compatibility alias
    RRED_Unburned = 2
    RRED_Burned = 3
    UserDefined = 4
    SingleUserDefined = 5
    SpatialAPI = 9


_COVERAGE_PERCENTAGES: Tuple[float, ...] = tuple(i / 100.0 for i in range(0, 103))
_CUSTOM_MAPPING_RELPATH_PREFIX = "landuse/"


def _management_description_from_filename(management_file: Any) -> str:
    token = str(management_file or "").strip()
    if not token:
        return ""
    stem = os.path.splitext(os.path.basename(token))[0]
    normalized = stem.replace("_", " ").replace("-", " ").strip()
    return normalized or token


def _relabel_summary_for_stale_custom_mapping_description(
    summary: Any,
    *,
    dom: str,
    effective_map: Mapping[str, Mapping[str, Any]],
    base_map: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> None:
    if base_map is None:
        return

    entry = effective_map.get(str(dom))
    base_entry = base_map.get(str(dom))
    if not isinstance(entry, Mapping) or not isinstance(base_entry, Mapping):
        return

    management_file = str(entry.get("ManagementFile") or "").strip()
    base_management_file = str(base_entry.get("ManagementFile") or "").strip()
    if not management_file or management_file == base_management_file:
        return

    current_description = str(entry.get("Description") or "").strip()
    base_description = str(base_entry.get("Description") or "").strip()
    if current_description and current_description != base_description:
        return

    normalized_description = _management_description_from_filename(management_file)
    if normalized_description:
        summary.desc = normalized_description


def _normalize_custom_mapping_relpath_for_comparison(value: Any) -> Optional[str]:
    token = str(value or "").strip()
    if not token:
        return None

    normalized_token = token.replace("\\", "/").lstrip("/")
    while normalized_token.startswith("./"):
        normalized_token = normalized_token[2:]
    if not normalized_token:
        return None

    try:
        normalized_token = normalize_relpath(normalized_token)
    except ValueError:
        # Preserve existing explicit validation behavior in setters; this helper
        # is comparison-only for stale-path recovery.
        pass

    lowered = str(normalized_token).strip().lower()
    return lowered or None


def _is_managed_landuse_projection(path: Path) -> bool:
    resolved = path.resolve()
    nodir = path.absolute().parent / ".nodir"
    return any(resolved.is_relative_to(nodir / layer / "landuse") for layer in ("upper", "lower"))


def _clear_directory_preserving_symlink_mount(
    path: str,
    *,
    preserve_names: Optional[set[str]] = None,
) -> None:
    """Clear directory contents without deleting an active NoDir projection symlink."""
    preserved = set(preserve_names or set())

    if not os.path.lexists(path):
        return

    if os.path.islink(path):
        resolved = os.path.realpath(path)
        if not os.path.isdir(resolved):
            raise NotADirectoryError(f"Expected directory symlink target for landuse root: {path}")
        if not _is_managed_landuse_projection(Path(path)):
            # Unmanaged symlink: drop only the link and preserve target contents.
            os.unlink(path)
            return

        for name in os.listdir(resolved):
            if name in preserved:
                continue
            candidate = os.path.join(resolved, name)
            if os.path.isdir(candidate) and not os.path.islink(candidate):
                shutil.rmtree(candidate)
            else:
                os.unlink(candidate)
        return

    if os.path.isdir(path):
        if not preserved:
            shutil.rmtree(path)
            return

        for name in os.listdir(path):
            if name in preserved:
                continue
            candidate = os.path.join(path, name)
            if os.path.isdir(candidate) and not os.path.islink(candidate):
                shutil.rmtree(candidate)
            else:
                os.unlink(candidate)
        return
    else:
        os.unlink(path)


def read_cover_defaults(fn: str) -> Dict[str, Dict]:
    with open(fn) as fp:
        d = {}
        rdr = csv.DictReader(fp)
        for row in rdr:
            d[row['key']] = row

    return d


def _corine_catalog_id(dataset: Optional[str]) -> Optional[str]:
    if not dataset or not dataset.lower().startswith("eu/corine_landcover/"):
        return None
    try:
        catalog_id = landcover_catalog_id(dataset)
    except ValueError:
        return None
    return catalog_id if get_landcover_entry(catalog_id) is not None else None


class Landuse(NoDbBase):
    """
    Manager that keeps track of project details
    and coordinates access of NoDb instances.
    """
    __name__ = 'Landuse'

    filename = 'landuse.nodb'
    
    def __init__(
        self, 
        wd: str, 
        cfg_fn: str, 
        run_group: Optional[str] = None, 
        group_name: Optional[str] = None
    ) -> None:
        super(Landuse, self).__init__(wd, cfg_fn, run_group=run_group, group_name=group_name)

        with self.locked():
            self._mode = LanduseMode.Gridded
            self._single_selection = 0  # No Data
            self._single_man = None
            self.domlc_d = None  # topaz_id keys, ManagementSummary values
            self.managements = None
            cover_defaults_fn = self.config_get_path('landuse', 'cover_defaults')

            if cover_defaults_fn is not None:
                self.cover_defaults_d = read_cover_defaults(cover_defaults_fn)
            else:
                self.cover_defaults_d = None

            self._mapping = self.config_get_str('landuse', 'mapping')
            self._custom_mapping_relpath = None
            self._nlcd_db = self.config_get_path('landuse', 'nlcd_db')
            self._landuse_is_vrt = False

            _landuse_map = self.config_get_path('landuse', 'landuse_map')
            if _landuse_map is not None:
                os.makedirs(self.lc_dir, exist_ok=True)
                shutil.copyfile(_landuse_map, self.lc_fn)
                prj = _landuse_map[:-4] + '.prj'
                if _exists(prj):
                    shutil.copyfile(_landuse_map[:-4] + '.prj', self.lc_fn[:-4] + '.prj')

            self._landuse_map = _landuse_map
            self._user_defined_landcover_fn = None

            self.domlc_mofe_d = None
            self._mofe_buffer_selection = self.config_get_int('landuse', 'mofe_buffer_selection')
            self._buffer_man = None

            self._fractionals = self.config_get_list('landuse', 'fractionals')

            self._hillslope_cancovs = None
            self._hillslope_mofe_cancovs = None
            self._defer_disturbed_management_rebuild = False
            self._mofe_pair_count_cache = None
            self._mofe_pair_count_cache_signature = None

    @classmethod
    def _post_instance_loaded(cls, instance: 'Landuse') -> 'Landuse':
        instance = super()._post_instance_loaded(instance)

        if hasattr(instance, 'domlc_mofe_d') and instance.domlc_mofe_d is not None:
            for topaz_id in instance.domlc_mofe_d:
                mofe_d = {}
                hill_mofe_d = instance.domlc_mofe_d[topaz_id]
                for _id in sorted(int(_id) for _id in hill_mofe_d):
                    _id = str(_id)
                    dom = hill_mofe_d[_id]
                    if isinstance(dom, int):
                        dom = str(dom)
                    mofe_d[_id] = dom
                instance.domlc_mofe_d[topaz_id] = mofe_d

        if not hasattr(instance, '_defer_disturbed_management_rebuild'):
            instance._defer_disturbed_management_rebuild = False
        if not hasattr(instance, '_mofe_pair_count_cache'):
            instance._mofe_pair_count_cache = None
        if not hasattr(instance, '_mofe_pair_count_cache_signature'):
            instance._mofe_pair_count_cache_signature = None

        return instance

    @property
    def mapping(self) -> Optional[str]:
        if hasattr(self, '_mapping'):
            return self._mapping

        _mapping = None
        mode = getattr(self, "_mode", None)
        locales = getattr(self, "_locales", []) or []

        if mode in [LanduseMode.RRED_Unburned, LanduseMode.RRED_Burned]:
            _mapping = 'rred'
        elif mode == LanduseMode.Gridded and 'eu' in locales:
            _mapping = 'esdac'
        elif mode == LanduseMode.Gridded and 'au' in locales:
            _mapping = 'lu10v5ua'

        return _mapping

    def _corine_source_id(self, mode=None, dataset=None) -> Optional[str]:
        if (getattr(self, '_mode', None) if mode is None else mode) != LanduseMode.Gridded:
            return None
        if dataset is None:
            dataset = self._nlcd_db if hasattr(self, '_nlcd_db') else self.config_get_str('landuse', 'nlcd_db')
        return _corine_catalog_id(dataset)

    def _source_mapping_for(self, *, mode=None, dataset=None, upload_mapping=None) -> Optional[str]:
        source = self._corine_source_id(mode, dataset)
        if source is None:
            return self.mapping if upload_mapping is None else upload_mapping

        configured_source = _corine_catalog_id(self.config_get_str('landuse', 'nlcd_db'))
        if configured_source == source:
            configured_map = self.config_get_str('landuse', 'mapping')
            if configured_map and (configured_map.lower().endswith('.json') or '/' in configured_map or '\\' in configured_map):
                return configured_map
        return 'eu-disturbed'

    @property
    def source_mapping(self) -> Optional[str]:
        """Base management table for the selected land-cover source."""
        return self._source_mapping_for()

    @property
    def landuse_is_vrt(self) -> bool:
        return bool(getattr(self, "_landuse_is_vrt", False))

    @property
    def lc_dir(self) -> str:
        return _join(self.wd, "landuse")

    @property
    def lc_fn(self) -> str:
        ext = "vrt" if self.landuse_is_vrt else "tif"
        return _join(self.lc_dir, f"nlcd.{ext}")

    @property
    def domlc_fn(self) -> str:
        return _join(self.lc_dir, "landcov.asc")

    @property
    def user_defined_landcover_fn(self) -> Optional[str]:
        filename = getattr(self, "_user_defined_landcover_fn", None)
        if not filename:
            return None
        candidate = _join(self.lc_dir, f"_{filename}")
        if _exists(candidate):
            return filename
        return None

    @user_defined_landcover_fn.setter
    @nodb_setter
    def user_defined_landcover_fn(self, value: Optional[str]) -> None:
        if value is None:
            self._user_defined_landcover_fn = None
            return
        token = str(value).strip()
        self._user_defined_landcover_fn = token or None
    
    @mapping.setter
    @nodb_setter
    def mapping(self, value: str):
        self._mapping = value

    @property
    def custom_mapping_relpath(self) -> Optional[str]:
        value = getattr(self, "_custom_mapping_relpath", None)
        if value in (None, ""):
            return None
        token = str(value).strip()
        return token or None

    @custom_mapping_relpath.setter
    @nodb_setter
    def custom_mapping_relpath(self, value: Optional[str]) -> None:
        if value in (None, ""):
            self._custom_mapping_relpath = None
            return

        token = str(value).strip()
        if not token:
            self._custom_mapping_relpath = None
            return

        normalized = normalize_relpath(token)
        if normalized == ".":
            raise ValueError("custom mapping path must reference a JSON file under landuse/")
        if not normalized.startswith(_CUSTOM_MAPPING_RELPATH_PREFIX):
            raise ValueError("custom mapping path must be under landuse/")
        if not normalized.lower().endswith(".json"):
            raise ValueError("custom mapping path must use .json extension")

        self._custom_mapping_relpath = normalized

    @property
    def custom_mapping_path(self) -> Optional[str]:
        relpath = self.custom_mapping_relpath
        if relpath is None:
            return None
        return _join(self.wd, relpath)

    def _clear_stale_system_custom_mapping_reference(self, custom_relpath: str) -> bool:
        normalized_relpath = _normalize_custom_mapping_relpath_for_comparison(custom_relpath)
        if normalized_relpath not in _AUTO_CLEARABLE_CUSTOM_MAPPING_RELPATHS:
            return False

        logger = getattr(self, "logger", logging.getLogger(__name__))
        logger.warning(
            "Clearing stale system landuse custom mapping reference: %s",
            custom_relpath,
        )

        # Always clear in-memory first so read-path callers can recover even if
        # lock persistence is temporarily unavailable.
        self._custom_mapping_relpath = None

        islocked = getattr(self, "islocked", None)
        if callable(islocked) and islocked():
            return True

        # Unlocked callers are commonly read paths (for example run-page render).
        # Avoid lock acquisition here to prevent stale-write races from turning a
        # recoverable stale-system-map condition into a hard failure.
        return True

    def _resolve_effective_mapping_reference(
        self,
        mapping_reference: Optional[str] = None,
    ) -> Optional[str]:
        custom_relpath = self.custom_mapping_relpath
        if custom_relpath:
            custom_path = _join(self.wd, custom_relpath)
            if not _exists(custom_path):
                if self._clear_stale_system_custom_mapping_reference(custom_relpath):
                    return mapping_reference
                raise LanduseCustomMappingError(
                    f"Configured landuse custom mapping file is missing: {custom_relpath}",
                    code="LANDUSE_CUSTOM_MAP_MISSING",
                    details={"custom_mapping_relpath": custom_relpath},
                )
            return custom_path
        return mapping_reference

    def _coerce_custom_mapping_load_error(self, exc: ManagementMapLoadError) -> LanduseCustomMappingError:
        custom_relpath = self.custom_mapping_relpath
        details: Dict[str, Any] = {}
        if custom_relpath:
            details["custom_mapping_relpath"] = custom_relpath
        if getattr(exc, "map_path", None):
            details["map_path"] = str(exc.map_path)
        if str(exc):
            details["error"] = str(exc)
        return LanduseCustomMappingError(
            str(exc),
            code=getattr(exc, "code", "LANDUSE_CUSTOM_MAP_INVALID"),
            details=details,
        )

    def get_mapping_dict(self, *, mode=None, dataset=None, upload_mapping=None) -> dict[str, dict]:
        """
        Returns the management mapping dictionary
        """
        mapping = self._resolve_effective_mapping_reference(
            self._source_mapping_for(mode=mode, dataset=dataset, upload_mapping=upload_mapping)
        )
        try:
            return load_map(mapping)
        except ManagementMapLoadError as exc:
            if self.custom_mapping_relpath:
                raise self._coerce_custom_mapping_load_error(exc) from exc
            raise

    @property
    def mode(self) -> LanduseMode:
        return self._mode

    def _set_mode_value(self, value: Any) -> None:
        if isinstance(value, (LanduseMode, int)) and int(value) == 5:
            require_single_input_policy(self, require_enabled=True)
        if isinstance(value, LanduseMode):
            self._mode = value
        elif isinstance(value, int):
            self._mode = LanduseMode(value)
        else:
            raise ValueError('most be LanduseMode or int')
    
    @mode.setter
    @nodb_setter
    def mode(self, value: Any) -> None:
        self._set_mode_value(value)

    @property
    def single_selection(self) -> int:
        """
        id of the selected management
        """
        return self._single_selection

    def _set_single_selection_value(self, landuse_single_selection: int) -> None:
        k = landuse_single_selection
        self._single_selection = k
        mapping_reference = self._resolve_effective_mapping_reference(self.mapping)
        self._single_man = get_management_summary(k, mapping_reference, **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {}))

    @single_selection.setter
    @nodb_setter
    def single_selection(self, landuse_single_selection: int) -> None:
        self._set_single_selection_value(landuse_single_selection)

    def apply_set_landuse_mode_updates(
        self,
        *,
        mode: Optional[Any] = None,
        single_selection: Optional[Any] = None,
    ) -> None:
        """Apply set-landuse-mode route updates in one lock scope."""

        if mode is None and single_selection is None:
            return

        with self.locked():
            missing = object()
            snapshot_mode = getattr(self, "_mode", missing)
            snapshot_single_selection = getattr(self, "_single_selection", missing)
            snapshot_single_man = getattr(self, "_single_man", missing)
            try:
                if mode is not None:
                    self.validate_landuse_mode_for_mofe(mode)
                    self._set_mode_value(mode)
                if single_selection is not None:
                    self._set_single_selection_value(single_selection)
            except Exception:
                # Grouped update boundary: restore prior in-memory state on failure.
                if snapshot_mode is missing:
                    if hasattr(self, "_mode"):
                        delattr(self, "_mode")
                else:
                    self._mode = snapshot_mode

                if snapshot_single_selection is missing:
                    if hasattr(self, "_single_selection"):
                        delattr(self, "_single_selection")
                else:
                    self._single_selection = snapshot_single_selection

                if snapshot_single_man is missing:
                    if hasattr(self, "_single_man"):
                        delattr(self, "_single_man")
                else:
                    self._single_man = snapshot_single_man
                raise

    def apply_build_landuse_selection_updates(
        self,
        *,
        nlcd_db: Optional[str] = None,
        mode: Optional[Any] = None,
    ) -> None:
        """Persist the build dataset and method in one lock scope."""

        if nlcd_db is None and mode is None:
            return

        with self.locked():
            missing = object()
            snapshot_nlcd_db = getattr(self, "_nlcd_db", missing)
            snapshot_mode = getattr(self, "_mode", missing)
            try:
                if mode is not None:
                    self.validate_landuse_mode_for_mofe(mode)
                    self._set_mode_value(mode)
                if nlcd_db is not None:
                    self._nlcd_db = nlcd_db
            except ValueError:
                if snapshot_nlcd_db is missing:
                    if hasattr(self, "_nlcd_db"):
                        delattr(self, "_nlcd_db")
                else:
                    self._nlcd_db = snapshot_nlcd_db

                if snapshot_mode is missing:
                    if hasattr(self, "_mode"):
                        delattr(self, "_mode")
                else:
                    self._mode = snapshot_mode
                raise

    @property
    def single_man(self) -> Optional[Any]:
        """
        management summary object
        """
        return self._single_man

    @property
    def mofe_buffer_selection(self) -> Optional[int]:
        """
        id of the selected management
        """
        value = getattr(self, '_mofe_buffer_selection', None)
        if value is None:
            return None
        if isinstance(value, str):
            token = value.strip()
            if not token:
                return None
            value = token
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @mofe_buffer_selection.setter
    @nodb_setter
    def mofe_buffer_selection(self, value: Optional[int]) -> None:
        if value is None:
            self._mofe_buffer_selection = None
            self._buffer_man = None
            return

        if isinstance(value, str):
            token = value.strip()
            if not token:
                self._mofe_buffer_selection = None
                self._buffer_man = None
                return
            try:
                parsed = int(token)
            except ValueError as exc:
                raise ValueError('mofe_buffer_selection must be an integer') from exc
        else:
            try:
                parsed = int(value)
            except (TypeError, ValueError) as exc:
                raise ValueError('mofe_buffer_selection must be an integer') from exc

        summary = self.validate_mofe_buffer_selection(parsed)
        self._mofe_buffer_selection = parsed
        self._buffer_man = summary

    def validate_mofe_buffer_selection(self, value, *, mode=None, dataset=None, upload_mapping=None):
        """Resolve a supplied selection before any input/source mutation."""
        if self.config_get_str("landuse", "mapping") == "palouse-agriculture" and self.multi_ofe and int(value) != 200:
            raise ValueError("Select the established perennial grass filter strip for a Palouse buffer.")
        mapping_reference = self._resolve_effective_mapping_reference(
            self._source_mapping_for(mode=mode, dataset=dataset, upload_mapping=upload_mapping)
        )
        return get_management_summary(int(value), mapping_reference)

    def parse_inputs(self, payload: Mapping[str, Any]) -> None:
        """
        Update configurable properties from a request payload that may contain
        string or JSON-native values.
        """
        if not isinstance(payload, Mapping):
            return

        raw_buffer = payload.get('mofe_buffer_selection')
        if isinstance(raw_buffer, (list, tuple, set)):
            raw_buffer = next((item for item in raw_buffer if item not in (None, '')), None)

        if raw_buffer in (None, ''):
            return

        self.mofe_buffer_selection = raw_buffer

    @property
    def buffer_man(self) -> Optional[Any]:
        """
        management summary object
        """
        return getattr(self, '_buffer_man', None)

    @property
    def has_landuse(self) -> bool:
        mode = self._mode

        if mode == LanduseMode.Undefined:
            return False

        else:
            return self.domlc_d is not None

    #
    # build
    #

    def clean(self) -> None:

        lc_dir = self.lc_dir
        preserve_names = {"user-defined", "landuse_user_defined_mapping.json", "single-user-defined"}
        custom_map = self.custom_mapping_relpath
        if custom_map:
            try:
                relative_map = normalize_relpath(custom_map)
            except ValueError:
                relative_map = ''
            if relative_map.startswith(_CUSTOM_MAPPING_RELPATH_PREFIX):
                preserve_names.add(relative_map.split("/", 2)[1])
        if self._corine_source_id() is not None:
            mapping = self.source_mapping
            if mapping and mapping != "eu-disturbed":
                map_path = Path(os.path.abspath(os.path.expanduser(mapping)))
                directory = Path(os.path.abspath(lc_dir))
                if directory in map_path.parents:
                    preserve_names.add(map_path.relative_to(directory).parts[0])
        _clear_directory_preserving_symlink_mount(lc_dir, preserve_names=preserve_names)
        os.makedirs(lc_dir, exist_ok=True)
        mutation = self.mutation_state() if self._owns_mutation_scope() else self.locked()
        with mutation:
            self._landuse_is_vrt = False

    def validate_landuse_mode_for_mofe(self, mode: Optional[Any] = None) -> None:
        if mode is None:
            effective_mode = self._mode
        elif isinstance(mode, LanduseMode):
            effective_mode = mode
        elif isinstance(mode, int):
            effective_mode = LanduseMode(mode)
        else:
            raise ValueError('most be LanduseMode or int')

        if effective_mode != LanduseMode.Single:
            return

        if self.multi_ofe:
            raise ValueError(MOFE_SINGLE_LANDUSE_MESSAGE)

    def symlink_landuse_map(
        self,
        landuse_fn: str,
        *,
        as_cropped_vrt: bool = False,
        crop_window: Optional[Tuple[int, int, int, int]] = None,
    ) -> None:
        landuse_src = os.path.abspath(landuse_fn)
        if not _exists(landuse_src):
            raise FileNotFoundError(f"Landuse map does not exist: {landuse_src}")

        os.makedirs(self.lc_dir, exist_ok=True)
        use_vrt = bool(as_cropped_vrt)
        ron = self.ron_instance
        if use_vrt:
            if crop_window is None:
                crop_window = ron.crop_window
            if crop_window is None:
                raise ValueError("Crop window cannot be identified for as_cropped_vrt=True")

        # Select the proposed path without publishing its state before preparation.
        ext = "vrt" if use_vrt else "tif"
        dest = _join(self.lc_dir, f"nlcd.{ext}")

        if use_vrt:
            build_windowed_vrt_from_window(
                landuse_src,
                dest,
                crop_window,
                reference_geotransform=ron.crop_reference_geotransform,
                reference_shape=ron.crop_reference_shape,
            )
        else:
            if os.path.lexists(dest):
                if os.path.islink(dest):
                    existing = os.path.realpath(dest)
                    if existing != landuse_src:
                        os.unlink(dest)
                else:
                    if os.path.samefile(dest, landuse_src):
                        pass
                    else:
                        raise FileExistsError(
                            f"Landuse map path already exists and is not a symlink: {dest}"
                        )

            if not os.path.lexists(dest):
                os.symlink(landuse_src, dest)

            prj_src = os.path.splitext(landuse_src)[0] + ".prj"
            if _exists(prj_src):
                prj_dest = os.path.splitext(dest)[0] + ".prj"
                if os.path.lexists(prj_dest):
                    if os.path.islink(prj_dest):
                        existing = os.path.realpath(prj_dest)
                        if existing != prj_src:
                            os.unlink(prj_dest)
                    else:
                        if os.path.samefile(prj_dest, prj_src):
                            pass
                        else:
                            raise FileExistsError(
                                "Landuse projection path already exists and is not a symlink: "
                                f"{prj_dest}"
                            )
                if not os.path.lexists(prj_dest):
                    os.symlink(prj_src, prj_dest)

        base = os.path.abspath(self.wd)
        if os.path.commonpath([base, landuse_src]) == base:
            request_catalog_refresh(self.wd, dest)
        else:
            self.logger.info(
                "Skipping catalog update for external landuse symlink: %s",
                landuse_src,
            )

        mutation = self.mutation_state() if self._owns_mutation_scope() else self.locked()
        with mutation:
            self._landuse_is_vrt = use_vrt

    def _build_ESDAC(self) -> None:
        from wepppy.eu.soils.esdac import ESDAC
        esd = ESDAC()

        domlc_d = {}

        watershed = self.watershed_instance
        for topaz_id, (lng, lat) in watershed.centroid_hillslope_iter():
            d = esd.query(lng, lat, ['usedo'])
            assert 'usedom' in d, d
            dom = d['usedom'][1]
            domlc_d[topaz_id] = str(dom)

        self.domlc_d = domlc_d

    def _build_lu10v5ua(self) -> None:
        from wepppy.au.landuse_201011 import Lu10v5ua
        lu = Lu10v5ua()

        domlc_d = {}

        watershed = self.watershed_instance
        for topaz_id, (lng, lat) in watershed.centroid_hillslope_iter():
            dom = lu.query_dom(lng, lat)
            domlc_d[topaz_id] = dom

        self.domlc_d = domlc_d

    @property
    def fractionals(self) -> Optional[List]:
        return getattr(self, '_fractionals', self.config_get_list('landuse', 'fractionals'))

    @fractionals.setter
    @nodb_setter
    def fractionals(self, value: List) -> None:
        self._fractionals = value

    @property
    def nlcd_db(self) -> Optional[str]:
        return getattr(self, '_nlcd_db', self.config_get_str('landuse', 'nlcd_db'))

    @nlcd_db.setter
    @nodb_setter
    def nlcd_db(self, value: str) -> None:
        self._nlcd_db = value

    def _classify_hillslope_landcover(self, lc_fn: str, subwta_fn: str) -> dict[str, str]:
        if wepppyo3 is None:
            self.logger.info('Building landcover grid from NLCD raster using LandcoverMap.build_lcgrid')
            # create LandcoverMap instance
            lc = LandcoverMap(lc_fn)

            # build the grid
            # domlc_fn map is a Landuse property
            # domlc_d is a dictionary with topaz_id keys
            domlc_d = lc.build_lcgrid(subwta_fn, None)
        else:
            self.logger.info('Building landcover grid from NLCD raster using wepppyo3 identify_mode_single_raster_key')
            wait_s = get_peridot_input_wait_s()
            poll_s = get_peridot_input_poll_s()
            _wait_for_gdal_openable_raster(subwta_fn, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
            _wait_for_gdal_openable_raster(lc_fn, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
            domlc_d = identify_mode_single_raster_key(
                key_fn=subwta_fn, parameter_fn=lc_fn, ignore_channels=True, ignore_keys=set())
        return {str(k): str(v) for k, v in domlc_d.items()}

    def _build_NLCD(self, retrieve_nlcd: bool = True) -> None:
        _map = self.ron_instance.map

        # Get NLCD 2011 from wmesque webservice
        if retrieve_nlcd:
            self._landuse_is_vrt = False
        lc_fn = self.lc_fn

        if retrieve_nlcd:
            wmesque_retrieve(self.nlcd_db, _map.extent, lc_fn, _map.cellsize,
                             v=self.wmesque_version, wmesque_endpoint=self.wmesque_endpoint)
            request_catalog_refresh(self.wd, lc_fn)
        elif not _exists(lc_fn):
            raise FileNotFoundError(f"'{lc_fn}' not found!")

        subwta_fn = self.watershed_instance.subwta

        classes = self._classify_hillslope_landcover(lc_fn, subwta_fn)
        if self.config_get_str("landuse", "mapping") == "palouse-agriculture":
            catalog = self._palouse_catalog()
            unknown = set(classes.values()).difference(catalog)
            if unknown:
                raise ValueError(f"Unmapped palouse-agriculture landcover codes: {sorted(unknown)}")
            snapshot = {
                "identity": self._palouse_source_identity(catalog),
                "classes": dict(classes),
            }
            if "palouse_ag" in (self.mods or ()):
                from wepppy.nodb.mods.palouse_ag import PalouseAg
                snapshot["classification"], classes = PalouseAg.getInstance(self.wd).resolve(self, classes, catalog)
            self._palouse_source = snapshot
        self.domlc_d = classes

    def _palouse_catalog(self) -> dict:
        if self.source_mapping != "palouse-agriculture" or self.custom_mapping_relpath:
            raise ValueError("Palouse Agriculture requires the palouse-agriculture mapping.")
        return self.get_mapping_dict()

    def _palouse_source_identity(self, catalog: dict) -> dict:
        from wepppy.all_your_base.file_digest import sha256_file

        source = self.user_defined_landcover_fn if self.mode == LanduseMode.UserDefined else self.nlcd_db
        identity = {
            "mode": int(self.mode),
            "source": source,
            "landcover_sha256": sha256_file(self.lc_fn),
            "delineation_sha256": sha256_file(self.watershed_instance.subwta),
            # The buffer entry is outside the original agricultural footprint.
            "catalog_sha256": hashlib.sha256(json.dumps(
                {key: entry for key, entry in catalog.items() if key != "200"}, sort_keys=True
            ).encode()).hexdigest(),
        }

        if "palouse_ag" in (self.mods or ()):
            identity["boundary_sha256"] = sha256_file(self.watershed_instance.bound_shp)
        return identity

    @property
    def palouse_classification(self):
        if self.mode not in (LanduseMode.Gridded, LanduseMode.UserDefined):
            return None
        return (getattr(self, "_palouse_source", None) or {}).get("classification")

    def agriculture_treatments(self) -> dict[str, str]:
        """Return the original catalog's selectable agriculture keys and descriptions."""
        if self.config_get_str("landuse", "mapping") != "palouse-agriculture":
            raise ValueError("Agriculture scenarios require the Palouse Agriculture preset.")
        return {k: entry["Description"] for k, entry in self._palouse_catalog().items()
                if entry.get("DisturbedClass") == "agriculture crops" and entry.get("FertilizerProgram")}

    def agriculture_source_hillslopes(self) -> set[str]:
        """Return the original crop footprint for Omni after verifying the source build."""
        catalog = self._palouse_catalog()
        saved = getattr(self, "_palouse_source", None)
        rebuild = "Build Landuse to refresh the Palouse Agriculture source footprint."
        if not saved:
            raise ValueError(rebuild)
        try:
            identity = self._palouse_source_identity(catalog)
        except FileNotFoundError as exc:
            raise ValueError(rebuild) from exc
        if saved["identity"] != identity:
            raise ValueError(rebuild)
        return {
            hill for hill, key in saved["classes"].items()
            if catalog[key].get("DisturbedClass") == "agriculture crops"
            and catalog[key].get("FertilizerProgram") is not None
        }

    def user_defined_raster_destination(self) -> Path:
        destination = Path(self.lc_dir)
        if (not destination.resolve().is_relative_to(Path(self.wd).resolve())
                or (destination.is_symlink() and not _is_managed_landuse_projection(destination))):
            raise UserDefinedLanduseIncompatible("Expected a run-owned land-use directory.")
        return destination

    @staticmethod
    def align_user_defined_raster(source: Path, grid: str, aligned: Path) -> None:
        """Preserve genuine code zero while marking cells outside upload coverage."""
        from rasterio.errors import CRSError, WarpOperationError
        from wepppy.all_your_base.geo import raster_stacker

        try:
            raster_stacker(
                str(source), grid, str(aligned),
                dst_nodata=float(np.iinfo(np.int32).min), dst_dtype="float64",
            )
        except (ValueError, CRSError, WarpOperationError) as exc:
            raise UserDefinedLanduseIncompatible(
                "The raster could not be aligned to the watershed. Check its projection and class values."
            ) from exc

    @staticmethod
    def _covered_upload_segments(aligned_path: Path, subwta_fn: str, mofe_map_fn: str):
        import rasterio

        covered = {}
        with rasterio.open(aligned_path) as raster, rasterio.open(subwta_fn) as subwta, rasterio.open(mofe_map_fn) as mofe:
            if (raster.shape != subwta.shape or raster.shape != mofe.shape
                    or raster.transform != subwta.transform or raster.transform != mofe.transform):
                raise UserDefinedLanduseIncompatible("The land-use and watershed grids do not match.")
            for _, window in raster.block_windows(1):
                valid = raster.read_masks(1, window=window) != 0
                hills = subwta.read(1, window=window, masked=True)
                segments = mofe.read(1, window=window, masked=True)
                valid &= ~np.ma.getmaskarray(hills) & ~np.ma.getmaskarray(segments)
                pairs = np.column_stack((hills.data[valid], segments.data[valid]))
                for topaz_id, segment_id in np.unique(pairs, axis=0):
                    if not is_channel(topaz_id):
                        covered.setdefault(str(topaz_id), set()).add(str(segment_id))
        return covered

    def inspect_user_defined_raster(
        self, aligned_path: Path, *, mapping: str, dataset: str | None, buffer_code: int | None,
    ) -> list[str]:
        """Check that the ordinary builder can classify every modeled unit."""
        watershed = self.watershed_instance
        if not watershed.is_abstracted:
            from wepppy.nodb.core.watershed import WatershedNotAbstractedError

            raise WatershedNotAbstractedError()

        hillslope_ids = {str(key) for key in watershed.subs_summary if not is_channel(key)}
        if not hillslope_ids:
            raise UserDefinedLanduseIncompatible("The watershed has no modeled hillslopes.")
        coverage = count_intersecting_raster_key_pairs(
            key_fn=watershed.subwta, key2_fn=str(aligned_path), ignore_channels=True,
            ignore_keys=set(), ignore_keys2=set(),
        )
        missing_hillslopes = hillslope_ids - coverage.keys()
        if missing_hillslopes:
            raise UserDefinedLanduseIncompatible(
                f"The raster does not cover {len(missing_hillslopes)} modeled hillslopes."
            )
        assignments = self._classify_hillslope_landcover(str(aligned_path), watershed.subwta)
        classified_ids = {key for key in assignments if not is_channel(key)}
        if classified_ids != hillslope_ids:
            raise UserDefinedLanduseIncompatible(
                f"The raster does not align with the modeled hillslopes "
                f"({len(hillslope_ids - classified_ids)} missing, {len(classified_ids - hillslope_ids)} extra)."
            )
        codes = {assignments[key] for key in hillslope_ids}
        if mapping == "palouse-agriculture":
            codes.update(str(code) for hill in hillslope_ids for code in coverage[hill])

        if self.multi_ofe:
            model_segments = watershed.mofe_nsegments or {}
            expected = {str(key): {str(i) for i in range(1, int(count) + 1)}
                        for key, count in model_segments.items() if not is_channel(key)}
            if expected.keys() != hillslope_ids or not all(expected.values()):
                raise UserDefinedLanduseIncompatible("The watershed has incomplete modeled OFE segments.")
            covered = self._covered_upload_segments(aligned_path, watershed.subwta, watershed.mofe_map)
            missing_segments = {key for key, segments in expected.items() if segments - covered.get(key, set())}
            if missing_segments:
                raise UserDefinedLanduseIncompatible(
                    f"The raster does not cover the modeled OFE segments on {len(missing_segments)} hillslopes."
                )
            segment_assignments = {
                str(key): {str(i): str(code) for i, code in segments.items()}
                for key, segments in self._classify_mofe_landcover(
                    str(aligned_path), watershed.subwta, watershed.mofe_map
                ).items() if not is_channel(key)
            }
            actual = {key: set(segments) for key, segments in segment_assignments.items()}
            if actual != expected:
                mismatched = {key for key in expected.keys() | actual.keys()
                              if expected.get(key) != actual.get(key)}
                raise UserDefinedLanduseIncompatible(
                    f"The raster does not cover the modeled OFE segments on {len(mismatched)} hillslopes."
                )
            codes.update(code for segments in segment_assignments.values() for code in segments.values())

        source = dict(mode=LanduseMode.UserDefined, dataset=dataset, upload_mapping=mapping)
        table = self.get_mapping_dict(**source)
        if buffer_code is not None:
            codes.add(str(buffer_code))
        if "disturbed" in self.mods:
            from wepppy.nodb.mods.disturbed import build_disturbed_key_lookup

            wildfire_keys = build_disturbed_key_lookup(table)
            for vegetation in ("forest", "shrub", "grass"):
                for severity in ("low", "moderate", "high"):
                    codes.add(wildfire_keys[f"{vegetation}_{severity}_sev_fire"])

        missing = sorted(codes - table.keys())
        if missing:
            detail = ", ".join(missing[:20])
            if len(missing) > 20:
                detail += f" and {len(missing) - 20} more"
            raise UserDefinedLanduseIncompatible(f"Unmapped land-use codes: {detail}.")

        self._verify_upload_management_files(codes, **source)
        return sorted(codes)

    def _verify_upload_management_files(self, codes, *, mode, dataset, upload_mapping):
        mapping_reference = self._resolve_effective_mapping_reference(
            self._source_mapping_for(mode=mode, dataset=dataset, upload_mapping=upload_mapping)
        )
        for code in sorted(codes):
            try:
                get_management_summary(code, mapping_reference).get_management()
            except (AssertionError, IndexError, OSError, TypeError, ValueError) as exc:
                raise UserDefinedLanduseIncompatible(
                    f"Cannot read the management file for code {code}."
                ) from exc

    def observe_user_defined_upload(self, *, mapping: str, dataset: str | None):
        """Bind ordered map records, relevant selections, and current watershed inputs."""
        watershed = self.watershed_instance
        paths = (watershed.subwta, watershed.mofe_map) if self.multi_ofe else (watershed.subwta,)
        observation = observe_raster_dependencies(paths)
        if observation is None:
            raise UserDefinedLanduseIncompatible(
                "The watershed raster identity could not be verified. Rebuild the watershed."
            )
        table = self.get_mapping_dict(mode=LanduseMode.UserDefined, dataset=dataset, upload_mapping=mapping)
        signatures = {
            "geometry": observation.signature,
            "hillslopes": sorted(map(str, watershed.subs_summary)),
            "segments": watershed.mofe_nsegments if self.multi_ofe else None,
            "mapping": list(table.items()),
            "buffer_active": getattr(watershed, "mofe_buffer", None) is not None and bool(watershed.mofe_buffer),
        }
        fingerprint = hashlib.sha256(json.dumps(signatures, sort_keys=True).encode()).hexdigest()
        return observation, fingerprint

    def user_defined_selection_identity(self) -> list:
        return [int(self.mode), self.nlcd_db, self.mapping, self.mofe_buffer_selection, self.landuse_is_vrt]

    def publish_user_defined_raster(
        self, staging: Path, *, filename: str, mapping: str, dataset: str | None,
        buffer_code: int | None, expected_inputs: dict | None = None,
        receipt_digest: str | None = None, invalidate_build: Callable[[], None] | None = None,
        batch_raw_digest: str | None = None,
    ) -> None:
        """Publish admitted uploads and their matching land-use selections."""
        from wepppy.all_your_base.file_digest import sha256_file
        from wepppy.nodb._derived_build import finalize, publish_files

        with finalize(self) as files:
            if expected_inputs is not None:
                observation, fingerprint = self.observe_user_defined_upload(mapping=mapping, dataset=dataset)
                if fingerprint != expected_inputs["fingerprint"]:
                    raise ValueError("Land-use inputs changed after admission. Submit the raster again.")
                self._verify_upload_management_files(
                    expected_inputs["codes"], mode=LanduseMode.UserDefined, dataset=dataset, upload_mapping=mapping,
                )
                observation.check_unchanged()

                if getattr(self, "_user_defined_upload_receipt", None) == receipt_digest:
                    accepted_dataset = dataset if dataset is not None else expected_inputs["selection"][1]
                    accepted = [int(LanduseMode.UserDefined), accepted_dataset, mapping, buffer_code, False]
                    if (self.user_defined_selection_identity() != accepted
                            or self.user_defined_landcover_fn != filename):
                        raise ValueError("Applied land-use settings changed after admission. Submit the raster again.")
                    for candidate in staging.iterdir():
                        applied = Path(self.lc_dir) / candidate.name
                        if applied.is_symlink() or sha256_file(applied) != sha256_file(candidate):
                            raise ValueError("The applied land-use upload changed. Submit the raster again.")
                elif self.user_defined_selection_identity() != expected_inputs["selection"]:
                    raise ValueError("Land-use settings changed after admission. Submit the raster again.")

            files.enter_context(publish_files(staging, self.lc_dir, self))
            self._set_mode_value(LanduseMode.UserDefined)
            self._mapping = mapping
            self._user_defined_landcover_fn = filename
            self._landuse_is_vrt = False
            self._batch_user_defined_raw_digest = batch_raw_digest
            self._user_defined_upload_receipt = receipt_digest
            if dataset is not None:
                self._nlcd_db = dataset
            self._mofe_buffer_selection = buffer_code
            self._buffer_man = None if buffer_code is None else self.validate_mofe_buffer_selection(buffer_code)
            if invalidate_build is not None:
                invalidate_build()

    def _align_batch_user_defined_raster(self, expected_digest: str) -> None:
        """Align a copied batch source to the leaf watershed before accepting it."""
        from tempfile import TemporaryDirectory
        from wepppy.all_your_base.file_digest import sha256_file
        from wepppy.nodb._derived_build import finalize, publish_files

        source_name = self.user_defined_landcover_fn
        if not source_name or Path(source_name).name != source_name:
            raise UserDefinedLanduseIncompatible("The batch land-use upload is unavailable.")
        destination = self.user_defined_raster_destination()
        source = destination / f"_{source_name}"
        if (source.is_symlink() or not source.resolve().is_relative_to(Path(self.wd).resolve())
                or sha256_file(source, use_cache=False) != expected_digest):
            raise UserDefinedLanduseIncompatible("The batch land-use upload changed. Upload it again.")
        with TemporaryDirectory(prefix=".align-batch-landuse-", dir=destination) as staging:
            aligned = Path(staging) / "nlcd.tif"
            self.align_user_defined_raster(source, self.watershed_instance.subwta, aligned)
            if sha256_file(source, use_cache=False) != expected_digest:
                raise UserDefinedLanduseIncompatible("The batch land-use upload changed during alignment.")
            self.inspect_user_defined_raster(
                aligned, mapping=self.mapping, dataset=self.nlcd_db,
                buffer_code=self.mofe_buffer_selection,
            )
            with finalize(self) as files:
                files.enter_context(publish_files(staging, destination, self))
                self._landuse_is_vrt = False

    @property
    def single_user_defined_filename(self) -> Optional[str]:
        metadata = source_metadata(self)
        return metadata.get("filename") if isinstance(metadata, dict) else None

    def _build_single_user_defined(self) -> None:
        from wepppy.wepp.management.managements import ManagementSummary
        require_single_input_policy(self, watershed=self.watershed_instance, require_enabled=True)
        path = write_generated_source(self, "landuse")
        summary = ManagementSummary(Key="single-user-defined", ManagementFile=os.path.basename(path),
                                    ManagementDir=self.lc_dir, Description="Single User-Defined",
                                    Color=(80, 130, 100, 255))
        previous = (self.managements or {}).get("single-user-defined")
        for cover in ("cancov", "inrcov", "rilcov"):
            setattr(summary, cover + "_override", getattr(previous, cover + "_override", None))
        self.managements = {"single-user-defined": summary}
        self.domlc_d = {str(topaz_id): "single-user-defined" for topaz_id in self.watershed_instance._subs_summary}

    def _build_single_selection(self) -> None:
        assert self.single_selection is not None

        domlc_d = {}

        watershed = self.watershed_instance
        for topaz_id in watershed._subs_summary:
            domlc_d[topaz_id] = str(self.single_selection)

        self.domlc_d = domlc_d

    def _build_spatial_api(self) -> None:
        # fetch landcover map

        _map = self.ron_instance.map

        # Get NLCD 2011 from wmesque webservice
        lc_fn = _join(self.lc_dir, "nlcd.tif")

        wmesque_retrieve(self.nlcd_db, _map.extent, lc_fn, _map.cellsize, 
                         v=self.wmesque_version, wmesque_endpoint=self.wmesque_endpoint)
        request_catalog_refresh(self.wd, lc_fn)

        # read the keys out of the raster
        nlcd, transform, proj = read_raster(lc_fn, dtype=np.int32)

        doms = set([int(x) for x in nlcd.flatten()])
        doms = sorted(doms)

        managements = {}
        mapping_reference = self._resolve_effective_mapping_reference(self.source_mapping)
        for dom in doms:
            man = managements[dom] = get_management_summary(dom, mapping_reference, **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {}))

            # copy the management file to landuse directory
            shutil.copyfile(_join(man.man_dir, man.man_fn), _join(self.lc_dir, _split(man.man_fn)[-1]))
            managements[dom].man_dir = self.lc_dir

        with self.locked():
            self._landuse_is_vrt = False
            self._managements = managements

    def build(self, retrieve_nlcd: bool = True) -> None:
        assert not self.islocked()
        self.logger.info('Building landuse')
        os.makedirs(self.lc_dir, exist_ok=True)

        wd = self.wd

        if self._mode == LanduseMode.SpatialAPI:
            self._build_spatial_api()
            return

        watershed = self.watershed_instance
        if not watershed.is_abstracted:
            from wepppy.nodb.core.watershed import WatershedNotAbstractedError
            raise WatershedNotAbstractedError()

        require_single_input_policy(self, watershed=watershed, require_enabled=self._mode == LanduseMode.SingleUserDefined)
        self.validate_landuse_mode_for_mofe()

        from wepppy.nodb.project_config_capabilities import (
            resolve_run_capability_authority,
        )

        run_authority = resolve_run_capability_authority(self)
        effective_locales = run_authority.runtime_tokens or tuple(self.locales or ())

        if self._mode in [LanduseMode.RRED_Burned, LanduseMode.RRED_Unburned]:
            from wepppy.nodb.mods.rred import Rred
            rred = Rred.getInstance(wd)
            rred.build_landuse(self._mode)
            self = self.getInstance(wd)  # reload instance from .nodb
            self.build_managements()
            return

        batch_raw_digest = getattr(self, "_batch_user_defined_raw_digest", None)
        if self._mode == LanduseMode.UserDefined and batch_raw_digest:
            self._align_batch_user_defined_raster(batch_raw_digest)

        with self.locked():
            self._armored_bare_origins = {}
            self._armored_bare_selections = {}
            if self._mode != LanduseMode.UserDefined and retrieve_nlcd:
                self.clean()
            if self._mode == LanduseMode.SingleUserDefined:
                self._build_single_user_defined()
            elif self._mode == LanduseMode.UserDefined:
                self._build_NLCD(retrieve_nlcd=False)
            elif self._mode == LanduseMode.Gridded:
                if 'au' in effective_locales:
                    self._build_lu10v5ua()
                else:
                    self._build_NLCD(retrieve_nlcd=retrieve_nlcd)
            elif self._mode == LanduseMode.Single:
                self._build_single_selection()
            elif self._mode == LanduseMode.Undefined:
                raise Exception('LanduseMode is not set')
            if self.multi_ofe:
                # MOFE assignments are produced later by _build_multiple_ofe(); clear
                # stale values now so pre-build passes cannot run pair-count work.
                self.domlc_mofe_d = None
                self._invalidate_mofe_pair_count_cache(reason='landuse_build_cycle_reset')

        if not self.multi_ofe:
            self.build_managements()

        if 'rap' in self.mods:
            from wepppy.nodb.mods.rap import RAP
            with self.timed('  Calculating RAP'):
                rap = RAP.getInstance(wd)
                year = int(self.nlcd_db[-4:])
                rap.acquire_rasters(year)
                rap.analyze()
        else:
            rap = None

        if self.multi_ofe:
            if self._mode == LanduseMode.SingleUserDefined:
                assignments = {
                    str(topaz_id): {str(index): "single-user-defined" for index in range(1, int(count) + 1)}
                    for topaz_id, count in watershed.mofe_nsegments.items()
                }
                self._build_multiple_ofe(domlc_mofe_override=assignments)
            else:
                self._build_multiple_ofe()

        self = Landuse.getInstance(wd)
        with self.locked():
            self._defer_disturbed_management_rebuild = True
        try:
            self.trigger(TriggerEvents.LANDUSE_DOMLC_COMPLETE)
            self = Landuse.getInstance(wd)
            self.build_managements()
        finally:
            self = Landuse.getInstance(wd)
            with self.locked():
                self._defer_disturbed_management_rebuild = False

        self.set_cover_defaults()
        if rap:
            self.logger.info('Calculating covers from RAP')

            cancov_d = {}
            for i, (topaz_id, dom) in enumerate(self.domlc_d.items()):
                if topaz_id.endswith('4'):
                    continue

                _tree_cov = rap.data[RAP_Band.TREE][topaz_id] / 100.0
                _shrub_cov = rap.data[RAP_Band.SHRUB][topaz_id] / 100.0
                _grass_cov = (rap.data[RAP_Band.ANNUAL_FORB_AND_GRASS][topaz_id] + rap.data[RAP_Band.PERENNIAL_FORB_AND_GRASS][topaz_id]) / 100.0

                man_summary = self.managements[dom]

                # rhem has rap but no disturbed class
                disturbed_class = getattr(man_summary, 'disturbed_class', None)
                self.logger.debug(
                    'RAP cover lookup topaz_id=%s dom=%s disturbed_class=%s',
                    topaz_id,
                    dom,
                    disturbed_class,
                )

                if disturbed_class in (None, '', 'armored bare'):
                    continue

                cancov = 0.0
                if disturbed_class in ['tall grass', 'grass high sev fire', 'grass moderate sev fire', 'grass low sev fire']:
                    cancov = _grass_cov
                elif disturbed_class in ['shrub', 'shrub high sev fire', 'shrub moderate sev fire', 'shrub low sev fire']:
                    cancov = _grass_cov + _shrub_cov
                elif is_forest_cover_disturbed_class(disturbed_class):
                    cancov = _grass_cov + _shrub_cov + _tree_cov
                cancov_d[topaz_id] = max(cancov, 0.05)

#            self.logger.info(f"cancov: {cancov_d}")
            self.logger.info('Calculated RAP covers for %s disturbed hillslopes', len(cancov_d))

            if cancov_d:
                self.hillslope_cancovs = cancov_d

            # need to find covers by landuse type
            area_data = {}
            for i, (topaz_id, dom) in enumerate(self.domlc_d.items()):
                if topaz_id.endswith('4'):
                    continue

                if dom not in area_data:
                    area_data[dom] = []

                area = watershed.hillslope_area(topaz_id)
                _cancov=cancov_d.get(topaz_id, None)
                if _cancov is not None:
                    area_data[dom].append(dict(area=area, cancov=_cancov))

            with self.locked():
                cancov = 0.0
                for dom, values in area_data.items():
                    if self.managements[dom].disturbed_class == "armored bare":
                        continue
                    dom_total_area = sum(d['area'] for d in values)
                    x = sum(d['area'] * d['cancov'] for d in values)
                    if dom_total_area > 0.0:
                        cancov = x / dom_total_area
                    self._modify_coverage(dom, 'cancov', cancov)

        try:
            prep = RedisPrep.getInstance(self.wd)
            prep.timestamp(TaskEnum.build_landuse)
        except FileNotFoundError:
            pass

        self._build_fractionals()

    def _build_fractionals(self) -> None:
        global wepppyo3

        fractionals = self.fractionals
        frac_dir = _join(self.lc_dir, 'fractionals')

        if len(fractionals) == 0:
            return

        os.makedirs(frac_dir, exist_ok=True)

        _map = self.ron_instance.map
        subwta_fn = self.watershed_instance.subwta

        frac_d = {}
        dom_d = {}
        wait_s = get_peridot_input_wait_s()
        poll_s = get_peridot_input_poll_s()
        if wepppyo3 is not None:
            _wait_for_gdal_openable_raster(subwta_fn, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
        for frac in fractionals:
            lc_fn = _join(frac_dir, frac.replace('/', '_') + '.tif')
            wmesque_retrieve(frac, _map.extent, lc_fn, _map.cellsize, 
                             v=self.wmesque_version, wmesque_endpoint=self.wmesque_endpoint)
            request_catalog_refresh(self.wd, lc_fn)

            if wepppyo3 is None:
                lc = LandcoverMap(lc_fn)

                dom_d[frac] = lc.build_lcgrid(subwta_fn)
                frac_d[frac] = lc.calc_fractionals(subwta_fn)
            else:
                _wait_for_gdal_openable_raster(lc_fn, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
                dom_d[frac] = identify_mode_single_raster_key(
                    key_fn=subwta_fn, parameter_fn=lc_fn, ignore_channels=True, ignore_keys=set())
                dom_d[frac] = {k: str(v) for k, v in dom_d[frac].items()}

                frac_d[frac] = identify_mode_single_raster_key(
                    key_fn=subwta_fn, parameter_fn=lc_fn, ignore_channels=True, ignore_keys=set())
                frac_d[frac] = {k: str(v) for k, v in frac_d[frac].items()}

        with open(_join(frac_dir, 'dom.json'), 'w') as fp:
            json.dump(dom_d, fp, indent=2)

        with open(_join(frac_dir, 'fractionals.json'), 'w') as fp:
            json.dump(frac_d, fp, indent=2)

    def _classify_mofe_landcover(
        self, lc_fn: str, subwta_fn: str, mofe_map_fn: str,
    ) -> dict[str, dict[str, str]]:
        if wepppyo3 is None:
            return LandcoverMap(lc_fn).build_lcgrid(subwta_fn, mofe_map_fn)

        wait_s = get_peridot_input_wait_s()
        poll_s = get_peridot_input_poll_s()
        for path in (subwta_fn, mofe_map_fn, lc_fn):
            _wait_for_gdal_openable_raster(path, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
        assignments = identify_mode_intersecting_raster_keys(
            key_fn=subwta_fn, key2_fn=mofe_map_fn, parameter_fn=lc_fn,
        )
        return {
            topaz_id: {segment_id: str(code) for segment_id, code in segments.items()}
            for topaz_id, segments in assignments.items()
        }

    def _build_multiple_ofe(
        self,
        *,
        domlc_mofe_override: Optional[Mapping[str, Mapping[str, Any]]] = None,
    ) -> None:
        from wepppy.nodb.mods.disturbed import Disturbed

        wd = self.wd

        watershed = self.watershed_instance
        require_single_input_policy(self, watershed=watershed)
        disturbed = None if single_input_uploads_enabled(self) else Disturbed.tryGetInstance(wd)
        if disturbed is not None:
            _land_soil_replacements_d = disturbed.land_soil_replacements_d
        else:
            _land_soil_replacements_d = None

        if domlc_mofe_override is not None:
            domlc_d = {
                str(topaz_id): {
                    str(mofe_id): str(dom)
                    for mofe_id, dom in ofe_map.items()
                }
                for topaz_id, ofe_map in domlc_mofe_override.items()
            }
        elif "palouse_ag" in (self.mods or ()):
            domlc_d = {
                str(hill): {str(i): str(self.domlc_d[str(hill)]) for i in range(1, int(count) + 1)}
                for hill, count in watershed.mofe_nsegments.items()
            }
        else:
            domlc_d = self._classify_mofe_landcover(self.lc_fn, watershed.subwta, watershed.mofe_map)

        mapping_reference = self._resolve_effective_mapping_reference(self.source_mapping)
        cached_managements = self.managements or {}
        refresh_provider = domlc_mofe_override is None and (
            getattr(self, "_mode", None) == LanduseMode.UserDefined or self._corine_source_id() is not None
        )
        managements = {} if refresh_provider else dict(cached_managements)

        def resolve_segment_management(dom):
            summary = get_management_summary(
                dom, mapping_reference,
                **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {}),
            )
            cached = cached_managements.get(dom)
            if cached is not None and (cached.man_fn, cached.disturbed_class) == (summary.man_fn, summary.disturbed_class):
                for cover in ("cancov", "inrcov", "rilcov"):
                    setattr(summary, f"{cover}_override", getattr(cached, f"{cover}_override", None))
            return summary

        if refresh_provider:
            base_classes = {code for topaz_id, code in (self.domlc_d or {}).items() if not is_channel(topaz_id)}
            managements.update({code: resolve_segment_management(code) for code in base_classes})

        if disturbed is not None and domlc_mofe_override is None:
            disturbed_key_lookup = disturbed.get_disturbed_key_lookup()
            burn_shrubs = disturbed.burn_shrubs
            burn_grass = disturbed.burn_grass
            sbs = disturbed.get_sbs()

            if sbs is not None:
                self.logger.info('Applying burn severities to landuse by multiple OFE')

                wait_s = get_peridot_input_wait_s()
                poll_s = get_peridot_input_poll_s()
                _wait_for_gdal_openable_raster(watershed.subwta, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
                _wait_for_gdal_openable_raster(watershed.mofe_map, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
                _wait_for_gdal_openable_raster(disturbed.disturbed_cropped, timeout_s=wait_s, poll_s=poll_s, logger=self.logger)
                # Use direct zonal dominance over the SBS raster instead of global-mode fallback.
                # SBS.data already classifies pixels; nodata remains unburned.
                sbs_lc_d = sbs.build_lcgrid(watershed.subwta, watershed.mofe_map)
                
                for k, v in sbs_lc_d.items():
                    for k2, v2 in v.items():
                        sbs_lc_d[k][k2] = str(v2)
                        
            
                meta = {}
                for topaz_id, hill_sbs_d in sbs_lc_d.items():
                    if (int(topaz_id) - 4) % 10 == 0:
                        continue

                    for mofe_id, val in hill_sbs_d.items():
                        dom = domlc_d[topaz_id][mofe_id]
                        if dom not in managements:
                            managements[dom] = resolve_segment_management(dom)
                        man = managements[dom]

                        burn_class = val if val in ('130', '131', '132', '133') else '130'

                        if burn_class in ['131', '132', '133']:
                            if is_unburned_forest_disturbed_class(man.disturbed_class):
                                domlc_d[topaz_id][mofe_id] = {'131': disturbed_key_lookup['forest_low_sev_fire'], 
                                                            '132': disturbed_key_lookup['forest_moderate_sev_fire'], 
                                                            '133': disturbed_key_lookup['forest_high_sev_fire']}[burn_class]

                            elif man.disturbed_class == 'shrub' and burn_shrubs:
                                domlc_d[topaz_id][mofe_id] = {'131': disturbed_key_lookup['shrub_low_sev_fire'], 
                                                            '132': disturbed_key_lookup['shrub_moderate_sev_fire'], 
                                                            '133': disturbed_key_lookup['shrub_high_sev_fire']}[burn_class]
                                
                            elif man.disturbed_class in ['tall grass'] and burn_grass:
                                domlc_d[topaz_id][mofe_id] = {'131': disturbed_key_lookup['grass_low_sev_fire'], 
                                                            '132': disturbed_key_lookup['grass_moderate_sev_fire'], 
                                                            '133': disturbed_key_lookup['grass_high_sev_fire']}[burn_class]

                        meta[topaz_id] = dict(burn_class=burn_class, disturbed_class=man.disturbed_class)

        total_mofe_segments = sum(len(hill_sbs_d) for hill_sbs_d in domlc_d.values())
        self.logger.info(
            'Prepared multi-OFE landuse assignments for %s hillslopes (%s OFE segments)',
            len(domlc_d),
            total_mofe_segments,
        )
        self.logger.debug('domlc_d = %s', domlc_d)

        if 'rap' in self.mods:
            self.logger.info(f'acquiring rap')
            from wepppy.nodb.mods.rap import RAP

            rap = RAP.getInstance(wd)
        else:
            rap = None


        lc_dir = self.lc_dir
        task_args_list: List[Tuple[str, str, int, List[Dict[str, Any]]]] = []

        watershed = self.watershed_instance
        cancov_d = {}
        for topaz_id in watershed._subs_summary:
            if rap is not None:
                cancov_d[topaz_id] = {}

            self.logger.debug('building management for hillslope: %s', topaz_id)

            nsegments = int(watershed.mofe_nsegments[str(topaz_id)])
            if single_input_uploads_enabled(self) and not 1 <= nsegments <= 32:
                raise ValueError("Single-input projects support 1–32 OFEs per hillslope.")
            mofe_lc_fn = _join(lc_dir, f'hill_{topaz_id}.mofe.man')

            mofe_ids = sorted(domlc_d[str(topaz_id)], key=int)
            if set(mofe_ids) != {str(index) for index in range(1, nsegments + 1)}:
                raise ValueError(f'MOFE landuse assignments have incomplete OFE segments for Topaz ID: {topaz_id}')

            apply_buffer = watershed.mofe_buffer and not str(topaz_id).endswith('1')
            if apply_buffer:
                buffer_selection = self.mofe_buffer_selection
                if buffer_selection is not None:
                    buffer_selection = str(buffer_selection)
                domlc_d[topaz_id][mofe_ids[-1]] = buffer_selection

            doms = [domlc_d[topaz_id][_id] for _id in mofe_ids]

            segment_plans: List[Dict[str, Any]] = []
            for i, dom in enumerate(doms):
                mofe_id = str(i + 1)

                if dom not in managements:
                    managements[dom] = resolve_segment_management(dom)

                summary = managements[dom]
                disturbed_class = summary.disturbed_class
                texid = 'sand loam'
                replacements = None
                cancov_override = getattr(summary, 'cancov_override', None)
                rdmax = None
                xmxlai = None

                if disturbed_class is None or disturbed_class == '':
                    pass
                else:
                    if _land_soil_replacements_d is not None:
                        replacements = _land_soil_replacements_d.get((texid, disturbed_class))

                    if rap is not None and disturbed_class != "armored bare":
                        _tree_cov = rap.mofe_data[RAP_Band.TREE][topaz_id][mofe_id] / 100.0
                        _shrub_cov = rap.mofe_data[RAP_Band.SHRUB][topaz_id][mofe_id] / 100.0
                        _grass_cov = (rap.mofe_data[RAP_Band.ANNUAL_FORB_AND_GRASS][topaz_id][mofe_id] + rap.mofe_data[RAP_Band.PERENNIAL_FORB_AND_GRASS][topaz_id][mofe_id]) / 100.0
                        cancov = 0.0
                        if disturbed_class in ['tall grass', 'grass high sev fire', 'grass moderate sev fire', 'grass low sev fire']:
                            cancov = _grass_cov
                        elif disturbed_class in ['shrub', 'shrub high sev fire', 'shrub moderate sev fire', 'shrub low sev fire']:
                            cancov = _grass_cov + _shrub_cov
                        elif is_forest_cover_disturbed_class(disturbed_class):
                            cancov = _grass_cov + _shrub_cov + _tree_cov
                        cancov_d[topaz_id][mofe_id] = max(cancov, 0.05)
                        cancov_override = cancov_d[topaz_id][mofe_id]

                    rdmax, xmxlai = resolve_disturbed_scalar_replacements(
                        disturbed_class=disturbed_class,
                        disturbed_class_str=disturbed_class,
                        replacements=replacements,
                        cancov_override=None,
                    )

                if all(
                    hasattr(summary, attr)
                    for attr in ('key', 'man_fn', 'man_dir', 'desc', 'color')
                ):
                    segment_plan = {
                        'key': summary.key,
                        'single_input_policy': single_input_uploads_enabled(self),
                        'palouse_ag': 'palouse_ag' in (self.mods or ()),
                        'man_fn': summary.man_fn,
                        'man_dir': summary.man_dir,
                        'desc': summary.desc,
                        'color': summary.color,
                        'replacements': replacements,
                        'cancov_override': cancov_override,
                        'inrcov_override': getattr(summary, 'inrcov_override', None),
                        'rilcov_override': getattr(summary, 'rilcov_override', None),
                        'rdmax': rdmax,
                        'xmxlai': xmxlai,
                    }
                else:
                    management = summary.get_management(
                        **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {})
                    )
                    if replacements is not None:
                        apply_disturbed_management_overrides(management, replacements)
                    if cancov_override is not None:
                        management.set_cancov(cancov_override)
                    for cover in ('inrcov', 'rilcov'):
                        override = getattr(summary, f'{cover}_override', None)
                        if override is not None:
                            management[f'ini.data.{cover}'] = float(override)
                    if rdmax is not None and isfloat(rdmax):
                        management.set_rdmax(float(rdmax))
                    if xmxlai is not None and isfloat(xmxlai):
                        management.set_xmxlai(float(xmxlai))
                    segment_plan = {'preloaded_management': management}

                segment_plans.append(segment_plan)

            assert len(segment_plans) > 0, topaz_id
            assert len(segment_plans) == nsegments, (topaz_id, len(segment_plans),  nsegments)

            if len(segment_plans) > 1:
                self.logger.debug(
                    'building management for hillslope: %s with doms %s',
                    topaz_id,
                    doms,
                )
            task_args_list.append((str(topaz_id), mofe_lc_fn, nsegments, segment_plans))

        cpu_count = os.cpu_count() or 1
        ncpu_override = os.getenv('WEPPPY_NCPU')
        max_workers = NCPU if ncpu_override else cpu_count
        if max_workers < 1:
            max_workers = 1
        if ncpu_override:
            if max_workers > NCPU:
                max_workers = NCPU
        elif max_workers > max(cpu_count, 20):
            max_workers = max(cpu_count, 20)
        if task_args_list:
            max_workers = min(max_workers, len(task_args_list))
        max_workers = min(max_workers, _MOFE_MAN_SYNTH_MAX_WORKERS)
        task_batches = _chunk_mofe_management_tasks(task_args_list, max_workers)

        def _run_mofe_management_pool(
            prefer_spawn: bool,
        ) -> Tuple[bool, Optional[Exception]]:
            try:
                with createProcessPoolExecutor(
                    max_workers=max_workers,
                    logger=self.logger,
                    prefer_spawn=prefer_spawn,
                ) as executor:
                    futures = [
                        executor.submit(_write_mofe_management_file_batch_task, task_batch)
                        for task_batch in task_batches
                    ]
                    futures_n = len(futures)
                    count = 0
                    pending_futures = set(futures)
                    last_progress_time = time.time()

                    while pending_futures:
                        done, pending_futures = wait(
                            pending_futures, timeout=5, return_when=FIRST_COMPLETED
                        )

                        if not done:
                            since_progress = time.time() - last_progress_time
                            pending_count = len(pending_futures)
                            if since_progress >= 60:
                                self.logger.error(
                                    '  MOFE management synthesis tasks still pending after %.1fs; %s tasks waiting.',
                                    round(since_progress, 1),
                                    pending_count,
                                )
                            else:
                                self.logger.info(
                                    '  Waiting on MOFE management synthesis tasks (pending=%s, %.1fs since last completion).',
                                    pending_count,
                                    round(since_progress, 1),
                                )
                            continue

                        for future in done:
                            exc = future.exception()
                            if exc is not None:
                                if isinstance(exc, BrokenProcessPool):
                                    self.logger.error(
                                        '  MOFE management synthesis process pool terminated unexpectedly: %s',
                                        exc,
                                    )
                                    for pending_future in pending_futures:
                                        pending_future.cancel()
                                    return False, exc
                                self.logger.error(
                                    '  A MOFE management synthesis task failed with an error: %s',
                                    exc,
                                )
                                for pending_future in pending_futures:
                                    pending_future.cancel()
                                raise exc

                            completed_batch = future.result()
                            for completed_topaz_id, elapsed_time in completed_batch:
                                count += 1
                                self.logger.info(
                                    '  (%s/%s) Completed MOFE management synthesis for %s in %ss',
                                    count,
                                    len(task_args_list),
                                    completed_topaz_id,
                                    elapsed_time,
                                )
                            last_progress_time = time.time()

                    return True, None
            except BrokenProcessPool as exc:
                self.logger.error('  Failed to initialize MOFE management synthesis process pool: %s', exc)
                return False, exc

        def _run_mofe_management_sequential() -> None:
            total = len(task_args_list)
            self.logger.warning('  Running MOFE management synthesis sequentially')
            for idx, task_args in enumerate(task_args_list, start=1):
                completed_topaz_id, elapsed_time = _write_mofe_management_file_task(task_args)
                self.logger.info(
                    '  (%s/%s) Completed MOFE management synthesis for %s in %ss [sequential]',
                    idx,
                    total,
                    completed_topaz_id,
                    elapsed_time,
                )

        run_concurrent = max_workers > 1 and len(task_args_list) > 1
        if run_concurrent:
            self.logger.info('  Submitting MOFE management synthesis tasks to ProcessPoolExecutor')
            success, failure_exc = _run_mofe_management_pool(prefer_spawn=True)
            if not success and isinstance(failure_exc, BrokenProcessPool):
                self.logger.warning(
                    '  Retrying MOFE management synthesis with fork-based executor after spawn failure'
                )
                success, failure_exc = _run_mofe_management_pool(prefer_spawn=False)

            if not success:
                if isinstance(failure_exc, BrokenProcessPool):
                    self.logger.warning(
                        '  Falling back to sequential MOFE management synthesis after process pool failures'
                    )
                    _run_mofe_management_sequential()
                else:
                    if failure_exc is None:
                        raise RuntimeError(
                            'MOFE management synthesis process pool failed without an exception payload.'
                        )
                    raise failure_exc
        elif task_args_list:
            _run_mofe_management_sequential()

        with self.locked():
            if cancov_d:
                self._hillslope_mofe_cancovs = cancov_d
            self.domlc_mofe_d = domlc_d
            self.managements = managements

    def identify_disturbed_class(
        self, 
        topaz_id: str, 
        mofe_id: Optional[str] = None
    ) -> Optional[str]:

        if mofe_id is None:
            dom = self.domlc_d[str(topaz_id)]
        else:
            dom = self.domlc_mofe_d[str(topaz_id)][str(mofe_id)]

        man = self.managements[dom]
        if disturbed_class is None or disturbed_class == '':
            return ''
            
        disturbed_class = man.disturbed_class.lower()

        if 'forest' in disturbed_class:
            return 'forest'

        elif 'shrub' in disturbed_class:
            return 'shrub'

        if 'grass' in disturbed_class:
            return 'grass'

        return ''

    def identify_burn_class(
        self, 
        topaz_id: str, 
        mofe_id: Optional[str] = None
    ) -> Optional[str]:

        if mofe_id is None:
            dom = self.domlc_d[str(topaz_id)]
        else:
            dom = self.domlc_mofe_d[str(topaz_id)][str(mofe_id)]

        man = self.managements[dom]
        desc = man.desc.lower()

        if 'unburned' in desc:
            return 'Unburned'

        if 'sev' not in desc or 'fire' not in desc:
            return 'Unburned'

        if 'low' in desc or 'prescribed' in desc:
            return 'Low'

        elif 'mod' in desc:
            return 'Moderate'

        elif 'high' in desc:
            return 'High'

        return 'Unburned'

    def set_cover_defaults(self) -> None:

        defaults = self.cover_defaults_d

        if defaults is None:
            return

        with self.locked():
            applicable = any(str(dom) in defaults for dom in self.managements)
            if applicable and self.multi_ofe:
                assignments = getattr(self, 'domlc_mofe_d', None)
                if not isinstance(assignments, dict) or not assignments:
                    raise ValueError('MOFE landuse assignments are unavailable; build landuse before modifying it.')
                assignments = deepcopy(assignments)
            for dom in self.managements:
                dom = str(dom)
                if dom in defaults:
                    for cover in ['cancov', 'inrcov', 'rilcov']:
                        self._modify_coverage(dom, cover, defaults[dom][cover])

        if applicable and self.multi_ofe:
            # Rebuild even when saved values match: a previous writer may have failed.
            self._build_multiple_ofe(domlc_mofe_override=assignments)

    def _modify_coverage(
        self, 
        dom: str, 
        cover: str, 
        value: float
    ) -> None:
        if not self.islocked():
            raise Exception('must be locked to call _modify_coverage')
        
        dom = str(dom)
        assert dom in self.managements

        assert cover in ['cancov', 'inrcov', 'rilcov']

        value = float(value)
        assert value >= 0.0
        assert value <= 1.0

        if cover == 'cancov':
            self.managements[dom].cancov_override = value
        elif cover == 'inrcov':
            self.managements[dom].inrcov_override = value
        elif cover == 'rilcov':
            self.managements[dom].rilcov_override = value

    def modify_coverage(
        self, 
        dom: str, 
        cover: str, 
        value: float
    ) -> None:
        with self.locked():
            if self.multi_ofe and cover in ('cancov', 'inrcov', 'rilcov'):
                assignments = getattr(self, 'domlc_mofe_d', None)
                if not isinstance(assignments, dict) or not assignments:
                    raise ValueError('MOFE landuse assignments are unavailable; build landuse before modifying it.')
            self._modify_coverage(dom, cover, value)

        if self.multi_ofe and cover in ('cancov', 'inrcov', 'rilcov'):
            self._build_multiple_ofe(domlc_mofe_override=deepcopy(self.domlc_mofe_d))

    def modify_mapping(self, dom: str, newdom: str) -> None:
        from wepppy.nodb.armored_bare import record_selection
        with self.locked():
            dom = str(dom)
            newdom = str(newdom)
            assert dom in self.managements

            for topazid in self.domlc_d:
                if self.domlc_d[topazid] == dom:
                    self.domlc_d[topazid] = newdom
                    record_selection(self, topazid, "0", newdom)

            # Multi-OFE runs track landuse assignments per OFE segment in
            # domlc_mofe_d; remap those values too so report reloads persist.
            domlc_mofe_d = getattr(self, 'domlc_mofe_d', None)
            if isinstance(domlc_mofe_d, dict):
                for topaz_id, ofe_map in domlc_mofe_d.items():
                    if not isinstance(ofe_map, dict):
                        continue
                    for ofe_id in ofe_map:
                        if str(ofe_map[ofe_id]) == dom:
                            ofe_map[ofe_id] = newdom
                            record_selection(self, topaz_id, ofe_id, newdom)

        self.build_managements()

    @property
    def landuseoptions(self) -> Dict:
        return [
            dataset.to_mapping()
            for dataset in self.available_datasets
            if dataset.kind == "mapping"
        ]

    @property
    def available_datasets(self) -> List[LanduseDataset]:
        mapping = self._resolve_effective_mapping_reference(self.source_mapping)
        from wepppy.nodb.project_config_capabilities import (
            resolve_run_capability_authority,
        )

        run_authority = resolve_run_capability_authority(self)
        effective_locales = run_authority.runtime_tokens or tuple(self.locales or ())
        try:
            return available_landuse_datasets(mapping, self.mods, effective_locales)
        except ManagementMapLoadError as exc:
            if self.custom_mapping_relpath:
                raise self._coerce_custom_mapping_load_error(exc) from exc
            raise

    @property
    def landcover_datasets(self) -> List[LanduseDataset]:
        datasets = [dataset for dataset in self.available_datasets if dataset.kind == "landcover"]
        from wepppy.nodb.project_config_capabilities import (
            capability_ids,
            resolve_run_capability_authority,
        )

        authority = resolve_run_capability_authority(self).graph
        if authority is not None:
            datasets = [
                dataset
                for dataset in datasets
                if dataset.catalog_id in authority.landuse_datasets
            ]
        else:
            allowed = capability_ids(self, "landuse_datasets")
            if allowed is not None:
                datasets = [dataset for dataset in datasets if dataset.key in allowed]
        return datasets

    @property
    def coverage_percentages(self) -> Tuple[float, ...]:
        return _COVERAGE_PERCENTAGES

    @staticmethod
    def _mofe_structure_signature(domlc_mofe_d: Mapping[str, Mapping[str, Any]]) -> str:
        digest = hashlib.sha256()
        for topaz_id in sorted(domlc_mofe_d.keys(), key=lambda value: str(value)):
            digest.update(str(topaz_id).encode('utf-8'))
            digest.update(b':')
            ofe_map = domlc_mofe_d[topaz_id]
            if isinstance(ofe_map, Mapping):
                for ofe_id in sorted(ofe_map.keys(), key=lambda value: str(value)):
                    digest.update(str(ofe_id).encode('utf-8'))
                    digest.update(b',')
            digest.update(b';')
        return digest.hexdigest()

    def _build_mofe_pair_count_signature(
        self,
        *,
        subwta_fn: str,
        mofe_map_fn: str,
        domlc_mofe_d: Mapping[str, Mapping[str, Any]],
    ) -> Optional[tuple]:
        rasters = observe_raster_dependencies((subwta_fn, mofe_map_fn))
        if rasters is None:
            return None
        return rasters, self._mofe_structure_signature(domlc_mofe_d)

    def _invalidate_mofe_pair_count_cache(self, *, reason: str) -> None:
        had_cache = getattr(self, '_mofe_pair_count_cache', None) is not None
        self._mofe_pair_count_cache = None
        self._mofe_pair_count_cache_signature = None
        if had_cache:
            self.logger.debug('Invalidated MOFE pair-count cache (%s)', reason)

    def build_managements(self, _map: Optional[str] = None, *, applied_treatments: Collection[str] = ()) -> None:
        if _map is None:
            _map = self._resolve_effective_mapping_reference(self.source_mapping)

        effective_map: Optional[dict[str, dict[str, Any]]] = None
        base_map: Optional[dict[str, dict[str, Any]]] = None
        if self.custom_mapping_relpath:
            try:
                effective_map = load_map(_map)
            except ManagementMapLoadError as exc:
                raise self._coerce_custom_mapping_load_error(exc) from exc
            try:
                base_map = load_map(self.source_mapping)
            except ManagementMapLoadError:
                base_map = None

        with self.locked(): 
            watershed = self.watershed_instance
            ron = self.ron_instance
            cell2 = ron.cellsize ** 2
            domlc_d = self.domlc_d
            existing_managements: Dict[str, Any] = dict(getattr(self, "managements", {}) or {})

            def _resolve_management_summary(dom_key: str) -> Any:
                if dom_key in applied_treatments:
                    return deepcopy(existing_managements[dom_key])
                try:
                    man = get_management_summary(dom_key, _map, **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {}))
                except InvalidManagementKey:
                    # Runtime-generated treatment keys (for example mulch_15/30/60 variants)
                    # are persisted in landuse.managements but intentionally absent from
                    # static mapping tables. Reuse the generated summary when rebuilding.
                    cached = existing_managements.get(str(dom_key))
                    if cached is None:
                        raise
                    return deepcopy(cached)

                if effective_map is not None:
                    _relabel_summary_for_stale_custom_mapping_description(
                        man,
                        dom=dom_key,
                        effective_map=effective_map,
                        base_map=base_map,
                    )
                if self.multi_ofe:
                    cached = existing_managements.get(str(dom_key))
                    for cover in ('cancov', 'inrcov', 'rilcov'):
                        setattr(man, f'{cover}_override', getattr(cached, f'{cover}_override', None))
                return man

            # create a dictionary of management keys and
            # wepppy.landcover.ManagementSummary values

            # Always rebuild summaries from the active map reference so
            # management metadata changes are not masked by stale cached objects.
            managements: Dict[str, Any] = {}

            # while we are at it we will calculate the pct coverage
            # for the landcover types in the watershed
            total_area = 0.0
            for topaz_id, k in domlc_d.items():
                area = watershed.hillslope_area(topaz_id)

                if k not in managements:
                    assert not k.endswith('-mulch_15') and not k.endswith('-mulch_30') and not k.endswith('-mulch_60'), k
                    man = _resolve_management_summary(k)
                    man.area = area
                    managements[k] = man
                else:
                    managements[k].area += area

                if self.multi_ofe:
                    managements[k].area = 0

                total_area += area

            if not hasattr(self, 'domlc_mofe_d'):
                self.domlc_mofe_d = None

            if self.multi_ofe and isinstance(self.domlc_mofe_d, dict) and self.domlc_mofe_d:
                pair_count_signature = self._build_mofe_pair_count_signature(
                    subwta_fn=watershed.subwta,
                    mofe_map_fn=watershed.mofe_map,
                    domlc_mofe_d=self.domlc_mofe_d,
                )
                cached_signature = getattr(self, '_mofe_pair_count_cache_signature', None)
                pair_counts = getattr(self, '_mofe_pair_count_cache', None)
                if (pair_count_signature is not None and pair_counts is not None
                        and cached_signature == pair_count_signature):
                    self.logger.debug(
                        'Reusing MOFE pair-count cache for unchanged same-cycle inputs'
                    )
                else:
                    pair_counts = count_intersecting_raster_key_pairs(
                        key_fn=watershed.subwta,
                        key2_fn=watershed.mofe_map,
                        ignore_channels=False,
                        ignore_keys=None,
                        ignore_keys2=None,
                    )
                if pair_count_signature is not None:
                    current_signature = self._build_mofe_pair_count_signature(
                        subwta_fn=watershed.subwta,
                        mofe_map_fn=watershed.mofe_map,
                        domlc_mofe_d=self.domlc_mofe_d,
                    )
                    if (current_signature != pair_count_signature
                            or current_signature[0].read_guard != pair_count_signature[0].read_guard):
                        raise OSError(errno.ESTALE, "MOFE dependencies changed during management build")
                total_area = 0.0
                for topaz_id in self.domlc_mofe_d:
                    topaz_pair_counts = pair_counts.get(str(topaz_id), {})
                    for _id, k in self.domlc_mofe_d[topaz_id].items():
                        area_cells = topaz_pair_counts.get(str(_id), 0)
                        area = float(area_cells) * cell2 / 10000

                        if k not in managements:
                            man = _resolve_management_summary(k)
                            man.area = area
                            managements[k] = man
                        else:
                            managements[k].area += area
                        total_area += area

            for k in managements:
                coverage = 100.0 * managements[k].area / total_area
                managements[k].pct_coverage = coverage

            # Install counts only after validation and successful area calculation.
            if self.multi_ofe and isinstance(self.domlc_mofe_d, dict) and self.domlc_mofe_d:
                self._mofe_pair_count_cache = pair_counts if pair_count_signature is not None else None
                self._mofe_pair_count_cache_signature = pair_count_signature
            # store the managements dict
            self.managements = managements

        self.dump_landuse_parquet()
        self.trigger(TriggerEvents.LANDUSE_BUILD_COMPLETE)

    @property
    def report(self) -> str:
        """
        returns a list of managements sorted by coverage in
        descending order
        """
        used_mans = [
            dom
            for dom, man in self.managements.items()
            if man.area is not None and man.area > 0
        ]
        report = [self.managements[str(dom)] for dom in used_mans]
        report.sort(key=lambda x: x.pct_coverage or 0, reverse=True)
        return [man.as_dict() for man in report]

    #
    # modify
    #
    def modify(self, topaz_ids: List[str], landuse: str) -> None:
        topaz_ids = [str(topaz_id) for topaz_id in topaz_ids]
        landuse = str(int(landuse))
        mapping_reference = self._resolve_effective_mapping_reference(self.source_mapping)
        try:
            get_management_summary(landuse, mapping_reference, **({"native_scenario_references": True} if single_input_uploads_enabled(self) else {}))
        except InvalidManagementKey as exc:
            raise ValueError(f'Unknown landuse class: {landuse}') from exc
        assert self.domlc_d is not None
        missing_topaz_ids = [topaz_id for topaz_id in topaz_ids if topaz_id not in self.domlc_d]
        if missing_topaz_ids:
            raise ValueError(
                'Landuse assignments are missing for Topaz ID(s): '
                + ', '.join(missing_topaz_ids)
            )

        with self.locked():
            assert self.domlc_d is not None

            if self.multi_ofe:
                domlc_mofe_d = getattr(self, 'domlc_mofe_d', None)
                if not isinstance(domlc_mofe_d, dict) or not domlc_mofe_d:
                    raise ValueError(
                        'MOFE landuse assignments are unavailable; build landuse before modifying it.'
                    )
                missing_state_ids = [topaz_id for topaz_id in self.domlc_d if topaz_id not in domlc_mofe_d]
                if missing_state_ids:
                    raise ValueError(
                        'MOFE landuse assignments are missing for Topaz ID(s): '
                        + ', '.join(missing_state_ids)
                    )
                malformed_state_ids = [
                    topaz_id
                    for topaz_id, ofe_map in domlc_mofe_d.items()
                    if (
                        not isinstance(ofe_map, dict)
                        or not ofe_map
                        or any(
                            not str(mofe_id).strip() or not str(dom).strip()
                            for mofe_id, dom in ofe_map.items()
                        )
                    )
                ]
                if malformed_state_ids:
                    raise ValueError(
                        'MOFE landuse assignments are malformed for Topaz ID(s): '
                        + ', '.join(map(str, malformed_state_ids))
                    )
                expected_segments = self.watershed_instance.mofe_nsegments
                missing_segment_counts = [
                    str(topaz_id) for topaz_id in self.domlc_d if str(topaz_id) not in expected_segments
                ]
                if missing_segment_counts:
                    raise ValueError(
                        'MOFE segment counts are missing for Topaz ID(s): '
                        + ', '.join(missing_segment_counts)
                    )
                incomplete_state_ids = [
                    str(topaz_id)
                    for topaz_id, ofe_map in domlc_mofe_d.items()
                    if str(topaz_id) in expected_segments
                    and (
                        len(ofe_map) != int(expected_segments[str(topaz_id)])
                        or set(map(str, ofe_map))
                        != {str(index) for index in range(1, int(expected_segments[str(topaz_id)]) + 1)}
                    )
                ]
                if incomplete_state_ids:
                    raise ValueError(
                        'MOFE landuse assignments have incomplete OFE segments for Topaz ID(s): '
                        + ', '.join(incomplete_state_ids)
                    )
            from wepppy.nodb.armored_bare import record_selection
            for topaz_id in topaz_ids:
                self.domlc_d[topaz_id] = landuse
                record_selection(self, topaz_id, "0", landuse)

                if self.multi_ofe:
                    for mofe_id in self.domlc_mofe_d[topaz_id]:
                        self.domlc_mofe_d[topaz_id][mofe_id] = landuse
                        record_selection(self, topaz_id, mofe_id, landuse)

        if self.multi_ofe:
            self._build_multiple_ofe(domlc_mofe_override=self.domlc_mofe_d)
        self.build_managements()
        self.set_cover_defaults()

    def _x_summary(self, topaz_id: str):
        
        if pick_existing_parquet_path(self.wd, "landuse/landuse.parquet") is not None:
            return get_landuse_sub_summary(self.wd, topaz_id)
        
        return self._deprecated_x_summary(topaz_id)
        
    @deprecated
    def _deprecated_x_summary(self, topaz_id: str):
        topaz_id = str(topaz_id)
        domlc_d = self.domlc_d

        if domlc_d is None:
            return None

        if str(topaz_id) in domlc_d:
            dom = str(domlc_d[topaz_id])
            d = self.managements[dom].as_dict()

            if self.hillslope_cancovs and self.managements[dom].disturbed_class != "armored bare":
                d['cancov'] = self._hillslope_cancovs.get(topaz_id, d['cancov'])
            return d
        else:
            return None

    @property
    def legend(self) -> List[str]:
        doms = sorted(set(self.domlc_d.values()))
        mans = [self.managements[dom] for dom in doms]
        descs = [man.desc for man in mans]
        colors = [man.color for man in mans]

        return list(zip(doms, descs, colors))

    def sub_summary(self, topaz_id: str):
        return self._x_summary(topaz_id)

    def chn_summary(self, topaz_id: str) -> Optional[Dict]:
        return self._x_summary(topaz_id)

    @property
    def hillslope_cancovs(self) -> Optional[List]:
        return getattr(self, '_hillslope_cancovs', None)

    @hillslope_cancovs.setter
    @nodb_setter
    def hillslope_cancovs(self, value):
        self._hillslope_cancovs = value

    @property
    def hillslope_mofe_cancovs(self) -> Optional[List]:
        return getattr(self, '_hillslope_mofe_cancovs', None)

    @property
    def subs_summary(self) -> Dict:
        """
        Returns a dictionary with topaz_id keys and dictionary soils values.
        """
        if pick_existing_parquet_path(self.wd, "landuse/landuse.parquet") is not None:
            return get_landuse_subs_summary(self.wd)
            
        return self._subs_summary_gen()
        
    def _subs_summary_gen(self):

        domlc_d = self.domlc_d
        mans = self.managements

        if domlc_d is None:
            return None

        man_dicts_cache = {dom: man.as_dict() for dom, man in mans.items()}

        # Compile the summary using cached soil dictionaries
        summary = {
            topaz_id: deepcopy(man_dicts_cache[dom])
            for topaz_id, dom in domlc_d.items()
            if not is_channel(topaz_id)
        }

        hillslope_cancovs = self.hillslope_cancovs

        if hillslope_cancovs is not None:
            for topaz_id in hillslope_cancovs:
                if self.managements[domlc_d[topaz_id]].disturbed_class != "armored bare":
                    summary[topaz_id].update(dict(cancov=hillslope_cancovs[topaz_id]))

        return summary

    def dump_landuse_parquet(self) -> None:
        """
        Dumps the subs_summary to a Parquet file using Pandas.
        """
        dict_result = self._subs_summary_gen()
        if dict_result is None or len(dict_result) == 0:
            return
            
        df = pd.DataFrame.from_dict(dict_result, orient='index')
        df.index.name = 'topaz_id'
        df.reset_index(inplace=True)

        df['topaz_id'] = pd.to_numeric(df['topaz_id'], errors='raise').astype('Int32')

        translator = None
        try:
            import duckdb  # type: ignore[import-not-found]
        except ModuleNotFoundError:
            try:
                translator = self.watershed_instance.translator_factory()
            except (RuntimeError, FileNotFoundError, ValueError):
                translator = None
        else:
            try:
                translator = self.watershed_instance.translator_factory()
            except (RuntimeError, FileNotFoundError, ValueError, duckdb.Error):
                translator = None

        if 'wepp_id' in df.columns:
            df['wepp_id'] = pd.to_numeric(df['wepp_id'], errors='coerce').astype('Int32')
        else:
            if translator is not None:
                wepp_values = []
                for top in df['topaz_id']:
                    if pd.isna(top):
                        wepp_values.append(pd.NA)
                    else:
                        try:
                            value = translator.wepp(top=int(top))
                        except (KeyError, TypeError, ValueError):
                            value = None
                        wepp_values.append(value if value is not None else pd.NA)
                df['wepp_id'] = pd.Series(pd.array(wepp_values, dtype='Int32'))
            else:
                df['wepp_id'] = pd.Series(pd.array([pd.NA] * len(df), dtype='Int32'))

        if 'key' in df.columns:
            key_series = df['key']
            if key_series.dtype == object:
                key_series = key_series.map(
                    lambda value: value.decode('utf-8')
                    if isinstance(value, (bytes, bytearray))
                    else value
                )
            numeric_key = pd.to_numeric(key_series, errors='coerce')
            non_null = key_series.notna()
            if numeric_key[non_null].notna().all():
                df['key'] = numeric_key.astype('Int32')
            else:
                df['key'] = key_series.astype('string')

        for legacy_col in ('TopazID', 'WeppID'):
            if legacy_col in df.columns:
                df.drop(columns=[legacy_col], inplace=True)

        preferred_order = ['topaz_id', 'wepp_id']
        remaining = [c for c in df.columns if c not in preferred_order]
        df = df.loc[:, preferred_order + remaining]

        df.to_parquet(_join(self.lc_dir, "landuse.parquet"), index=False)
        request_catalog_refresh(self.wd, 'landuse/landuse.parquet')

    @property
    def hill_table(self) -> List[Dict]:
        """
        Returns a pandas DataFrame with the hill table.
        """
        if pick_existing_parquet_path(self.wd, "landuse/landuse.parquet") is not None:
            return get_landuse_subs_summary(self.wd, return_as_df=True)
        
        return self._deprecated_hill_table()

    @deprecated
    def _deprecated_hill_table(self):
        
        dict_result = self._subs_summary_gen()
        df = pd.DataFrame.from_dict(dict_result, orient='index')
        df.index.name = 'topaz_id'
        df.reset_index(inplace=True)
        df['topaz_id'] = pd.to_numeric(df['topaz_id'], errors='raise').astype('Int32')

        translator = None
        try:
            import duckdb  # type: ignore[import-not-found]
        except ModuleNotFoundError:
            try:
                translator = self.watershed_instance.translator_factory()
            except (RuntimeError, FileNotFoundError, ValueError):
                translator = None
        else:
            try:
                translator = self.watershed_instance.translator_factory()
            except (RuntimeError, FileNotFoundError, ValueError, duckdb.Error):
                translator = None

        if translator is not None:
            wepp_values = []
            for top in df['topaz_id']:
                if pd.isna(top):
                    wepp_values.append(pd.NA)
                else:
                    try:
                        value = translator.wepp(top=int(top))
                    except (KeyError, TypeError, ValueError):
                        value = None
                    wepp_values.append(value if value is not None else pd.NA)
            df['wepp_id'] = pd.Series(pd.array(wepp_values, dtype='Int32'))
        else:
            df['wepp_id'] = pd.Series(pd.array([pd.NA] * len(df), dtype='Int32'))

        return df
    
    def sub_iter(self):
        domlc_d = self.domlc_d
        mans = self.managements

        assert mans is not None

        if domlc_d is not None:
            for topaz_id, k in domlc_d.items():
                if is_channel(topaz_id):
                    continue

                yield topaz_id, mans[k]

    @property
    def chns_summary(self) -> Dict:
        """
        returns a dictionary of topaz_id keys and jsonified
        managements values
        """
        domlc_d = self.domlc_d
        mans = self.managements

        assert mans is not None

        summary = {}
        for topaz_id, k in domlc_d.items():
            if not is_channel(topaz_id):
                continue

            summary[topaz_id] = mans[k].as_dict()

        return summary

    def chn_iter(self):
        domlc_d = self.domlc_d
        mans = self.managements

        if domlc_d is not None:
            for topaz_id, k in domlc_d.items():
                if not is_channel(topaz_id):
                    continue

                yield topaz_id, mans[k]

    # gotcha: using __getitem__ breaks jinja's attribute lookup, so...
    def _(self, wepp_id):
        wd = self.wd

        translator = self.watershed_instance.translator_factory()
        topaz_id = str(translator.top(wepp=int(wepp_id)))
        domlc_d = self.domlc_d

        if topaz_id in domlc_d:
            key = domlc_d[topaz_id]
            return self.managements[key]

        raise IndexError
