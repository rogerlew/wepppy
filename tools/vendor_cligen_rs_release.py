#!/usr/bin/env python3
"""Import a pinned CLIGEN Linux release ZIP offline into the WEPPpy checkout."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import zipfile

# Import without initializing the climate pipeline or requiring its Python stack.
CLIGEN = Path(__file__).resolve().parents[1] / "wepppy/climates/cligen"
_spec = importlib.util.spec_from_file_location("rust_release", CLIGEN / "rust_release.py")
if _spec is None or _spec.loader is None:
    raise ImportError("Cannot load CLIGEN release inventory")
release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release)

ARCHIVE_SHA256 = "d0f8d41619364d5cd92c374f26f5b561d27eda1d8110416bcc05fa596d612a31"
MEMBERS = frozenset({
    "cligen", "cligen.json", "CITATION.cff", "CREDITS.md", "LICENSE", "NOTICE",
    "RELEASE_NOTES.md", "THIRD_PARTY.txt", "software-management.md", "source-distribution.md",
})


def _stage(archive: bytes, stage: Path) -> None:
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Incorrect CLIGEN release archive SHA-256")
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        members = bundle.infolist()
        if len(members) != len(MEMBERS) or {m.filename for m in members} != MEMBERS:
            raise ValueError("Unexpected CLIGEN release members")
        for member in members:
            if not stat.S_ISREG(member.external_attr >> 16) or not member.file_size:
                raise ValueError("Expected nonempty regular CLIGEN release members")
            path = stage / member.filename
            path.write_bytes(bundle.read(member))
            path.chmod(0o755 if member.filename == "cligen" else 0o644)


def _probe(stage: Path) -> None:
    binary = release.verify_pair(stage, protected=False)
    data = json.loads((stage / "cligen.json").read_bytes())
    if not (data["schema"] == "cligen-rs-binary-release-v1"
            and data["package_version"] == "6.0.0" and data["release_tag"] == "v6.0.0"
            and data["validation"]["status"] == "release"
            and data["validation"]["version_doi"] == release.VERSION_DOI
            and data["binary"]["role"] == "generator" and data["binary"]["name"] == binary.name
            and data["binary"]["sha256"] == release.RELEASE_SHA256
            and data["binary"]["size_bytes"] == binary.stat().st_size
            and data["source"]["commit"] == release.SOURCE_COMMIT
            and data["build"]["run_id"] == "51496488448"
            and data["build"]["target"] == "x86_64-unknown-linux-gnu"):
        raise ValueError("Wrong CLIGEN release identity")
    version = subprocess.check_output([binary, "--version"], cwd=stage, timeout=15)
    if version.strip() != b"cligen 6.0.0":
        raise ValueError("Unexpected CLIGEN executable version")
    output = subprocess.check_output([binary, "capabilities", "--json"], cwd=stage, timeout=15)
    # Plain Python equality considers True, 1 and 1.0 interchangeable.
    if json.dumps(json.loads(output), sort_keys=True) != json.dumps(data["features"], sort_keys=True):
        raise ValueError("CLIGEN capabilities disagree with release metadata")


def install_release(archive: Path) -> Path:
    """Install the complete distribution once. Do not overwrite an existing release."""
    destination = CLIGEN / "bin" / release.RELEASE_ID
    if destination.is_symlink() or destination.exists():
        raise FileExistsError("CLIGEN release destination already exists")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        _stage(archive.read_bytes(), stage)
        _probe(stage)
        stage.rename(destination)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(install_release(parser.parse_args().archive))
