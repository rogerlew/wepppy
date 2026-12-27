"""Reconstruct archived Disturbed V7778 stack values without running watersheds."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from wepppy.soils.forest_rs import profiles


def compare(path, directory):
    tasks = {}
    plans = []
    flag = None
    for archived in sorted(path.glob("hill_*.mofe.sol")):
        header, body = archived.read_text().split("Any comments:")
        count, ksflag = map(int, body.strip().splitlines()[0].split())
        if flag is None:
            flag = ksflag
        assert flag == ksflag
        stack = []
        uses = []
        for row in header.split("# Stack:\n")[-1].splitlines():
            member = Path(row.removeprefix("# ")).name
            src = path / member
            key = src.stem
            mukey, texture, *use = key.split("-", 2)
            uses.append(use[0] if use else None)
            stack.append(directory / member)
            if key in tasks:
                continue
            source = src.read_text()
            assert "h0_max_om = None" in source
            replacements = dict(
                line[4:].split(" -> ", 1)
                for line in source.splitlines()
                if line.startswith("#   ") and " -> " in line
            )
            tasks[key] = {
                "disturbed_mukey": key,
                "source_soil_path": path / f"{int(mukey)}.sol",
                "output_path": directory / member,
                "land_use": uses[-1],
                "texture": texture,
                "replacements": replacements,
                "sol_ver": 7778,
            }
        assert count == len(stack)
        plans.append(
            {
                "topaz_id": archived.stem.split(".")[0].removeprefix("hill_"),
                "key": archived.stem,
                "sol_fn": archived.name,
                "stack": stack,
                "land_uses": uses,
            }
        )
    assert plans
    start = perf_counter()
    profiles.disturb(list(tasks.values()), plans, directory, 10, flag)
    print("seconds", round(perf_counter() - start, 3))

    def inspect(root):
        return profiles.batch(
            "inspect",
            [
                (p["key"], {"source": (root / p["sol_fn"]).read_text(), "capacity": 10})
                for p in plans
            ],
        )

    old, new = inspect(path), inspect(directory)
    diffs = [k for k in old if old[k] != new[k]]
    print(
        "treatments",
        len(tasks),
        "stacks",
        len(old),
        "ofes",
        sum(len(s["ofes"]) for s in old.values()),
        "mismatches",
        len(diffs),
    )
    if diffs:
        key = diffs[0]
        raise AssertionError((key, old[key], new[key]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("exporter", type=Path)
    parser.add_argument("projects", nargs="+", type=Path)
    args = parser.parse_args()
    profiles._EXPORTER = args.exporter.resolve(strict=True)
    for project in args.projects:
        with TemporaryDirectory() as tmp:
            print(project.name, flush=True)
            compare(project / "soils", Path(tmp))
