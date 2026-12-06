"""Stage the separate Colorado zero-CMN diagnostic and run a selected native executable."""

import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path, help="Forest fixture checkout at c20180723")
    parser.add_argument("binary", type=Path, help="native Linux hillslope executable")
    parser.add_argument("destination", type=Path, help="new local output directory")
    args = parser.parse_args()
    fixtures = args.fixtures.resolve()
    binary = args.binary.resolve()
    stage = args.destination.resolve()
    stage.mkdir(parents=True, exist_ok=False)
    runs = stage / "runs"
    sys.path.insert(0, str(fixtures / "tools"))
    from replay_wepp_wq_storm import configure_event
    from smoke_wepp_wq_release import stage_hillslope

    inputs = fixtures / "tests" / "fixtures"
    stage_hillslope(inputs / "delicate_game_pw0" / "runs", runs, "p1")
    configure_event(inputs / "wepp_wq_hillslope", runs, 70, 20, 0.5)
    crop = (runs / "crop").read_text().splitlines()
    record = crop[10].split()
    record[2] = "1"
    record[17:23] = ["0.04", "0.03", "0.015", "0.01", "0.005", "0.001"]
    crop[10] = " ".join(record)
    (runs / "crop").write_text("\n".join(crop) + "\n")

    # Change only the humus mineralization coefficient in the ordinary Colorado legume case.
    soil = (runs / "soil").read_text().splitlines()
    assert float(soil[10]) == 0.0003
    soil[10] = "0"
    (runs / "soil").write_text("\n".join(soil) + "\n")
    environment = dict(os.environ, WEPP_WQ_CONFIG=str(runs / "p1.wq"),
                       WEPP_WQ_BUDGET_FILE=str(stage / "budget.csv"))
    with (runs / "p1.run").open() as deck, (stage / "native.log").open("w") as log:
        proc = subprocess.run([binary], cwd=runs, stdin=deck, stdout=log,
                              stderr=subprocess.STDOUT, env=environment, timeout=120)
    output = (stage / "native.log").read_text()
    if proc.returncode != -signal.SIGFPE or "computeNutrientMineralization.f90:120" not in output:
        raise SystemExit(f"Expected zero-CMN SIGFPE signature missing. Read {stage / 'native.log'}")
    print(f"Reproduced separate zero-CMN trap. Native evidence in {stage}")


if __name__ == "__main__":
    main()
