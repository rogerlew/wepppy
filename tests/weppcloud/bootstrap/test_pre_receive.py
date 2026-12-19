from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from wepppy.weppcloud.bootstrap import pre_receive

pytestmark = pytest.mark.integration


MULTI_OFE_SLP = """97.5
2
180 10
1 50
0.0 0.1
1 50
0.0 0.1
"""


def _run_git(cwd: Path, args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"git {' '.join(args)} failed: {result.stdout.strip()} {result.stderr.strip()}".strip()
    )
    return result.stdout.strip()


def _init_repo(tmp_path: Path) -> Path:
    _run_git(tmp_path, ["init", "-b", "main"])
    _run_git(tmp_path, ["config", "user.name", "Test User"])
    _run_git(tmp_path, ["config", "user.email", "test@example.com"])
    _run_git(tmp_path, ["commit", "--allow-empty", "-m", "baseline"])
    return tmp_path


def _commit_all(cwd: Path, message: str) -> str:
    _run_git(cwd, ["add", "--", "."])
    _run_git(cwd, ["commit", "-m", message])
    return _run_git(cwd, ["rev-parse", "HEAD"])


def _run_pre_receive(
    monkeypatch: pytest.MonkeyPatch,
    repo: Path,
    old_sha: str,
    new_sha: str,
    user: str = "alice@example.com",
    ref: str = "refs/heads/main",
) -> int:
    monkeypatch.chdir(repo)
    monkeypatch.setenv("HTTP_X_AUTH_USER", user)
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(f"{old_sha} {new_sha} {ref}\n"),
        raising=False,
    )
    return pre_receive.main()


def test_pre_receive_rejects_run_file_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    run_path = repo / "wepp" / "runs" / "inputs.run"
    run_path.parent.mkdir(parents=True, exist_ok=True)
    run_path.write_text("baseline")
    baseline_sha = _commit_all(repo, "add run file")

    _run_git(repo, ["checkout", "-b", "push"])
    run_path.write_text("modified")
    new_sha = _commit_all(repo, "modify run file")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"\.run files are read-only"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_logs_push_for_multi_ofe_slp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    baseline_sha = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    slp_path = repo / "wepp" / "runs" / "multi.slp"
    slp_path.parent.mkdir(parents=True, exist_ok=True)
    slp_path.write_text(MULTI_OFE_SLP)
    new_sha = _commit_all(repo, "add multi ofe slp")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    result = _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)
    assert result == 0

    log_path = repo / ".git" / "bootstrap" / "push-log.ndjson"
    assert log_path.exists()
    entries = [
        json.loads(line)
        for line in log_path.read_text().splitlines()
        if line.strip()
    ]
    assert any(entry["sha"] == new_sha and entry["user"] == "alice@example.com" for entry in entries)


def test_pre_receive_rejects_oversize_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    baseline_sha = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    data_path = repo / "wepp" / "runs" / "big.txt"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text("x" * 32)
    new_sha = _commit_all(repo, "add large file")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    monkeypatch.setattr(pre_receive, "MAX_FILE_BYTES", 10)
    with pytest.raises(RuntimeError, match=r"exceeds"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_rejects_binary_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    baseline_sha = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    data_path = repo / "wepp" / "runs" / "binary.txt"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_bytes(b"abc\x00def")
    new_sha = _commit_all(repo, "add binary file")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"binary"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_rejects_disallowed_path_in_non_tip_new_ref_commit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _init_repo(tmp_path)

    _run_git(repo, ["checkout", "-b", "push"])
    bad_path = repo / "outside-allowed-path.txt"
    bad_path.write_text("nope")
    _commit_all(repo, "add disallowed path")
    _run_git(repo, ["commit", "--allow-empty", "-m", "tip commit"])
    tip_sha = _run_git(repo, ["rev-parse", "HEAD"])
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"outside allowed directories"):
        _run_pre_receive(
            monkeypatch,
            repo,
            pre_receive.ZERO_SHA,
            tip_sha,
            ref="refs/heads/incoming",
        )


