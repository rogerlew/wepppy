"""Bind project config to one build and stage previously in-place generation."""
from __future__ import annotations

from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
import json
import logging
import re
import shutil
import tempfile

from wepppy.cligen_selection import check_admission, project_selection
from wepppy.climates.cligen.rust_adapter import RustBuild, build_scope, current_build, digest, write_status
from wepppy.climates.cligen.rust_release import RELEASE_ID, VERSION_DOI
from wepppy.nodb._derived_build import finalize, publish_files


def uses_rust(selection, mode):
    from .climate import ClimateMode as Mode

    return selection.get("cligen_binary") == RELEASE_ID and mode in (
        Mode.Vanilla, Mode.PRISM, Mode.EOBS, Mode.AGDC, Mode.Future, Mode.EddeV2,
        Mode.Observed, Mode.ObservedPRISM, Mode.GridMetPRISM, Mode.Prism800m,
    )


def validate_continuous_years(selection, mode, years):
    from .climate import CLIMATE_MAX_YEARS, ClimateMode as Mode

    if (selection.get("cligen_binary") == RELEASE_ID
            and mode in (Mode.Vanilla, Mode.PRISM, Mode.EOBS, Mode.AGDC)
            and (type(years) is not int or not 1 <= years <= CLIMATE_MAX_YEARS)):
        raise ValueError(f"CLIGEN simulation length must be 1 to {CLIMATE_MAX_YEARS} years.")


@dataclass(frozen=True)
class _JimfGridmet:
    clip: bool
    stage: Path | None


_jimf_gridmet: ContextVar[_JimfGridmet | None] = ContextVar("jimf_gridmet", default=None)


def gridmet_text_clipping(climate) -> bool:
    """Only Jimf gridMET consumes the preference, including the revision pass."""
    from .climate import ClimateMode

    if current_build() is not None or getattr(climate, "_climate_mode", None) != ClimateMode.GridMetPRISM:
        return True
    value = climate.clip_dewpoint_to_tmin
    if value is None:
        raise ValueError("Choose whether to clip dew point to Tmin in Climate advanced options.")
    bound = _jimf_gridmet.get()
    if bound and value != bound.clip:
        raise RuntimeError("Climate build superseded by changed dew point setting.")
    return value


def _generation_stage():
    build = current_build() or _jimf_gridmet.get()
    return build.stage if build else None


def generation_directory(climate):
    stage = _generation_stage()
    return str(stage) if stage else climate.cli_dir


def check_selection(climate):
    build = current_build()
    if not build or build.mode is None:
        check_admission(climate)
        return
    if (project_selection(climate) != dict(build.selection)
            or climate.cligen_seed != build.seed or climate.climate_mode != build.mode):
        raise RuntimeError("CLIGEN build superseded by changed inputs.")


@contextmanager
def generation_transaction(climate):
    """Give in-place producers rollback at the controller's normal commit."""
    prepared = _generation_stage()
    if not prepared:
        with climate.locked():
            check_admission(climate)
            yield
            check_admission(climate)
        return

    with finalize(climate) as publications:
        check_selection(climate)
        climate.sub_cli_fns = climate.sub_par_fns = None
        climate._observed_quality_guard_summary_warning = None
        yield
        check_selection(climate)
        directory = Path(climate.cli_dir)
        obsolete = [p.name for p in directory.iterdir() if p.is_file() and not p.name.startswith(".")]
        if _jimf_gridmet.get():
            from .climate_observed_build import _publish_retained_attempt

            _publish_retained_attempt(publications, prepared, directory, climate, remove=obsolete)
            return
        # Acquisition caches may contain directories. Keep them in the attempt.
        stage = publications.enter_context(tempfile.TemporaryDirectory(dir=directory))
        for path in prepared.iterdir():
            if path.is_symlink():
                raise ValueError("Linked CLIGEN generation artifact.")
            if path.is_file():
                shutil.copy2(path, Path(stage) / path.name)
        publications.enter_context(publish_files(stage, directory, climate, remove=obsolete))


