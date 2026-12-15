"""Catalog activation helpers for WEPPcloud query engine assets."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Callable, Iterable

from wepppy.project_assets import WATERSHED_HILLSLOPES
from wepppy.runtime_paths.parquet_sidecars import list_existing_retired_root_resources
from .catalog_refresh import (
    CatalogRevisionConflict, CatalogScope, catalog_metadata_guard, catalog_snapshot,
    is_refresh_path, publish_catalog,
)

from .access_scope import current_scope, check_source

LOGGER = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS: tuple[str, ...] = (
    ".nodb",
    ".tsv",
    ".csv",
    ".tif",
    ".parquet",
    ".json",
    ".geojson",
)

GEO_SCHEMA_EXTENSIONS: tuple[str, ...] = (
    ".geojson",
)

READONLY_SENTINEL = "READONLY"
PASS_FAMILY_LEGACY_ASCII = "legacy_ascii"
PASS_FAMILY_HBP = "hbp"


def _raise_if_retired_root_resources(base: Path) -> None:
    retired = list_existing_retired_root_resources(base)
    if not retired:
        return

    retired_list = ", ".join(retired)
    raise ValueError(
        "Migration required before query-engine activation: retired WD-root resources detected "
        f"({retired_list}). Move them to canonical directory paths first."
    )


def _collect_nodir_parquet_targets(base: Path) -> dict[str, Path]:
    """Return canonical NoDir parquet logical ids present under directory roots."""
    targets: dict[str, Path] = {}

    def _allowed_file(candidate: Path) -> bool:
        if not candidate.is_file():
            return False
        try:
            resolved = candidate.resolve()
        except FileNotFoundError:
            return False
        return _is_allowed_target(base, resolved)

    hillslopes = WATERSHED_HILLSLOPES.relative_path()
    canonical_targets = {
        hillslopes: base / hillslopes,
        "landuse/landuse.parquet": base / "landuse" / "landuse.parquet",
        "soils/soils.parquet": base / "soils" / "soils.parquet",
    }
    for logical, candidate in canonical_targets.items():
        if _allowed_file(candidate):
            targets[logical] = candidate

    climate_dir = base / "climate"
    if climate_dir.is_dir():
        for candidate in sorted(climate_dir.glob("*.parquet")):
            if _allowed_file(candidate):
                targets[f"climate/{candidate.name}"] = candidate

    watershed_dir = base / "watershed"
    if watershed_dir.is_dir():
        for candidate in sorted(watershed_dir.glob("*.parquet")):
            if candidate != canonical_targets[hillslopes] and _allowed_file(candidate):
                targets[f"watershed/{candidate.name}"] = candidate

    return targets


def _attach_fs_path(entry: dict[str, object], *, base: Path, physical_path: Path) -> None:
    logical_path = str(entry.get("path") or "")
    if not logical_path:
        return
    try:
        physical_ref = str(physical_path.relative_to(base)).replace(os.sep, "/")
    except ValueError:
        physical_ref = str(physical_path)

    if physical_ref and physical_ref != logical_path:
        entry["fs_path"] = physical_ref


def _canonicalize_nodir_parquets(base: Path, entries: list[dict[str, object]]) -> list[dict[str, object]]:
    """Ensure NoDir-root parquets are catalogued under canonical logical ids."""
    by_path: dict[str, dict[str, object]] = {entry["path"]: entry for entry in entries if "path" in entry}

    # Canonicalize the current root first (scenario overrides win).
    targets = _collect_nodir_parquet_targets(base)
    for logical, physical in targets.items():
        by_path.pop(logical, None)

        entry = _build_entry(base, physical, catalog_path=logical)
        if entry is None:  # pragma: no cover - defensive: physical should be a supported file
            continue
        _attach_fs_path(entry, base=base, physical_path=physical)
        by_path[logical] = entry

    parent_root = _find_parent_run_root(base)
    if parent_root is not None and parent_root != base:
        parent_targets = _collect_nodir_parquet_targets(parent_root)
        for logical, physical in parent_targets.items():
            if logical in by_path:
                continue
            entry = _build_entry(base, physical, catalog_path=logical)
            if entry is None:
                continue
            _attach_fs_path(entry, base=base, physical_path=physical)
            by_path[logical] = entry

    return sorted(by_path.values(), key=lambda item: item["path"])


def activate_query_engine(
    wd: str | Path,
    *,
    run_interchange: bool = True,
    force_refresh: bool = False,
    mutation_checkpoint: Callable[[], None] | None = None,
    retry_publication: bool = False,
) -> dict[str, object]:
    """Scan a working directory and build the query-engine catalog.

    Args:
        wd: Working directory for a WEPPcloud run (parent of `wepp/`, `landuse/`, etc.).
        run_interchange: When True, generate missing WEPP interchange outputs.
        force_refresh: When True, rebuild the catalog even if one already exists.
        retry_publication: Allow a finalizer one metadata-only retry after a competing publish.

    Returns:
        Catalog dictionary persisted under `<wd>/_query_engine/catalog.json`.

    Raises:
        FileNotFoundError: If the supplied working directory does not exist.
        PermissionError: If the working directory is flagged read-only.
    """

    scope = current_scope()
    checkpoint = mutation_checkpoint or (scope.checkpoint if scope is not None else (lambda: None))
    checkpoint()
    base = Path(wd).expanduser().resolve()
    if not base.exists():
        raise FileNotFoundError(base)

    query_engine_dir = base / "_query_engine"
    catalog_path = query_engine_dir / "catalog.json"
    readonly = (base / READONLY_SENTINEL).exists()

    _raise_if_retired_root_resources(base)

    if not force_refresh and catalog_path.exists():
        try:
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):  # derived catalog repair
            LOGGER.warning("Existing catalog unreadable for %s; rebuilding", base, exc_info=True)
        else:
            if not readonly:
                cache_dir = query_engine_dir / "cache"
                cache_dir.mkdir(parents=True, exist_ok=True)
            return catalog

    if readonly:
        _raise_if_readonly(base)

    checkpoint()
    query_engine_dir.mkdir(exist_ok=True)
    cache_dir = query_engine_dir / "cache"
    cache_dir.mkdir(exist_ok=True)

    if run_interchange:
        start_year = None
        is_single_storm = False
        pass_family = PASS_FAMILY_LEGACY_ASCII
        try:
            from wepppy.nodb.core.climate import Climate  # local import to avoid heavy deps during import

            climate = Climate.getInstance(str(base))
            start_year = climate.calendar_start_year
            is_single_storm = climate.is_single_storm
        except Exception:  # pragma: no cover - best effort
            LOGGER.debug(
                "Unable to infer start_year from climate for %s; proceeding without override",
                base,
                exc_info=True,
            )
        try:
            from wepppy.nodb.core.wepp import Wepp  # local import to avoid heavy deps during import

            wepp = Wepp.getInstance(str(base))
            pass_family = _normalize_pass_family(getattr(wepp, "pass_family", PASS_FAMILY_LEGACY_ASCII))
        except ValueError:
            raise
        except Exception:  # pragma: no cover - best effort
            LOGGER.debug(
                "Unable to infer pass_family from wepp for %s; defaulting to legacy_ascii",
                base,
                exc_info=True,
            )
        checkpoint()
        _ensure_interchange(
            base,
            pass_family=pass_family,
            start_year=start_year,
            is_single_storm=is_single_storm,
        )
        checkpoint()

    snapshot = catalog_snapshot(base)
    while True:
        catalog: dict[str, object] = {
            "version": 1,
            "root": str(base),
            "files": _build_catalog(base),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        checkpoint()
        try:
            publish_catalog(base, catalog, snapshot=snapshot)
        except CatalogRevisionConflict:
            if not force_refresh and not retry_publication and snapshot[1] is None:
                # Ordinary activation can use the concurrent publication, just
                # as if the catalog had existed when activation began.
                checkpoint()
                with catalog_metadata_guard(base):
                    catalog_snapshot(base, expected_scope=snapshot[0])
                    return json.loads(catalog_path.read_text(encoding="utf-8"))
            if not retry_publication:
                raise
            retry_publication = False
            checkpoint()
            snapshot = catalog_snapshot(base, expected_scope=snapshot[0])
        else:
            return catalog


def update_catalog_entry(
    wd: str | Path,
    asset_path: str,
) -> dict[str, object] | None:
    """Update the catalog entry for a single asset under the WEPP working directory.

    Args:
        wd: Working directory for a WEPPcloud run.
        asset_path: File path relative to the working directory (or absolute path).

    Returns:
        The updated catalog entry or None if the file was removed.

    Raises:
        FileNotFoundError: If the working directory or catalog does not exist.
        PermissionError: If the working directory is flagged as read-only.
        ValueError: If the requested path resides outside the working directory.
            Child `_pups` scenarios may reference files under their parent run.
    """

    return _update_catalog_entry(Path(wd).expanduser().resolve(), asset_path)


def _update_catalog_entry(
    base: Path, asset_path: str, *, retry_scope: CatalogScope | None = None,
) -> dict[str, object] | None:
    if not base.exists():
        raise FileNotFoundError(base)

    _raise_if_retired_root_resources(base)
    _raise_if_readonly(base)

    rel_path_obj = Path(asset_path)
    catalog_entry_path: str | None = None

    if rel_path_obj.is_absolute():
        target = rel_path_obj
        resolved_target = target.resolve()
        if not _is_within_directory(base, resolved_target):
            raise ValueError(f"Path '{asset_path}' is outside working directory '{base}'")
        rel_from_base = resolved_target.relative_to(base)
        catalog_entry_path = str(rel_from_base).replace(os.sep, "/")
    else:
        normalized_parts = _normalize_relative_parts(rel_path_obj)
        target = base.joinpath(*normalized_parts)
        resolved_target = target.resolve()
        if not _is_allowed_target(base, resolved_target):
            raise ValueError(f"Path '{asset_path}' is outside working directory '{base}'")
        catalog_entry_path = "/".join(normalized_parts)

    if is_refresh_path(catalog_entry_path) or is_refresh_path(resolved_target):
        raise ValueError("Refresh metadata is not a query dataset")

    catalog_path = base / "_query_engine" / "catalog.json"
    if retry_scope is None and not catalog_path.exists():
        # fall back to full activation
        return activate_query_engine(base, run_interchange=False)

    publication_snapshot = catalog_snapshot(base, expected_scope=retry_scope)
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    files: list[dict[str, object]] = catalog.get("files", [])
    files_by_path = {entry["path"]: entry for entry in files}


    updated_entry: dict[str, object] | None = None

    if target.exists():
        if target.is_dir():
            prefix = catalog_entry_path.rstrip("/") + "/"
            files_by_path = {key: value for key, value in files_by_path.items()
                             if key != catalog_entry_path and not key.startswith(prefix)}
            new_entries = _build_catalog_subset(base, target)
            for entry in new_entries:
                files_by_path[entry["path"]] = entry
            updated_entry = None
        else:
            entry = _build_entry(base, target, catalog_path=catalog_entry_path)
            if entry is None:
                raise ValueError(f"Unsupported asset type for '{target}'")
            files_by_path[entry["path"]] = entry
            updated_entry = entry
    else:
        prefix = catalog_entry_path.rstrip("/") + "/"
        files_by_path = {key: value for key, value in files_by_path.items()
                         if key != catalog_entry_path and not key.startswith(prefix)}

    catalog["files"] = sorted(files_by_path.values(), key=lambda item: item["path"])
    catalog["generated_at"] = datetime.now(timezone.utc).isoformat()
    try:
        publish_catalog(base, catalog, snapshot=publication_snapshot)
    except CatalogRevisionConflict:
        if retry_scope is not None:
            raise
        # Geneva and synchronous return-period preparation update entries on
        # the read path. Rebuild against the winner, including path checks.
        return _update_catalog_entry(base, asset_path, retry_scope=publication_snapshot[0])
    return updated_entry


def _ensure_interchange(
    base: Path,
    *,
    pass_family: str,
    start_year: int | None,
    is_single_storm: bool = False,
) -> None:
    """Generate WEPP interchange outputs when missing.

    Args:
        base: Working directory path.
        start_year: Optional start year override for climate-aware runs.
        is_single_storm: Whether this is a single storm run (affects which outputs exist).
    """
    try:
        start_year = int(start_year)  # type: ignore
    except (TypeError, ValueError):
        start_year = None

    from wepppy.wepp.interchange import (
        generate_interchange_documentation,
        needs_major_refresh,
        remove_incompatible_interchange,
        run_wepp_hillslope_interchange,
        run_wepp_watershed_interchange,
    )

    for output_dir in base.rglob("output"):
        if output_dir.parent.name != "wepp":
            continue

        interchange_dir = output_dir / "interchange"
        refresh_required = needs_major_refresh(interchange_dir)
        if interchange_dir.exists() and not refresh_required:
            continue

        if refresh_required:
            LOGGER.info("Refreshing interchange outputs for %s due to version change", output_dir)
            remove_incompatible_interchange(interchange_dir)

        LOGGER.info("Generating interchange outputs for %s", output_dir)
        # Single storm runs don't produce .loss.dat, .soil.dat, or .wat.dat hillslope files
        run_wepp_hillslope_interchange(
            output_dir,
            pass_family=pass_family,
            start_year=start_year,
            run_loss_interchange=not is_single_storm,
            run_soil_interchange=not is_single_storm,
            run_wat_interchange=not is_single_storm,
        )
        run_wepp_watershed_interchange(
            output_dir,
            pass_family=pass_family,
            start_year=start_year,
            run_soil_interchange=not is_single_storm,
            run_chnwb_interchange=not is_single_storm,
        )
        generate_interchange_documentation(interchange_dir)


def _normalize_pass_family(value: str) -> str:
    normalized = str(value).strip().lower()
    if normalized in {PASS_FAMILY_LEGACY_ASCII, PASS_FAMILY_HBP}:
        return normalized
    raise ValueError("pass_family must be 'legacy_ascii' or 'hbp'")


def _build_catalog(base: Path) -> list[dict[str, object]]:
    """Walk the directory tree and collect metadata for known asset types.

    Args:
        base: Working directory root.

    Returns:
        Sorted list of catalog entries keyed by path.
    """

    from wepppy.wepp.interchange._rust_interchange import call_wepppyo3_interchange

    scope = current_scope()
    if scope is not None:
        scope.before_scan(base)
    entries = call_wepppyo3_interchange(
        "query-engine catalog scan",
        "catalog_scan",
        str(base),
    )
    LOGGER.info("wepp interchange: catalog scan via WEPPpyo3")
    return _canonicalize_nodir_parquets(base, [entry for entry in entries
                                              if not is_refresh_path(entry["path"])])


def _build_catalog_subset(base: Path, directory: Path) -> list[dict[str, object]]:
    """Build catalog entries limited to a specific directory subtree.

    Args:
        base: Run directory root.
        directory: Directory tree that should be re-indexed.

    Returns:
        List of catalog entries contained inside the subtree.
    """
    return [
        entry
        for path in _iter_catalog_files(base, directory=directory)
        if (entry := _build_entry(base, path)) is not None
    ]


def _read_parquet_schema(path: Path) -> dict[str, object] | None:
    """Read parquet schema metadata for inclusion in the catalog.

    Args:
        path: Path to the parquet file.

    Returns:
        Dictionary describing schema fields, or None if unavailable.
    """
    check_source(Path(path))
    try:
        import pyarrow.parquet as pq  # type: ignore
    except ImportError:  # pragma: no cover
        LOGGER.debug("pyarrow not available; skipping schema for %s", path)
        return None

    try:
        schema = pq.read_schema(path)
    except Exception:  # pragma: no cover - corrupted parquet or missing dependencies
        LOGGER.debug("Unable to read parquet schema for %s", path, exc_info=True)
        return None

    fields = []
    for field in schema:
        field_info = {"name": field.name, "type": str(field.type)}
        if field.metadata:
            if b"units" in field.metadata:
                field_info["units"] = field.metadata[b"units"].decode(errors="ignore")
            if b"description" in field.metadata:
                field_info["description"] = field.metadata[b"description"].decode(errors="ignore")
        fields.append(field_info)

    return {"fields": fields}


def _read_geo_schema(path: Path) -> dict[str, object] | None:
    """Attempt to read schema metadata for geojson-compatible files.

    Args:
        path: Path to the geospatial file.

    Returns:
        Dictionary describing schema fields, or None.
    """
    check_source(Path(path))
    try:
        import duckdb
    except ImportError:  # pragma: no cover
        LOGGER.debug("duckdb not available; skipping geo schema for %s", path)
        return None


def _build_entry(
    base: Path,
    path: Path,
    *,
    base_len: int | None = None,
    catalog_path: str | None = None,
) -> dict[str, object] | None:
    """Build a catalog entry for a single file path.

    Args:
        base: Base working directory.
        path: File path being catalogued.
        base_len: Optional cached length of the base path for slicing.

    Returns:
        Catalog entry dictionary or None when unsupported.
    """
    check_source(path)
    if is_refresh_path(path.relative_to(base) if path.is_relative_to(base) else path) or is_refresh_path(path.resolve()):
        return None
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        return None

    try:
        stat = path.stat()
    except FileNotFoundError:
        return None

    if base_len is None:
        base_len = len(str(base)) + 1

    if catalog_path is not None:
        rel_path = catalog_path
    else:
        try:
            rel_path = str(path.relative_to(base))
        except ValueError:
            rel_path = str(path)[base_len:]

    entry: dict[str, object] = {
        "path": rel_path.replace(os.sep, "/"),
        "extension": suffix,
        "size_bytes": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }

    if suffix == ".parquet":
        entry["schema"] = _read_parquet_schema(path)
    elif suffix in GEO_SCHEMA_EXTENSIONS:
        entry["schema"] = _read_geo_schema(path)

    return entry


def _raise_if_readonly(base: Path) -> None:
    """Raise PermissionError when a WEPP run is marked read-only."""
    if (base / READONLY_SENTINEL).exists():
        raise PermissionError(f"Working directory '{base}' is flagged as read-only")


def _normalize_relative_parts(path: Path) -> tuple[str, ...]:
    """Normalize a relative path and reject traversal attempts."""
    parts: list[str] = []
    for part in path.parts:
        if part in ("", "."):
            continue
        if part == "..":
            raise ValueError("Relative asset paths cannot escape the working directory")
        parts.append(part)
    if not parts:
        raise ValueError("Asset path must reference a file or directory")
    return tuple(parts)


def _is_within_directory(base: Path, target: Path) -> bool:
    """Return True when `target` resides under `base`."""
    try:
        target.relative_to(base)
    except ValueError:
        return False
    return True


def _find_parent_run_root(base: Path) -> Path | None:
    """Best-effort inference of the run root for `_pups` child directories."""
    scope = current_scope()
    if scope is not None:
        return scope.parent if base == scope.root and scope.parent != base else None
    parts = base.parts
    try:
        idx = parts.index("_pups")
    except ValueError:
        return None
    if idx == 0:
        return None
    return Path(*parts[:idx])


def _is_allowed_target(base: Path, target: Path) -> bool:
    """Allow child run directories to reference parent-run assets."""
    parent_root = _find_parent_run_root(base)
    native_allowed = (_is_within_directory(base, target)
                      or (parent_root is not None and _is_within_directory(parent_root, target)))
    if not native_allowed:
        return False  # Preserve the scanner's skip policy for external DEM links.
    scope = current_scope()
    if scope is not None:
        scope.require_path(target)
    return True


def _iter_catalog_files(base: Path, *, directory: Path | None = None) -> Iterable[Path]:
    """Yield files rooted at ``base`` (or ``directory``), following allowed symlinks."""
    start = directory or base
    stack: list[Path] = [start]
    visited_paths: set[Path] = set()
    visited_real_dirs: set[Path] = set()

    while stack:
        current = stack.pop()
        if is_refresh_path(current.relative_to(base) if current.is_relative_to(base) else current):
            continue
        try:
            resolved_current = current.resolve()
        except FileNotFoundError:
            continue

        if current in visited_paths:
            continue
        visited_paths.add(current)

        if is_refresh_path(resolved_current) or not _is_allowed_target(base, resolved_current):
            continue

        is_symlink_dir = current.is_symlink()
        if not is_symlink_dir:
            if resolved_current in visited_real_dirs:
                continue
            visited_real_dirs.add(resolved_current)

        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    entry_path = Path(entry.path)
                    if is_refresh_path(entry_path.relative_to(base)):
                        continue
                    try:
                        resolved_entry = entry_path.resolve()
                    except FileNotFoundError:
                        continue

                    if is_refresh_path(resolved_entry):
                        continue

                    if entry.is_dir(follow_symlinks=False):
                        stack.append(entry_path)
                        continue

                    if entry.is_symlink():
                        if resolved_entry.is_dir():
                            if not _is_allowed_target(base, resolved_entry):
                                continue
                            if resolved_entry in visited_real_dirs:
                                continue
                            stack.append(entry_path)
                            continue
                        if not resolved_entry.is_file():
                            continue

                    if resolved_entry.is_file() and _is_allowed_target(base, resolved_entry):
                        yield entry_path
        except (PermissionError, FileNotFoundError, NotADirectoryError):
            continue
