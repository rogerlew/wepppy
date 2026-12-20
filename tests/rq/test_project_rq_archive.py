from __future__ import annotations

import errno
import io
from configparser import RawConfigParser
from datetime import datetime, timezone
import json
import os
import shutil
import stat
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import redis

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.microservices.vector_upload_normalization import VectorUploadError
from wepppy.nodb.project_config_reader import load_project_config
from wepppy.nodb.project_config_snapshot import materialize_preset_snapshot, resolve_preset_snapshot
from wepppy.nodb.project_config_update import (
    JOURNAL_NAME,
    apply_project_config_update,
    preview_project_config_update,
)
from wepppy.project_config_sanitization import scan_archive
from wepppy.project_config_serialization import parse_config_text, serialize_config

pytestmark = pytest.mark.unit


def test_private_zip_cap_allows_header_rewrites_at_exact_final_size(tmp_path):
    from wepppy.rq.project_rq_archive import _BoundedPrivateArchiveFile

    payload = b'archive source bytes' * 100
    baseline = io.BytesIO()
    with zipfile.ZipFile(baseline, 'w', compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.writestr('payload.bin', payload)
    limit = len(baseline.getvalue())
    offsets = []

    class ObservedArchiveFile(_BoundedPrivateArchiveFile):
        def write(self, data):
            offsets.append(self.tell())
            return super().write(data)

    target = tmp_path / 'bounded.zip'
    with ObservedArchiveFile(str(target), limit) as output:
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as zipped:
            zipped.writestr('payload.bin', payload)
    assert any(right < left for left, right in zip(offsets, offsets[1:]))
    assert target.stat().st_size == limit
    with zipfile.ZipFile(target) as zipped:
        assert zipped.read('payload.bin') == payload


def test_private_zip_cap_rejects_central_directory_before_growth(tmp_path):
    from wepppy.rq.project_rq_archive import _BoundedPrivateArchiveFile

    baseline = io.BytesIO()
    with zipfile.ZipFile(baseline, 'w', compression=zipfile.ZIP_STORED) as zipped:
        zipped.writestr('payload.bin', b'complete source')
        member_end = baseline.tell()
    assert len(baseline.getvalue()) > member_end
    target = tmp_path / 'bounded.zip'
    with _BoundedPrivateArchiveFile(str(target), member_end) as output:
        zipped = zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED)
        zipped.writestr('payload.bin', b'complete source')
        with pytest.raises(VectorUploadError, match='reserved size'):
            zipped.close()
        output.flush()
        assert target.stat().st_size == member_end


def test_private_zip_cap_limits_file_extent_after_seeks(tmp_path):
    from wepppy.rq.project_rq_archive import _BoundedPrivateArchiveFile

    target = tmp_path / 'bounded.zip'
    with _BoundedPrivateArchiveFile(str(target), 8) as output:
        output.write(b'12345678')
        output.seek(1)
        output.write(b'XX')
        for offset in (7, 8, 1024):
            output.seek(offset)
            with pytest.raises(VectorUploadError, match='reserved size'):
                output.write(b'zz')
    assert target.read_bytes() == b'1XX45678'


class _PrepStub:
    def __init__(self) -> None:
        self.cleared = 0

    def clear_archive_job_id(self) -> None:
        self.cleared += 1


