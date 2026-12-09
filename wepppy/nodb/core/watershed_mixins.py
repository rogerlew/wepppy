# Copyright (c) 2016-2018, University of Idaho
# All rights reserved.
#
# Roger Lew (rogerlew@gmail.com)
#
# The project described was supported by NSF award number IIA-1301792
# from the NSF Idaho EPSCoR Program and by the National Science Foundation.

"""Watershed mixins extracted from the Watershed NoDb facade.

These classes hold operational and lookup-heavy methods to keep
``wepppy/nodb/core/watershed.py`` below code-quality red-zone size thresholds
without changing the public Watershed facade contract.
"""

from typing import Generator, Dict, Union, Tuple, Optional, List, Any, Callable

import time
import os
import inspect
import math
import sys
from concurrent.futures import FIRST_COMPLETED, wait
from concurrent.futures.process import BrokenProcessPool

from os.path import join as _join
from os.path import exists as _exists

import numpy as np

from osgeo import gdal, osr
from osgeo.gdalconst import *

from deprecated import deprecated

from wepppy.nodb.single_input_policy import single_input_uploads_enabled, require_single_input_policy, SingleInputPolicyError
from wepppy.topo.watershed_abstraction import WeppTopTranslator
from wepppy.topo.peridot.peridot_runner import (
    run_peridot_abstract_watershed,
    run_peridot_wbt_abstract_watershed,
    post_abstract_watershed,
    read_network,
)
from wepppy.topo.peridot.flowpath import (
    PeridotHillslope,
    PeridotChannel,
)

from wepppy.topo.watershed_abstraction import SlopeFile
from wepppy.topo.watershed_abstraction.support import (
    ChannelSummary,
    HillSummary,
    identify_edge_hillslopes,
    json_to_wgs,
    polygonize_netful,
)
from wepppy.topo.watershed_abstraction.mofe_map import assign_mofe_map_with_wepppyo3
from wepppy.topo.watershed_abstraction.slope_file import mofe_distance_fractions
from wepppy.topo.wbt import WhiteboxToolsTopazEmulator
from wepppy.all_your_base import NCPU
from wepppy.all_your_base.geo import read_raster
from wepppy.all_your_base.geo.vrt import build_windowed_vrt_from_window
from wepppy.nodb.duckdb_agents import get_watershed_chns_summary

from wepppy.runtime_paths.parquet_sidecars import (
    pick_existing_parquet_path as _default_pick_existing_parquet_path,
)
from wepppy.nodb.base import createProcessPoolExecutor, nodb_setter
from wepppy.nodb.core.channel_boundary import validate_channel_extent
from wepppy.nodb.redis_prep import RedisPrep, TaskEnum

from wepppy.nodb.duckdb_agents import (
    get_watershed_subs_summary,
    get_watershed_sub_summary,
    get_watershed_chn_summary,
)

from .topaz import Topaz
from .watershed_errors import (
    WATERSHED_BOUNDARY_TOUCH_MESSAGE,
    WatershedBoundaryTouchesEdgeError,
)

# Debris-flow routines need the portion of the basin with slopes steeper than 30%.
# ``hillslopes.parquet`` stores slope as a rise/run ratio, so 30% equals 0.30.
_SLOPE_RATIO_THRESHOLD = 0.30


def _pick_existing_parquet_path(wd: str, relpath: str) -> Optional[str]:
    """Read parquet-path resolver through watershed module for monkeypatch parity."""
    watershed_module = sys.modules.get("wepppy.nodb.core.watershed")
    picker = getattr(watershed_module, "pick_existing_parquet_path", None)
    if callable(picker):
        return picker(wd, relpath)
    return _default_pick_existing_parquet_path(wd, relpath)


def _compute_mofe_segment_cell_counts(d_fractions: np.ndarray, n_cells: int) -> np.ndarray:
    """Convert cumulative MOFE distance fractions into per-segment cell counts."""
    if n_cells <= 0:
        raise ValueError(f"n_cells must be positive; received {n_cells}")

    if len(d_fractions) < 2:
        raise ValueError(f"d_fractions must include at least two points; received {d_fractions}")

    n_ofe = len(d_fractions) - 1
    if n_cells < n_ofe:
        raise ValueError(f"cannot assign {n_ofe} OFE ids across only {n_cells} cells")

    segment_lengths = np.diff(np.asarray(d_fractions, dtype=np.float64))
    if np.any(segment_lengths < 0):
        raise ValueError(f"d_fractions must be non-decreasing; received {d_fractions}")

    raw_counts = segment_lengths * float(n_cells)
    counts = np.floor(raw_counts).astype(np.int32)
    remainders = raw_counts - counts

    # Preserve at least one cell per OFE when feasible.
    counts = np.maximum(counts, 1)

    diff = int(n_cells - int(np.sum(counts)))
    if diff > 0:
        order = np.argsort(-remainders)
        idx = 0
        while diff > 0:
            counts[order[idx % len(order)]] += 1
            diff -= 1
            idx += 1
    elif diff < 0:
        order = np.argsort(remainders)
        for index in order:
            while diff < 0 and counts[index] > 1:
                counts[index] -= 1
                diff += 1
            if diff == 0:
                break

    if diff != 0:
        raise ValueError(
            f"unable to reconcile MOFE segment counts for {n_cells} cells: "
            f"counts={counts.tolist()}, d_fractions={d_fractions}"
        )

    return counts


def _assign_mofe_ids_by_discharge_rank(discha_vals: np.ndarray, d_fractions: np.ndarray) -> np.ndarray:
    """Assign contiguous OFE ids by discharge rank using MOFE distance fractions."""
    flat_discha_vals = np.asarray(discha_vals).reshape(-1)
    n_cells = int(flat_discha_vals.size)

    counts = _compute_mofe_segment_cell_counts(np.asarray(d_fractions, dtype=np.float64), n_cells)
    order = np.argsort(flat_discha_vals, kind="stable")[::-1]

    labels = np.empty(n_cells, dtype=np.int32)
    start = 0
    for ofe_id, count in enumerate(counts, start=1):
        end = start + int(count)
        labels[order[start:end]] = ofe_id
        start = end

    if start != n_cells:
        raise ValueError(f"MOFE rank assignment mismatch: assigned={start}, n_cells={n_cells}")

    return labels


def _resolve_hillslope_slope_path(
    wat_dir: str, wat_ss: Union[HillSummary, PeridotHillslope, Dict[str, Any]]
) -> str:
    if isinstance(wat_ss, HillSummary):
        return _join(wat_dir, wat_ss.fname)
    if isinstance(wat_ss, PeridotHillslope):
        return _join(wat_dir, wat_ss.slp_rel_path)
    return _join(wat_dir, wat_ss.get("slp_rel_path", wat_ss.get("fname", "")))


