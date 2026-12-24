"""Check the local proposal. Add --public to check the pinned source excerpts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import re
import sys
from urllib.request import urlopen

import demo

BASE = Path(__file__).resolve().parent


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(row):
    url = row["url"]
    match = re.fullmatch(r"https://github.com/([\w.-]+/[\w.-]+)/blob/([a-f0-9]{40})/"
                         r"([\w./-]+)#L(\d+)-L(\d+)", url)
    require(match, "unrecognized source URL " + row["id"])
    repo, sha, path, start, stop = match.groups()
    raw = f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
    with urlopen(raw, timeout=30) as response:
        contents = response.read().decode("utf-8").splitlines()
    excerpt = "\n".join(contents[int(start)-1:int(stop)])
    for token in row["markers"].split("|"):
        require(token in excerpt, f"{row['id']} missing {token}")
    return row["id"]


def table(filename):
    with (BASE / filename).open() as f:
        return list(csv.DictReader(f))


def check_grid_records():
    base = ("https://raw.githubusercontent.com/wepp-in-the-woods/wepp-forest-rs/"
            "46a71e61447d2da7e3290ef2eb051d0a99aeaf71/docs/work-packages/20261222_")

    def read_series(path):
        with urlopen(base + path, timeout=30) as stream:
            return list(csv.DictReader(stream.read().decode("utf-8").splitlines()))

    before = read_series("hill45/refinement.csv")
    after = read_series("interrill/grid.csv")
    sizes = {float(r["dx_m"]) for r in before}
    require(len(sizes) == 6, "mesh count")
    for size in sorted(sizes):
        rows = [r for r in before if float(r["dx_m"]) == size and r["divisor"] == "1"]
        gross = sum(float(r["gross_kg"]) for r in rows)
        require(round(gross, 3) == 167.464, f"annual detachment at {size} m")
        if size == 2:
            station = sum(float(r["station_positive_kg"]) for r in rows)
            deposited = sum(float(r["deposited_kg"]) for r in rows)
            require(round(station, 3) == 2.291, "station reporting")
            require(round(100 * deposited / gross, 2) == 99.68, "deposited share")
    fixed = [float(r["det_kg"]) for r in after if float(r["dx_m"]) == 2 and r["divisor"] == "1"]
    require(len(fixed) == 1 and round(fixed[0], 3) == 0.877, "corrected annual detachment")
    print(f"Six resolutions checked. Corrected 2 m record: {fixed[0]:.6f} kg")


def run():
    answer = (BASE / "answer.txt").read_text()
    units = len(answer.encode("utf-16-le")) // 2
    require(0 < units <= 2000, "answer length")
    print(f"Form including final newline: {units} UTF-16 units")
    demo.run()
    retained = 100 * 166.932 / 167.464
    shift = 100 * (5585.781 - 5585.381) / 5585.781
    require(round(retained, 2) == 99.68 and round(shift, 3) == 0.007, "Kamloops percentages")
    print(f"Kamloops deposited {retained:.2f}%, outlet shift {shift:.5f}%")
    sources = table("sources.csv")
    texts = "\n".join(f.read_text() for f in BASE.glob("*.md"))
    for row in sources:
        require(row["url"] in texts, f"missing citation {row['id']}")
    require("https://github.com/rogerlew/wepppy/pull/883" in answer, "missing application link")
    for row in table("profile.csv"):
        require(sum(int(v) for v in list(row.values())[3:]) == int(row["through_dec23"]),
                "profile totals " + row["year"])
    loc = table("loc.csv")
    require(len(loc) == len({row["repository"] for row in loc}) == 17, "location counts")
    require(sum(int(row["source"]) for row in loc) == 1281244, "source")
    require(sum(int(row["tests_tools"]) for row in loc) == 544341, "tests and tools")
    print(f"Tables reconcile. {len(sources)} source references indexed.")
    if "--public" in sys.argv:
        check_grid_records()
        with ThreadPoolExecutor(4) as pool:
            for value in pool.map(verify, sources):
                print(value, "OK")


if __name__ == "__main__":
    run()