def _active_files(climate, directory):
    files = {}
    for name in [climate.cli_fn, *(climate.sub_cli_fns or {}).values()]:
        if name in files:
            continue
        if not name or Path(name).name != name or (directory / name).is_symlink():
            raise ValueError("Invalid active climate filename.")
        files[name] = digest(directory / name)
    return files


@contextmanager
def project_generation(climate, selection, *, executable, staged):
    """Only generated Rust products get new attribution. Imports retain their source."""
    from .climate import ClimateMode as Mode
    from .climate_observed_build import _require_climate_directory, gridmet_attempt

    mode = climate.climate_mode
    if executable is None:
        with build_scope(None):
            if mode != Mode.GridMetPRISM:
                yield
                return
            # Single/centroid generation stages itself. Interpolated workers must
            # also finish in isolation until the locked input comparison passes.
            staging = nullcontext() if staged else gridmet_attempt(climate)
            with staging as stage:
                binding = _JimfGridmet(gridmet_text_clipping(climate), Path(stage) if stage else None)
                token = _jimf_gridmet.set(binding)
                try:
                    yield
                finally:
                    _jimf_gridmet.reset(token)
        return
    seed = climate.cligen_seed
    _require_climate_directory(climate)
    directory = Path(climate.cli_dir)
    root = Path(tempfile.mkdtemp(prefix="cligen-build-", dir=directory))
    stage = None if staged else root / "prepared"
    mapped = selection.get("cligen_observed_input") == "parquet" and mode in (
        Mode.Observed, Mode.ObservedPRISM, Mode.GridMetPRISM, Mode.Prism800m,
    )
    build = RustBuild(executable, root, mapped, seed, stage, tuple(selection.items()), mode)
    receipt = root / "build-status.json"
    info = dict(selection=selection, climate_mode=mode.name, requested_seed=seed, doi=VERSION_DOI,
                route="parquet" if mapped else "prn" if mode in (
                    Mode.Observed, Mode.ObservedPRISM, Mode.GridMetPRISM, Mode.Prism800m,
                    Mode.Future, Mode.EddeV2) else "continuous")
    write_status(receipt, state="working", **info)
    state = "failed"
    try:
        if stage:
            stage.mkdir()
        with build_scope(build):
            check_selection(climate)
            yield
            check_selection(climate)
            info.update(active_sha256=_active_files(climate, directory), watershed=climate.cli_fn,
                        hillslopes=climate.sub_cli_fns)
        state = "complete"
    finally:
        write_status(receipt, state=state, **info)
    write_status(directory / "cligen-active.json", attempt=root.name, route=info["route"],
                 name=climate.cli_fn, sha256=info["active_sha256"][climate.cli_fn], release=RELEASE_ID)


def _read_receipt(path, limit):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or linked CLIGEN receipt")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Oversized CLIGEN receipt")
    return json.loads(data)


def report_generation(climate):
    """Attribute only the exact published text. Optional evidence never blocks a report."""
    directory = Path(climate.cli_dir)
    pointer = directory / "cligen-active.json"
    try:
        if not pointer.is_file():
            return None
        record = _read_receipt(pointer, 4096)
        name = record["name"]
        if (not uses_rust({"cligen_binary": record["release"]}, climate.climate_mode)
                or record["route"] not in ("continuous", "parquet", "prn")
                or not re.fullmatch(r"cligen-build-[a-z0-9_]+", record["attempt"])
                or (directory / record["attempt"]).is_symlink()
                or not (directory / record["attempt"]).is_dir()
                or name != climate.cli_fn or Path(name).name != name
                or (directory / name).is_symlink() or not (directory / name).is_file()
                or digest(directory / name) != record["sha256"]):
            return None
        # Spatial receipts have one digest per active hillslope file.
        receipt = _read_receipt(directory / record["attempt"] / "build-status.json", 16 * 1024 * 1024)
        if (receipt["state"] != "complete" or receipt["climate_mode"] != climate.climate_mode.name
                or receipt["route"] != record["route"] or receipt["watershed"] != name
                or receipt["selection"]["cligen_binary"] != record["release"]
                or receipt["active_sha256"][name] != record["sha256"]):
            return None
        return record
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        logging.getLogger(__name__).warning("Cannot read optional CLIGEN build attribution")
        return None
