"""Guard the actual WEPPpy Peridot installation without requiring network access."""

import json
import shutil
import subprocess

import pytest

from tools import peridot_release as release
from wepppy.topo.peridot import peridot_runner


def test_installed_release_matches_runner_and_versions():
    release.check(release.ROOT)
    manifest = json.loads((release.ROOT / "release.json").read_text())
    executables = (
        peridot_runner._get_bin(),
        peridot_runner._get_wbt_bin(),
        peridot_runner._get_wbt_sub_field_bin(),
        peridot_runner.get_subfield_channel_connectivity_bin(),
    )
    assert set(executables) == {str(release.ROOT / "bin" / name) for name in release.BINARIES}
    for name, record in manifest["binaries"].items():
        path = release.ROOT / "bin" / name
        version = subprocess.check_output([path, "--version"], text=True).strip()
        assert version == record["version"]


def test_release_rejects_stale_source_or_lock():
    with pytest.raises(ValueError, match="Peridot revision mismatch"):
        release.check(release.ROOT, expected="0" * 40)
    with pytest.raises(ValueError, match="Cargo.lock mismatch"):
        release.check(release.ROOT, lock="0" * 64)


def test_release_rejects_partial_install_and_changed_bytes(tmp_path):
    shutil.copyfile(release.ROOT / "release.json", tmp_path / "release.json")
    (tmp_path / "bin").mkdir()
    with pytest.raises(ValueError, match="Missing or invalid executable"):
        release.check(tmp_path)
    path = tmp_path / "bin" / release.BINARIES[0]
    path.write_bytes(b"wrong build")
    path.chmod(0o755)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        release.check(tmp_path)