def test_pre_receive_new_ref_logs_only_introduced_commits(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _init_repo(tmp_path)
    _run_git(repo, ["commit", "--allow-empty", "-m", "baseline-2"])
    main_head = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    slp_path = repo / "wepp" / "runs" / "multi.slp"
    slp_path.parent.mkdir(parents=True, exist_ok=True)
    slp_path.write_text(MULTI_OFE_SLP)
    new_sha = _commit_all(repo, "add multi ofe slp")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    result = _run_pre_receive(
        monkeypatch,
        repo,
        pre_receive.ZERO_SHA,
        new_sha,
        ref="refs/heads/incoming",
    )
    assert result == 0

    log_path = repo / ".git" / "bootstrap" / "push-log.ndjson"
    entries = [
        json.loads(line)
        for line in log_path.read_text().splitlines()
        if line.strip()
    ]
    shas = {entry["sha"] for entry in entries}
    assert new_sha in shas
    assert main_head not in shas


def test_pre_receive_rejects_symlink_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    baseline_sha = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    runs_dir = repo / "wepp" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    (runs_dir / "plain.sol").write_text("plain text")
    (runs_dir / "linked.sol").symlink_to("plain.sol")
    new_sha = _commit_all(repo, "add symlink")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"Symlinks are not allowed"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_rejects_submodule_entries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    baseline_sha = _run_git(repo, ["rev-parse", "HEAD"])

    _run_git(repo, ["checkout", "-b", "push"])
    head_sha = _run_git(repo, ["rev-parse", "HEAD"])
    _run_git(
        repo,
        ["update-index", "--add", "--cacheinfo", f"160000,{head_sha},wepp/runs/submodule-entry"],
    )
    _run_git(repo, ["commit", "-m", "add gitlink"])
    new_sha = _run_git(repo, ["rev-parse", "HEAD"])
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"Submodules are not allowed"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_rejects_rename_operations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    runs_dir = repo / "wepp" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    original_path = runs_dir / "source.sol"
    original_path.write_text("source")
    baseline_sha = _commit_all(repo, "add source")

    _run_git(repo, ["checkout", "-b", "push"])
    _run_git(repo, ["mv", "wepp/runs/source.sol", "wepp/runs/renamed.sol"])
    new_sha = _commit_all(repo, "rename source")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"Rename/copy not allowed"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


def test_pre_receive_rejects_deleting_allowed_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path)
    runs_dir = repo / "wepp" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    target_path = runs_dir / "delete-me.sol"
    target_path.write_text("delete me")
    baseline_sha = _commit_all(repo, "add input")

    _run_git(repo, ["checkout", "-b", "push"])
    _run_git(repo, ["rm", "wepp/runs/delete-me.sol"])
    new_sha = _commit_all(repo, "remove input")
    _run_git(repo, ["checkout", "main"])
    _run_git(repo, ["branch", "-D", "push"])

    with pytest.raises(RuntimeError, match=r"Deleting inputs is not allowed"):
        _run_pre_receive(monkeypatch, repo, baseline_sha, new_sha)


@pytest.mark.parametrize("suffix", [".pkl", ".pickle", ".PkL", ".PiCkLe"])
@pytest.mark.parametrize("prefix", ["wepp/runs", "swat/TxtInOut"])
def test_pickle_push_rejected_without_ref_or_log(tmp_path, suffix, prefix, monkeypatch):
    import shlex

    source = tmp_path / "source"
    source.mkdir()
    _init_repo(source)
    remote = tmp_path / "remote.git"
    _run_git(tmp_path, ["init", "--bare", "-b", "main", str(remote)])
    _run_git(source, ["remote", "add", "origin", str(remote)])
    _run_git(source, ["push", "origin", "main"])
    baseline = _run_git(remote, ["rev-parse", "main"])
    hook = remote / "hooks" / "pre-receive"
    hook.write_text(
        "#!/bin/sh\nexec " + shlex.quote(sys.executable)
        + " -m wepppy.weppcloud.bootstrap.pre_receive\n"
    )
    hook.chmod(0o755)
    monkeypatch.setenv("PYTHONPATH", str(Path(pre_receive.__file__).resolve().parents[3]))
    monkeypatch.setenv("HTTP_X_AUTH_USER", "pickle-test")
    artifact = source / prefix / "nested" / f"legacy{suffix}"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"N.")  # Inert NUL-free protocol-shaped bytes, never loaded.
    _commit_all(source, "add forbidden artifact")
    result = subprocess.run(
        ["git", "push", "origin", "main"], cwd=source,
        text=True, capture_output=True, check=False,
    )
    assert result.returncode != 0
    assert "Pickle files are not allowed" in result.stderr
    assert _run_git(remote, ["rev-parse", "main"]) == baseline
    assert not (remote / "bootstrap" / "push-log.ndjson").exists()


