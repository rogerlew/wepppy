"""Read back synthetic daily CLI records written by the installed revision kernel."""
from pathlib import Path
from tempfile import TemporaryDirectory

from wepppyo3.climate import cli_revision


ROOT = Path(__file__).resolve().parents[4]
# Reference and hillslope triples are January precipitation (mm), Tmax and Tmin (C).
CASES = [
    ("equal", (40, 8, 2), (40, 8, 2)),
    ("centroid", (40, 8, 2), (60, 5, 1)),
    ("dry station", (10, 10, 4), (60, 5, 1)),
    ("wet station", (120, 2, -2), (60, 5, 1)),
    ("dry centroid", (0.1, 8, 2), (60, 5, 1)),
    ("near-zero station", (0.001, 10, 4), (60, 5, 1)),
    ("narrow daily range", (40, 10, 0), (40, 5, 2)),
]


def main():
    header = (ROOT / "tests/climate/test.cli").read_text().splitlines()[:15]
    with TemporaryDirectory() as directory:
        src = Path(directory) / "source.cli"
        dst = Path(directory) / "hill.cli"
        rows = ["1 1 2023 10 2 .5 1 3 1 150 1 180 0",
                "2 1 2023 0 0 0 0 3 1 150 1 180 0"]
        src.write_text("\n".join(header + rows) + "\n")
        for name, reference, hill in CASES:
            normals = [[value] * 12 for value in (*reference, *hill)]
            cli_revision(str(src), str(dst), *normals)
            wet_line, dry_line = dst.read_text().splitlines()[15:]
            wet, dry = wet_line.split(), dry_line.split()
            if len(wet) != 13 or len(dry) != 13:
                print(name, "unexpected field count:", repr(wet_line))
                continue
            print(name, "wet depth, duration, Tmax, Tmin:", wet[3], wet[4],
                  wet[7], wet[8], "dry depth:", dry[3])


if __name__ == "__main__":
    main()
