"""Check the April 30 audit tables offline, optionally against the source repository."""

import argparse
import calendar
import csv
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PIN = "dac3c950d8b16cc73774bf5ce2e7e11f80baac70"
CUTOFF = "2026-04-30"


def read(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert rows and all(None not in row and None not in row.values() for row in rows), name
    return rows


def index(name, field):
    rows = read(name)
    lookup = {row[field]: row for row in rows}
    assert len(lookup) == len(rows) and "" not in lookup, name
    return lookup


def limits(date):
    parts = list(map(int, date.split("-")))
    if len(parts) == 1:
        return date + "-01-01", date + "-12-31"
    if len(parts) == 2:
        return date + "-01", date + "-" + str(calendar.monthrange(*parts)[1])
    return date, date


def earliest(rows):
    end = min((limits(x["date"])[1] for x in rows), default="")
    return [x for x in rows if limits(x["date"])[0] <= end]


def priority(rows):
    developers = [x for x in rows if x["role"] in ("Lead", "Coauthor")]
    users = [x for x in rows if x["role"] == "User"]
    if not users and not developers:
        return "Unresolved" if rows else "No evidence"
    if not users or not developers:
        return "Developer only" if developers else "User only"
    first = earliest(developers + users)
    if all(x in users for x in first):
        return "User first"
    return "Developer first" if all(x in developers for x in first) else "Overlap"


def check_tables():
    releases = index("releases", "key")
    papers = index("papers", "key")
    sites = index("study-sites", "key")
    features = index("features", "feature_id")
    docs = index("documentation-features", "feature_id")
    anchors = index("import-anchors", "feature_id")
    history = index("history", "commit")
    packages = read("release-packages")
    assert releases["260430r2"]["commit"] == PIN
    assert (len(releases), len(history), len(packages)) == (92, 264, 101)
    assert len({x["sha256"] for x in packages}) == 74
    assert all(x["commit"] in history for x in packages)
    assert all(not x["commit"] or x["commit"] in history for x in releases.values())
    for group in (releases, papers, features):
        dates = [row["date"] for row in group.values()]
        assert dates == sorted(dates) and all(limits(d)[1] <= CUTOFF for d in dates)
    assert len(papers) == len({x["doi"].lower() for x in papers.values()}) == 72
    assert papers.keys() == sites.keys()
    assert features.keys() == docs.keys() and len(features) == 175
    assert anchors.keys() == {i for i, f in features.items() if f["release_key"] == "Import"}
    evidence = read("evidence")
    assert len(evidence) == len({(x["feature_id"], x["paper"]) for x in evidence}) == 355
    by_id = defaultdict(list)
    for x in evidence:
        i, k = x["feature_id"], x["paper"]
        assert x["feature"] == features[i]["feature"] and x["evidence"] and x["credit"]
        assert x["date"] == papers[k]["date"]
        assert x["setting"] == papers[k]["setting"] == sites[k]["setting"]
        by_id[i].append(x)
    for k, paper in papers.items():
        counts = Counter(x["depth"] for x in evidence if x["paper"] == k)
        assert counts["Described"] == int(paper["described_features"])
        assert counts["Described"] + counts["Named"] == int(paper["direct_features"])
    for i, f in features.items():
        assert releases[f["release_key"]]["date"] == f["date"]
        assert docs[i]["assessment"] == f["documentation"]
        assert docs[i]["source_url"] == f["source_url"]
        rows = by_id[i]
        direct = [x for x in rows if x["depth"] in ("Described", "Named")]
        desc = [x for x in rows if x["depth"] == "Described"]
        assert f["direct_priority"] == priority(direct), i
        assert f["description_priority"] == priority(desc), i
        depth = {x["depth"] for x in rows}
        levels = ("Described", "Named", "Open", "Related")
        assert f["depth"] == next((v for v in levels if v in depth), "Unlocated")
        checks = {
            "first_direct": earliest(direct),
            "first_description": earliest(desc),
            "described": desc,
            "named": [x for x in rows if x["depth"] == "Named"],
            "unconfirmed": [x for x in rows if x not in direct],
            "contrast": [x for x in desc if x["setting"] == "Distinct"],
            "separate_fit": [x for x in desc if x["separate_fit"] == "Yes"],
            "mechanism": [x for x in desc if x["detail"] == "Mechanism"],
            "text_description": [x for x in desc if x["access"] == "Text"],
            "version_label": [x for x in direct if x["lineage"] == "Forest"],
        }
        for column, selected in checks.items():
            assert f[column].split() == [x["paper"] for x in selected], (i, column)
    conflicts = {x["feature_id"] for x in read("documentation-findings") if x["feature_id"]}
    assert conflicts == {i for i, x in docs.items() if x["assessment"] == "Conflict"}
    for row in read("summary"):
        scope = row["scope"]
        group = [f for i, f in features.items() if scope in ("All", f["domain"])
                 or (scope == "Scientific" and f["domain"] != "Operation and reporting")
                 or (scope == "By import" and i in anchors)
                 or (scope == "After import" and i not in anchors)]
        counts = Counter(x["depth"] for x in group)
        counts.update("doc_" + x["documentation"] for x in group)
        counts["features"] = len(group)
        counts["direct"] = counts["Named"] + counts["Described"]
        for x in group:
            for field in ("mechanism", "contrast", "separate_fit", "text_description", "version_label"):
                counts[field] += bool(x[field])
            counts["developer_description"] += any(
                a["role"] in ("Lead", "Coauthor") and a["depth"] == "Described"
                for a in by_id[x["feature_id"]]
            )
        for field, value in row.items():
            if field != "scope":
                assert int(value) == counts[field], (scope, field)
    for md in ROOT.glob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
            if link.startswith(("data/", "Documentation-", "Release-", "README")):
                assert (ROOT / link.split("#")[0]).exists(), link
    print("Verified 175 families, 355 evidence pairs, 72 DOIs and the coverage summaries.")


def check_repo(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    assert set(git("rev-list", PIN).decode().split()) == set(index("history", "commit"))
    blobs = {row.split("\t")[1]: row.split()[2]
             for row in git("ls-tree", "-r", PIN, "src").decode().splitlines()}
    for path, row in index("source-files", "path").items():
        assert blobs[path] == row["git_blob"], path
    for feature in read("features"):
        path, number = feature["source"].split(":")
        lines = git("cat-file", "blob", blobs[path]).splitlines()
        assert 1 <= int(number) <= len(lines) and lines[int(number) - 1].strip()
    digests = {}
    for x in read("release-packages"):
        oid = x["git_blob"]
        assert git("rev-parse", x["commit"] + ":release/" + x["file"]).decode().strip() == oid
        if oid not in digests:
            data = git("cat-file", "blob", oid)
            digests[oid] = (len(data), hashlib.sha256(data).hexdigest())
        assert (int(x["bytes"]), x["sha256"]) == digests[oid]
    print("Verified Git ancestry, source inventory, source locations and package digests.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled for verification.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path)
    args = parser.parse_args()
    check_tables()
    if args.repo:
        check_repo(args.repo)