def _owned_project(root: Path) -> tuple[Path, Path, tuple[str, str]]:
    candidate = resolve_preset_snapshot(
        "disturbed9002_wbt",
        {},
        source_revision="deployment-a",
        resolved_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
    )
    materialize_preset_snapshot(root, candidate)
    config_path = root / candidate.config_filename
    config = parse_config_text(config_path.read_text(encoding="utf-8"))
    target = ("unitizer", "is_english")
    del config[target[0]][target[1]]
    config_bytes = serialize_config(config)
    config_path.write_bytes(config_bytes)
    manifest_path = root / "config-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    import hashlib
    manifest["config"]["sha256"] = hashlib.sha256(config_bytes).hexdigest()
    manifest_path.write_text(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return config_path, manifest_path, target


@pytest.fixture()
def archive_rq_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    import wepppy.rq.project_rq as project
    from wepppy.rq import project_rq_archive as archive_module

    # Ordinary archive fixtures have no vector-retention filesystem. Tests that
    # exercise that boundary explicitly supply their identity and real ledger.
    monkeypatch.delenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", raising=False)
    monkeypatch.delenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", raising=False)

    published: list[tuple[str, str]] = []
    prep_by_run: dict[str, _PrepStub] = {}

    class Lease:
        def assert_owned(self) -> None:
            return None

        def release(self) -> None:
            return None

    monkeypatch.setattr(archive_module, "RedisScopeLeaseFactory", lambda: lambda _scope: Lease())

    monkeypatch.setattr(project, "get_current_job", lambda: SimpleNamespace(id="job-archive"))
    monkeypatch.setattr(project, "get_wd", lambda runid: str(tmp_path / runid))
    monkeypatch.setattr(project.StatusMessenger, "publish", lambda channel, message: published.append((channel, message)))
    monkeypatch.setattr(project.RedisPrep, "getInstanceFromRunID", lambda runid: prep_by_run.setdefault(runid, _PrepStub()))
    monkeypatch.setattr(project, "lock_statuses", lambda runid: {})
    monkeypatch.setattr(project, "clear_nodb_file_cache", lambda runid: [])
    monkeypatch.setattr(
        project.shutil,
        "disk_usage",
        lambda _path: SimpleNamespace(total=2_000_000_000, used=100_000_000, free=1_900_000_000),
    )

    return project, tmp_path, published, prep_by_run


@pytest.mark.parametrize('state', ['working', 'failed', 'completed'])
@pytest.mark.parametrize('management_key', ['424', '425', '443', '450', '451', '458'])
def test_mofe_ground_cover_records_survive_archive_restore(archive_rq_environment, state, management_key):
    from wepppy.wepp.management import get_management_summary
    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'demo'
    (root / 'landuse').mkdir(parents=True)
    (root / 'wepp/runs').mkdir(parents=True)
    management = get_management_summary(management_key, 'c3s-disturbed').get_management()
    management['ini.data.inrcov'] = 0.9
    management['ini.data.rilcov'] = 0.9
    expected = {
        'landuse/hill_101.mofe.man': str(management).encode(),
        'wepp/runs/p1.man': str(management).encode(),
        'landuse.log': f'{state}: MOFE management synthesis\n'.encode(),
    }
    for relative, content in expected.items():
        (root / relative).write_bytes(content)
    project.archive_rq('demo', comment=state)
    archive = next((root / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as z:
        for relative, content in expected.items():
            assert z.read(relative) == content
    (root / 'landuse/hill_101.mofe.man').write_text('later partial overwrite')
    project.restore_archive_rq('demo', archive.name)
    for relative, content in expected.items():
        assert (root / relative).read_bytes() == content


@pytest.mark.parametrize('state', ['working', 'failed', 'completed'])
def test_treatment_soils_survive_archive_restore(archive_rq_environment, state):
    from wepppy.nodb.mods.disturbed.disturbed import read_disturbed_land_soil_lookup
    from wepppy.wepp.soils.utils import WeppSoilUtil

    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'demo'
    repo = Path(__file__).resolve().parents[2]
    source = repo / 'tests/omni/fixtures/honeyed_marathoner_sediment_inversion/run_root/wepp/runs/p118.sol'
    lookup = read_disturbed_land_soil_lookup(str(
        repo / 'wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv'))
    expected = {}
    for index, base in enumerate(('thinning', 'forest high sev fire'), 1):
        soil = WeppSoilUtil(str(source)).to_over9000(lookup[('loam', base)], version=9002)
        for relative in (f'soils/treatment-{index}.sol', f'wepp/runs/p{index}.sol'):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            soil.write(str(path))
            expected[relative] = path.read_bytes()
    # These are labeled artifact snapshots, not a scenario lifecycle simulation.
    expected['soils.log'] = f'{state}: treatment soils\n'.encode()
    (root / 'soils.log').write_bytes(expected['soils.log'])
    project.archive_rq('demo', comment=state)
    archive = next((root / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as z:
        for relative, content in expected.items():
            assert z.read(relative) == content
    for relative in expected:
        (root / relative).write_text('later partial overwrite')
    project.restore_archive_rq('demo', archive.name)
    for relative, content in expected.items():
        assert (root / relative).read_bytes() == content


def test_archive_rq_fails_fast_when_nodb_files_are_locked(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    (run_dir / "input.txt").write_text("input", encoding="utf-8")

    monkeypatch.setattr(project, "lock_statuses", lambda runid: {"watershed.nodb": True})

    with pytest.raises(RuntimeError, match="Cannot archive while files are locked"):
        project.archive_rq("demo", comment="snapshot")

    assert prep_by_run["demo"].cleared == 1


def test_archive_rq_checks_disk_headroom_before_writing_archive(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    (run_dir / "input.bin").write_bytes(b"x" * 1024)

    monkeypatch.setattr(
        project.shutil,
        "disk_usage",
        lambda _path: SimpleNamespace(total=1024, used=1024, free=0),
    )

    with pytest.raises(OSError) as exc_info:
        project.archive_rq("demo", comment="snapshot")

    assert exc_info.value.errno == errno.ENOSPC
    assert prep_by_run["demo"].cleared == 1
    assert not (run_dir / "archives").exists()


def test_archive_rq_preserves_nodir_cache_entries(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)

    (run_dir / "input.txt").write_text("input", encoding="utf-8")
    (run_dir / ".nodir" / "cache" / "watershed" / "123").mkdir(parents=True)
    (run_dir / ".nodir" / "cache" / "watershed" / "123" / "entry.bin").write_bytes(b"cache")
    (run_dir / ".nodir" / "projections").mkdir(parents=True)
    (run_dir / ".nodir" / "projections" / "read.json").write_text("{}", encoding="utf-8")

    project.archive_rq("demo", comment="snapshot")

    archive_paths = sorted((run_dir / "archives").glob("*.zip"))
    assert len(archive_paths) == 1

    with zipfile.ZipFile(archive_paths[0], mode="r") as zf:
        names = set(zf.namelist())

    assert "input.txt" in names
    assert ".nodir/projections/read.json" in names
    assert ".nodir/cache/watershed/123/entry.bin" in names
    assert prep_by_run["demo"].cleared == 1


def test_archive_holds_vector_scope_before_sensitive_tree_scan(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    (run_dir / "input.txt").write_text("input", encoding="utf-8")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", "archive-order-test")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", os.fspath(tmp_path))
    state = {"locked": False}

    class Lease:
        def assert_owned(self) -> None:
            assert state["locked"] is True

        def release(self) -> None:
            state["locked"] = False

    def acquire(scope: str) -> Lease:
        assert scope == "run:demo"
        state["locked"] = True
        return Lease()

    from wepppy.rq import project_rq_archive as archive_module
    original_scan = archive_module._calculate_run_payload_bytes

    def checked_scan(path: Path) -> tuple[int, int]:
        assert state["locked"] is True
        return original_scan(path)

    monkeypatch.setattr(archive_module, "RedisScopeLeaseFactory", lambda: acquire)
    monkeypatch.setattr(archive_module, "_calculate_run_payload_bytes", checked_scan)

    project.archive_rq("demo", comment="locked snapshot")

    assert state["locked"] is False
    assert len(list((run_dir / "archives").glob("*.zip"))) == 1


@pytest.mark.parametrize("as_directory", [False, True])
def test_archive_rejects_file_and_directory_symlinks(
    archive_rq_environment,
    tmp_path: Path,
    as_directory: bool,
) -> None:
    project, root, _published, _prep = archive_rq_environment
    run_dir = root / "demo"
    run_dir.mkdir(parents=True)
    target = tmp_path / ("outside-dir" if as_directory else "outside.txt")
    if as_directory:
        target.mkdir()
        (target / "secret.txt").write_text("secret")
    else:
        target.write_text("secret")
    (run_dir / "alias").symlink_to(target, target_is_directory=as_directory)

    with pytest.raises(ValueError, match="symbolic links"):
        project.archive_rq("demo", comment="must fail")

    assert not list((run_dir / "archives").rglob("*.zip"))


def test_archive_aborts_before_publication_when_vector_scope_is_lost(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, root, _published, _prep = archive_rq_environment
    run_dir = root / "demo"
    (run_dir / "vector_upload_attempts" / "attempt").mkdir(parents=True)
    (run_dir / "vector_upload_attempts" / "attempt" / "normalization.json").write_text("{}")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", "archive-lease-loss")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", os.fspath(root))

    class Lease:
        assertions = 0

        def assert_owned(self) -> None:
            self.assertions += 1
            if self.assertions >= 3:
                raise VectorUploadError(
                    "vector_retention_quota_exceeded",
                    "lease lost",
                    status_code=507,
                )

        def release(self) -> None:
            return None

    class Reservation:
        reservation_id = "archive-lease-loss"

        def bind_attempt(self, _attempt_dir: Path) -> None:
            return None

        def commit(self, _exact_bytes: int) -> None:
            return None

        def release_prewrite(self) -> None:
            return None

    from wepppy.rq import project_rq_archive as archive_module
    monkeypatch.setattr(archive_module, "RedisScopeLeaseFactory", lambda: lambda _scope: Lease())
    monkeypatch.setattr(archive_module, "assert_project_retention_capacity", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(archive_module, "RedisRetentionLedger", lambda: SimpleNamespace(reserve=lambda **_kwargs: Reservation()))

    with pytest.raises(VectorUploadError, match="lease lost"):
        project.archive_rq("demo", comment="must fail")

    assert not list((run_dir / "archives").rglob("*.zip"))


def test_archive_recovers_pending_update_and_preserves_one_pair(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    config_path, manifest_path, target = _owned_project(run_dir)
    preview = preview_project_config_update(run_dir)

    def _stop_after_config(stage: str) -> None:
        if stage == "config_replaced":
            raise RuntimeError("simulated stop")

    with pytest.raises(RuntimeError, match="simulated stop"):
        apply_project_config_update(
            run_dir,
            preview.preview_id or "",
            trigger_section=target[0],
            trigger_option=target[1],
            application_revision="wp10-test",
            fault_hook=_stop_after_config,
        )
    assert (run_dir / JOURNAL_NAME).exists()

    project.archive_rq("demo", comment="consistent")

    assert not (run_dir / JOURNAL_NAME).exists()
    archive_path = next((run_dir / "archives").glob("*.zip"))
    with zipfile.ZipFile(archive_path) as zf:
        names = set(zf.namelist())
        assert zf.read(config_path.name) == config_path.read_bytes()
        assert zf.read(manifest_path.name) == manifest_path.read_bytes()
    assert JOURNAL_NAME not in names
    assert ".config-amendment.lock" not in names
    assert scan_archive(archive_path) == ()


def test_archive_restore_preserves_owned_config_and_manifest_bytes(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)
    config_path, manifest_path, _target = _owned_project(run_dir)
    expected_config = config_path.read_bytes()
    expected_manifest = manifest_path.read_bytes()

    project.archive_rq("demo", comment="owned bytes")
    archive_path = next((run_dir / "archives").glob("*.zip"))
    config_path.write_text("[changed]\nvalue = true\n", encoding="utf-8")
    manifest_path.write_text("{}\n", encoding="utf-8")

    project.restore_archive_rq("demo", archive_path.name)

    assert config_path.read_bytes() == expected_config
    assert manifest_path.read_bytes() == expected_manifest
    assert not (run_dir / JOURNAL_NAME).exists()
    loaded = load_project_config(
        wd=run_dir,
        config_token=config_path.stem,
        parent_wd=None,
        config_dir=run_dir,
        defaults_resolver=lambda _wd: str(run_dir / "unused.cfg"),
        parser_factory=RawConfigParser,
        run_id="demo",
    )
    assert loaded.status.mode == "flattened"
    assert loaded.status.manifest_valid is True


def test_restore_legacy_archive_ignores_transaction_files_and_uses_fallback(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)
    archive_path = archives_dir / "legacy.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("legacy.txt", "legacy")
        zf.writestr("legacy.cfg", "[local]\nvalue = retained\n")
        zf.writestr(JOURNAL_NAME, "untrusted transaction state")
        zf.writestr(".config-amendment.lock", "")
    defaults_path = tmp_path / "shared-defaults.cfg"
    defaults_path.write_text("[legacy]\nvalue = shared\n", encoding="utf-8")

    project.restore_archive_rq("demo", archive_path.name)

    assert not (run_dir / JOURNAL_NAME).exists()
    loaded = load_project_config(
        wd=run_dir,
        config_token="legacy",
        parent_wd=None,
        config_dir=run_dir,
        defaults_resolver=lambda _wd: str(defaults_path),
        parser_factory=RawConfigParser,
        run_id="demo",
    )
    assert loaded.status.mode == "legacy"
    assert loaded.parser.get("legacy", "value") == "shared"
    assert loaded.parser.get("local", "value") == "retained"


@pytest.mark.parametrize(
    ("manifest_change", "warning_code"),
    [
        (lambda manifest: manifest.update({"schema_version": 999}), "manifest_schema_newer"),
        (lambda manifest: manifest.update({"parent_chain": []}), "manifest_invalid"),
    ],
)
def test_restore_degraded_manifest_remains_readable_with_updates_disabled(
    archive_rq_environment,
    manifest_change,
    warning_code: str,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    config_path, manifest_path, _target = _owned_project(source_dir)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_change(manifest)
    archive_path = archives_dir / "degraded.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr(config_path.name, config_path.read_bytes())
        zf.writestr(
            manifest_path.name,
            json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n",
        )

    project.restore_archive_rq("demo", archive_path.name)
    loaded = load_project_config(
        wd=run_dir,
        config_token=config_path.stem,
        parent_wd=None,
        config_dir=run_dir,
        defaults_resolver=lambda _wd: str(run_dir / "unused.cfg"),
        parser_factory=RawConfigParser,
        run_id="demo",
    )
    assert loaded.status.mode == "flattened"
    assert loaded.status.updates_enabled is False
    assert [warning.code for warning in loaded.status.warnings] == [warning_code]


def test_archive_composite_run_uses_top_level_config_authority(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    parent = tmp_path / "run-1"
    child = parent / "_pups" / "omni" / "scenarios" / "treated"
    child.mkdir(parents=True)
    (child / "child.txt").write_text("child", encoding="utf-8")
    runid = "run-1;;omni;;treated"
    monkeypatch.setattr(
        project,
        "get_wd",
        lambda value: str(child if value == runid else parent),
    )
    guarded: list[Path] = []
    real_guard = project.project_config_lifecycle_guard

    def _guard(path):
        guarded.append(Path(path))
        return real_guard(path)

    monkeypatch.setattr(project, "project_config_lifecycle_guard", _guard)

    project.archive_rq(runid, comment=None)

    assert guarded == [parent]


def test_calculate_run_payload_bytes_includes_nodir_cache(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    run_dir.mkdir(parents=True)

    (run_dir / "included.txt").write_bytes(b"abc")
    (run_dir / ".nodir" / "cache" / "watershed" / "123").mkdir(parents=True)
    (run_dir / ".nodir" / "cache" / "watershed" / "123" / "ignored.bin").write_bytes(b"x" * 100)

    total_bytes, file_count = project._calculate_run_payload_bytes(run_dir)
    assert total_bytes == 103
    assert file_count == 2


def test_restore_archive_rq_validates_zip_integrity_before_removing_existing_files(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)

    current_file = run_dir / "current.txt"
    current_file.write_text("keep-me", encoding="utf-8")

    archive_path = archives_dir / "demo.20260218T000000Z.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")

    monkeypatch.setattr(project.zipfile.ZipFile, "testzip", lambda self: "restored.txt")

    with pytest.raises(zipfile.BadZipFile, match="Archive integrity check failed"):
        project.restore_archive_rq("demo", archive_path.name)

    assert current_file.exists()
    assert current_file.read_text(encoding="utf-8") == "keep-me"
    assert prep_by_run["demo"].cleared == 1


def test_restore_archive_rq_rechecks_locks_before_removing_existing_files(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)
    current_file = run_dir / "current.txt"
    current_file.write_text("keep-me", encoding="utf-8")
    archive_path = archives_dir / "snapshot.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")

    monkeypatch.setattr(project, "lock_statuses", lambda runid: {"watershed.nodb": True})

    with pytest.raises(RuntimeError, match="Cannot restore while NoDb files are locked"):
        project.restore_archive_rq("demo", archive_path.name)

    assert current_file.read_text(encoding="utf-8") == "keep-me"
    assert prep_by_run["demo"].cleared == 1


def test_restore_archive_rq_ignores_false_lock_entries(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, _prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)
    archive_path = archives_dir / "snapshot.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")

    monkeypatch.setattr(project, "lock_statuses", lambda runid: {"watershed.nodb": False})

    project.restore_archive_rq("demo", archive_path.name)
    assert (run_dir / "restored.txt").read_text(encoding="utf-8") == "value"


def test_restore_archive_rq_restores_nodir_cache_entries(
    archive_rq_environment,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)

    archive_path = archives_dir / "demo.20260218T000000Z.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")
        zf.writestr(".nodir/cache/watershed/123/entry.bin", "cache")

    project.restore_archive_rq("demo", archive_path.name)

    assert (run_dir / "restored.txt").read_text(encoding="utf-8") == "value"
    assert (run_dir / ".nodir" / "cache" / "watershed" / "123" / "entry.bin").read_text(encoding="utf-8") == "cache"
    assert prep_by_run["demo"].cleared == 1


def test_restore_archive_rq_checks_disk_headroom_before_removing_existing_files(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)

    current_file = run_dir / "current.txt"
    current_file.write_text("keep-me", encoding="utf-8")

    archive_path = archives_dir / "demo.20260218T000000Z.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")

    monkeypatch.setattr(
        project.shutil,
        "disk_usage",
        lambda _path: SimpleNamespace(total=1024, used=1024, free=0),
    )

    with pytest.raises(OSError) as exc_info:
        project.restore_archive_rq("demo", archive_path.name)

    assert exc_info.value.errno == errno.ENOSPC
    assert current_file.exists()
    assert current_file.read_text(encoding="utf-8") == "keep-me"
    assert prep_by_run["demo"].cleared == 1


def test_restore_archive_rq_retries_directory_cleanup_after_permission_error(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, _published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)

    stale_export_dir = run_dir / "export" / "features" / "artifacts" / "artifact-1"
    stale_export_dir.mkdir(parents=True)
    (stale_export_dir / "features_export.gdb").write_text("stale", encoding="utf-8")

    archive_path = archives_dir / "demo.20260218T000000Z.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("restored.txt", "value")

    real_rmtree = project._archive_helpers.shutil.rmtree
    raised_once = {"value": False}

    def _flaky_rmtree(path: str | Path, *args: object, **kwargs: object) -> None:
        if Path(path) == run_dir / "export" and not raised_once["value"]:
            raised_once["value"] = True
            raise PermissionError(errno.EACCES, "permission denied", str(path))
        real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(project._archive_helpers.shutil, "rmtree", _flaky_rmtree)

    project.restore_archive_rq("demo", archive_path.name)

    assert raised_once["value"]
    assert not (run_dir / "export").exists()
    assert (run_dir / "restored.txt").read_text(encoding="utf-8") == "value"
    assert prep_by_run["demo"].cleared == 1


def test_restore_archive_rq_fails_when_nodb_cache_clear_fails(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project, tmp_path, published, prep_by_run = archive_rq_environment
    run_dir = tmp_path / "demo"
    archives_dir = run_dir / "archives"
    archives_dir.mkdir(parents=True)

    (run_dir / "old.txt").write_text("old", encoding="utf-8")

    archive_path = archives_dir / "demo.20260218T000000Z.zip"
    with zipfile.ZipFile(archive_path, mode="w") as zf:
        zf.writestr("new.txt", "new")

    monkeypatch.setattr(project, "clear_nodb_file_cache", lambda runid: (_ for _ in ()).throw(RuntimeError("cache clear failed")))

    with pytest.raises(RuntimeError, match="cache clear failed"):
        project.restore_archive_rq("demo", archive_path.name)

    assert (run_dir / "new.txt").exists()
    assert prep_by_run["demo"].cleared == 1
    assert any("Failed to clear NoDb cache after restore" in message for _, message in published)


def test_postfire_records_survive_canonical_archive_and_restore(archive_rq_environment):
    from wepppy.nodb.mods.postfire_debris_flow.observability import record_attempts, record_error
    project, tmp_path, _, _ = archive_rq_environment
    run_dir = tmp_path/'demo'; run_dir.mkdir()
    root = run_dir/'postfire_debris_flow'
    failed = root/'attempts'/('a'*32)
    record = {'id':'a'*32,'phase':'failed','job_id':'expired-rq-job','error':{'code':'invalid_raster'}}
    record_attempts(run_dir, {'upload_attempt':record,'run_attempt':None})
    try:
        raise ValueError('retained failure')
    except ValueError:
        record_error(run_dir,'a'*32)
    artifacts = {'source/map.img':b'original upload','normalized/incomplete.json':b'{"status":"incomplete"}',
                 'normalized/dnbr.tif':b'partial raster', 'predictors/wbt/summary.json':b'{"t":0.5}',
                 'predictors/wbt/stderr.log':b'tool diagnostic'}
    for name, data in artifacts.items():
        path = failed/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(data)
    source_records = {
        'source_preparation/failed/acquisition/native_failure.json':b'{"status":"failed"}',
        'source_preparation/failed/acquisition/thick_requests/request-00003.body':b'original range bytes',
        'source_preparation/failed/acquisition/native_thick.tif':b'original native THICK window',
        'source_preparation/recovered/receipt.json':b'{"status":"prepared"}',
        'source_preparation/recovered/snapshot/cache.sqlite':b'copied SQLite main',
        'source_preparation/recovered/snapshot/cache.sqlite-wal':b'copied committed WAL',
        'attempts/m3/predictors/valid_mask.tif':b'exact predictor mask',
        'attempts/m3/results/valid_mask.tif':b'exact predictor mask',
        'attempts/kf/kf/requests/request-00001.body':b'original KFFACT range bytes',
        'attempts/kf/kf/native_kf.tif':b'native KFFACT window',
        'attempts/kf/kf/publisher_metadata.xml':b'original KFFACT metadata',
        'attempts/kf/kf/incomplete.json':b'{"status":"incomplete"}',
        'attempts/kf/kf/kf_failure.json':b'{"status":"failed"}',
    }
    for name,data in source_records.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    record_attempts(run_dir, {'upload_attempt':{'id':'b'*32,'phase':'complete'},'run_attempt':None})
    work = root/'publication_work'/'interrupted'; work.mkdir(parents=True)
    (work/'status.json').write_text('{"status":"incomplete"}')
    (work/'events.parquet').write_bytes(b'partial copy')
    expected = {str(path.relative_to(run_dir)):path.read_bytes() for path in root.rglob('*') if path.is_file()}
    project.archive_rq('demo',comment='observable scientific records')
    archive = next((run_dir/'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as zipped:
        for name, data in expected.items():
            assert zipped.read(name) == data
    (failed/'status.json').write_text('changed')
    project.restore_archive_rq('demo',archive.name)
    assert {name:(run_dir/name).read_bytes() for name in expected} == expected


@pytest.mark.parametrize("state", ["working", "failed", "success", "restored"])
def test_batch_handoff_records_survive_archive_restore(archive_rq_environment, state):
    project, tmp_path, _published, _prep = archive_rq_environment
    run_dir = tmp_path / "demo"
    receipt = run_dir / "batch_handoff" / "attempt.json"
    receipt.parent.mkdir(parents=True)
    payload = json.dumps({"status": state, "runid": "batch;;demo;;leaf"}).encode()
    receipt.write_bytes(payload)
    project.archive_rq("demo", comment="batch handoff evidence")
    archive = next((run_dir / "archives").glob("*.zip"))
    with zipfile.ZipFile(archive) as zf:
        assert zf.read("batch_handoff/attempt.json") == payload
    receipt.unlink()
    project.restore_archive_rq("demo", archive.name)
    assert receipt.read_bytes() == payload


def _directory_member(name, mode):
    import stat
    member = zipfile.ZipInfo(name.rstrip('/') + '/')
    member.create_system = 3
    member.external_attr = (stat.S_IFDIR | mode) << 16
    return member


def test_archive_restores_directory_modes_and_empty_folders(archive_rq_environment):
    import stat
    project, tmp_path, _, _ = archive_rq_environment
    run = tmp_path / 'demo'
    private = run / 'geneva' / 'cache_attempts' / 'attempt'
    private.mkdir(parents=True, mode=0o700)
    private.chmod(0o700)
    empty = private / 'empty'
    empty.mkdir(mode=0o750)
    empty.chmod(0o750)
    payload = private / 'candidate.tif'
    payload.write_bytes(b'failed native candidate')
    project.archive_rq('demo', comment='private attempt directory modes')
    archive = next((run / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as zipped:
        assert stat.S_IMODE(zipped.getinfo('geneva/cache_attempts/attempt/').external_attr >> 16) == 0o700
        assert stat.S_IMODE(zipped.getinfo('geneva/cache_attempts/attempt/empty/').external_attr >> 16) == 0o750
    private.chmod(0o755)
    empty.chmod(0o755)
    project.restore_archive_rq('demo', archive.name)
    assert stat.S_IMODE(private.stat().st_mode) == 0o700
    assert stat.S_IMODE(empty.stat().st_mode) == 0o750
    assert payload.read_bytes() == b'failed native candidate'


def test_vector_attempts_archive_privately_with_hash_sidecar_and_restore(
    archive_rq_environment, monkeypatch: pytest.MonkeyPatch,
):
    project, tmp_path, _published, _prep = archive_rq_environment
    run = tmp_path / "demo"
    attempt = run / "roads" / "vector_upload_attempts" / "attempt-1"
    original_dir = attempt / "original"
    original_dir.mkdir(parents=True, mode=0o700)
    attempt.chmod(0o700)
    original_dir.chmod(0o700)
    original = original_dir / "roads.zip.upload"
    original.write_bytes(b"hostile-review-fixture")
    original.chmod(0o600)
    (attempt / "normalization.json").write_text('{"status":"rejected"}')

    filesystem_id = f"archive-{tmp_path.name}"
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", filesystem_id)
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", os.fspath(tmp_path))
    connection_kwargs = redis_connection_kwargs(RedisDB.LOCK, decode_responses=True)
    password_path = Path("/run/secrets/redis_password")
    if not password_path.exists():
        password_path = Path(os.getenv("REDIS_PASSWORD_FILE", "/nonexistent"))
    if password_path.exists():
        connection_kwargs["password"] = password_path.read_text().strip()
    connection = redis.client.Redis(**connection_kwargs)
    from wepppy.microservices.vector_upload_normalization import RedisRetentionLedger, RedisScopeLeaseFactory
    from wepppy.microservices import vector_upload_normalization as normalization_module
    from wepppy.rq import project_rq_archive as archive_module
    monkeypatch.setattr(archive_module, "RedisRetentionLedger", lambda: RedisRetentionLedger(connection))
    monkeypatch.setattr(archive_module, "RedisScopeLeaseFactory", lambda: RedisScopeLeaseFactory(connection))
    monkeypatch.setattr(
        archive_module,
        "acquire_retention_maintenance_lease",
        lambda: normalization_module.acquire_retention_maintenance_lease(connection),
    )
    monkeypatch.setattr(
        archive_module,
        "begin_retention_rebuild_obligation",
        lambda root, **kwargs: normalization_module.begin_retention_rebuild_obligation(
            root, connection=connection, **kwargs
        ),
    )
    monkeypatch.setattr(
        archive_module,
        "complete_retention_rebuild_obligation",
        lambda path: normalization_module.complete_retention_rebuild_obligation(
            path, connection=connection
        ),
    )
    monkeypatch.setattr(
        archive_module,
        "reconcile_retention",
        lambda root, **kwargs: normalization_module.reconcile_retention(
            root, connection=connection, **kwargs
        ),
    )
    monkeypatch.setattr(
        normalization_module.shutil,
        "disk_usage",
        lambda _path: SimpleNamespace(total=30_000_000_000, used=1_000_000_000, free=29_000_000_000),
    )
    prefix = f"vector-upload-retention:{filesystem_id}"
    try:
        existing = list(connection.scan_iter(match=f"{prefix}:*"))
        if existing:
            connection.delete(*existing)
        connection.hset(f"{prefix}:totals", mapping={"initialized": 1, "committed": 0, "reserved": 0, "inflight": 0})
        project.archive_rq(
            "demo",
            comment="private vector evidence",
            retention_actor={"kind": "human", "identifier": 42},
        )
        archive = next((run / "archives" / "private").glob("*/*.zip"))
        sidecar = archive.with_suffix(".zip.sensitive.json")
        metadata = json.loads(sidecar.read_text())
        assert metadata["contains_vector_upload_attempts"] is True
        assert metadata["archive_sha256"] == __import__("hashlib").sha256(archive.read_bytes()).hexdigest()
        assert stat.S_IMODE(archive.stat().st_mode) == 0o600
        assert stat.S_IMODE(sidecar.stat().st_mode) == 0o600
        receipt = json.loads((archive.parent / "normalization.json").read_text())
        assert receipt["canonical_path"] == archive.relative_to(run).as_posix()
        assert receipt["actor"] == {"kind": "human", "user_id": 42}
        with zipfile.ZipFile(archive) as zipped:
            assert zipped.read("roads/vector_upload_attempts/attempt-1/original/roads.zip.upload") == b"hostile-review-fixture"

        shutil.rmtree(run / "roads")
        project.restore_archive_rq("demo", archive.relative_to(run / "archives").as_posix())
        restored = run / "roads" / "vector_upload_attempts" / "attempt-1" / "original" / "roads.zip.upload"
        assert restored.read_bytes() == b"hostile-review-fixture"
        assert stat.S_IMODE(restored.stat().st_mode) == 0o600
    finally:
        keys = list(connection.scan_iter(match=f"{prefix}:*"))
        if keys:
            connection.delete(*keys)


def test_restore_acquires_global_maintenance_before_project_scope_for_incoming_evidence(
    archive_rq_environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from wepppy.rq import project_rq_archive as archive_module

    project, tmp_path, _published, _prep = archive_rq_environment
    run = tmp_path / "demo"
    archives = run / "archives"
    archives.mkdir(parents=True)
    archive = archives / "incoming-sensitive.zip"
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("roads/vector_upload_attempts/attempt/normalization.json", "{}")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", "restore-lock-order")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", str(tmp_path))
    monkeypatch.setattr(project, "lock_statuses", lambda _runid: {"ron.nodb": True})
    events: list[str] = []

    class Lease:
        # This ordering fixture has no descendant reservations; the real
        # reservation discovery is covered by test_vector_archive_recovery.py.
        connection = SimpleNamespace(scan_iter=lambda **_: ())

        def __init__(self, name: str) -> None:
            self.name = name

        def assert_owned(self) -> None:
            events.append(f"assert:{self.name}")

        def release(self) -> None:
            events.append(f"release:{self.name}")

    monkeypatch.setattr(
        archive_module,
        "acquire_retention_maintenance_lease",
        lambda: events.append("acquire:maintenance") or Lease("maintenance"),
    )
    monkeypatch.setattr(
        archive_module,
        "RedisScopeLeaseFactory",
        lambda: lambda scope: events.append(f"acquire:{scope}") or Lease(scope),
    )

    with pytest.raises(RuntimeError, match="Cannot restore while NoDb files are locked"):
        project.restore_archive_rq("demo", archive.name)

    assert events.index("acquire:maintenance") < events.index("acquire:run:demo")
    assert events[-2:] == ["release:run:demo", "release:maintenance"]


def test_restore_stages_private_ancestry_before_payload_and_restores_zero_mode(
        archive_rq_environment, monkeypatch):
    import builtins
    import stat
    from wepppy.rq import project_rq_archive as archive_module
    project, tmp_path, _, _ = archive_rq_environment
    run = tmp_path / 'demo'
    archives = run / 'archives'
    archives.mkdir(parents=True)
    root_mode = stat.S_IMODE(run.stat().st_mode)
    archive = archives / 'unordered.zip'
    with zipfile.ZipFile(archive, 'w') as zipped:
        zipped.writestr('private/readonly/payload.txt', b'contents')
        zipped.writestr(_directory_member('private/readonly', 0o000), b'')
        zipped.writestr(_directory_member('private', 0o700), b'')
        zipped.writestr(_directory_member('.', 0o777), b'')
    observed = []
    def checked_open(path, mode='r', *args, **kwargs):
        if mode == 'wb' and Path(path).name == 'payload.txt':
            observed.append(True)
            assert stat.S_IMODE((run / 'private').stat().st_mode) == 0o700
            assert stat.S_IMODE((run / 'private/readonly').stat().st_mode) == 0o700
        return builtins.open(path, mode, *args, **kwargs)
    monkeypatch.setattr(archive_module, 'open', checked_open, raising=False)
    project.restore_archive_rq('demo', archive.name)
    assert observed == [True]
    assert stat.S_IMODE((run / 'private/readonly').stat().st_mode) == 0
    assert stat.S_IMODE(run.stat().st_mode) == root_mode
    (run / 'private/readonly').chmod(0o700)
    assert (run / 'private/readonly/payload.txt').read_bytes() == b'contents'


def test_conflicting_directory_modes_reject_before_cleanup(archive_rq_environment):
    project, tmp_path, _, _ = archive_rq_environment
    run = tmp_path / 'demo'
    archives = run / 'archives'
    archives.mkdir(parents=True)
    marker = run / 'keep.txt'
    marker.write_text('existing project')
    archive = archives / 'conflict.zip'
    with zipfile.ZipFile(archive, 'w') as zipped:
        zipped.writestr(_directory_member('private', 0o700), b'')
        with pytest.warns(UserWarning, match='Duplicate name'):
            zipped.writestr(_directory_member('private', 0o755), b'')
    with pytest.raises(ValueError, match='Conflicting archive directory modes'):
        project.restore_archive_rq('demo', archive.name)
    assert marker.read_text() == 'existing project'


@pytest.mark.parametrize('state', ['working', 'failed', 'complete'])
def test_prism_source_attempts_survive_archive_restore(archive_rq_environment, state):
    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'demo'
    attempt = root / 'climate/prism800m-build-example'
    (attempt / 'source/provider').mkdir(parents=True)
    expected = {
        'climate/prism800m-build-example/build-status.json': json.dumps({'state': state}).encode(),
        'climate/prism800m-build-example/source/provider/bulk.csv.gz': b'provider source bytes',
        'climate/prism800m-build-example/provenance.json': b'{"source_directory":"climate/prism800m-build-example/source/provider"}',
    }
    for relative, content in expected.items():
        (root / relative).write_bytes(content)
    project.archive_rq('demo', comment='PRISM ' + state)
    archive = next((root / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as z:
        for relative, content in expected.items(): assert z.read(relative) == content
    (attempt / 'source/provider/bulk.csv.gz').unlink()
    project.restore_archive_rq('demo', archive.name)
    for relative, content in expected.items(): assert (root / relative).read_bytes() == content


def test_restore_retires_catalog_receipts_and_rotates_incarnation(archive_rq_environment, monkeypatch):
    from wepppy.query_engine.catalog_refresh import resolve_scope

    project, tmp_path, _, _ = archive_rq_environment
    monkeypatch.setenv("QUERY_CATALOG_ROOTS_JSON", json.dumps([{
        "path": str(tmp_path), "namespace": "archive-test", "layout": "flat",
        "coordination": str(tmp_path.parent / (tmp_path.name + "-coordination")),
    }]))
    root = tmp_path / "demo"
    root.mkdir()
    old_scope = resolve_scope(root, create=True)
    child = root / "_pups/omni/scenarios/burned"
    child.mkdir(parents=True)
    old_child_scope = resolve_scope(child, create=True)
    receipt = root / "_query_engine/refresh/requests/old-request.json"
    receipt.parent.mkdir(parents=True)
    receipt.write_text('{"state": "pending"}')
    project.archive_rq("demo")
    archive = next((root / "archives").glob("*.zip"))
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.read("_query_engine/refresh/requests/old-request.json") == receipt.read_bytes()
    project.restore_archive_rq("demo", archive.name)
    restored_scope = resolve_scope(root)
    assert restored_scope.incarnation != old_scope.incarnation
    assert resolve_scope(child).incarnation != old_child_scope.incarnation
    assert not receipt.exists()
    retained = list((root / "_query_engine/refresh/attempts").glob("retired-*/old-request.json"))
    assert len(retained) == 1
    assert retained[0].read_text() == '{"state": "pending"}'


@pytest.mark.parametrize('incoming_mode', [True, False, None])
def test_developer_mode_restore_uses_incoming_state(archive_rq_environment, incoming_mode):
    from wepppy.nodb.core.ron import Ron
    project, tmp_path, _, _ = archive_rq_environment
    runid = 'dm-restore'
    wd = tmp_path / runid
    wd.mkdir()
    ron = Ron(str(wd), 'canada-wbt-mofe.cfg', initialize_components=False)
    if incoming_mode is not None:
        with ron.locked():
            ron._developer_mode = incoming_mode
    archived_ron = (wd / 'ron.nodb').read_bytes()
    project.archive_rq(runid)
    archive = next((wd / 'archives').glob('*.zip'))
    ron.enable_developer_mode()
    assert Ron.load_detached(str(wd)).developer_mode is True
    project.restore_archive_rq(runid, archive.name)
    assert (wd / 'ron.nodb').read_bytes() == archived_ron
    assert Ron.load_detached(str(wd)).developer_mode is (incoming_mode is True)


def test_archive_capture_serializes_activation_and_saved_overrides(archive_rq_environment, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from wepppy.nodb.core.ron import Ron
    from wepppy.nodb.core.wepp import Wepp
    project, tmp_path, _, _ = archive_rq_environment
    runid = 'dm-capture'
    wd = tmp_path / runid
    wd.mkdir()
    ron = Ron(str(wd), 'canada-wbt-mofe.cfg', initialize_components=False)
    monkeypatch.setattr(Wepp, 'clean', lambda self: None)
    wepp = Wepp(str(wd), 'canada-wbt-mofe.cfg')
    with wepp.locked():
        wepp._multi_ofe = True
        wepp._run_wepp_ui = True
    wepp.parse_inputs({'soil_anisotropy_upper': 10, 'soil_anisotropy_lower': 1})
    entered = Event()
    def activate_and_save():
        entered.set()
        ron.enable_developer_mode()
        wepp.parse_inputs({'soil_anisotropy_upper': 101, 'soil_anisotropy_lower': 11})
    original_write = zipfile.ZipFile.write
    futures = []
    with ThreadPoolExecutor(max_workers=1) as pool:
        def write_with_activation(archive, filename, arcname=None, *args, **kwargs):
            result = original_write(archive, filename, arcname, *args, **kwargs)
            if arcname == 'ron.nodb':
                futures.append(pool.submit(activate_and_save))
                assert entered.wait(2)
                assert not futures[0].done()
            return result
        monkeypatch.setattr(zipfile.ZipFile, 'write', write_with_activation)
        project.archive_rq(runid)
        assert len(futures) == 1
        futures[0].result(timeout=10)
    assert Ron.load_detached(str(wd)).developer_mode is True
    assert Wepp.load_detached(str(wd)).soil_anisotropy_upper == 101
    archive = next((wd / 'archives').glob('*.zip'))
    project.restore_archive_rq(runid, archive.name)
    assert Ron.load_detached(str(wd)).developer_mode is False
    assert Wepp.load_detached(str(wd)).soil_anisotropy_upper == 10


def test_pmet_identity_and_failed_attempt_survive_archive_restore(archive_rq_environment):
    from wepppy.wepp.management import read_management
    from wepppy.wepp.management.pmetpara import pmetpara_prep
    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'demo'
    runs = root / 'wepp/runs'
    runs.mkdir(parents=True)
    fixture = (Path(__file__).resolve().parents[1] / 'wepp/management/fixtures/ag_fields_rotation_synth/oats_spring_conventional.man')
    (runs / 'p1.man').write_text(str(read_management(str(fixture))))
    pmetpara_prep(str(runs), 0.5, 0.8)
    (runs / 'p1.man.mipa-test.tmp').write_text('failed preparation evidence')
    expected = {str(path.relative_to(root)): path.read_bytes() for path in runs.iterdir()}
    project.archive_rq('demo', comment='MIPA-01 identity')
    archive = next((root / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as z:
        for relative, content in expected.items():
            assert z.read(relative) == content
    (runs / 'p1.man').write_text('partial later attempt')
    project.restore_archive_rq('demo', archive.name)
    for relative, content in expected.items():
        assert (root / relative).read_bytes() == content
    pmetpara_prep(str(runs), 0.5, 0.8)
    assert (runs / 'p1.man').read_bytes() == expected['wepp/runs/p1.man']


def test_revegetation_retired_and_failed_inputs_survive_archive_restore(archive_rq_environment):
    from wepppy.nodb.mods.rap.revegetation_inputs import cover_output, publish_revegetation_input
    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'demo'
    runs = root / 'wepp/runs'
    runs.mkdir(parents=True)
    (runs / 'firedate.txt').write_text('6 1 24')
    publish_revegetation_input(str(runs), 'firedate.txt', '6 1 2024\n')
    with pytest.raises(RuntimeError):
        with cover_output(str(runs), 'p1.cov') as stream:
            stream.write('2024\npartial')
            raise RuntimeError('retained failed cover')
    expected = {str(path.relative_to(root)): path.read_bytes()
                for path in runs.rglob('*') if path.is_file()}
    project.archive_rq('demo', comment='MIPA-03 executable input history')
    archive = next((root / 'archives').glob('*.zip'))
    with zipfile.ZipFile(archive) as z:
        for relative, content in expected.items():
            assert z.read(relative) == content
    (runs / 'firedate.txt').write_text('later state')
    project.restore_archive_rq('demo', archive.name)
    for relative, content in expected.items():
        assert (root / relative).read_bytes() == content


def _declarative_archive_project(environment):
    from uuid import uuid4
    from wepppy.declarative import records, schema
    project, tmp_path, _, _ = environment
    submission = str(uuid4())
    runid, queue = schema.identities(submission)
    root = tmp_path / runid
    root.mkdir()
    (root / 'dem').mkdir()
    (root / 'dem/dem.tif').write_bytes(b'protected DEM')
    (root / 'READONLY').touch()
    admission = {'schema': schema.SCHEMA, 'runid': runid, 'queue': queue,
                 'definition': {'submission_id': submission}, 'owner_id': 1,
                 'attempt_id': str(uuid4()), 'finalizer_id': str(uuid4())}
    with records.guard(root):
        records.write(root, 'provenance/declarative.json', admission)
        records.write(root, 'provenance/build.json', {'processing': 'succeeded', 'protection': 'readonly'})
        records.write(root, 'provenance/protected.json', records.protected_manifest(root))
    project.archive_rq(runid)
    archive = next((root / 'archives').glob('*.zip'))
    return project, root, runid, archive


def test_declarative_archive_restore_preserves_records_and_raster(archive_rq_environment):
    from wepppy.declarative import records
    project, root, runid, archive = _declarative_archive_project(archive_rq_environment)
    before = {p.relative_to(root): p.read_bytes() for p in (root / 'provenance').rglob('*') if p.is_file()}
    (root / 'dem/dem.tif').write_bytes(b'damaged')
    project.restore_archive_rq(runid, archive.name)
    records.verify_protected(root)
    assert (root / 'READONLY').is_file()
    assert before == {p: (root / p).read_bytes() for p in before}


@pytest.mark.parametrize('extra', ['dem/dem.vrt', 'extra.nodb', './dem/dem.tif'])
def test_declarative_restore_rejects_extra_or_aliased_protected_paths(archive_rq_environment, extra):
    from wepppy.declarative.records import ProtectedProjectError
    project, root, runid, archive = _declarative_archive_project(archive_rq_environment)
    with zipfile.ZipFile(archive, 'a') as zf:
        zf.writestr(extra, b'changed consumer')
    before = (root / 'dem/dem.tif').read_bytes()
    with pytest.raises(ProtectedProjectError):
        project.restore_archive_rq(runid, archive.name)
    assert (root / 'dem/dem.tif').read_bytes() == before


def test_interrupted_declarative_restore_retains_fence(archive_rq_environment, monkeypatch):
    from wepppy.declarative import policy, records
    from wepppy.rq import project_rq_archive as helper
    project, root, runid, archive = _declarative_archive_project(archive_rq_environment)
    original = helper._remove_restore_directory
    def interrupted(path):
        original(path)
        if path.name == 'dem':
            raise OSError('injected interrupted extraction')
    monkeypatch.setattr(helper, '_remove_restore_directory', interrupted)
    with pytest.raises(OSError):
        project.restore_archive_rq(runid, archive.name)
    assert not (root / 'dem').exists()
    assert (root / 'READONLY').is_file()
    assert records.marker(root)['runid'] == runid
    with pytest.raises(records.ProtectedProjectError):
        policy.reject_mutation(root)


def test_ordinary_restore_rejects_aliased_declarative_marker(archive_rq_environment):
    from wepppy.declarative.records import ProtectedProjectError
    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / 'ordinary'
    (root / 'archives').mkdir(parents=True)
    (root / 'keep.txt').write_text('keep')
    archive = root / 'archives/incoming.zip'
    with zipfile.ZipFile(archive, 'w') as zf:
        zf.writestr('./provenance/declarative.json', '{}')
    with pytest.raises(ProtectedProjectError):
        project.restore_archive_rq('ordinary', archive.name)
    assert (root / 'keep.txt').read_text() == 'keep'


def test_armored_bare_selection_and_outputs_survive_archive_restore(archive_rq_environment):
    from wepppy.wepp.management import get_management_summary

    project, tmp_path, _, _ = archive_rq_environment
    root = tmp_path / "demo"
    management = get_management_summary(998, "disturbed").get_management()
    expected = {
        "landuse.nodb": b'{"_armored_bare_origins":{"101:0":{"selected":"31","effective":"998"}}}',
        "soils.nodb": b'{"_armored_bare_enabled":true,"_armored_bare_attempt":"failed"}',
        "soils.log": b"Armored Bare soil identity mismatch",
        "soils/80854.sol.provenance.json": b'{"mukey":80854,"cokey":28132098}',
        "wepp/runs/p1.man": str(management.build_multiple_year_man(2)).encode(),
        "wepp/runs/pmetpara.txt": b"ArmBare1,0.95,0.8,sand_loam-armored_bare\n",
    }
    for name, content in expected.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    project.archive_rq("demo", comment="Armored Bare recovery")
    archive = next((root / "archives").glob("*.zip"))
    with zipfile.ZipFile(archive) as stream:
        for name, content in expected.items():
            assert stream.read(name) == content
            (root / name).unlink()
    project.restore_archive_rq("demo", archive.name)
    assert {name: (root / name).read_bytes() for name in expected} == expected


def test_archive_round_trip_preserves_omni_shared_inputs(archive_rq_environment):
    project, root, _, _ = archive_rq_environment
    run = root / "demo"
    (run / "climate").mkdir(parents=True)
    (run / "climate/p1.cli").write_bytes(b"shared weather")
    (run / "wepp/runs").mkdir(parents=True)
    (run / "wepp/runs/p1.run").write_text("shared deck")
    (run / "watershed.nodb").write_text("shared watershed")
    aliases = {
        "_pups/omni/scenarios/undisturbed/climate": "climate",
        "_pups/omni/contrasts/1/watershed.nodb": "watershed.nodb",
        "_pups/omni/contrasts/1/wepp/runs/p1.run": "wepp/runs/p1.run",
    }
    for alias, target in aliases.items():
        path = run / alias
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(os.path.relpath(run / target, path.parent))
    project.archive_rq("demo")
    archive, = (run / "archives").glob("*.zip")
    with zipfile.ZipFile(archive) as zf:
        assert "_pups/omni/scenarios/undisturbed/climate/p1.cli" not in zf.namelist()
        for alias in aliases:
            assert stat.S_ISLNK(zf.getinfo(alias).external_attr >> 16)
            assert zf.read(alias) == os.fsencode(os.readlink(run / alias))
    (run / "climate/p1.cli").unlink()
    project.restore_archive_rq("demo", archive.name)
    for alias, target in aliases.items():
        assert (run / alias).is_symlink()
        assert (run / alias).samefile(run / target)
    assert (run / "climate/p1.cli").read_bytes() == b"shared weather"


def test_restore_local_omni_directory_over_live_link(archive_rq_environment):
    project, root, _, _ = archive_rq_environment
    run = root / "demo"
    alias = run / "_pups/omni/scenarios/treatment/climate"
    alias.mkdir(parents=True)
    (run / "climate").mkdir()
    (run / "climate/p1.cli").write_text("parent")
    (alias / "p1.cli").write_text("child")
    project.archive_rq("demo")
    archive, = (run / "archives").glob("*.zip")
    shutil.rmtree(alias)
    alias.symlink_to("../../../../climate")
    project.restore_archive_rq("demo", archive.name)
    assert not alias.is_symlink()
    assert (alias / "p1.cli").read_text() == "child"
    assert (run / "climate/p1.cli").read_text() == "parent"


@pytest.mark.parametrize("defect", ["wrong target", "missing target", "nested payload", "file target"])
def test_invalid_omni_link_inventory_preserves_live_project(archive_rq_environment, defect):
    project, root, _, _ = archive_rq_environment
    run = root / "demo"
    (run / "archives").mkdir(parents=True)
    (run / "keep.txt").write_text("original")
    archive = run / "archives/incoming.zip"
    alias = "_pups/omni/contrasts/1/climate"
    with zipfile.ZipFile(archive, "w") as zf:
        if defect != "missing target":
            zf.writestr("climate" if defect == "file target" else "climate/", b"")
        member = zipfile.ZipInfo(alias)
        member.create_system = 3
        member.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(member, "../../../../soils" if defect == "wrong target" else "../../../../climate")
        if defect == "nested payload":
            zf.writestr(alias + "/p1.cli", b"extra")
    with pytest.raises(ValueError, match="Omni"):
        project.restore_archive_rq("demo", archive.name)
    assert (run / "keep.txt").read_text() == "original"


@pytest.mark.parametrize("replace_generation", [False, True])
def test_repacked_generation_must_match_archived_receipt(archive_rq_environment, replace_generation):
    from wepp_runner.wepp_rs_runner import file_identity

    from wepp_runner.forest_release import MODEL, RELEASE
    project, root, _, _ = archive_rq_environment
    run = root / "demo"
    source = run / "wepp/forest-generation.json"
    child = run / "_pups/omni/scenarios/burn/wepp/forest-generation.json"
    for path in (source, child):
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(dict(attempt="archived", release=RELEASE, model=MODEL)))
    receipt = child.with_name("forest-scenario.json")
    saved = {"source": file_identity(source), "baseline": file_identity(source), "child": file_identity(child)}
    receipt.write_text(json.dumps(saved))
    project.archive_rq("demo")
    archive, = (run / "archives").glob("*.zip")
    rebuilt = archive.with_name("repacked.zip")
    with zipfile.ZipFile(archive) as original, zipfile.ZipFile(rebuilt, "w") as output:
        for member in original.infolist():
            payload = original.read(member)
            if replace_generation and member.filename == "wepp/forest-generation.json":
                payload = b'{"attempt": "replaced"}'
            output.writestr(member, payload)
    project.restore_archive_rq("demo", rebuilt.name)
    current = {"source": file_identity(source), "baseline": file_identity(source), "child": file_identity(child)}
    assert json.loads(receipt.read_text()) == (saved if replace_generation else current)
    assert json.loads(child.read_bytes())["model"] == MODEL
    assert json.loads(source.read_bytes()).get("model") == (None if replace_generation else MODEL)


@pytest.mark.parametrize("historical", [False, True])
def test_restored_forest_tracing_preserves_generation_and_contrast_citations(archive_rq_environment, historical):
    from wepp_runner.forest_release import MODEL, MODEL_132, digest, recorded_model
    from wepp_runner.wepp_rs_runner import ANNUAL, DAILY, file_identity
    from wepppy.nodb.mods.omni.omni_forest import contrast_completed

    model = MODEL_132 if historical else MODEL
    project, root, _, _ = archive_rq_environment
    run = root / "demo"
    generation = run / "wepp/forest-generation.json"
    contrast = run / "_pups/omni/contrasts/1/wepp/forest-contrast.json"
    for path in (generation, contrast):
        tables = path.parent / "output/interchange"
        tables.mkdir(parents=True)
        loss = tables / "loss_pw0.out.parquet"
        routed = {}
        for table in (loss, tables / DAILY, tables / ANNUAL):
            table.write_bytes(table.name.encode())
            routed[table.name] = digest(table)
        saved = dict(model=model, trace_threshold_kg=0, routed=routed, routed_identities={})
        if path == generation:
            saved.update(release=model["source_tag"], attempt="a", publication="p", completed="done")
        else:
            binding = dict(release=model["source_tag"], name="name", index=1,
                           sources={"base": file_identity(generation)})
            saved.update(forest=binding, loss=file_identity(loss))
            state = dict(wd=str(run), _contrast_dependency_tree={"name": saved})
            (run / "omni.nodb").write_text(json.dumps({"py/state": state}))
        path.write_text(json.dumps(saved))
    project.archive_rq("demo")
    archive, = (run / "archives").glob("*.zip")
    project.restore_archive_rq("demo", archive.name)
    assert contrast_completed(contrast.parent.parent)
    for path in (generation, contrast):
        tables = path.parent / "output/interchange"
        assert recorded_model(tables) == model
        (tables / ANNUAL).write_bytes(b"replaced")
        assert recorded_model(tables) is None
    assert not contrast_completed(contrast.parent.parent)