def _build_mofe_map_labels_python_legacy(
    subwta: np.ndarray,
    discha: np.ndarray,
    topaz_ids: List[int],
    d_fractions_by_topaz: Dict[int, np.ndarray],
) -> np.ndarray:
    """Legacy Python MOFE-map assignment retained for parity/benchmark comparison."""
    mofe_map = np.zeros(subwta.shape, np.int32)

    for topaz_id in topaz_ids:
        indices = np.where(subwta == int(topaz_id))
        if len(indices[0]) == 0:
            raise ValueError(
                f"No subwta cells found for topaz_id={topaz_id} while building MOFE map"
            )

        _discha_vals = discha[indices]
        max_discha = np.max(_discha_vals)
        d_fractions = np.asarray(d_fractions_by_topaz[topaz_id], dtype=np.float64)

        n_ofe = len(d_fractions) - 1
        if n_ofe == 1:
            mofe_indices = np.where(subwta == int(topaz_id))
            mofe_map[mofe_indices] = 1
        else:
            j = 1
            for i in range(n_ofe):
                _max_pct = (1.0 - d_fractions[i]) * 100
                _min_pct = (1.0 - d_fractions[i + 1]) * 100
                _min = np.percentile(_discha_vals, _min_pct)
                _max = np.percentile(_discha_vals, _max_pct)

                mofe_indices = np.where(
                    (subwta == int(topaz_id))
                    & (mofe_map == 0)
                    & (discha >= _min)
                    & (discha <= _max)
                )
                if len(mofe_indices[0]) == 0:
                    available_indices = np.where((subwta == int(topaz_id)) & (mofe_map == 0))
                    candidate_indices = available_indices if len(available_indices[0]) > 0 else indices
                    candidate_discha_vals = discha[candidate_indices]
                    target_value = (1.0 - d_fractions[i]) * max_discha
                    diff = np.abs(target_value - candidate_discha_vals)
                    closest_index = np.argmin(diff)
                    mofe_indices = (
                        candidate_indices[0][closest_index],
                        candidate_indices[1][closest_index],
                    )

                mofe_map[mofe_indices] = j
                j += 1

        mofe_ids = set(mofe_map[indices])
        if 0 in mofe_ids:
            mofe_ids.remove(0)

        if len(mofe_ids) != n_ofe:
            repaired_labels = _assign_mofe_ids_by_discharge_rank(_discha_vals, d_fractions)
            mofe_map[indices] = repaired_labels
            mofe_ids = set(mofe_map[indices])
            mofe_ids.discard(0)

        if len(mofe_ids) != n_ofe:
            expected = set(range(1, n_ofe + 1))
            missing = sorted(expected.difference(mofe_ids))
            raise ValueError(
                f"Unable to assign contiguous MOFE ids for topaz_id={topaz_id}: "
                f"expected=1..{n_ofe} present={sorted(mofe_ids)} missing={missing} "
                f"cells={len(indices[0])}"
            )

    return mofe_map


def _segment_hillslope_mofe_task(
    task_args: Tuple[str, str, float, bool, float, int, bool]
) -> Tuple[str, int, float]:
    """Run MOFE slope segmentation for a single hillslope."""
    topaz_id, slp_fn, target_length, apply_buffer, buffer_length, max_ofes, palouse = task_args
    started = time.time()
    slope_file = SlopeFile(slp_fn)
    if apply_buffer and palouse:
        from wepppy.nodb.mods.palouse_ag.buffer import segment_toe
        n_segments = segment_toe(slope_file, target_length, buffer_length, max_ofes)
    else:
        n_segments = slope_file.segmented_multiple_ofe(
            target_length=target_length,
            apply_buffer=apply_buffer,
            buffer_length=buffer_length,
            max_ofes=max_ofes,
        )
    elapsed = round(time.time() - started, 3)
    return topaz_id, int(n_segments), elapsed


