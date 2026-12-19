"""Protect Bootstrap spatial tracer values before checkout or preparation."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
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


def _snapshot(wepp, payload: dict) -> str | None:
    """Compare committed blobs on both affected refs with the generated input."""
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

    revisions = _git(root, "rev-parse", "HEAD", "refs/heads/main").decode("ascii").splitlines()
    if _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all",
            "--ignored", "--", "wepp/runs/p*.pollutants.toml"):
        raise ValueError("Commit or restore uncommitted Bootstrap pollutant inputs before preparation.")

    blobs = set()
    for revision in set(revisions):
        tree = _git(root, "ls-tree", "-z", revision, "--", "wepp/runs/")
        for entry in tree.split(b"\0"):
            if not entry.endswith(b".pollutants.toml"):
                continue
            mode, kind, oid = entry.split(b"\t", 1)[0].split()
            if mode != b"100644" or kind != b"blob":
                raise ValueError("Expected regular Bootstrap pollutant files")
            blobs.add(oid)
    if not blobs:
        return None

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


def guard(wepp, payload: dict) -> str | None:
    """Confirm exactly this revision and intended replacement at submission."""
    expected = _snapshot(wepp, payload)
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


def verify(wepp, fingerprint: str | None) -> None:
    """Recheck after dispatch, before switching to main or cleaning the runs directory."""
    if _snapshot(wepp, {}) != fingerprint:
        raise ValueError("Bootstrap pollutant inputs changed since submission. Review the inputs again.")