@pytest.mark.parametrize("suffix", [".pkl", ".PiCkLe", ".txt", ".run.toml"])
@pytest.mark.parametrize("mode", ["main-first", "legacy-first", "fast-forward"])
def test_merge_from_existing_remote_branch_admission(tmp_path, suffix, mode, monkeypatch):
    import shlex

    source = tmp_path / "source"
    source.mkdir()
    _init_repo(source)
    inherited = source / "wepp" / "runs" / "inherited.pkl"
    inherited.parent.mkdir(parents=True)
    inherited.write_bytes(b"unchanged legacy bytes")
    _commit_all(source, "baseline legacy artifact")
    remote = tmp_path / "remote.git"
    _run_git(tmp_path, ["init", "--bare", "-b", "main", str(remote)])
    _run_git(source, ["remote", "add", "origin", str(remote)])
    _run_git(source, ["push", "origin", "main"])
    baseline = _run_git(remote, ["rev-parse", "main"])
    # Model an already reachable legacy branch from before suffix restriction.
    _run_git(source, ["checkout", "-b", "legacy"])
    artifact = source / "wepp" / "runs" / f"legacy{suffix}"
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_bytes(b"N.")
    _commit_all(source, "legacy artifact")
    _run_git(source, ["push", "origin", "legacy"])
    _run_git(source, ["checkout", "main"])
    if mode == "fast-forward":
        _run_git(source, ["merge", "--ff-only", "legacy"])
    else:
        _run_git(source, ["commit", "--allow-empty", "-m", "diverge main"])
        if mode == "legacy-first":
            _run_git(source, ["checkout", "legacy"])
            _run_git(source, ["merge", "--no-ff", "main", "-m", "merge main"])
        else:
            _run_git(source, ["merge", "--no-ff", "legacy", "-m", "merge legacy inputs"])
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable)
                    + " -m wepppy.weppcloud.bootstrap.pre_receive\n")
    hook.chmod(0o755)
    monkeypatch.setenv("PYTHONPATH", str(Path(pre_receive.__file__).resolve().parents[3]))
    monkeypatch.setenv("HTTP_X_AUTH_USER", "pickle-test")
    result = subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=source,
                            text=True, capture_output=True, check=False)
    if suffix == ".txt":
        assert result.returncode == 0, result.stderr
        assert _run_git(remote, ["rev-parse", "main"]) == _run_git(source, ["rev-parse", "HEAD"])
        return
    assert result.returncode != 0
    expected = ".run files are read-only" if suffix == ".run.toml" else "Pickle files are not allowed"
    assert expected in result.stderr
    assert _run_git(remote, ["rev-parse", "main"]) == baseline
    assert not (remote / "bootstrap" / "push-log.ndjson").exists()


def _tracer_repo(tmp_path):
    from types import SimpleNamespace
    from wepp_runner.forest_release import RELEASE
    from wepppy.nodb.core import pollutant_deck

    repo = _init_repo(tmp_path)
    runs = repo / "wepp/runs"
    runs.mkdir(parents=True)
    (repo / ".gitignore").write_text("wepp/pollutant-preparation.json\n")
    row = dict(id="TP", name="Total P", surface_mg_l=0.003, lateral_mg_l=0.004,
               baseflow_mg_l=0.005, sediment_mg_kg=1000)
    wepp = SimpleNamespace(wepp_bin=RELEASE, wd=str(repo), runs_dir=str(runs),
                           run_wepp_ui=True, bootstrap_enabled=True,
                           pollutants={"enabled": True, "constituents": [row]})
    assert pollutant_deck.prepare(wepp, [1, 2], hourly=True)
    for i in (1, 2):
        (runs / f"p{i}.run.toml").write_text(f'[inputs]\npollutants = "p{i}.pollutants.toml"\n')
    _commit_all(repo, "Generated")
    return wepp, runs / "p2.pollutants.toml"