class WatershedOperationsMixin:
    def translator_factory(self) -> WeppTopTranslator:
        # Try to get IDs from in-memory summaries first
        if self._subs_summary is not None and self._chns_summary is not None:
            return WeppTopTranslator(
                map(int, self._subs_summary.keys()), map(int, self._chns_summary.keys())
            )
        
        # Fall back to loading IDs from parquet files
        hillslopes_parquet = _pick_existing_parquet_path(
            self.wd, "watershed/hillslopes.parquet"
        )
        channels_parquet = _pick_existing_parquet_path(
            self.wd, "watershed/channels.parquet"
        )
        
        if hillslopes_parquet is not None and channels_parquet is not None:
            import duckdb
            with duckdb.connect() as con:
                sub_ids = con.execute(
                    f"SELECT topaz_id FROM read_parquet('{hillslopes_parquet}')"
                ).fetchall()
                chn_ids = con.execute(
                    f"SELECT topaz_id FROM read_parquet('{channels_parquet}')"
                ).fetchall()
            return WeppTopTranslator(
                (row[0] for row in sub_ids), (row[0] for row in chn_ids)
            )
        
        raise RuntimeError(
            "No sub_ids/chn_ids available for translator (no summaries or parquet files)"
        )

    #
    # build channels
    #
    def build_channels(self, csa: Optional[float] = None, mcl: Optional[float] = None) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}(csa={csa}, mcl={mcl})')

        assert not self.islocked()

        self.logger.info("Building Channels")

        ron = self.ron_instance
        validate_channel_extent(ron, use_dem_extent=self.set_extent_mode == 3 or ron.dem_is_vrt)

        reset_channels_vrt = self.flovec_netful_relief_chnjnt_are_vrt
        if csa is not None or mcl is not None or reset_channels_vrt:
            with self.locked():
                if csa is not None:
                    self._csa = csa

                if mcl is not None:
                    self._mcl = mcl

                if reset_channels_vrt:
                    self._flovec_netful_relief_chnjnt_are_vrt = False

        # Preserve outlet information during channel building
        preserved_outlet = self.outlet
        if preserved_outlet is not None:
            self.remove_outlet()

        if self.delineation_backend_is_topaz:
            self.logger.info(f' delineation_backend_is_topaz')
            Topaz.getInstance(self.wd).build_channels(csa=self.csa, mcl=self.mcl)
        elif self.delineation_backend_is_wbt:
            self.logger.info(f' delineation_backend_is_wbt')
            wbt = WhiteboxToolsTopazEmulator(
                self.wbt_wd,
                ron.dem_fn,
                logger=self.logger,
            )
            wbt.flovec_netful_relief_are_vrt = False
            wbt.delineate_channels(
                csa=self.csa,
                mcl=self.mcl,
                stream_pruning_method=self.stream_pruning_method,
                fill_or_breach=self.wbt_fill_or_breach,
                blc_dist=self.wbt_blc_dist,
                logger=self.logger,
            )
            self._wbt = wbt

      
        if _exists(self.subwta):
            self.logger.info(f' Removing subcatchment: {self.subwta}')
            os.remove(self.subwta)

        prep = RedisPrep.getInstance(self.wd)
        prep.timestamp(TaskEnum.build_channels)

    def symlink_channels_map(
        self,
        flovec_src: str,
        netful_src: str,
        relief_src: Optional[str] = None,
        chnjnt_src: Optional[str] = None,
        *,
        as_cropped_vrt: bool = True,
        crop_window: Optional[Tuple[int, int, int, int]] = None,
    ) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(
            f"{self.class_name}.{func_name}(flovec_src={flovec_src}, netful_src={netful_src}, "
            f"relief_src={relief_src}, chnjnt_src={chnjnt_src})"
        )

        if not self.delineation_backend_is_wbt:
            raise RuntimeError("symlink_channels_map requires WBT delineation backend")

        flovec_src = os.path.abspath(flovec_src)
        netful_src = os.path.abspath(netful_src)
        if relief_src is not None:
            relief_src = os.path.abspath(relief_src)
        if chnjnt_src is not None:
            chnjnt_src = os.path.abspath(chnjnt_src)

        if not _exists(flovec_src):
            raise FileNotFoundError(f"Flow vector file does not exist: {flovec_src}")
        if not _exists(netful_src):
            raise FileNotFoundError(f"Stream network file does not exist: {netful_src}")
        if relief_src is not None and not _exists(relief_src):
            raise FileNotFoundError(f"Relief file does not exist: {relief_src}")
        if chnjnt_src is not None and not _exists(chnjnt_src):
            raise FileNotFoundError(f"Channel junction file does not exist: {chnjnt_src}")

        os.makedirs(self.wbt_wd, exist_ok=True)

        ron = self.ron_instance
        if as_cropped_vrt:
            if crop_window is None:
                crop_window = ron.crop_window
            if crop_window is None:
                raise ValueError("Crop window cannot be identified for as_cropped_vrt=True")

        def _ensure_symlink(src: str, dest: str) -> None:
            if os.path.lexists(dest):
                if os.path.islink(dest):
                    existing = os.path.realpath(dest)
                    if existing != src:
                        os.unlink(dest)
                else:
                    if os.path.samefile(dest, src):
                        return
                    raise FileExistsError(
                        f"Destination exists and is not a symlink: {dest}"
                    )
            if not os.path.lexists(dest):
                os.symlink(src, dest)

        def _ensure_vrt(src: str, dest: str) -> None:
            if crop_window is None:
                raise ValueError("crop_window is required to build windowed VRTs")
            build_windowed_vrt_from_window(
                src,
                dest,
                crop_window,
                reference_geotransform=ron.crop_reference_geotransform,
                reference_shape=ron.crop_reference_shape,
            )

        if as_cropped_vrt:
            # Use .vrt extension so WhiteboxTools recognizes the format
            _ensure_vrt(flovec_src, _join(self.wbt_wd, "flovec.vrt"))
            _ensure_vrt(netful_src, _join(self.wbt_wd, "netful.vrt"))
            if relief_src is not None:
                _ensure_vrt(relief_src, _join(self.wbt_wd, "relief.vrt"))
            if chnjnt_src is not None:
                _ensure_vrt(chnjnt_src, _join(self.wbt_wd, "chnjnt.vrt"))
        else:
            _ensure_symlink(flovec_src, _join(self.wbt_wd, "flovec.tif"))
            _ensure_symlink(netful_src, _join(self.wbt_wd, "netful.tif"))
            if relief_src is not None:
                _ensure_symlink(relief_src, _join(self.wbt_wd, "relief.tif"))
            if chnjnt_src is not None:
                _ensure_symlink(chnjnt_src, _join(self.wbt_wd, "chnjnt.tif"))

        channels_are_vrt = bool(as_cropped_vrt)

        netful_geojson = self.netful_utm_shp
        netful_wgs_geojson = self.netful_shp
        for path in (netful_geojson, netful_wgs_geojson):
            if path and _exists(path):
                os.remove(path)

        netful_ext = "vrt" if channels_are_vrt else "tif"
        polygonize_netful(_join(self.wbt_wd, f"netful.{netful_ext}"), netful_geojson)
        json_to_wgs(netful_geojson)

        try:
            prep = RedisPrep.getInstance(self.wd)
            prep.timestamp(TaskEnum.build_channels)
        except FileNotFoundError:
            pass

        mutation = self.mutation_state() if self._owns_mutation_scope() else self.locked()
        with mutation:
            self._flovec_netful_relief_chnjnt_are_vrt = channels_are_vrt
            wbt = getattr(self, "_wbt", None)
            if wbt is not None:
                wbt.flovec_netful_relief_are_vrt = channels_are_vrt

    @property
    def target_watershed_path(self) -> str:
        return _join(self.wd, 'dem', "target_watershed.tif")

    def set_outlet(self, lng: Optional[float] = None, lat: Optional[float] = None, da: float = 0.0) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}(lng={lng}, lat={lat}, da={da})')
        
        assert not self.islocked()
        self.logger.info("Setting Outlet")

        if lng is None or lat is None:
            raise ValueError("lng and lat must be provided")
        
        assert float(lng), lng
        assert float(lat), lat
        self.validate_outlet_location(lng, lat)

        if self.delineation_backend_is_topaz:
            self.logger.info(f' delineation_backend_is_topaz')
            topaz = Topaz.getInstance(self.wd)
            topaz.set_outlet(lng=lng, lat=lat, da=da)
            _outlet = topaz.outlet
            if _outlet is None:
                raise ValueError("Failed to set outlet in Topaz")
            self.outlet = _outlet
        elif self.delineation_backend_is_wbt:
            self.logger.info(f' delineation_backend_is_wbt')
            wbt = self._ensure_wbt()
            _outlet = wbt.set_outlet(lng=lng, lat=lat, logger=self.logger)
            if _outlet is None:
                raise ValueError("Failed to set outlet in WBT")

            with self.locked():
                self._outlet = _outlet
                self._wbt = wbt
        try:
            prep = RedisPrep.getInstance(self.wd)
            prep.timestamp(TaskEnum.set_outlet)
        except FileNotFoundError:
            pass

    def remove_outlet(self) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}()')

        self.outlet = None

    #
    # build subcatchments
    #
    def build_subcatchments(
        self,
        pkcsa: Optional[str] = None,
        boundary_touch_behavior: Optional[str] = None,
    ) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(
            f'{self.class_name}.{func_name}('
            f'pkcsa={pkcsa}, boundary_touch_behavior={boundary_touch_behavior})'
        )

        assert not self.islocked()

        effective_boundary_touch_behavior = self.wbt_boundary_touch_behavior
        if boundary_touch_behavior is not None:
            effective_boundary_touch_behavior = str(boundary_touch_behavior)
            if effective_boundary_touch_behavior not in {"warn", "error"}:
                raise ValueError(
                    "Invalid execution boundary_touch_behavior value: "
                    f"{boundary_touch_behavior}"
                )

        try:
            prep = RedisPrep.getInstance(self.wd)
            prep.remove_timestamp(TaskEnum.build_subcatchments)
            prep.remove_timestamp(TaskEnum.abstract_watershed)
        except FileNotFoundError:
            prep = None

        if _exists(self.subwta):
            self.logger.info(f' Removing subcatchment: {self.subwta}')
            os.remove(self.subwta)

        if self.delineation_backend_is_topaz:
            self.logger.info(f' delineation_backend_is_topaz')
            Topaz.getInstance(self.wd).build_subcatchments()
            self.identify_edge_hillslopes()
        elif self.delineation_backend_is_wbt:
            self.logger.info(f' delineation_backend_is_wbt')
            with self.locked():
                self._edge_hillslopes = []
            wbt = self._ensure_wbt()
            wbt.delineate_subcatchments(self.logger)
            self.identify_edge_hillslopes()
            edge_ids = self.edge_hillslopes
            if edge_ids:
                warning = (
                    f"{WATERSHED_BOUNDARY_TOUCH_MESSAGE} "
                    f"Edge hillslope IDs: {edge_ids}."
                )
                if effective_boundary_touch_behavior == "error":
                    if _exists(self.subwta):
                        os.remove(self.subwta)
                    raise WatershedBoundaryTouchesEdgeError(edge_ids)
                self.logger.warning(warning)
        else:
            self.logger.info(f' delineation_backend_is_taudem')
            with self.locked():
                if pkcsa is not None:
                    self._pkcsa = pkcsa
            self._taudem_build_subcatchments()

        try:
            prep = prep or RedisPrep.getInstance(self.wd)
            prep.timestamp(TaskEnum.build_subcatchments)
        except FileNotFoundError:
            pass

    def identify_edge_hillslopes(self) -> None:
        """
        Identify edge hillslopes in the watershed.
        This is used to determine which hillslopes are at the edge of the watershed.
        """
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}()')

        if self.readonly:
            self._edge_hillslopes = sorted(
                {int(value) for value in identify_edge_hillslopes(self.subwta, self.logger)}
            )
            return
            
        with self.locked():
            self._edge_hillslopes = sorted(
                {int(value) for value in identify_edge_hillslopes(self.subwta, self.logger)}
            )


    @property
    def edge_hillslopes(self) -> List[int]:
        """
        Get the edge hillslopes in the watershed.
        """
        if not hasattr(self, "_edge_hillslopes"):
            self.identify_edge_hillslopes()
        return self._edge_hillslopes

    @property
    def pkcsa(self) -> Optional[str]:
        return getattr(self, "_pkcsa", None)

    @property
    def network(self) -> Any:
        if self.abstraction_backend_is_peridot:
            network = read_network(_join(self.wat_dir, "network.txt"))
            return network
        else:
            raise NotImplementedError("network not implemented")

    #
    # abstract watershed
    #

    def abstract_watershed(self) -> None:
        assert not self.islocked()
        self.logger.info("Abstracting Watershed")

        if self.abstraction_backend_is_peridot:
            if self.delineation_backend_is_topaz:
                run_peridot_abstract_watershed(
                    self.wd,
                    clip_hillslopes=False,
                    clip_hillslope_length=self.clip_hillslope_length,
                    bieger2015_widths=self.bieger2015_widths,
                    skip_flowpaths=self.skip_flowpaths,
                )
            elif self.delineation_backend_is_wbt:
                run_peridot_wbt_abstract_watershed(
                    self.wd,
                    clip_hillslopes=self.clip_hillslopes,
                    clip_hillslope_length=self.clip_hillslope_length,
                    bieger2015_widths=self.bieger2015_widths,
                    skip_flowpaths=self.skip_flowpaths,
                    representative_flowpath=self.representative_flowpath,
                )

            self._peridot_post_abstract_watershed()

        else:
            if self.delineation_backend_is_topaz:
                self._topaz_abstract_watershed()
            else:
                self._taudem_abstract_watershed()

        if self.multi_ofe:
            self._build_multiple_ofe()

        try:
            prep = RedisPrep.getInstance(self.wd)
            prep.timestamp(TaskEnum.abstract_watershed)
        except FileNotFoundError:
            pass

    @property
    def mofe_nsegments(self) -> Optional[Dict[str, int]]:
        return getattr(self, "_mofe_nsegments", None)

    @property
    def mofe_target_length(self) -> float:
        return getattr(self, "_mofe_target_length", 50)

    @mofe_target_length.setter
    @nodb_setter
    def mofe_target_length(self, value: float) -> None:
        self._mofe_target_length = value

    @property
    def mofe_buffer(self) -> bool:
        return getattr(self, "_mofe_buffer", False)

    @mofe_buffer.setter
    @nodb_setter
    def mofe_buffer(self, value: bool) -> None:
        if value and single_input_uploads_enabled(self):
            raise SingleInputPolicyError("Buffer OFEs are disabled for single-input upload projects.")
        self._mofe_buffer = bool(value)

    @property
    def mofe_max_ofes(self) -> int:
        return getattr(self, "_mofe_max_ofes", 19)

    @mofe_max_ofes.setter
    @nodb_setter
    def mofe_max_ofes(self, value: int) -> None:
        self._mofe_max_ofes = value

    @property
    def mofe_buffer_length(self) -> float:
        return getattr(self, "_mofe_buffer_length", 15)

    @mofe_buffer_length.setter
    @nodb_setter
    def mofe_buffer_length(self, value: float) -> None:
        self._mofe_buffer_length = value

    def _build_multiple_ofe(self) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}()')
        subwta, _, _ = read_raster(self.subwta, dtype=np.int32)
        require_single_input_policy(self, watershed=self)
        sub_ids, sub_counts = np.unique(subwta, return_counts=True)
        hillslope_cell_counts = {
            str(int(_id)): int(count)
            for _id, count in zip(sub_ids, sub_counts)
            if int(_id) > 0
        }

        task_args_list: List[Tuple[str, str, float, bool, float, int, bool]] = []
        for topaz_id, wat_ss in self.subs_summary.items():
            topaz_id_s = str(topaz_id)
            not_top = not str(topaz_id).endswith("1")
            topaz_cell_count = hillslope_cell_counts.get(str(topaz_id), 0)
            if topaz_cell_count <= 0:
                self.logger.warning(
                    "No subwta cells found for topaz_id=%s while building MOFE slopes; forcing max_ofes=1",
                    topaz_id,
                )
            try:
                configured_max_ofes_raw = int(self.mofe_max_ofes)
            except (TypeError, ValueError, OverflowError):
                configured_max_ofes_raw = 19
            configured_max_ofes = max(1, min(19, configured_max_ofes_raw))
            max_ofes = min(configured_max_ofes, max(1, topaz_cell_count))

            if isinstance(wat_ss, HillSummary):
                slp_fn = _join(self.wat_dir, wat_ss.fname)
            elif isinstance(wat_ss, PeridotHillslope):
                slp_fn = _join(self.wat_dir, wat_ss.slp_rel_path)
            else:
                # Handle dict case
                slp_fn = _join(self.wat_dir, wat_ss.get('slp_rel_path', wat_ss.get('fname', '')))

            task_args_list.append(
                (
                    topaz_id_s,
                    slp_fn,
                    float(self.mofe_target_length),
                    bool(self.mofe_buffer and not_top),
                    float(self.mofe_buffer_length),
                    int(max_ofes),
                    "palouse_ag" in (getattr(self, "mods", ()) or ()),
                )
            )

        if not task_args_list:
            self.logger.info("No hillslopes available for MOFE segmentation.")
            with self.locked():
                self._mofe_nsegments = {}
            self._build_mofe_map()
            return

        cpu_count = os.cpu_count() or 1
        ncpu_override = os.getenv("WEPPPY_NCPU")
        max_workers = NCPU if ncpu_override else cpu_count
        if max_workers < 1:
            max_workers = 1
        if ncpu_override:
            if max_workers > NCPU:
                max_workers = NCPU
        elif max_workers > max(cpu_count, 20):
            max_workers = max(cpu_count, 20)
        max_workers = min(max_workers, len(task_args_list))

        def _run_mofe_pool(
            prefer_spawn: bool,
        ) -> Tuple[bool, Optional[Exception], Dict[str, int]]:
            try:
                with createProcessPoolExecutor(
                    max_workers=max_workers,
                    logger=self.logger,
                    prefer_spawn=prefer_spawn,
                ) as executor:
                    futures = [executor.submit(_segment_hillslope_mofe_task, args) for args in task_args_list]
                    futures_n = len(futures)
                    count = 0
                    pending_futures = set(futures)
                    last_progress_time = time.time()
                    nsegments: Dict[str, int] = {}

                    while pending_futures:
                        done, pending_futures = wait(
                            pending_futures, timeout=5, return_when=FIRST_COMPLETED
                        )

                        if not done:
                            since_progress = time.time() - last_progress_time
                            pending_count = len(pending_futures)
                            if since_progress >= 60:
                                self.logger.error(
                                    "  MOFE segmentation tasks still pending after %.1fs; %s tasks waiting.",
                                    round(since_progress, 1),
                                    pending_count,
                                )
                            else:
                                self.logger.info(
                                    "  Waiting on MOFE segmentation tasks (pending=%s, %.1fs since last completion).",
                                    pending_count,
                                    round(since_progress, 1),
                                )
                            continue

                        for future in done:
                            try:
                                topaz_id_s, n_segments, elapsed = future.result()
                                count += 1
                                nsegments[topaz_id_s] = int(n_segments)
                                self.logger.info(
                                    "  (%s/%s) Completed MOFE slope segmentation for topaz_id=%s in %ss",
                                    count,
                                    futures_n,
                                    topaz_id_s,
                                    elapsed,
                                )
                                last_progress_time = time.time()
                            except BrokenProcessPool as exc:
                                self.logger.error(
                                    "  MOFE process pool terminated unexpectedly: %s",
                                    exc,
                                )
                                for pending_future in pending_futures:
                                    pending_future.cancel()
                                return False, exc, {}
                            except Exception as exc:
                                self.logger.error(
                                    "  A MOFE segmentation task failed with an error: %s",
                                    exc,
                                )
                                for pending_future in pending_futures:
                                    pending_future.cancel()
                                return False, exc, {}

                    return True, None, nsegments
            except BrokenProcessPool as exc:
                self.logger.error("  Failed to initialize MOFE process pool: %s", exc)
                return False, exc, {}
            except Exception as exc:
                self.logger.error("  Unexpected error during MOFE process pool execution: %s", exc)
                return False, exc, {}

        def _run_mofe_sequential() -> Dict[str, int]:
            total = len(task_args_list)
            self.logger.warning("  Running MOFE segmentation sequentially")
            nsegments: Dict[str, int] = {}
            for idx, task_args in enumerate(task_args_list, start=1):
                topaz_id_s, n_segments, elapsed = _segment_hillslope_mofe_task(task_args)
                nsegments[topaz_id_s] = int(n_segments)
                self.logger.info(
                    "  (%s/%s) Completed MOFE slope segmentation for topaz_id=%s in %ss [sequential]",
                    idx,
                    total,
                    topaz_id_s,
                    elapsed,
                )
            return nsegments

        run_concurrent = max_workers > 1 and len(task_args_list) > 1
        if run_concurrent:
            self.logger.info("  Submitting MOFE segmentation tasks to ProcessPoolExecutor")
            success, failure_exc, _mofe_nsegments = _run_mofe_pool(prefer_spawn=True)
            if not success and isinstance(failure_exc, BrokenProcessPool):
                self.logger.warning(
                    "  Retrying MOFE segmentation with fork-based executor after spawn failure"
                )
                success, failure_exc, _mofe_nsegments = _run_mofe_pool(prefer_spawn=False)

            if not success:
                if isinstance(failure_exc, BrokenProcessPool):
                    self.logger.warning(
                        "  Falling back to sequential MOFE segmentation after process pool failures"
                    )
                    _mofe_nsegments = _run_mofe_sequential()
                else:
                    if failure_exc is None:
                        raise RuntimeError(
                            "MOFE segmentation process pool failed without an exception payload."
                        )
                    raise failure_exc
        else:
            _mofe_nsegments = _run_mofe_sequential()

        with self.locked():
            self._mofe_nsegments = _mofe_nsegments

        self._build_mofe_map()

    @property
    def mofe_map(self) -> str:
        return _join(self.wat_dir, "mofe.tif")

    def _build_mofe_map(self) -> None:
        func_name = inspect.currentframe().f_code.co_name  # type: ignore
        self.logger.info(f'{self.class_name}.{func_name}()')
        subwta, transform_s, proj_s = read_raster(self.subwta, dtype=np.int32)
        discha_path = self.discha
        if discha_path is None:
            raise ValueError("discha path is None")
        discha, _, _ = read_raster(discha_path, dtype=np.int32)

        topaz_ids: List[int] = []
        d_fractions_by_topaz: Dict[int, np.ndarray] = {}
        for topaz_id, wat_ss in self.subs_summary.items():
            topaz_id_i = int(topaz_id)
            topaz_ids.append(topaz_id_i)

            slp_fn = _resolve_hillslope_slope_path(self.wat_dir, wat_ss)
            mofe_slp_fn = slp_fn.replace(".slp", ".mofe.slp")
            d_fractions_by_topaz[topaz_id_i] = np.asarray(
                mofe_distance_fractions(mofe_slp_fn),
                dtype=np.float64,
            )

        mofe_map = assign_mofe_map_with_wepppyo3(
            subwta=subwta,
            discha=discha,
            topaz_ids=topaz_ids,
            d_fractions_by_topaz=d_fractions_by_topaz,
        )

        if mofe_map.shape != subwta.shape:
            raise ValueError(
                f"MOFE map shape mismatch from wepppyo3: expected={subwta.shape}, received={mofe_map.shape}"
            )

        mofe_map = np.asarray(mofe_map, dtype=np.int32)

        num_cols, num_rows = mofe_map.shape

        driver = gdal.GetDriverByName("GTiff")
        dst = driver.Create(self.mofe_map, num_cols, num_rows, 1, GDT_Byte)  # type: ignore[name-defined]

        srs = osr.SpatialReference()
        srs.ImportFromProj4(proj_s)
        wkt = srs.ExportToWkt()

        dst.SetProjection(wkt)
        dst.SetGeoTransform(transform_s)
        band = dst.GetRasterBand(1)
        band.WriteArray(mofe_map.T)
        del dst  # Writes and closes file

        assert _exists(self.mofe_map)


