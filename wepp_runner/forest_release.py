"""Trust anchors for the public Linux bundle. Never infer the engine from its name."""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import subprocess

# Last pre-DOI release, with no sediment inventory.
PREVIOUS_RELEASE = "wepp_forest_rs_261220"
RELEASE_132 = "wepp_forest_rs_261221"
RELEASE = "wepp_forest_rs_261222"
EXECUTABLE_SHA = "b148cfc7defb2c74573d360687cbb044a57fc1f727230af7b16ccef270c7772c"
SIDECARS = {
    RELEASE: "4caba03d10675dc40e0122237cb345bbf546bbea7c7202ced60ad526d835b178",
    RELEASE + "_hill": "3b98ddc97bf1a688856f0d1a565e67210f325a844117ece6b696944baaadeeff",
}
NOTICES = {
    RELEASE + "_release_notes.md": "1a2a18834464e3f654bef4125408cb33b0a559b9835dae610b637bf80c4e11aa",
    RELEASE + "_SOURCE.txt": "4199847a81679affbfd6808645fead84b237dcbfa8eea5d8fa08fc4525e263fc",
}


# Preserve published identities independently of the installed files. Project
# receipts may select a known citation but can never supply a hyperlink.
def _model(tag, version, commit, doi, source_sha, binary_sha):
    return {
        "source_tag": tag,
        "package_version": version,
        "source_commit": commit,
        "source_doi": doi,
        "source_url": ("https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/"
                       f"{tag}/{tag}_source.tar.gz"),
        "source_sha256": source_sha,
        "license": "AGPL-3.0-only",
        "target": "x86_64-unknown-linux-gnu",
        "roles": {
            "watershed": {"binary_name": tag, "sha256": binary_sha},
            "hillslope": {"binary_name": tag + "_hill", "sha256": binary_sha},
        },
    }


MODEL_132 = _model(
    RELEASE_132, "1.3.2", "68f562e33b2a3d85806628cc7fb056eae4a0d7b7", "10.5281/zenodo.25455425",
    "a0e541849a156c8de065d3634d30d095c199cd8469128b7a1f8ab4d93ab3ec93",
    "a91be388edbbba1c7a13573a3975da9a6392a6e904f6d6b1e66bbe74e98a6149",
)
MODEL = _model(
    RELEASE, "1.3.3", "65990305d76f8aa5065e3ba4a43a6e104ea957c2", "10.5281/zenodo.25460665",
    "d8a19b9433c3d0dd4ef136eee6440e0bbb3a7b83e385da20e8d47946c791a797", EXECUTABLE_SHA,
)
SCHEMAS = {role: f"wepp-forest-{role}-runfile-v1" for role in ("hillslope", "watershed")}


def digest(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file at {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files(directory: Path) -> dict:
    """Verify both roles and exact final metadata before inspecting dynamic libraries."""
    for name, expected in NOTICES.items():
        if digest(directory / name) != expected:
            raise ValueError(f"Forest notice does not match the published release: {name}")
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
        names = [*SIDECARS, *(name + ".json" for name in SIDECARS), *NOTICES]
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


def trusted_model(release, model) -> dict | None:
    """Match the full receipt to a known release before using local citation data."""
    for known in (MODEL, MODEL_132):
        if release == known["source_tag"] and model == known:
            return known
    return None


def recorded_model(tables: Path, *, publishing=False) -> dict | None:
    """Resolve only the local publication in the authorized project's interchange."""
    from .wepp_rs_runner import file_identity, sediment_current

    base = tables.parent.parent
    if (base.name != "wepp" or tables.parent.name != "output" or tables.name != "interchange"
            or any(p.is_symlink() for p in (base, tables.parent, tables))):
        return None
    contrast = base.parent.parts[-4:-1] == ("_pups", "omni", "contrasts")
    receipt = base / ("forest-contrast.json" if contrast else "forest-generation.json")
    loss = tables / "loss_pw0.out.parquet"
    try:
        # Receipts include per-hill input inventories. Bound optional report
        # reads even for a malformed restored project, and never parse devices.
        if file_identity(receipt)[2] > 128 * 1024 * 1024:
            return None
        data = json.loads(receipt.read_bytes())
        release = data["forest"]["release"] if contrast else data["release"]
        model = trusted_model(release, data.get("model"))
        if model is None:
            return None
        if contrast:
            if data["loss"] != file_identity(loss):
                return None
        else:
            if not data["publication"] or not data["attempt"] or not (publishing or data.get("completed")):
                return None
            if digest(loss) != data["routed"][loss.name]:
                return None
        return model if sediment_current(tables, data) else None
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return None
