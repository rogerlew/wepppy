"""Observe pre-format sediment in scratch replays and verify the seven standard outputs."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import sys

from study import cases, work
from replay import forest, sha

hist = Path("/workdir/topanga-mutations.V7qrD1iL")
roots = {
    "261210": work / "legacy/cases",
    "261010": Path("/wc1/holdouts/chrqin-mutation-20261010/executions/observer"),
    "Forest": hist / "cases",
    "Pre-port": hist / "b96bfced2/cases",
    "260430": hist / "dac3c950/cases",
}


def run(task):
    version, key = task
    directory = work / "recorders" / version
    trace = directory / "delivery" / key / "delivery.csv"
    with TemporaryDirectory(dir=work) as tmp:
        root = Path(tmp)
        shutil.copytree(work / "cases" / key / "runs", root / "runs")
        (root / "output").mkdir()
        deck = root / "runs" / ("p" + key.parts[1][1:] + ".run")
        results = forest(directory / "src/wepp_hill", root, deck)
        archive = roots[version] / key / "output"
        different = [
            name
            for name, digest in results.items()
            if sha((archive / name).read_bytes()) != digest
        ]
        assert not different, (version, key, different)
        data = (root / "runs/delivery.csv").read_bytes()
        trace.parent.mkdir(parents=True, exist_ok=True)
        trace.write_bytes(data)
    return f"{sha(data)}  {version}/delivery/{key}/delivery.csv\n"


if __name__ == "__main__":
    versions = list(roots) if len(sys.argv) == 3 else sys.argv[3:]
    tasks = [(v, k) for v in versions for k in cases]

    with ThreadPoolExecutor(int(os.getenv("JOBS", "24"))) as pool:
        for i, line in enumerate(pool.map(run, tasks), 1):
            if i % 100 == 0:
                print(i, flush=True)
            print(line, end="", file=sys.stderr, flush=True)
