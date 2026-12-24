"""Fixed WEPPpy installation of the published Linux CLIGEN generator."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import stat

# Final distribution inventory, not the pre-publication candidate sidecar.
# https://github.com/rogerlew/cligen-rs/blob/6041eee/release/records/v6.0.0.json
RELEASE_ID = "cligen-rs-6.0.0"
RELEASE_SHA256 = "6a23dbf0d25227974520c42a7022e02998d1858066215592b31db2e9f4d4e7d9"
SIDECAR_SHA256 = "3a0aff12483f3bd3ead70a802e205f61b59901b87ee2adc4d0bd10d780333812"
SOURCE_COMMIT = "92f7df115ce51232965d32b979edc354c723a3b5"
VERSION_DOI = "10.5281/zenodo.25587163"
_CHECKOUT = Path(__file__).resolve().parent / "bin" / RELEASE_ID
_INSTALLED = Path("/opt") / RELEASE_ID


class CligenReleaseError(RuntimeError):
    """The requested CLIGEN release cannot safely be used."""


def _check_protection(path: Path) -> None:
    # Checking only the file would allow replacement through a writable parent.
    info = path.lstat()
    if (info.st_uid != 0 or stat.S_ISLNK(info.st_mode)
            or os.access(path, os.W_OK, effective_ids=True)):
        raise CligenReleaseError("CLIGEN requires a protected, root-owned installation")


def verify_pair(directory: Path, *, protected: bool) -> Path:
    """Verify the approved bytes before use, including before the import probes."""
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise CligenReleaseError("CLIGEN 6.0.0 requires Linux x86-64")
    if directory.is_symlink() or not directory.is_dir():
        raise CligenReleaseError("CLIGEN 6.0.0 installation missing or linked")
    if protected:
        for path in (*directory.parents, directory):
            _check_protection(path)
    binary = directory / "cligen"
    for path, digest in ((binary, RELEASE_SHA256), (directory / "cligen.json", SIDECAR_SHA256)):
        if not stat.S_ISREG(path.lstat().st_mode):
            raise CligenReleaseError("CLIGEN installation requires regular files")
        if protected:
            _check_protection(path)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise CligenReleaseError("CLIGEN release checksum mismatch")
    if not os.access(binary, os.X_OK):
        raise CligenReleaseError("CLIGEN generator is not executable")
    return binary


def verify_release() -> Path:
    """Return the absolute executable for one build. No search or fallback."""
    # Match the WEPPcloud deployment default. Only explicit dev/test profiles
    # may use a checkout owned by the developer, including a bind-mounted tree.
    profile = os.getenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "").strip().lower()
    development = profile in {"development", "test"}
    try:
        return verify_pair(_CHECKOUT if development else _INSTALLED, protected=not development)
    except OSError as exc:
        raise CligenReleaseError("Cannot read the CLIGEN 6.0.0 installation") from exc