def test_spatial_replacement_rechecks_main_dirty_paths_and_target(tmp_path):
    from wepppy.nodb.core import pollutant_bootstrap as guard

    wepp, path = _tracer_repo(tmp_path)
    base = _run_git(tmp_path, ["rev-parse", "HEAD"])
    assert guard.guard(wepp, {}) is None
    path.write_text(path.read_text().replace("0.003", "0.006"))
    with pytest.raises(ValueError, match="uncommitted"):
        guard.guard(wepp, {})
    _run_git(tmp_path, ["add", "."])
    with pytest.raises(ValueError, match="uncommitted"):
        guard.verify(wepp, None)
    _commit_all(tmp_path, "Spatial")
    with pytest.raises(guard.ReplacementRequired) as err:
        guard.guard(wepp, {})
    fingerprint = err.value.fingerprint
    payload = dict(pollutants=dict(wepp.pollutants, replace_spatial=fingerprint))
    assert guard.guard(wepp, payload) == fingerprint
    guard.verify(wepp, fingerprint)
    payload["pollutants"]["enabled"] = False
    with pytest.raises(ValueError, match="changed"):
        guard.guard(wepp, payload)
    with pytest.raises(guard.ReplacementRequired) as legacy:
        guard.guard(wepp, {"wepp_bin": "legacy"})
    token = legacy.value.fingerprint
    assert guard.guard(wepp, {"wepp_bin": "legacy", "replace_pollutant_spatial": token}) == token
    _run_git(tmp_path, ["checkout", "--detach", base])
    with pytest.raises(ValueError, match="changed"):
        guard.verify(wepp, fingerprint)
    with pytest.raises(guard.ReplacementRequired):
        guard.guard(wepp, {})  # The selected commit is clean but main still has spatial edits.
    assert _run_git(tmp_path, ["rev-parse", "HEAD"]) == base
    path.write_text(path.read_text().replace("0.003", "0.007"))
    _commit_all(tmp_path, "Detached edits")
    _run_git(tmp_path, ["branch", "-f", "main", base])
    with pytest.raises(guard.ReplacementRequired):
        guard.guard(wepp, {})  # The detached commit differs although main matches.


def test_spatial_push_changes_only_coefficients(tmp_path, monkeypatch):
    import shlex

    source = tmp_path / "source"
    source.mkdir()
    _, path = _tracer_repo(source)
    remote = tmp_path / "remote.git"
    _run_git(source, ["clone", "--bare", str(source), str(remote)])
    hook = remote / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable)
                    + " -m wepppy.weppcloud.bootstrap.pre_receive\n")
    hook.chmod(0o755)
    monkeypatch.setenv("PYTHONPATH", str(Path(pre_receive.__file__).resolve().parents[3]))
    monkeypatch.setenv("HTTP_X_AUTH_USER", "pollutant-test")
    path.write_text(path.read_text().replace("0.003", "0.006"))
    accepted = _commit_all(source, "Coefficient")
    _run_git(source, ["push", str(remote), "main"])
    log = remote / "bootstrap/push-log.ndjson"
    saved = log.read_bytes()
    for old, new, message in (("Total P", "Other P", "Only concentrations"),
                              ("0.006", "-1.0", "Invalid pollutant"),
                              ("TP", "NEW_ID", "Only concentrations")):
        path.write_text(path.read_text().replace(old, new))
        _commit_all(source, "Invalid edit")
        result = subprocess.run(["git", "push", str(remote), "main"], cwd=source,
                                text=True, capture_output=True, check=False)
        assert result.returncode != 0 and message in result.stderr, result.stderr
        assert _run_git(remote, ["rev-parse", "main"]) == accepted
        assert log.read_bytes() == saved
        _run_git(source, ["reset", "--hard", accepted])


