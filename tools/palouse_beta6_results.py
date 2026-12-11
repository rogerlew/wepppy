"""Collect native harvests, HBP events, soil pools and ledger fluxes for the regional replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date
from functools import partial
import gzip
from itertools import chain
import json
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

import pandas as pd
from wepppyo3.wepp_interchange import wepp_interchange_rust as rust

CATALOG = (
    Path(__file__).resolve().parents[1]
    / "wepppy/wepp/management/data/palouse_agriculture_map.json"
)
CROP_IDS = {
    "winter wheat": 28,
    "spring barley": 31,
    "field pea": 33,
    "spring lentil": 32,
}


def soil_samples(path, years):
    with path.open("rb") as stream:
        names = stream.readline().decode().split()
        stream.readline()
        first = next(stream)
        ends = [0] + [m.end() for m in re.finditer(rb"\S+", first)]
        if len(ends) != len(names) + 1:
            raise ValueError(f"Incomplete first chemistry row in {path}")

        def column(name):
            i = names.index(name)
            return slice(ends[i], ends[i + 1])

        month, day, year, layer, depth, nitrate, uptake = map(
            column,
            (
                "MONTH",
                "DAY",
                "YEAR",
                "SOIL-LAYER",
                "BOTTOM-DEPTH",
                "NITRATE-N",
                "UPTAKE-N",
            ),
        )
        for line in chain((first,), stream):
            y = years[int(line[year])]
            y["uptake_n_kg_ha"] += float(line[uptake])
            md = (line[month].strip(), line[day].strip())
            if md not in ((b"3", b"1"), (b"8", b"31")):
                continue
            prefix = "march" if md[0] == b"3" else "aug"
            bottom = float(line[depth])
            if int(line[layer]) == 1:
                top = 0
            if bottom <= top:
                raise ValueError(f"Invalid layer geometry in {path}")
            for limit in (600, 1200):
                key = f"{prefix}_nitrate_{limit}"
                share = max(0, min(bottom, limit) - top) / (bottom - top)
                y[key] = y.get(key, 0) + share * float(line[nitrate])
            top = bottom
            y["soil_depth_mm"] = bottom


def collect(receipt, checker):
    metadata = json.loads(receipt.read_text())
    base = receipt.parent / "wepp"
    runs, out = base / "runs", base / "output"
    common = {k: metadata[k] for k in ("station", "soil", "treatment", "model")}
    phases = json.loads(CATALOG.read_text())[str(common["treatment"])][
        "FertilizerProgram"
    ]["phases"]
    years = {
        i: dict(
            **common,
            year=i,
            crop=phases[(i - 1) % len(phases)]["crop"],
            grain_kg_m2=None,
            event_runoff_mm=0.0,
            event_sediment_t_ha=0.0,
            uptake_n_kg_ha=0.0,
            autumn_max_live_kg_m2=None,
        )
        for i in range(1, 31)
    }
    yield_text = (out / "yield.txt").read_text()
    codes = dict(re.findall(r"Crop Type #\s+(\d+) is (\w+)", yield_text))
    ids = dict(
        line.replace("'", "").split()
        for line in (runs / "cropReferenceNumbers.dat").read_text().splitlines()
    )
    harvests = iter(
        re.findall(
            r"Crop Type #\s+(\d+) Date =\s*(\d+) OFE #\s+1\s+yield=\s*([\d.]+)",
            yield_text,
        )
    )
    for line in (runs / "p2.err").read_text().splitlines():
        if match := re.search(r"SIMULATION YEAR\s*=\s*(\d+)", line):
            row = years[int(match[1])]
        if match := re.search(
            r"ANNUAL CROP HARVEST DATE\s+(\d+).*yield\s+([\d.]+)", line
        ):
            index, day, grain = next(harvests)
            if (
                int(ids[codes[index]]) != CROP_IDS[row["crop"]]
                or int(day) != int(match[1])
                or float(grain) != float(match[2])
                or row["grain_kg_m2"] is not None
            ):
                raise ValueError(
                    f"Harvest mismatch in {receipt.parent} year {row['year']}"
                )
            row["grain_kg_m2"] = float(grain)
    if next(harvests, None) or any(
        (r["grain_kg_m2"] is None) != (r["crop"] == "summer fallow")
        for r in years.values()
    ):
        raise ValueError(f"Harvest coverage mismatch in {receipt.parent}")
    ledger = runs / "budget.csv"
    frame = pd.read_csv(ledger)
    if (frame.burial != 0).any():
        raise ValueError(f"External burial in {ledger}")
    area = float(frame.area_ha.iloc[0])
    fluxes = frame.columns[8:]
    for (year, species), group in frame.groupby(["year", "species"]):
        element = {1: "N", 2: "P"}[species]
        years[year].update(
            {f"{element}_{n}": v for n, v in group[fluxes].sum().items()}
        )
    try:
        balance = runpy.run_path(str(checker))["check"](
            ledger, date(1, 1, 1), date(30, 12, 31), 1, [1, 2]
        )
    except ValueError as exc:
        balance = {"failure": str(exc)}
    metadata["balance"] = balance
    with TemporaryDirectory() as temp:
        parquet = Path(temp) / "events.parquet"
        rust.hillslope_pass_files_to_parquet(
            [str(out / "H2.hbp")], str(parquet), 1, 0, pass_family="hbp"
        )
        events = pd.read_parquet(parquet)
    if len(events) != (date(30, 12, 31) - date(1, 1, 1)).days + 1:
        raise ValueError(f"Incomplete HBP period in {out}")
    wet = events[events.event == "EVENT"].copy()
    wet["mass"] = wet.runvol * wet[[f"sedcon_{i}" for i in range(1, 6)]].sum(axis=1)
    totals = wet.groupby("year")[["runvol", "mass"]].sum().reindex(years, fill_value=0)
    for y, (volume, mass) in zip(
        years.values(), totals.itertuples(index=False, name=None), strict=True
    ):
        y.update(runoff_mm=volume / (area * 10), sediment_t_ha=mass / (area * 1000))
    length = float((runs / "p2.slp").read_text().splitlines()[3].split()[1])
    for line in (out / "H2.ebe.dat").read_text().splitlines()[3:]:
        cells = line.split()
        if cells:
            row = years[int(cells[2])]
            row["event_runoff_mm"] += float(cells[4])
            row["event_sediment_t_ha"] += 10 * float(cells[12]) / length
    for line in (out / "H2.element.dat").read_text().splitlines()[2:]:
        cells = line.split()
        if cells and int(cells[2]) >= 10:
            y = years[int(cells[3])]
            y["autumn_max_live_kg_m2"] = max(
                y["autumn_max_live_kg_m2"] or 0, float(cells[17])
            )
    soil_samples(runs / "p2.wq.dailyChemicals.txt", years)
    if any(
        "aug_nitrate_1200" not in y or "march_nitrate_1200" not in y
        for y in years.values()
    ):
        raise ValueError(f"Missing nitrate observation window in {receipt.parent}")
    return metadata, list(years.values())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "output", "checker"):
        p.add_argument("--" + key, required=True, type=Path)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--expected", type=int, required=True)
    a = p.parse_args()
    files = sorted(a.staging.glob("*/receipt.json"))
    if len(files) != a.expected:
        raise ValueError(f"Expected {a.expected} native receipts, found {len(files)}")
    a.output.mkdir(parents=True, exist_ok=True)
    with (
        ProcessPoolExecutor(a.workers) as pool,
        gzip.open(a.output / "annual.csv.gz", "wt") as f,
        gzip.open(a.output / "receipts.jsonl.gz", "wt") as r,
    ):
        writer = None
        for metadata, rows in pool.map(partial(collect, checker=a.checker), files):
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            r.write(json.dumps(metadata) + "\n")


if __name__ == "__main__":
    main()
