from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import zipfile

import pytest

from tools import vendor_cligen_rs_release as vendor
from wepppy.climates.cligen import rust_release as release


pytestmark = pytest.mark.unit


def test_checkout_matches_published_release(monkeypatch):
    monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "development")
    binary = release.verify_release()
    assert binary.is_absolute() and binary.name == "cligen"
    assert {p.name for p in binary.parent.iterdir()} == vendor.MEMBERS
    vendor._probe(binary.parent)


@pytest.mark.parametrize("profile", [None, "production", "unknown"])
def test_no_fallback_to_checkout_when_deployed_release_is_missing(tmp_path, monkeypatch, profile):
    if profile is None:
        monkeypatch.delenv("WEPPCLOUD_DEPLOYMENT_PROFILE", raising=False)
    else:
        monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", profile)
    monkeypatch.setattr(release, "_INSTALLED", tmp_path / "unavailable")
    with pytest.raises(release.CligenReleaseError, match="missing"):
        release.verify_release()


def test_production_rejects_worker_owned_copy(monkeypatch):
    monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "production")
    monkeypatch.setattr(release, "_INSTALLED", release._CHECKOUT)
    with pytest.raises(release.CligenReleaseError, match="protected"):
        release.verify_release()


@pytest.mark.parametrize("name", ["cligen", "cligen.json"])
@pytest.mark.parametrize("mutation", ["missing", "link", "modified"])
def test_pair_fails_closed(tmp_path, monkeypatch, name, mutation):
    monkeypatch.setenv("WEPPCLOUD_DEPLOYMENT_PROFILE", "test")
    original = release._CHECKOUT
    for member in ("cligen", "cligen.json"):
        if member != name:
            shutil.copy2(original / member, tmp_path / member)
    if mutation == "link":
        (tmp_path / name).symlink_to(original / name)
    elif mutation == "modified":
        (tmp_path / name).write_bytes(b"modified")
    monkeypatch.setattr(release, "_CHECKOUT", tmp_path)
    with pytest.raises(release.CligenReleaseError):
        release.verify_release()


def test_wrong_architecture(monkeypatch):
    monkeypatch.setattr(release.platform, "machine", lambda: "aarch64")
    with pytest.raises(release.CligenReleaseError, match="Linux"):
        release.verify_release()


@pytest.mark.parametrize("mismatch", ["version", "capability"])
def test_probe_rejects_mismatch_before_activation(monkeypatch, mismatch):
    features = json.loads((release._CHECKOUT / "cligen.json").read_bytes())["features"]
    features["cli_text_version"] = True  # Would compare equal to numeric 1.

    def probe(cmd, **kwargs):
        if cmd[1] == "--version":
            return b"cligen 5" if mismatch == "version" else b"cligen 6.0.0"
        return json.dumps(features).encode()

    monkeypatch.setattr(subprocess, "check_output", probe)
    with pytest.raises(ValueError, match="version|capabilities"):
        vendor._probe(release._CHECKOUT)


def test_import_binds_zip_before_extraction_and_preserves_existing_release(tmp_path, monkeypatch):
    monkeypatch.setattr(vendor, "CLIGEN", tmp_path)
    root = tmp_path / "bin"
    root.mkdir()
    source = tmp_path / "source.zip"
    source.write_bytes(b"not a ZIP")
    with pytest.raises(ValueError, match="SHA-256"):
        vendor.install_release(source)
    assert list(root.iterdir()) == []
    with zipfile.ZipFile(source, "w") as archive:
        for entry in release._CHECKOUT.iterdir():
            archive.write(entry, entry.name)
    monkeypatch.setattr(vendor, "ARCHIVE_SHA256", hashlib.sha256(source.read_bytes()).hexdigest())
    destination = vendor.install_release(source)
    assert destination == root / release.RELEASE_ID
    for name in vendor.MEMBERS:
        assert (destination / name).read_bytes() == (release._CHECKOUT / name).read_bytes()
    with pytest.raises(FileExistsError):
        vendor.install_release(source)


@pytest.mark.parametrize("entry", ["../cligen", "cligen"])
def test_rejects_unexpected_or_linked_archive_member(tmp_path, monkeypatch, entry):
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w") as archive:
        member = zipfile.ZipInfo(entry)
        member.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(member, "other")
    monkeypatch.setattr(vendor, "MEMBERS", {"cligen"})
    archive_bytes = source.read_bytes()
    monkeypatch.setattr(vendor, "ARCHIVE_SHA256", hashlib.sha256(archive_bytes).hexdigest())
    with pytest.raises(ValueError, match="members"):
        vendor._stage(archive_bytes, tmp_path)
