"""Generate independent single- and multi-OFE beta 4 layout probes in a fresh directory."""
import argparse
from pathlib import Path
import shutil
import sys

import pyarrow.parquet as pq
from wepppyo3.wepp_interchange import hillslope_chemistry_to_parquet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "binary", "scratch"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.forest.resolve() / "tools"))
    from smoke_wepp_wq_release import run_hillslope, stage_hillslope

    fixtures = args.forest / "tests/fixtures"
    manual = fixtures / "wepp_wq_hillslope"
    single = args.scratch.resolve() / "single/wepp/runs"
    stage_hillslope(fixtures / "delicate_game_pw0/runs", single, "p1")
    for src in manual.iterdir():
        if src.suffix != ".md":
            shutil.copyfile(src, single / src.name)
    raw = single / "p1.wq.dailyChemicals.txt"
    run_hillslope(args.binary, single, "p1")
    assert not raw.exists()
    run_hillslope(args.binary, single, "p1", single / "p1.wq")
    assert len(raw.read_text().splitlines()) == 3287

    # Use Forest's committed three-OFE geometry and management. Repeat its qualified
    # three-layer WQ soil profile so each OFE satisfies the host's common-depth check.
    runs = args.scratch.resolve() / "multi/wepp/runs"
    stage_hillslope(fixtures / "mofe_coefficient_ownership/default", runs, "p11")
    for src in manual.iterdir():
        if src.suffix not in {".md", ".wq"}:
            shutil.copyfile(src, runs / src.name)
    head, profile = (single / "p1.sol").read_text().split("\n1 0\n")
    (runs / "p11.sol").write_text(head + "\n3 0\n" + (profile.rstrip() + "\n") * 3)
    (runs / "cropReferenceNumbers.dat").write_text("'Tah_4899' 1\n'OFE2_Tah' 1\n'OFE3_Tah' 1\n")
    lines = (single / "p1.wq").read_text().splitlines()
    manifest = runs / "p11.wq"
    manifest.write_text("\n".join(lines[:16] + ["3"] + lines[17:] * 3) + "\n")
    for name, record in [("pest", "2 second 1 1 1 1 1 1 1"), ("soil", "2 1 1 2 2 2")]:
        with (runs / name).open("a") as stream:
            print(record, file=stream)
    deck = runs / "p11.run"
    deck.write_text(deck.read_text().replace("\n16\n", "\n1\n"))
    management = runs / "manage"
    management.write_text(management.read_text().replace("\n3 2 ", "\n2000 2 "))
    run_hillslope(args.binary, runs, "p11", manifest)
    raw = Path(str(manifest) + ".dailyChemicals.txt")
    output = runs.parent / "output/H.wq.daily.parquet"
    hillslope_chemistry_to_parquet([(11, str(raw), 2000, 1, [3, 3, 3])], str(output))
    table = pq.read_table(output)
    assert table.num_rows == 366 * 9 and set(table["ofe_id"].to_pylist()) == {1, 2, 3}
    names, _, first, second, *_ = raw.read_text().splitlines()
    assert names.split().count("SOC-Pest") == 2
    for slot, index in [(1, -12), (2, -6)]:
        assert table[f"soc_pest_{slot}"][0].as_py() == float(first.split()[index])
        assert table[f"soc_pest_{slot}"][1].as_py() == float(second.split()[index // 2])
        assert table[f"runoff_pest_{slot}"][1].as_py() is None
    print("Manual on/off, 3,285 single-OFE rows. Three OFEs, two pesticide slots, 3,294 rows.")


if __name__ == "__main__":
    main()
