from __future__ import annotations

import errno
from glob import escape as glob_escape
import json
import os
import shutil
import time
from os.path import exists as _exists
from os.path import isfile as _isfile
from os.path import join as _join
from os.path import split as _split
from pathlib import Path
from typing import Any, Dict, Optional

from wepppy.microservices.vector_retention_lifecycle import retained_tree_operation, retained_tree_repair_pending


def _symlink_relative_to_destination(src: str, dst: str) -> None:
    """Create a relocatable link from *dst* to *src*."""
    os.symlink(os.path.relpath(src, os.path.dirname(dst)), dst)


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


def _reset_workspace(path: str | Path, *, logger: Any, project_key: str) -> None:
    target = Path(path)
    stale_workspaces = tuple(target.parent.glob(f"{glob_escape(target.name)}.stale.*"))
    if not target.exists() and not retained_tree_repair_pending(
        target, "omni_workspace_reset", recovery_paths=stale_workspaces,
    ):
        return

    with retained_tree_operation(
        target,
        project_keys=(project_key,),
        operation="omni_workspace_reset",
        recovery_paths=stale_workspaces,
    ) as retention_operation:
        retention_operation.checkpoint()
        stale_dir = target.with_name(
            f"{target.name}.stale.{int(time.time() * 1000)}.{os.getpid()}"
        )
        try:
            os.replace(target, stale_dir)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise RuntimeError(
                f"omni clone workspace reset rename failed for {target}: {exc}"
            ) from exc

        try:
            _rmtree_with_retry(stale_dir)
        except OSError as exc:
            # Boundary catch: stale workspace cleanup should not fail clone startup.
            logger.warning(
                "omni clone workspace reset: deferred cleanup failed for %s (%s); leaving stale dir in place",
                stale_dir,
                exc,
            )
        retention_operation.sync_paths += tuple(
            target.parent.glob(f"{glob_escape(target.name)}.stale.*")
        )


