"""Trust anchors for the public Linux bundle. Never infer the engine from its name."""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess

RELEASE = "wepp_forest_rs_261219"
EXECUTABLE_SHA = "94bda2f8acebe08452c606b0f852c963150622285c75762b3980a4b85704bcf1"
SIDECARS = {
    RELEASE: "95c1c4283df956c3825971c6083e9bfd9efc06fffe9a9deb836b298cb066830b",
    RELEASE + "_hill": "685dbdb20bfe99df76ff2ad2d25cf61b7e581a2debf740102532007844de7be7",
}
SCHEMAS = {role: f"wepp-forest-{role}-runfile-v1" for role in ("hillslope", "watershed")}


def digest(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file at {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files(directory: Path) -> dict:
    """Verify both roles and exact final metadata before inspecting dynamic libraries."""
    notes = directory / (RELEASE + "_release_notes.md")
    if notes.is_symlink() or digest(notes) != "d7fbb231a0095e2d622c2e8cf07804ca0c579b325480bca7d654771a0067de2d":
        raise ValueError("Forest operator notes do not match the published release")
    for name, expected in SIDECARS.items():
        path = directory / name
        sidecar = directory / (name + ".json")
        if (path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK)
                or digest(path) != EXECUTABLE_SHA or sidecar.is_symlink() or digest(sidecar) != expected):
            raise ValueError(f"Unverified Forest executable or release metadata for {name}")
    # Both pinned JSON digests bind names, source, roles, features and validation.release_notes.
    return json.loads((directory / (RELEASE + ".json")).read_bytes())["features"]


def verify_pair(directory: Path) -> tuple[Path, Path]:
    from .wepp_runner import _check_elf_runtime

    features = verify_files(directory)
    roles = (directory / RELEASE, directory / (RELEASE + "_hill"))
    for binary in roles:
        _check_elf_runtime(str(binary.absolute()), forest=True)
    for binary in roles:
        proc = subprocess.run([binary, "capabilities", "--json"], capture_output=True,
                              check=True, timeout=10, env={})
        if json.dumps(json.loads(proc.stdout), sort_keys=True) != json.dumps(features, sort_keys=True):
            raise ValueError(f"Forest runtime capabilities disagree for {binary.name}")
    return roles


def installed(directory: Path) -> bool:
    """Cache discovery only while the installed roles and metadata are unchanged."""
    import logging
    try:
        names = [*SIDECARS, *(name + ".json" for name in SIDECARS), RELEASE + "_release_notes.md"]
        stats = [(directory / name).lstat() for name in names]
        identity = tuple((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) for s in stats)
        return _verified_inventory(directory, identity)
    except FileNotFoundError:
        return False
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        logging.getLogger(__name__).warning("Unavailable Forest pair %s", exc)
        return False


@lru_cache(maxsize=1)
def _verified_inventory(directory: Path, identity: tuple) -> bool:
    verify_pair(directory)
    return True
