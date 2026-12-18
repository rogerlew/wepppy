"""Build or verify the complete Peridot release consumed by WEPPpy."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "wepppy/topo/peridot"
REPOSITORY = "https://github.com/wepp-in-the-woods/peridot"
BINARIES = (
    "abstract_watershed",
    "wbt_abstract_watershed",
    "sub_fields_abstraction",
    "subfield_channel_connectivity",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output(*args, cwd=None) -> str:
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def source_id(source: Path) -> tuple[str, str]:
    if output("git", "status", "--porcelain", "--untracked-files=all", cwd=source):
        raise ValueError(f"Commit Peridot changes first in {source}")
    return output("git", "rev-parse", "HEAD", cwd=source), digest(source / "Cargo.lock")


def check(root: Path, expected: str | None = None, lock: str | None = None) -> str:
    manifest = json.loads((root / "release.json").read_text())
    commit = manifest["source_commit"]
    if manifest["source_repository"] != REPOSITORY or not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Invalid Peridot source identity")
    if expected is not None and commit != expected:
        raise ValueError(f"Peridot revision mismatch. Installed {commit}, expected {expected}")
    if not re.fullmatch("[0-9a-f]{64}", manifest["cargo_lock_sha256"]):
        raise ValueError("Invalid Peridot Cargo.lock digest")
    if lock is not None and manifest["cargo_lock_sha256"] != lock:
        raise ValueError("Peridot Cargo.lock mismatch")
    if set(manifest["binaries"]) != set(BINARIES):
        raise ValueError("Expected the complete Peridot executable set")
    for name in BINARIES:
        path = root / "bin" / name
        if path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError(f"Missing or invalid executable {path}")
        if digest(path) != manifest["binaries"][name]["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {name}")
    return commit


def install(source: Path) -> str:
    commit, lock = source_id(source)
    with tempfile.TemporaryDirectory() as target, tempfile.TemporaryDirectory(dir=ROOT) as staging:
        # Peridot stamps versions at build time. Never reuse an older Cargo target.
        args = ["cargo", "build", "--locked", "--release", "--target-dir", target]
        for name in BINARIES:
            args.extend(["--bin", name])
        subprocess.run(args, cwd=source, check=True)
        if source_id(source) != (commit, lock):
            raise ValueError("Peridot source changed during build")
        stage = Path(staging)
        (stage / "bin").mkdir()
        records = {}
        for name in BINARIES:
            path = stage / "bin" / name
            shutil.copyfile(Path(target) / "release" / name, path)
            path.chmod(0o755)
            records[name] = {"sha256": digest(path), "version": output(path, "--version")}
        manifest = {
            "source_repository": REPOSITORY,
            "source_commit": commit,
            "cargo_lock_sha256": lock,
            "rustc": output("rustc", "--version", cwd=source),
            "binaries": records,
        }
        (stage / "release.json").write_text(json.dumps(manifest, indent=2) + "\n")
        check(stage, commit, lock)
        # Publish the manifest last so an interrupted replacement fails verification.
        for name in BINARIES:
            (stage / "bin" / name).replace(ROOT / "bin" / name)
        (stage / "release.json").replace(ROOT / "release.json")
        return check(ROOT, commit, lock)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("install").add_argument("source", type=Path)
    verify = commands.add_parser("check").add_mutually_exclusive_group()
    verify.add_argument("--source", type=Path, help="Compare with a clean local Peridot build source")
    verify.add_argument("--upstream", action="store_true", help="Require the current public main SHA")
    args = parser.parse_args()
    if args.command == "install":
        commit = install(args.source)
    elif args.upstream:
        remote = output("git", "ls-remote", "--exit-code", REPOSITORY, "refs/heads/main")
        commit = check(ROOT, remote.split()[0])
    elif args.source:
        commit = check(ROOT, *source_id(args.source))
    else:
        commit = check(ROOT)
    print(f"Verified {len(BINARIES)} Peridot binaries at {commit}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Peridot release check failed. {exc}") from exc