def test_watershed_checkout_and_commit_guard_share_git_lock(tmp_path, monkeypatch):
    import redis
    from types import SimpleNamespace
    from wepppy.nodb.core import pollutant_bootstrap as guard
    from wepppy.rq import wepp_rq_stage_finalize as finalize
    from wepppy.weppcloud.bootstrap import git_lock

    wepp, path = _tracer_repo(tmp_path)
    job = SimpleNamespace(id="job", meta={})
    released = []
    held = []

    class LockStore:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            assert not held

        def set(self, key, value, **kwargs):
            held.append(json.loads(value)["operation"])
            return True

        def eval(self, script, count, key, token):
            released.append(held.pop())
            return 1

    monkeypatch.setattr(redis, "Redis", lambda **kw: LockStore())
    monkeypatch.setattr(finalize, "get_current_job", lambda: job)
    monkeypatch.setattr(finalize, "acquire_bootstrap_git_lock", git_lock.acquire_bootstrap_git_lock)
    monkeypatch.setattr(finalize, "release_bootstrap_git_lock", git_lock.release_bootstrap_git_lock)
    wepp.ensure_bootstrap_main = lambda: _run_git(tmp_path, ["checkout", "main"])
    wepp.bootstrap_commit_inputs = lambda stage: pytest.fail("must not commit an unexpected edit")
    base = _run_git(tmp_path, ["rev-parse", "HEAD"])
    path.write_text(path.read_text().replace("0.003", "0.009"))
    spatial = _commit_all(tmp_path, "Spatial")
    _run_git(tmp_path, ["checkout", "--detach", base])
    with pytest.raises(ValueError, match="differ from main"):
        guard.admit(wepp, {}, {}, watershed_only=True)
    assert _run_git(tmp_path, ["rev-parse", "HEAD"]) == base

    _run_git(tmp_path, ["checkout", "--detach", spatial])
    guard.admit(wepp, {}, job.meta, watershed_only=True)
    outside = path.parent / "p999.pollutants.toml"
    outside.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="uncommitted"):
        guard.checkout_main(wepp, job, "run", watershed_only=True)
    assert _run_git(tmp_path, ["branch", "--show-current"]) == ""
    outside.unlink()
    _run_git(tmp_path, ["commit", "--allow-empty", "-m", "Unrelated change"])
    with pytest.raises(ValueError, match="changed since submission"):
        guard.checkout_main(wepp, job, "run", watershed_only=True)
    assert _run_git(tmp_path, ["branch", "--show-current"]) == ""
    guard.admit(wepp, {}, job.meta, watershed_only=True)
    guard.checkout_main(wepp, job, "run", watershed_only=True)
    assert _run_git(tmp_path, ["branch", "--show-current"]) == "main"
    outside.write_bytes(path.read_bytes())
    with pytest.raises(ValueError, match="Watershed-only"):
        finalize._bootstrap_autocommit_with_lock("run", wepp, "watershed", actor="test")
    assert released == ["checkout", "checkout", "checkout", "auto_commit"]
    assert _run_git(tmp_path, ["rev-parse", "HEAD"]) == spatial
    assert outside.exists()


def test_auto_commit_only_generated_inputs(tmp_path):
    from types import SimpleNamespace
    from wepppy.nodb.core import forest, pollutant_deck, pollutant_bootstrap as guard

    wepp, path = _tracer_repo(tmp_path)
    translator = SimpleNamespace(top=lambda wepp: wepp, iter_wepp_sub_ids=lambda: (1, 2))
    wepp.watershed_instance = SimpleNamespace(translator_factory=lambda: translator)
    wepp.pollutants["constituents"][0]["surface_mg_l"] = 0.006
    ids = forest.hill_ids(wepp)
    meta = dict(forest=dict(panel=forest._panel_binding(wepp),
                            mapping=forest._fingerprint([ids, forest._mapping(wepp, ids)])))
    guard.admit(wepp, {}, meta, watershed_only=False)
    pollutant_deck.prepare(wepp, ids, hourly=True)
    guard.check_autocommit(wepp, meta)
    generated = path.read_bytes()
    path.write_bytes(generated.replace(b"0.006", b"0.009"))
    with pytest.raises(ValueError, match="inputs changed"):
        guard.check_autocommit(wepp, meta)
    path.write_bytes(generated)
    outside = path.parent / "p999.pollutants.toml"
    outside.write_bytes(generated)
    with pytest.raises(ValueError, match="Unexpected"):
        guard.check_autocommit(wepp, meta)
    _run_git(tmp_path, ["add", str(outside)])
    with pytest.raises(ValueError, match="Unexpected"):
        guard.check_autocommit(wepp, meta)
    _run_git(tmp_path, ["rm", "--cached", str(outside)])
    outside.unlink()
    _run_git(tmp_path, ["commit", "--allow-empty", "-m", "New version"])
    with pytest.raises(ValueError, match="checkout changed"):
        guard.check_autocommit(wepp, meta)
