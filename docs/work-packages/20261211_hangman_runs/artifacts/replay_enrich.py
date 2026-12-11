"""Replay the March 21 H181 redistribution using a supplied original enrich.for."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("enrich", type=Path)
    args = parser.parse_args()
    source = args.enrich.read_text(encoding="latin1").splitlines(keepends=True)
    start = next(i for i, line in enumerate(source) if line.startswith("   50       ratbot"))
    stop = next(i for i, line in enumerate(source[start:], start) if line.startswith("   80         continue"))
    # Entry to label 50 after the five class floors, traced in Forest on OFE 15.
    setup = """      program replay
      implicit none
      integer i,npart,iplane,iiflag
      real ldbot,gend(5),sedmax(5),ratbot,sumg,gadd,frcflw(5,1)
      npart=5
      iplane=1
      ldbot=9.68801941E-17
      gend=1.0E-15
      sedmax=(/1.07654927E-11,8.88360108E-16,7.78493423E-16,
     1         7.78493423E-16,7.78493423E-16/)
"""
    end = """            end if
      print *,gend(1),sumg,frcflw(1,1)
      if (frcflw(1,1).ge.0) stop 1
      end
"""
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "replay.for").write_text(setup + "".join(source[start:stop + 1]) + end)
        for flags in ([], ["-fdefault-real-8"]):
            subprocess.run(["gfortran", "-O2", *flags, "replay.for", "-o", "replay"], cwd=work, check=True)
            subprocess.run(["./replay"], cwd=work, check=True)


if __name__ == "__main__":
    main()
