"""Protect Bootstrap spatial tracer values before checkout or preparation."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess

from wepp_runner.pollutants import panel_text


class ReplacementRequired(ValueError):
    def __init__(self, fingerprint: str):
        self.fingerprint = fingerprint
        super().__init__(
            "Preparation will replace committed Bootstrap pollutant concentrations. "
            "Run without prep to use the committed values, or confirm replacement."
        )


def _git(root: Path, *args: str, data: bytes | None = None) -> bytes:
    # Git status must not refresh the index during read-only submission checks.
    result = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, input=data,
                            capture_output=True, check=False)
    if result.returncode:
        raise ValueError("Could not inspect Bootstrap pollutant inputs. Check the selected checkout and main.")
    return result.stdout


def _repository(wepp) -> Path | None:
    if not getattr(wepp, "bootstrap_enabled", False):
        return None
    from . import pollutant_deck

    root = Path(wepp.wd)
    repo = root / ".git"
    runs = root / "wepp/runs"
    manifest = pollutant_deck._manifest(runs)
    if runs.parent.is_symlink() or runs.is_symlink() or manifest.is_symlink() or repo.is_symlink():
        raise ValueError("Unsafe Bootstrap pollutant input location")
    if not repo.is_dir():
        if manifest.exists() or any(runs.glob("p*.pollutants.toml")):
            raise ValueError("Bootstrap repository is missing for the pollutant inputs")
        return None

    return root


def _changes(root: Path) -> list[bytes]:
    status = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                  "--ignored", "--no-renames", "--", "wepp/runs/*.pollutants.toml")
    return status.split(b"\0")[:-1]


def _tree(root: Path, revision: str) -> dict[bytes, bytes]:
    blobs = {}
    tree = _git(root, "ls-tree", "-rz", revision, "--", "wepp/runs/")
    for entry in tree.split(b"\0"):
        if not entry.endswith(b".pollutants.toml"):
            continue
        header, path = entry.split(b"\t", 1)
        mode, kind, oid = header.split()
        if mode != b"100644" or kind != b"blob":
            raise ValueError("Expected regular Bootstrap pollutant files")
        blobs[path] = oid
    return blobs


def _snapshot(wepp, payload: dict, *, watershed_only=False, meta=None) -> str | None:
    """Compare committed blobs on both affected refs with the generated input."""
    root = _repository(wepp)
    if root is None:
        return None
    from . import pollutant_deck

    revisions = _git(root, "rev-parse", "HEAD", "refs/heads/main").decode("ascii").splitlines()
    if _changes(root):
        raise ValueError("Commit or restore uncommitted Bootstrap pollutant inputs before preparation.")
    if meta is not None:
        meta["pollutant_checkout"] = dict(revisions=revisions, watershed_only=watershed_only)
    head, main = revisions
    if watershed_only:
        if head != main and _tree(root, head) != _tree(root, main):
            raise ValueError("Bootstrap pollutant inputs differ from main. Run without prep or regenerate hillslopes.")
        return None
    blobs = {oid for revision in set(revisions) for oid in _tree(root, revision).values()}
    if not blobs:
        return None

    manifest = pollutant_deck._manifest(root / "wepp/runs")
    # Full preparation writes one common native panel for every hill. Hash it
    # with Git's own object format, without opening each hill file or object.
    baseline = None
    if manifest.is_file():
        try:
            definition = json.loads(manifest.read_bytes())
            common = panel_text(pollutant_deck._native(definition["rows"]))
        except (TypeError, KeyError, ValueError, RecursionError) as exc:
            raise ValueError("Invalid Bootstrap pollutant preparation record") from exc
        baseline = _git(root, "hash-object", "--stdin", data=common.encode()).strip().decode("ascii")
        if blobs == {baseline.encode()}:
            return None
    target = pollutant_deck.effective(wepp, payload)
    binary = payload.get("wepp_bin", getattr(wepp, "wepp_bin", None))
    binding = [getattr(wepp, "runid", None), revisions, baseline, binary, target]
    return sha256(json.dumps(binding, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def guard(wepp, payload: dict, *, watershed_only=False, meta=None) -> str | None:
    """Confirm exactly this revision and intended replacement at submission."""
    expected = _snapshot(wepp, payload, watershed_only=watershed_only, meta=meta)
    panel = payload.get("pollutants", {})
    supplied = payload.get("replace_pollutant_spatial")
    if isinstance(panel, dict) and "replace_spatial" in panel:
        if "replace_pollutant_spatial" in payload:
            raise ValueError("Conflicting Bootstrap pollutant replacement confirmations")
        supplied = panel["replace_spatial"]
    if supplied is None and expected is not None:
        raise ReplacementRequired(expected)
    if expected != supplied:
        raise ValueError("Bootstrap pollutant replacement changed. Review the inputs again.")
    return expected


def verify(wepp, fingerprint: str | None, *, watershed_only=False, meta=None) -> None:
    """Recheck after dispatch, before switching to main or cleaning the runs directory."""
    current = {}
    token = _snapshot(wepp, {}, watershed_only=watershed_only, meta=current)
    if token != fingerprint or (meta is not None
                                and meta.get("pollutant_checkout") != current.get("pollutant_checkout")):
        raise ValueError("Bootstrap pollutant inputs changed since submission. Review the inputs again.")


def admit(wepp, payload: dict, meta: dict, *, watershed_only: bool) -> None:
    token = guard(wepp, payload, watershed_only=watershed_only, meta=meta)
    if token is not None:
        meta["pollutant_replacement"] = token


def checkout_main(wepp, job, runid: str, *, watershed_only=False) -> None:
    """Verify the admitted checkout and switch to main within the same Git lock."""
    meta = getattr(job, "meta", {})
    if _repository(wepp) is None:
        if "pollutant_checkout" in meta:
            raise ValueError("Bootstrap checkout disappeared after submission")
        wepp.ensure_bootstrap_main()
        return

    import redis
    from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
    from wepppy.weppcloud.bootstrap.git_lock import acquire_bootstrap_git_lock, release_bootstrap_git_lock

    with redis.Redis(**redis_connection_kwargs(RedisDB.LOCK)) as conn:
        lock = acquire_bootstrap_git_lock(conn, runid=runid, operation="checkout",
                                          actor=f"rq:{getattr(job, 'id', '')}:wepp")
        if lock is None:
            raise ValueError("Bootstrap checkout is busy. Retry after the Git operation finishes.")
        try:
            if "wepp_binary" not in meta and "pollutant_checkout" not in meta:
                # The internal project fork invokes run_wepp_rq directly.
                admit(wepp, {}, meta, watershed_only=watershed_only)
            else:
                verify(wepp, meta.get("pollutant_replacement"), watershed_only=watershed_only, meta=meta)
            wepp.ensure_bootstrap_main()
        finally:
            release_bootstrap_git_lock(conn, runid=runid, token=lock.token)


def check_autocommit(wepp, meta: dict) -> None:
    """Under the Git lock, permit only the hill inputs this job could generate."""
    root = _repository(wepp)
    if root is None:
        return
    checkout = meta.get("pollutant_checkout")
    if (not checkout or _git(root, "symbolic-ref", "HEAD").strip() != b"refs/heads/main"
            or _git(root, "rev-parse", "HEAD").decode("ascii").strip() != checkout["revisions"][1]):
        raise ValueError("Bootstrap checkout changed before auto-commit")
    changes = _changes(root)
    if not changes:
        return
    if checkout["watershed_only"]:
        raise ValueError("Watershed-only preparation cannot commit pollutant edits")

    from . import forest, pollutant_deck
    expected = set()
    common = b""
    if "forest" in meta:
        if meta["forest"].get("panel") != forest._panel_binding(wepp):
            raise ValueError("Pollutant configuration changed before auto-commit")
        panel = pollutant_deck.effective(wepp)
        if panel:
            ids = forest.hill_ids(wepp)
            if meta["forest"]["mapping"] != forest._fingerprint([ids, forest._mapping(wepp, ids)]):
                raise ValueError("Bootstrap pollutant hillslopes changed before auto-commit")
            common = panel_text(pollutant_deck._native(panel["rows"])).encode()
            expected = {f"wepp/runs/p{i}.pollutants.toml".encode() for i in ids}
    for change in changes:
        status, name = change[:2], change[3:]
        if status == b" D" and name not in expected:
            continue  # Cleaning an obsolete hill or disabling pollutants.
        if status not in (b" M", b"??") or name not in expected:
            raise ValueError("Unexpected Bootstrap pollutant change before auto-commit")
        path = root / name.decode("ascii")
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o111
                or info.st_size != len(common) or path.read_bytes() != common):
            raise ValueError("Generated Bootstrap pollutant inputs changed before auto-commit")