class OmniCloneContrastService:
    """Own heavy clone/contrast internals while preserving module-level seams."""

    @staticmethod
    def _run_contrast_contract_refs():
        from wepppy.nodb.mods.omni.omni import (
            LOGGER,
            OMNI_REL_DIR,
            _apply_contrast_output_triggers,
            _clear_nodb_cache_and_locks,
            _contrast_topaz_ids_from_mapping,
            _merge_contrast_parquet,
            _post_watershed_run_cleanup,
            _resolve_base_scenario_key,
            _resolve_contrast_scenario_wd,
            _update_nodb_wd,
            copy_version_for_clone,
            nodir_resolve,
            pick_existing_parquet_path,
        )

        return (
            LOGGER,
            OMNI_REL_DIR,
            copy_version_for_clone,
            nodir_resolve,
            pick_existing_parquet_path,
            _clear_nodb_cache_and_locks,
            _update_nodb_wd,
            _resolve_base_scenario_key,
            _resolve_contrast_scenario_wd,
            _contrast_topaz_ids_from_mapping,
            _merge_contrast_parquet,
            _apply_contrast_output_triggers,
            _post_watershed_run_cleanup,
        )

    def run_contrast(
        self,
        contrast_id: str,
        contrast_name: str,
        contrasts: Dict[int | str, str],
        wd: str,
        runid: str,
        control_scenario_key: str,
        contrast_scenario_key: str,
        wepp_bin: Optional[str] = None,
        output_options: Optional[Dict[str, bool]] = None,
    ) -> str:
        from wepppy.nodb.core import Wepp

        (
            logger,
            omni_rel_dir,
            copy_version_for_clone,
            nodir_resolve,
            pick_existing_parquet_path,
            clear_nodb_cache_and_locks,
            update_nodb_wd,
            resolve_base_scenario_key,
            resolve_contrast_scenario_wd,
            contrast_topaz_ids_from_mapping,
            merge_contrast_parquet,
            apply_contrast_output_triggers,
            post_watershed_run_cleanup,
        ) = self._run_contrast_contract_refs()

        from . import omni_forest
        from .omni import Omni

        new_wd = str(omni_forest.child_root(wd, "contrasts", str(contrast_id)))
        prepared = None
        if omni_forest.execution_selection(Wepp.getInstance(wd)):
            parent = Omni.getInstance(wd)
            prepared = omni_forest.prepare_contrast(
                parent, (control_scenario_key, contrast_scenario_key), contrasts, output_options or {}
            )
        pup_relpath = os.path.relpath(new_wd, wd)

        if _exists(new_wd) or retained_tree_repair_pending(
            Path(new_wd), "omni_workspace_reset",
            recovery_paths=tuple(Path(new_wd).parent.glob(f"{glob_escape(Path(new_wd).name)}.stale.*")),
        ):
            _reset_workspace(new_wd, logger=logger, project_key=f"run:{runid}")
            clear_nodb_cache_and_locks(runid, pup_relpath)

        os.makedirs(new_wd)
        copy_version_for_clone(wd, new_wd)

        os.makedirs(_join(new_wd, "soils"), exist_ok=True)
        os.makedirs(_join(new_wd, "landuse"), exist_ok=True)

        for dirname in ("climate", "watershed"):
            src_dir = _join(wd, dirname)
            if not os.path.isdir(src_dir):
                continue
            dst = _join(new_wd, dirname)
            if not _exists(dst):
                _symlink_relative_to_destination(src_dir, dst)

        # Native contrasts need only the two merged tables written below.
        for root in (() if prepared is not None else ("landuse", "soils")):
            resolved_root = nodir_resolve(wd, root, view="effective")
            if resolved_root is None:
                continue

            if resolved_root.form == "dir":
                src_root = Path(resolved_root.dir_path)
                if resolved_root.inner_path:
                    src_root = src_root / resolved_root.inner_path

                if not src_root.is_dir():
                    logger.warning(
                        "Skipping %s copy for contrast clone; source directory missing: %s",
                        root,
                        src_root,
                    )
                    continue

                dst_root = Path(new_wd) / root
                if dst_root.exists():
                    shutil.rmtree(dst_root)
                shutil.copytree(str(src_root), str(dst_root))

        symlink_entries = {
            "climate.nodb",
            "watershed.nodb",
            "landuse.nodb",
            "soils.nodb",
            "unitizer.nodb",
            "treatments.nodb",
        }
        symlink_nodb_files = {entry for entry in symlink_entries if entry.endswith(".nodb")}

        for fn in os.listdir(wd):
            if fn in symlink_entries:
                src = _join(wd, fn)
                dst = _join(new_wd, fn)
                if not _exists(dst):
                    _symlink_relative_to_destination(src, dst)

        for nodb_fn in os.listdir(wd):
            if not nodb_fn.endswith(".nodb"):
                continue
            if nodb_fn in symlink_nodb_files:
                continue
            src = _join(wd, nodb_fn)
            if not _isfile(src):
                continue
            dst = _join(new_wd, nodb_fn)
            if not _exists(dst):
                shutil.copy(src, dst)

            with open(dst, "r") as f:
                data = json.load(f)

            update_nodb_wd(
                data,
                new_wd,
                parent_wd=wd,
                rewrite_disturbed_source=False,
            )

            with open(dst, "w") as fp:
                json.dump(data, fp)
                fp.flush()
                os.fsync(fp.fileno())

        wepp = Wepp.getInstance(new_wd)
        if wepp_bin is not None:
            wepp.wepp_bin = wepp_bin
        else:
            wepp.wepp_bin = Wepp.getInstance(wd).wepp_bin
        if prepared is not None:
            normalized_contrasts = contrasts
        else:
            wepp.clean()

            og_runs_dir = _join(wd, "wepp", "runs/")
            omni_runs_dir = _join(new_wd, "wepp", "runs/")
            for fn in os.listdir(og_runs_dir):
                entry_name = _split(fn)[-1]
                if entry_name in ("pw0.run", "pw0.err"):
                    continue
                src = _join(og_runs_dir, fn)
                if not _isfile(src):
                    continue
                dst = _join(omni_runs_dir, fn)
                if not _exists(dst):
                    _symlink_relative_to_destination(src, dst)

            old_prefix = _join(wd, "omni")
            new_prefix = _join(wd, omni_rel_dir)
            normalized_contrasts: Dict[int | str, str] = {}
            for topaz_id, wepp_id_path in contrasts.items():
                normalized_path = wepp_id_path
                if isinstance(wepp_id_path, str) and wepp_id_path.startswith(old_prefix):
                    candidate = new_prefix + wepp_id_path[len(old_prefix) :]
                    if _exists(f"{candidate}.pass.dat"):
                        logger.info("Updating contrast path %s -> %s", wepp_id_path, candidate)
                        normalized_path = candidate
                normalized_contrasts[topaz_id] = normalized_path

        base_key = resolve_base_scenario_key(wd)
        control_wd = resolve_contrast_scenario_wd(wd, control_scenario_key, base_key)
        contrast_wd = resolve_contrast_scenario_wd(wd, contrast_scenario_key, base_key)
        contrast_topaz_ids = contrast_topaz_ids_from_mapping(normalized_contrasts, contrast_wd)
        if not contrast_topaz_ids and control_scenario_key != contrast_scenario_key:
            raise ValueError(f"No contrast hillslopes detected for {contrast_name}.")

        control_landuse = pick_existing_parquet_path(control_wd, "landuse/landuse.parquet")
        if control_landuse is None:
            raise FileNotFoundError(
                f"Missing landuse parquet (landuse/landuse.parquet) in {control_wd}"
            )
        contrast_landuse = pick_existing_parquet_path(contrast_wd, "landuse/landuse.parquet")
        if contrast_landuse is None:
            raise FileNotFoundError(
                f"Missing landuse parquet (landuse/landuse.parquet) in {contrast_wd}"
            )
        control_soils = pick_existing_parquet_path(control_wd, "soils/soils.parquet")
        if control_soils is None:
            raise FileNotFoundError(f"Missing soils parquet (soils/soils.parquet) in {control_wd}")
        contrast_soils = pick_existing_parquet_path(contrast_wd, "soils/soils.parquet")
        if contrast_soils is None:
            raise FileNotFoundError(
                f"Missing soils parquet (soils/soils.parquet) in {contrast_wd}"
            )

        merge_contrast_parquet(
            control_parquet_fn=str(control_landuse),
            contrast_parquet_fn=str(contrast_landuse),
            output_parquet_fn=str(Path(new_wd) / "landuse" / "landuse.parquet"),
            contrast_topaz_ids=contrast_topaz_ids,
            label="landuse",
        )
        merge_contrast_parquet(
            control_parquet_fn=str(control_soils),
            contrast_parquet_fn=str(contrast_soils),
            output_parquet_fn=str(Path(new_wd) / "soils" / "soils.parquet"),
            contrast_topaz_ids=contrast_topaz_ids,
            label="soils",
        )

        if output_options is None:
            output_options = {}
        if prepared is not None:
            omni_forest.route_contrast(wepp, prepared, output_options, parent.rq_job_pool_max_worker_per_scenario_task)
            return new_wd
        wepp._contrast_output_options = dict(output_options)
        wepp.make_watershed_run(
            wepp_id_paths=list(normalized_contrasts.values()),
            output_options=output_options,
        )
        apply_contrast_output_triggers(wepp, output_options)
        wepp.run_watershed()
        post_watershed_run_cleanup(wepp)
        wepp.report_loss()

        return new_wd

    @staticmethod
    def _omni_clone_contract_refs():
        from wepppy.nodb.mods.omni.omni import (
            LOGGER,
            OMNI_REL_DIR,
            _clear_nodb_cache_and_locks,
            _scenario_name_from_scenario_definition,
            _update_nodb_wd,
            nodir_resolve,
        )

        return (
            LOGGER,
            OMNI_REL_DIR,
            nodir_resolve,
            _scenario_name_from_scenario_definition,
            _clear_nodb_cache_and_locks,
            _update_nodb_wd,
        )

    def omni_clone(self, scenario_def: Dict[str, Any], wd: str, runid: str, *, before_reset=None) -> str:
        (
            logger,
            omni_rel_dir,
            nodir_resolve,
            scenario_name_from_scenario_definition,
            clear_nodb_cache_and_locks,
            update_nodb_wd,
        ) = self._omni_clone_contract_refs()

        scenario_name = scenario_name_from_scenario_definition(scenario_def)
        from .omni_forest import child_root
        new_wd = str(child_root(wd, "scenarios", scenario_name))
        pup_relpath = os.path.relpath(new_wd, wd)

        if before_reset is not None:
            before_reset()

        if _exists(new_wd) or retained_tree_repair_pending(
            Path(new_wd), "omni_workspace_reset",
            recovery_paths=tuple(Path(new_wd).parent.glob(f"{glob_escape(Path(new_wd).name)}.stale.*")),
        ):
            _reset_workspace(new_wd, logger=logger, project_key=f"run:{runid}")
            clear_nodb_cache_and_locks(runid, pup_relpath)

        os.makedirs(new_wd)

        for dirname in ("climate", "watershed"):
            src_dir = _join(wd, dirname)
            if not os.path.isdir(src_dir):
                continue
            dst = _join(new_wd, dirname)
            if not _exists(dst):
                _symlink_relative_to_destination(src_dir, dst)

        for fn in os.listdir(wd):
            if fn in ["dem", "climate.nodb", "dem.nodb", "watershed.nodb"]:
                src = _join(wd, fn)
                dst = _join(new_wd, fn)
                if not _exists(dst):
                    _symlink_relative_to_destination(src, dst)
            elif fn in ["disturbed", "rap", "palouse_ag"]:
                src = _join(wd, fn)
                dst = _join(new_wd, fn)
                if not _exists(dst):
                    shutil.copytree(src, dst)
            elif fn.endswith(".nodb"):
                if fn == "omni.nodb":
                    continue

                src = _join(wd, fn)
                dst = _join(new_wd, fn)
                if not _exists(dst):
                    shutil.copy(src, dst)

                with open(dst, "r") as f:
                    data = json.load(f)

                update_nodb_wd(data, new_wd, parent_wd=wd)

                with open(dst, "w") as fp:
                    json.dump(data, fp)
                    fp.flush()
                    os.fsync(fp.fileno())

        soils_root = nodir_resolve(wd, "soils", view="effective")
        if soils_root is not None:
            if soils_root.form == "dir":
                src_root = Path(soils_root.dir_path)
                if soils_root.inner_path:
                    src_root = src_root / soils_root.inner_path

                if not src_root.is_dir():
                    logger.warning(
                        "Skipping soils copy for omni clone; source directory missing: %s",
                        src_root,
                    )
                else:
                    dst_root = Path(new_wd) / "soils"
                    if dst_root.exists():
                        shutil.rmtree(dst_root)
                    shutil.copytree(str(src_root), str(dst_root))

        landuse_root = nodir_resolve(wd, "landuse", view="effective")
        if landuse_root is not None:
            if landuse_root.form == "dir":
                src_root = Path(landuse_root.dir_path)
                if landuse_root.inner_path:
                    src_root = src_root / landuse_root.inner_path

                if not src_root.is_dir():
                    logger.warning(
                        "Skipping landuse copy for omni clone; source directory missing: %s",
                        src_root,
                    )
                else:
                    dst_root = Path(new_wd) / "landuse"
                    if dst_root.exists():
                        shutil.rmtree(dst_root)
                    shutil.copytree(str(src_root), str(dst_root))

        for fn in os.listdir(wd):
            if fn == "_pups" or (fn == "wepp" and (Path(wd) / "wepp/forest-generation.json").is_file()):
                continue

            src = _join(wd, fn)
            if os.path.isdir(src):
                dst = _join(new_wd, fn)

                if not _exists(dst):
                    try:
                        for root, dirs, _ in os.walk(src):
                            for dir_name in dirs:
                                src_dir = _join(root, dir_name)
                                rel_path = os.path.relpath(src_dir, src)
                                dst_dir = _join(dst, rel_path)
                                if not _exists(dst_dir):
                                    os.makedirs(dst_dir, exist_ok=True)
                    except PermissionError as exc:
                        logger.warning(
                            "Permission denied while creating Omni clone directory tree from %s to %s: %s",
                            src,
                            dst,
                            exc,
                        )
                    except OSError as exc:
                        logger.warning(
                            "Error creating Omni clone directory tree from %s to %s: %s",
                            src,
                            dst,
                            exc,
                        )

                if not _exists(dst):
                    os.makedirs(dst, exist_ok=True)

        if _exists(_join(new_wd, "READONLY")):
            os.remove(_join(new_wd, "READONLY"))
            from wepppy.nodb.persistence_events import notify_committed
            notify_committed(new_wd, runid, "readonly")

        from wepppy.nodb.persistence_events import notify_committed
        notify_committed(new_wd, runid, "lifecycle")
        return new_wd
