"""Count nonblank noncomment physical source lines at pinned Git revisions.

Usage: python3 loc.py PARENT [repo ...]. PARENT contains named local clones.
Only tracked, regular, selected files are extracted. No project code is run.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

LANG = set("py pyx pyi rs go js ts tsx jsx css scss vue sh bash sql r c cpp h hpp "
           "f f90 f95 for f77 pl pm php java rb nix lua jl cu".split())
SKIP = set("vendor vendors vendored third_party third-party deps node_modules target dist utils_not_used __generated__ "
           "build build-debug out generated external references reference examples sample "
           "samples fixtures test_fixtures docs papers artifacts data refdata stubs "
           "diagnostics .venv venv .git .github".split())
CHECKS = set("test tests __tests__ testing security-tests tools scripts _scripts benches benchmark "
             "benchmarks testsuite research assurance".split())


def bucket(path):
    parts = set(path.lower().split("/"))
    name = path.lower().split("/")[-1]
    if (name.split(".")[-1] not in LANG or SKIP & parts
            or any(s in name for s in (".min.", ".bundle.", ".generated.", "_pb2.",
                                       "jquery", "bootstrap.", "leaflet", "plotly.", "d3.js",
                                       "d3fc.js", "qrcode.js", "codemirror", "deck.gl",
                                       "github-markdown", "highlight.min"))):
        return None
    if path.startswith("whitebox-tools-app/src/tools/"):
        return "source"
    if (parts & CHECKS or name.startswith(("test_", "test-"))
            or any(s in name for s in ("_test.", "_tests.", ".test.", ".spec."))):
        return "tests_tools"
    return "source"


def count(row):
    repo = Path(sys.argv[1]) / row["repository"]
    revision = row["revision"]
    tree = subprocess.check_output(["git", "ls-tree", "-rz", revision], cwd=repo)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            for line in tree.split(b"\0"):
                if not line.startswith(b"100"):
                    continue
                header, raw = line.split(b"\t", 1)
                path = raw.decode()
                kind = bucket(path)
                if kind is None:
                    continue
                proc.stdin.write(header.split()[2] + b"\n")
                proc.stdin.flush()
                length = int(proc.stdout.readline().split()[2])
                body = proc.stdout.read(length)
                if proc.stdout.read(1) != b"\n":
                    raise ValueError("missing git object terminator")
                if b"\0" in body or length > 2_000_000 or body.startswith(b"version https://git-lfs"):
                    continue
                dest = root / kind / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
            proc.stdin.close()
            if proc.wait():
                raise ValueError("git cat-file failed")
        result = [row["repository"]]
        for kind in ("source", "tests_tools"):
            code = 0
            if (root / kind).exists():
                out = subprocess.check_output(["cloc", "--quiet", "--json", "--skip-uniqueness",
                                               "--timeout=60", str(root / kind)])
                code = json.loads(out).get("SUM", {}).get("code", 0)
            result.append(code)
        return result


if __name__ == "__main__":
    with Path(__file__).with_name("loc.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if not sys.argv[2:] or r["repository"] in sys.argv[2:]]
    with ThreadPoolExecutor(3) as pool:
        for item in pool.map(count, rows):
            print(*item, sep=",", flush=True)
