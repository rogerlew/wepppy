"""Input generations for the queued Deval report, independent of catalog refresh."""

from __future__ import annotations

import hashlib
import os
import secrets
import stat
from pathlib import Path
from typing import NamedTuple


# Keep in sync with new_report.Rmd and weppcloudr_report_functions.R.
_INPUTS = (
    "wepp/output/interchange/totalwatsed3.parquet",
    "wepp/output/interchange/chanwb.parquet",
    "wepp/output/interchange/ebe_pw0.parquet",
    "wepp/output/interchange/loss_pw0.hill.parquet",
    "watershed/hillslopes.parquet",
    "landuse/landuse.parquet",
    "soils/soils.parquet",
    "dem/wbt/subcatchments.WGS.geojson",
    "dem/wbt/subcatchments.geojson",
    "dem/topaz/SUBCATCHMENTS.WGS.JSON",
    "dem/topaz/SUBCATCHMENTS.JSON",
)
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def _generation(info: os.stat_result) -> tuple[int, ...]:
    # Device numbers can differ between mounts of the same shared run.
    return info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class DevalInputs(NamedTuple):
    digest: str
    newest_ns: int

    def key(self, artifact: os.stat_result) -> bytes:
        value = (self.digest, _generation(artifact))
        return hashlib.sha256(repr(value).encode()).hexdigest().encode("ascii")

    def matches(self, artifact: os.stat_result, record: bytes | None) -> bool:
        if not stat.S_ISREG(artifact.st_mode) or not artifact.st_size:
            return False
        if record is None:  # Legacy HTML predates generation records.
            return artifact.st_mtime_ns >= self.newest_ns
        return record == self.key(artifact)


def observe_inputs(root: Path, config: str) -> DevalInputs:
    digest = hashlib.sha256(config.encode())
    newest = 0
    for relative in _INPUTS:
        # Scenario inputs can be links to the parent project. Only observe metadata.
        try:
            info = (root / relative).stat()
        except FileNotFoundError:
            generation = None
        else:
            generation = _generation(info)
            newest = max(newest, info.st_mtime_ns)
        digest.update(repr((relative, generation)).encode())
    return DevalInputs(digest.hexdigest(), newest)


def _open_locks(root: Path) -> int:
    descriptor = os.open(root, _DIRECTORY)
    try:
        return os.open("_locks", _DIRECTORY, dir_fd=descriptor)
    finally:
        os.close(descriptor)


def read_record(root: Path, runid: str) -> bytes | None:
    """Only absence permits legacy reuse. Partial or malformed records miss."""
    try:
        directory = _open_locks(root)
        try:
            fd = os.open(
                f"deval_{runid}.key", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=directory,
            )
        finally:
            os.close(directory)
    except FileNotFoundError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Invalid Deval cache record")
        return os.read(fd, 65)
    finally:
        os.close(fd)


def write_record(root: Path, runid: str, key: bytes) -> None:
    """Publish one bounded record under the worker's existing artifact lock."""
    directory = _open_locks(root)
    temporary = f".deval-{secrets.token_hex(16)}"
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o660, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as stream:
                os.fchmod(stream.fileno(), 0o660)
                stream.write(key)
            os.replace(temporary, f"deval_{runid}.key", src_dir_fd=directory, dst_dir_fd=directory)
        finally:
            try:
                os.unlink(temporary, dir_fd=directory)
            except FileNotFoundError:
                pass
    finally:
        os.close(directory)
