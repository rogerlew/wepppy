"""Rebuild cached survey profiles and check their Forest-RS bottom boundaries."""

import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from replay import WeppSoil, profiles, survey_check


def check(project, scratch):
    soils = survey_check(project / "soils", scratch, legacy=False)
    root = scratch / "soils"
    runs = scratch / "wepp/runs"
    root.mkdir()
    runs.mkdir(parents=True)
    tasks, plans, inputs = [], [], []
    expected = {}
    for i, (key, soil) in enumerate(soils.items(), 1):
        prior = WeppSoil(
            soil.ssurgo_c,
            key,
            0.75,
            ksflag=True,
            horizon_defaults=soil.horizon_defaults,
        )
        assert prior.res_lyr_i == soil.res_lyr_i
        assert prior.res_lyr_ksat == soil.res_lyr_ksat
        source = Path(soil.write(str(root)).path)
        old = prior.build_file_contents().split("Any comments:")[-1].splitlines()
        new = source.read_text().split("Any comments:")[-1].splitlines()
        if prior.is_urban or prior.is_water:
            assert old == new
            continue
        assert old[:-1] == new[:-1], key
        mapped = prior.res_lyr_i is not None
        k = prior.res_lyr_ksat * 3.6 if mapped else 0.10
        legacy = k / 1000 if mapped else 0.01
        assert old[-1].split() == ["1", "10000.0", f"{legacy:.5f}"]
        assert new[-1].split() == ["1", "10000.0", f"{k:.5f}"]
        expected[i] = float(f"{k:.5f}")
        name = f"{key}-forest"
        member = root / f"{name}.sol"
        tasks.append(
            dict(
                disturbed_mukey=name,
                source_soil_path=source,
                output_path=member,
                sol_ver=7778,
                texture="loam",
                land_use="forest",
                replacements={"avke": 60},
            )
        )
        plans.append(
            dict(
                key=f"hill_{i}.mofe",
                topaz_id=str(i),
                sol_fn=f"hill_{i}.mofe.sol",
                stack=[member, member],
                land_uses=["forest", "forest"],
            )
        )
        inputs.append(
            (
                str(i),
                i,
                str(scratch),
                str(runs),
                1,
                None,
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
                (25, 1),
                False,
                10,
            )
        )
    profiles.disturb(tasks, plans, root, 10, True)
    profiles.prepare(inputs, multi=True)
    profiles.verify_pairs(runs, list(expected))
    inspected = profiles.batch(
        "inspect",
        [
            (str(i), {"source": (runs / f"p{i}.sol").read_text(), "capacity": 10})
            for i in expected
        ],
    )
    for i, k in expected.items():
        doc = yaml.safe_load((runs / f"p{i}.soil.yaml").read_text())
        for resolved in (doc, inspected[str(i)]):
            assert [
                o["bottom_boundary"]["conductivity_mm_h"] for o in resolved["ofes"]
            ] == [k, k], i
    print(
        project.name, len(expected), "pairs", sorted(Counter(expected.values()).items())
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("exporter", type=Path)
    parser.add_argument("projects", nargs="+", type=Path)
    args = parser.parse_args()
    profiles._EXPORTER = args.exporter.resolve(strict=True)
    profiles.check_exporter()
    for project in args.projects:
        with TemporaryDirectory() as tmp:
            check(project, Path(tmp))
