"""Offline survey and full-history verification. Supply read-only source snapshots."""

import argparse
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from wepppy.soils.forest_rs import profiles, survey
from wepppy.soils.ssurgo.ssurgo import WeppSoil


def survey_check(root, scratch, legacy):
    keys = sorted(int(p.stem) for p in root.glob("*.sol") if p.stem.isdigit())
    (database,) = root.glob("ssurgo_tabular_cache*.sqlite")
    # Include committed WAL rows in the isolated snapshot.
    dest = scratch / "cache.sqlite"
    for suffix in ("", "-wal"):
        path = Path(str(database) + suffix)
        if path.exists():
            shutil.copyfile(path, str(dest) + suffix)
    collection = SimpleNamespace(_db_path=str(dest), mukeys=keys, source_data="Surgo")
    start = perf_counter()
    survey.build(collection, 0.75, True, 10)
    print(
        "source profiles",
        len(collection.weppSoils),
        "seconds",
        round(perf_counter() - start, 3),
        flush=True,
    )
    assert keys and sorted(collection.weppSoils) == keys
    if legacy:
        start = perf_counter()
        for key, soil in collection.weppSoils.items():
            prior = WeppSoil(
                soil.ssurgo_c,
                key,
                0.75,
                ksflag=True,
                horizon_defaults=soil.horizon_defaults,
            )
            assert (prior.is_urban, prior.is_water) == (soil.is_urban, soil.is_water)
            assert getattr(prior.majorComponent, "cokey", None) == getattr(
                soil.majorComponent, "cokey", None
            )
            assert prior.horizons_mask == soil.horizons_mask
            assert prior.res_lyr_i == soil.res_lyr_i
            assert (
                prior.build_file_contents().split("Any comments:")[-1]
                == soil.build_file_contents().split("Any comments:")[-1]
            ), key
        print(
            "sequential reference seconds", round(perf_counter() - start, 3), flush=True
        )
    return collection.weppSoils


def prepare(scratch, basin, soils):
    cedar = basin == "cedar"
    key, texture, count = (61857, "loam", 1) if cedar else (1652212, "sand loam", 2)
    directory = scratch / "soils"
    directory.mkdir()
    source = soils[key].write(str(directory))
    name = f"{key}-{texture}-forest"
    member = directory / (name + ".sol")
    task = {
        "disturbed_mukey": name,
        "source_soil_path": source.path,
        "output_path": member,
        "sol_ver": 7778,
        "texture": texture,
        "land_use": "forest",
        "replacements": {
            "ki": 400000,
            "kr": 0.00002 if cedar else 0.00008,
            "shcrit": 3.5 if cedar else 2,
            "avke": 100 if cedar else 60,
        },
    }
    plan = {
        "key": "hill_11.mofe",
        "topaz_id": "11",
        "sol_fn": "hill_11.mofe.sol",
        "stack": [member] * count,
        "land_uses": ["forest"] * count,
    }
    profiles.disturb([task], [plan], directory, 10, cedar)
    # N5 Cedar history used 0.25 times the area mean. Blackwood used SA-01.
    args = (
        "11",
        1,
        str(scratch),
        str(scratch),
        24 if cedar else 46,
        0.04677734375 if cedar else None,
        0.75,
        False,
        None,
        False,
        None,
        False,
        None,
        None,
        False,
        False,
        (None, None) if cedar else (25, 1),
        False,
        10,
    )
    profiles.prepare([args], multi=True)
    profiles.verify_pairs(scratch, [1])


def compare(scratch, history, variant):
    reference = history / variant / "runs"
    archived = (reference / "p1.sol").read_text()
    generated = (scratch / "p1.sol").read_text()

    def inspect(text):
        return profiles.batch("inspect", [("1", {"source": text, "capacity": 10})])["1"]

    assert inspect(archived) == inspect(generated), variant
    results = []
    for kind in ("source", "export", "yaml"):
        work = scratch / variant / kind
        work.mkdir(parents=True)
        for filename in (
            "p1.slp",
            "p1.man",
            "p1.cli",
            "gwcoeff.txt",
            "pmetpara.txt",
            "frost.txt",
        ):
            if (reference / filename).is_file():
                shutil.copyfile(reference / filename, work / filename)
        soil = "p1.soil.yaml" if kind == "yaml" else "p1.sol"
        shutil.copyfile(
            (reference if kind == "source" else scratch) / soil, work / soil
        )
        deck = work / "p1.run.toml"
        deck.write_text((reference / deck.name).read_text().replace("p1.sol", soil))
        out = work / "hills"
        subprocess.run(
            [
                str(profiles._EXPORTER),
                "hillslopes",
                str(out),
                str(deck),
                "--threads",
                "1",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        (hbp,) = out.rglob("H1.hbp")
        results.append(sha256(hbp.read_bytes()).hexdigest())
    print(variant, results, flush=True)
    assert len(set(results)) == 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("exporter", "n5", "cedar", "blackwood"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    profiles._EXPORTER = args.exporter.resolve(strict=True)
    profiles.check_exporter()
    for basin in ("cedar", "blackwood"):
        print(basin, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            soils = survey_check(getattr(args, basin) / "soils", scratch, args.legacy)
            prepare(scratch, basin, soils)
            for variant in ("D-both", "S-both"):
                compare(scratch, args.n5 / basin, variant)
