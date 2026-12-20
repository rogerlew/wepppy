"""Run shipped Forest binaries on the frozen Topanga decks. See package.md."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

work = Path(sys.argv[1]).resolve()
pkg = Path(__file__).resolve().parent
ref = Path("/workdir/hand-to-mouth-fixed-census-20261006-v2")
src = work / "src/docs/work-packages/20261214_topanga_mutations"
sys.path.insert(0, str(src))
from replay import design, stage, sha, ENV

cases = design(ref)
original = json.loads((ref / "inputs.json").read_text())
template = (pkg / "template.toml").read_text()
versions = {
    "261220": Path("/workdir/wepppy/wepp_runner/bin/wepp_forest_rs_261220_hill"),
    "130": work / "261219",
    "122": work / "122",
    "121": work / "121",
}
observer = work / "src/target/release/wepp-forest-rs"
record = sys.argv[2] == "record"


def run(key):
    root = work / "cases" / key
    runs = root / "runs"
    h = key.parts[1][1:]
    if not record:
        digest = stage(ref, root, key, cases[key], original)
        assert (runs / f"p{h}.run").read_text().splitlines()[-7:] == [
            f"p{h}.{ext}" for ext in ["man", "slp", "cli", "sol"]
        ] + ["0", "45", "0"]
        snow = [
            float(s.split()[0])
            for s in (runs / "snow.txt").read_text().splitlines()
            if s.strip()
        ]
        assert snow == [-8.000711204658728e-12, 100.00349550000001, 250.048785]
        (runs / "study.toml").write_text(template.replace("106", h))
    hashes = []
    for binary in [observer] if record else versions.values():
        result = subprocess.run(
            [binary, "run", "study.toml"],
            cwd=runs,
            env=ENV,
            capture_output=True,
            check=True,
        )
        assert result.stdout.count(b"\n") == 16438, key
        hashes.append(sha(result.stdout))
        if record:
            (root / "trace.csv").write_bytes(result.stderr)
            assert hashes[0] == (root / "daily.sha256").read_text(), key
        else:
            assert not result.stderr, (key, result.stderr[:500])
    if record:
        return f"{sha(result.stderr)}  {key}\n"
    (root / "daily.sha256").write_text(hashes[0])
    return f"{digest}  {key}\n", ",".join([str(key), *hashes]) + "\n"


if __name__ == "__main__":
    with ThreadPoolExecutor(int(os.getenv("JOBS", "20"))) as pool:
        results = []
        for row in pool.map(run, cases):
            results.append(row)
            if len(results) % 100 == 0:
                print(len(results), flush=True)
    if record:
        (work / "traces.sha256").write_text("".join(sorted(results)))
    else:
        listing = "".join(sorted(r[0] for r in results))
        assert (
            sha(listing.encode())
            == "8297c589cb254d7e11fd7751ad2e8d387070716aab52e0a4590fbf1a95b7ff2f"
        )
        (work / "staged.sha256").write_text(listing)
        (work / "daily.csv").write_text(
            "case,261220,130,122,121\n" + "".join(r[1] for r in results)
        )
        for i, v in enumerate(versions, 1):
            print(
                v,
                sum(r[1].strip().split(",")[i] == r[1].split(",")[1] for r in results),
            )