class WatershedLookupMixin:
    @property
    def report(self) -> Dict[str, Union[int, float]]:
        return dict(hillslope_n=self.sub_n, channel_n=self.chn_n, totalarea=self.wsarea)

    @property
    def centroid(self) -> Optional[Tuple[float, float]]:
        return self._centroid

    @staticmethod
    def _coerce_centroid(
        centroid: object,
    ) -> Optional[Tuple[float, float]]:
        if not isinstance(centroid, (tuple, list)) or len(centroid) != 2:
            return None

        try:
            lng = float(centroid[0])
            lat = float(centroid[1])
        except (TypeError, ValueError):
            return None

        if (
            not math.isfinite(lng)
            or not math.isfinite(lat)
            or not (-180.0 <= lng <= 180.0)
            or not (-90.0 <= lat <= 90.0)
        ):
            return None

        return lng, lat

    def _centroid_state_error(self, detail: str) -> Exception:
        watershed_module = sys.modules.get("wepppy.nodb.core.watershed")
        error_cls = getattr(watershed_module, "WatershedCentroidStateError", RuntimeError)
        return error_cls(runid=self.runid, wd=self.wd, detail=detail)

    def _repair_centroid_from_artifacts_locked(self) -> None:
        sub_area, chn_area, ws_centroid, sub_ids, chn_ids = post_abstract_watershed(self.wd)
        self._centroid = ws_centroid
        self._sub_area = sub_area
        self._chn_area = chn_area
        self._wsarea = sub_area + chn_area
        self._subs_summary = {str(topaz_id): None for topaz_id in sub_ids}
        self._chns_summary = {str(topaz_id): None for topaz_id in chn_ids}

    def require_centroid(self) -> Tuple[float, float]:
        """Return watershed centroid or repair persisted state from abstraction artifacts."""
        centroid = self._coerce_centroid(self._centroid)
        if centroid is not None:
            return centroid

        self.logger.warning(
            "Watershed centroid missing for runid=%s; attempting artifact-based repair",
            self.runid,
        )

        try:
            # A globally held lock is not evidence that this caller owns it.
            # Repair is a high-level mutation, including failure recovery.
            with self.locked():
                self._repair_centroid_from_artifacts_locked()
        except (FileNotFoundError, KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
            raise self._centroid_state_error(
                "centroid missing and repair from watershed abstraction artifacts failed"
            ) from exc

        centroid = self._coerce_centroid(self._centroid)
        if centroid is None:
            raise self._centroid_state_error(
                "centroid remained unset after artifact-based repair"
            )

        return centroid

    def sub_summary(self, topaz_id: Union[str, int]) -> Union[PeridotHillslope, Dict[str, Any], None]:
        if _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet") is not None:
            return PeridotHillslope.from_dict(
                get_watershed_sub_summary(self.wd, topaz_id)
            )

        if _exists(_join(self.wat_dir, "hillslopes.csv")):
            import duckdb

            csv_fn = _join(self.wat_dir, "hillslopes.csv")
            with duckdb.connect() as con:
                result = con.execute(
                    f"SELECT * FROM read_csv('{csv_fn}') WHERE topaz_id = ?", [topaz_id]
                ).fetchall()

                columns = [desc[0] for desc in con.description]
                result = [dict(zip(columns, row)) for row in result]
                return result[0]

        return self._deprecated_sub_summary(topaz_id)

    @deprecated
    def _deprecated_sub_summary(self, topaz_id: Union[str, int]) -> Union[Dict[str, Any], None]:
        if self._subs_summary is None:
            return None

        if str(topaz_id) in self._subs_summary:
            d = self._subs_summary[str(topaz_id)]
            if isinstance(d, dict):
                return d
            else:
                return d.as_dict()
        else:
            return None

    @property
    def fps_summary(self) -> Optional[Dict[str, List[str]]]:
        flowpaths_parquet = _pick_existing_parquet_path(
            self.wd, "watershed/flowpaths.parquet"
        )
        if flowpaths_parquet is not None:
            import duckdb

            fps_summary: Dict[str, List[str]] = {}
            with duckdb.connect() as con:
                result = con.execute(
                    f"SELECT topaz_id, fp_id FROM read_parquet('{flowpaths_parquet}')"
                ).fetchall()

                for row in result:
                    topaz_id = str(row[0])
                    fp_id = str(row[1])
                    if topaz_id not in fps_summary:
                        fps_summary[topaz_id] = []
                    fps_summary[topaz_id].append(fp_id)
            return fps_summary
        return None

    # gotcha: using __getitem__ breaks jinja's attribute lookup, so...
    def _(self, wepp_id: int) -> Union[HillSummary, ChannelSummary]:
        translator = self.translator_factory()
        topaz_id = str(translator.top(wepp=int(wepp_id)))

        if self._subs_summary is not None and topaz_id in self._subs_summary:
            return self._subs_summary[topaz_id]
        elif self._chns_summary is not None and topaz_id in self._chns_summary:
            return self._chns_summary[topaz_id]

        raise IndexError

    @property
    def subs_summary(self) -> Dict[str, Union[PeridotHillslope, Dict[str, Any]]]:
        if _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet") is not None:

            summaries = get_watershed_subs_summary(self.wd)
            return {
                str(topaz_id): PeridotHillslope.from_dict(d)
                for topaz_id, d in summaries.items()
            }

        if self._subs_summary is None:
            return {}
        return {str(k): v.as_dict() for k, v in self._subs_summary.items()}

    def chn_summary(self, topaz_id: Union[str, int]) -> Union[PeridotChannel, Dict[str, Any], None]:
        if _pick_existing_parquet_path(self.wd, "watershed/channels.parquet") is not None:
            return PeridotChannel.from_dict(
                get_watershed_chn_summary(self.wd, topaz_id)
            )

        if _exists(_join(self.wat_dir, "channels.csv")):
            import duckdb

            csv_fn = _join(self.wat_dir, "channels.csv")
            with duckdb.connect() as con:
                result = con.execute(
                    f"SELECT * FROM read_csv('{csv_fn}') WHERE topaz_id = ?", [topaz_id]
                ).fetchall()

                columns = [desc[0] for desc in con.description]
                result = [dict(zip(columns, row)) for row in result]
                return result[0]

        return self._deprecated_chn_summary(topaz_id)

    @deprecated
    def _deprecated_chn_summary(self, topaz_id: Union[str, int]) -> Union[Dict[str, Any], None]:
        if self._chns_summary is None:
            return None
        if str(topaz_id) in self._chns_summary:
            d = self._chns_summary[str(topaz_id)]
            if isinstance(d, dict):
                return d
            else:
                return d.as_dict()
        else:
            return None

    @property
    def chns_summary(self) -> Dict[str, Union[PeridotChannel, Dict[str, Any]]]:
        if _pick_existing_parquet_path(self.wd, "watershed/channels.parquet") is not None:

            summaries = get_watershed_chns_summary(self.wd)
            return {
                topaz_id: PeridotChannel.from_dict(d)
                for topaz_id, d in summaries.items()
            }

        if self._chns_summary is None:
            return {}
        return {k: v.as_dict() for k, v in self._chns_summary.items()}

    def _load_lookup_from_duckdb(
        self,
        cache_attr: str,
        source_path: str,
        *,
        source_kind: str,
        value_columns: Tuple[str, ...],
        value_builder: Callable[[Tuple[Any, ...]], Any],
    ) -> Dict[str, Any]:
        import duckdb

        reader = {"parquet": "read_parquet", "csv": "read_csv"}.get(source_kind)
        if reader is None:
            raise ValueError(f"Unsupported source kind: {source_kind}")

        select_columns = ", ".join(("topaz_id", *value_columns))
        query = f"SELECT {select_columns} FROM {reader}('{source_path}')"

        with duckdb.connect() as con:
            rows = con.execute(query).fetchall()

        lookup = {str(row[0]): value_builder(row) for row in rows}
        setattr(self, cache_attr, lookup)
        return lookup

    def hillslope_area(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_sub_area_lookup") and topaz_id_str in self._sub_area_lookup:  # type: ignore[attr-defined]
            return self._sub_area_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            sub_area_lookup = self._load_lookup_from_duckdb("_sub_area_lookup", parquet_fn, source_kind="parquet", value_columns=("area",), value_builder=lambda row: row[1])
            return sub_area_lookup[topaz_id_str]

        return self._deprecated_area_of(topaz_id)

    def hillslope_slope(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_sub_slope_lookup") and topaz_id_str in self._sub_slope_lookup:  # type: ignore[attr-defined]
            return self._sub_slope_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            sub_slope_lookup = self._load_lookup_from_duckdb("_sub_slope_lookup", parquet_fn, source_kind="parquet", value_columns=("slope_scalar",), value_builder=lambda row: row[1])
            return sub_slope_lookup[topaz_id_str]

        raise Exception('Cannot find slope without hillslope.parquet file')

    def channel_area(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_chn_area_lookup") and topaz_id_str in self._chn_area_lookup:  # type: ignore[attr-defined]
            return self._chn_area_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/channels.parquet")
        if parquet_fn is not None:
            chn_area_lookup = self._load_lookup_from_duckdb("_chn_area_lookup", parquet_fn, source_kind="parquet", value_columns=("area",), value_builder=lambda row: row[1])
            return chn_area_lookup[topaz_id_str]

        return self._deprecated_area_of(topaz_id)

    @deprecated
    def _deprecated_area_of(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if self._chns_summary is None or self._subs_summary is None:
            raise ValueError("Summary data is None")
        if topaz_id_str.endswith("4"):
            return self._chns_summary[topaz_id_str].area
        else:
            return self._subs_summary[topaz_id_str].area

    def hillslope_length(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_sub_length_lookup") and topaz_id_str in self._sub_length_lookup:  # type: ignore[attr-defined]
            return self._sub_length_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            sub_length_lookup = self._load_lookup_from_duckdb("_sub_length_lookup", parquet_fn, source_kind="parquet", value_columns=("length",), value_builder=lambda row: row[1])
            return sub_length_lookup[topaz_id_str]

        return self._deprecated_length_of(topaz_id)

    def _compute_area_gt30_from_hillslopes(self) -> float:
        """Determine basin area with slopes ≥30% using hillslopes parquet data."""
        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is None:
            raise FileNotFoundError(
                "hillslopes parquet not found (expected watershed/hillslopes.parquet)"
            )

        import duckdb

        query = (
            f"SELECT COALESCE(SUM(area), 0.0) "
            f"FROM read_parquet('{parquet_fn}') "
            f"WHERE slope_scalar >= {_SLOPE_RATIO_THRESHOLD}"
        )

        try:
            with duckdb.connect() as con:
                result = con.execute(query).fetchone()
        except duckdb.duckdb.IOException:
            time.sleep(4)
            with duckdb.connect() as con:
                result = con.execute(query).fetchone()

        area = result[0] if result else 0.0
        return float(area or 0.0)

    def _compute_ruggedness_from_dem(self) -> float:
        """Approximate ruggedness using DEM statistics when TOPAZ values are absent."""
        ron = self.ron_instance
        dem_path = ron.dem_fn
        if not _exists(dem_path):
            raise FileNotFoundError(f"DEM not found at {dem_path}; cannot compute ruggedness")

        dataset = gdal.Open(dem_path, gdal.GA_ReadOnly)
        if dataset is None:
            raise RuntimeError(f"Unable to open DEM at {dem_path}")

        try:
            band = dataset.GetRasterBand(1)
            if band is None:
                raise RuntimeError("DEM is missing band 1; cannot compute ruggedness")

            stats = band.GetStatistics(False, True)
            if not stats or stats[0] is None or stats[1] is None:
                raise RuntimeError("Failed to compute DEM statistics for ruggedness")

            min_z, max_z = float(stats[0]), float(stats[1])

            geotransform = dataset.GetGeoTransform()
            if geotransform is None:
                raise RuntimeError("DEM lacks geotransform; cannot derive pixel area")

            pixel_width = float(geotransform[1])
            pixel_height = float(geotransform[5])
            if pixel_width == 0.0 or pixel_height == 0.0:
                raise RuntimeError("DEM pixel size is zero; cannot compute area")

            pixel_area = abs(pixel_width * pixel_height)
            raster_area = pixel_area * dataset.RasterXSize * dataset.RasterYSize
            if raster_area <= 0.0:
                raise RuntimeError("Computed DEM area is non-positive; cannot compute ruggedness")

            return float((max_z - min_z) / math.sqrt(raster_area))
        finally:
            dataset = None

    def channel_length(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_chn_length_lookup") and topaz_id_str in self._chn_length_lookup:  # type: ignore[attr-defined]
            return self._chn_length_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/channels.parquet")
        if parquet_fn is not None:
            chn_length_lookup = self._load_lookup_from_duckdb("_chn_length_lookup", parquet_fn, source_kind="parquet", value_columns=("length",), value_builder=lambda row: row[1])
            return chn_length_lookup[topaz_id_str]

        return self._deprecated_length_of(topaz_id)

    def hillslope_width(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_sub_width_lookup") and topaz_id_str in self._sub_width_lookup:  # type: ignore[attr-defined]
            return self._sub_width_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            sub_width_lookup = self._load_lookup_from_duckdb("_sub_width_lookup", parquet_fn, source_kind="parquet", value_columns=("width",), value_builder=lambda row: float(row[1]))
            if topaz_id_str in sub_width_lookup:
                return sub_width_lookup[topaz_id_str]
            return self._deprecated_width_of(topaz_id_str)

        csv_fn = _join(self.wat_dir, "hillslopes.csv")
        if _exists(csv_fn):
            sub_width_lookup = self._load_lookup_from_duckdb("_sub_width_lookup", csv_fn, source_kind="csv", value_columns=("width",), value_builder=lambda row: float(row[1]))
            if topaz_id_str in sub_width_lookup:
                return sub_width_lookup[topaz_id_str]
            return self._deprecated_width_of(topaz_id_str)

        return self._deprecated_width_of(topaz_id_str)

    def channel_width(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_chn_width_lookup") and topaz_id_str in self._chn_width_lookup:  # type: ignore[attr-defined]
            return self._chn_width_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/channels.parquet")
        if parquet_fn is not None:
            chn_width_lookup = self._load_lookup_from_duckdb("_chn_width_lookup", parquet_fn, source_kind="parquet", value_columns=("width",), value_builder=lambda row: float(row[1]))
            if topaz_id_str in chn_width_lookup:
                return chn_width_lookup[topaz_id_str]
            return self._deprecated_width_of(topaz_id_str)

        csv_fn = _join(self.wat_dir, "channels.csv")
        if _exists(csv_fn):
            chn_width_lookup = self._load_lookup_from_duckdb("_chn_width_lookup", csv_fn, source_kind="csv", value_columns=("width",), value_builder=lambda row: float(row[1]))
            if topaz_id_str in chn_width_lookup:
                return chn_width_lookup[topaz_id_str]
            return self._deprecated_width_of(topaz_id_str)

        return self._deprecated_width_of(topaz_id_str)

    @deprecated
    def _deprecated_length_of(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if self._chns_summary is None or self._subs_summary is None:
            raise ValueError("Summary data is None")
        if topaz_id_str.endswith("4"):
            return self._chns_summary[topaz_id_str].length
        else:
            return self._subs_summary[topaz_id_str].length

    @deprecated
    def _deprecated_width_of(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if topaz_id_str.endswith("4"):
            if self._chns_summary is None:
                raise ValueError("Channel summary data is None")
            channel_summary = self._chns_summary[topaz_id_str]
            if isinstance(channel_summary, dict):
                return float(channel_summary["width"])
            return float(channel_summary.width)

        if self._subs_summary is None:
            raise ValueError("Hillslope summary data is None")
        hillslope_summary = self._subs_summary[topaz_id_str]
        if isinstance(hillslope_summary, dict):
            return float(hillslope_summary["width"])
        return float(hillslope_summary.width)

    def width_of(self, topaz_id: Union[str, int]) -> float:
        topaz_id_str = str(topaz_id)
        if topaz_id_str.endswith("4"):
            return self.channel_width(topaz_id)
        return self.hillslope_width(topaz_id)

    def hillslope_centroid_lnglat(self, topaz_id: Union[str, int]) -> Tuple[float, float]:
        topaz_id_str = str(topaz_id)
        if hasattr(self, "_sub_centroid_lookup") and topaz_id_str in self._sub_centroid_lookup:  # type: ignore[attr-defined]
            return self._sub_centroid_lookup[topaz_id_str]  # type: ignore[attr-defined]

        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            sub_centroid_lookup = self._load_lookup_from_duckdb("_sub_centroid_lookup", parquet_fn, source_kind="parquet", value_columns=("centroid_lon", "centroid_lat"), value_builder=lambda row: (row[1], row[2]))
            return sub_centroid_lookup[topaz_id_str]

        if self._subs_summary is None:
            raise ValueError("subs_summary is None")
        wat_ss = self._subs_summary[topaz_id_str]
        lng, lat = wat_ss.centroid.lnglat
        return lng, lat

    def hillslope_slp_fn(self, topaz_id: Union[str, int]) -> str:
        wat_ss = self.subs_summary[str(topaz_id)]
        if isinstance(wat_ss, HillSummary):  # deprecated
            slp_fn = _join(self.wat_dir, wat_ss.fname)
        elif isinstance(wat_ss, PeridotHillslope):
            slp_fn = _join(self.wat_dir, wat_ss.slp_rel_path)
        else:
            # Handle dict case
            slp_fn = _join(self.wat_dir, wat_ss.get('slp_rel_path', wat_ss.get('fname', '')))

        return slp_fn

    def centroid_hillslope_iter(self) -> Generator[Tuple[Union[str, int], Tuple[float, float]], None, None]:
        parquet_fn = _pick_existing_parquet_path(self.wd, "watershed/hillslopes.parquet")
        if parquet_fn is not None:
            import duckdb

            with duckdb.connect() as con:
                # lazy load self._sub_area_lookup with duckdb
                result = con.execute(
                    f"SELECT topaz_id, centroid_lon, centroid_lat FROM read_parquet('{parquet_fn}')"
                ).fetchall()
                for topaz_id, lon, lat in result:
                    yield topaz_id, (lon, lat)

        else:
            yield from self._deprecated_centroid_hillslope_iter()

    @deprecated
    def _deprecated_centroid_hillslope_iter(self) -> Generator[Tuple[str, Tuple[float, float]], None, None]:
        if self._subs_summary is None:
            return
        i = 0
        for topaz_id, wat_ss in self._subs_summary.items():
            yield topaz_id, wat_ss.centroid.lnglat
            i += 1

        assert i == self.sub_n, (i, self.sub_n)
