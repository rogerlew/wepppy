"""Check the local proposal. Add --public to check the pinned source excerpts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import re
import sys
from urllib.request import urlopen

import demo
import practice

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


def run():
    answer = (BASE / "answer.txt").read_text()
    units = len(answer.encode("utf-16-le")) // 2
    require(0 < units <= 2000, "answer length")
    print(f"Form including final newline: {units} UTF-16 units")
    demo.run()
    practice.run()
    sources = table("sources.csv")
    texts = "\n".join(f.read_text() for f in BASE.glob("*.md"))
    for row in sources:
        require(row["url"] in texts, f"missing citation {row['id']}")
    require(sources[0]["url"] in answer, "form lacks the public proof")
    for row in table("profile.csv"):
        require(sum(int(v) for v in list(row.values())[3:]) == int(row["through_dec23"]),
                "profile totals " + row["year"])
    loc = table("loc.csv")
    require(len(loc) == len({row["repository"] for row in loc}) == 17, "location counts")
    require(sum(int(row["source"]) for row in loc) == 1281244, "source")
    require(sum(int(row["tests_tools"]) for row in loc) == 544341, "tests and tools")
    print(f"Tables reconcile. {len(sources)} source references indexed.")
    if "--public" in sys.argv:
        with ThreadPoolExecutor(4) as pool:
            for value in pool.map(verify, sources):
                print(value, "OK")


if __name__ == "__main__":
    run()
