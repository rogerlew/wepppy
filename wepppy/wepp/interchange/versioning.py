from __future__ import annotations

from contextlib import contextmanager
import tempfile
import json
import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, MutableMapping, Optional

import pyarrow as pa

LOGGER = logging.getLogger(__name__)

MANIFEST_FILENAME = "interchange_version.json"


@dataclass(frozen=True, slots=True)
class Version:
    """Simple semantic version container with major/minor components."""

    major: int
    minor: int

    def __post_init__(self) -> None:
        if self.major < 0 or self.minor < 0:
            raise ValueError("Version components must be non-negative integers")

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}"

    def to_dict(self) -> dict[str, int | str]:
        return {
            "major": self.major,
            "minor": self.minor,
            "version": str(self),
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> Version:
        try:
            major = int(payload["major"])
            minor = int(payload["minor"])
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid version payload: {payload}") from exc
        return cls(major=major, minor=minor)

    @classmethod
    def from_string(cls, value: str) -> Version:
        parts = value.split(".")
        if len(parts) != 2:
            raise ValueError(f"Unsupported version string '{value}'")
        try:
            major = int(parts[0])
            minor = int(parts[1])
        except ValueError as exc:
            raise ValueError(f"Unsupported version string '{value}'") from exc
        return cls(major=major, minor=minor)


INTERCHANGE_VERSION = Version(major=1, minor=2)


def manifest_path(interchange_dir: Path) -> Path:
    return interchange_dir / MANIFEST_FILENAME


def schema_with_version(schema: pa.Schema, *, version: Version = INTERCHANGE_VERSION) -> pa.Schema:
    """Attach the interchange version to schema metadata."""
    metadata: MutableMapping[bytes, bytes]
    metadata = dict(schema.metadata or {})
    metadata[b"dataset_version"] = str(version).encode("utf-8")
    metadata[b"dataset_version_major"] = str(version.major).encode("utf-8")
    metadata[b"dataset_version_minor"] = str(version.minor).encode("utf-8")
    metadata[b"schema_version"] = str(version.major).encode("utf-8")
    return schema.with_metadata(metadata)


def write_version_manifest(interchange_dir: Path, *, version: Version = INTERCHANGE_VERSION) -> Path:
    interchange_dir.mkdir(parents=True, exist_ok=True)
    payload = version.to_dict()
    path = manifest_path(interchange_dir)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    LOGGER.debug("Wrote interchange version manifest at %s (%s)", path, version)
    return path


def read_version_manifest(interchange_dir: Path) -> Optional[Version]:
    path = manifest_path(interchange_dir)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed interchange version manifest: {path}") from exc

    if isinstance(payload, Mapping):
        return Version.from_dict(payload)
    if isinstance(payload, str):
        return Version.from_string(payload)
    raise ValueError(f"Unsupported manifest payload type in {path}: {type(payload).__name__}")


def needs_major_refresh(interchange_dir: Path, *, version: Version = INTERCHANGE_VERSION) -> bool:
    if not interchange_dir.exists():
        return False
    try:
        stored = read_version_manifest(interchange_dir)
    except ValueError:
        LOGGER.warning("Interchange manifest invalid at %s; forcing rebuild", interchange_dir)
        return True
    if stored is None:
        LOGGER.debug("No interchange manifest present at %s; forcing rebuild", interchange_dir)
        return True
    return stored.major != version.major


def require_migration_target(interchange_dir: Path) -> None:
    """Migration must not displace existing results, even on a forced retry."""
    if (interchange_dir.parent.is_symlink() or interchange_dir.is_symlink()
            or (interchange_dir.exists() and any(interchange_dir.iterdir()))):
        raise ValueError("Preserving existing interchange. Migrate verified Fortran sources in a fresh directory.")


@contextmanager
def migration_workspace(output: Path):
    """Isolate partial conversions, including legacy writers that remove their sources."""
    require_migration_target(output / "interchange")
    with tempfile.TemporaryDirectory(prefix=".migration-", dir=output) as tmp:
        stage = Path(tmp) / output.parent.name / "output"
        stage.mkdir(parents=True)
        runs = output.parent / "runs"
        if runs.is_symlink():
            raise ValueError("Linked migration inputs require manual verification")
        if output.parent.name == "wepp" and runs.exists():
            staged_runs = stage.parent / "runs"
            staged_runs.mkdir()
            for pattern in ("p*.wq", "p*.wq.dailyChemicals.txt", "p*.run", "p*.cli",
                            "wq-selected-hillslopes.txt"):
                for source in runs.glob(pattern):
                    if source.is_symlink() or not source.is_file():
                        raise ValueError("Linked migration inputs require manual verification")
                    shutil.copy2(source, staged_runs / source.name)
        for source in output.iterdir():
            if source.is_symlink():
                raise ValueError("Linked migration source requires manual verification")
            if source.is_file():
                shutil.copy2(source, stage / source.name)
        yield stage


def migration_products(*, storm: bool, watershed: bool, pass_family: str):
    names = {"H.pass", "H.ebe", "H.element"}
    if not storm:
        names.update({"H.wat", "H.soil", "H.loss", "totalwatsed3"})
    if watershed:
        names.update({"loss_pw0.out", "loss_pw0.hill", "loss_pw0.chn", "loss_pw0.class_data",
                      "chan.out", "chanwb", "ebe_pw0"})
        if not storm:
            names.update({"soil_pw0", "chnwb"})
        if pass_family != "hbp":
            names.update({"pass_pw0.events", "pass_pw0.metadata"})
    return {name + ".parquet" for name in names}


def publish_migration(stage: Path, output: Path, *, storm: bool, watershed: bool, pass_family: str):
    import pyarrow.parquet as pq
    tables = stage / "interchange"
    if tables.is_symlink() or read_version_manifest(tables) != INTERCHANGE_VERSION:
        raise ValueError("Incomplete interchange migration")
    files = list(tables.glob("*.parquet"))
    expected = migration_products(storm=storm, watershed=watershed, pass_family=pass_family)
    missing = expected - {path.name for path in files}
    if missing:
        raise ValueError(f"Missing interchange migration products: {sorted(missing)}")
    # A complete hill set must be represented in each required raw group.
    suffixes = ["hbp" if pass_family == "hbp" else "pass.dat", "ebe.dat", "element.dat"]
    if not storm:
        suffixes.extend(["wat.dat", "soil.dat", "loss.dat"])
    groups = [{p.name.split(".")[0] for p in output.glob("H[0-9]*." + suffix + "*")
               if p.name.endswith(("." + suffix, "." + suffix + ".gz"))} for suffix in suffixes]
    if not groups[0] or any(group != groups[0] for group in groups[1:]):
        raise ValueError("Incomplete hillslope sources for interchange migration")
    for path in files:
        if path.is_symlink():
            raise ValueError("Linked interchange product")
        pq.ParquetFile(path)
    target = output / "interchange"
    require_migration_target(target)
    tables.rename(target)
    from wepppy.query_engine import request_catalog_refresh
    request_catalog_refresh(output.parents[1], str(target))


def require_conversion_target(interchange_dir: Path) -> None:
    """Permit fresh Fortran output or compatible additions, never native replacement."""
    if interchange_dir.is_symlink():
        raise ValueError("Interchange conversion requires a real directory")
    if not interchange_dir.exists() or not any(interchange_dir.iterdir()):
        return
    native = ("H.reporting.json", "H.peak.parquet", "H.wat.annual.parquet")
    if (any((interchange_dir / name).exists() for name in native)
            or manifest_path(interchange_dir).is_symlink() or needs_major_refresh(interchange_dir)):
        raise ValueError("Preserving native or incompatible interchange. Restore verified results "
                         "or explicitly migrate complete Fortran sources in a fresh directory.")


def remove_incompatible_interchange(interchange_dir: Path, *, version: Version = INTERCHANGE_VERSION) -> bool:
    if not needs_major_refresh(interchange_dir, version=version):
        return False
    if interchange_dir.exists():
        LOGGER.info(
            "Removing interchange directory %s due to version mismatch (expected major %s)",
            interchange_dir,
            version.major,
        )
        shutil.rmtree(interchange_dir, ignore_errors=True)
    return True
