"""Check HEC-RAS audit joins and recover coverage from the supporting CSV files."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data"


def rows(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def index(name, field):
    items = rows(name)
    by_key = {item[field]: item for item in items}
    assert "" not in by_key and len(items) == len(by_key), name
    return by_key


def main():
    releases = index("releases", "key")
    features = index("features", "id")
    articles = index("papers", "key")
    sites = index("study-sites", "key")
    docs = index("documentation-features", "id")
    checks = index("documentation-findings", "id")
    assert features.keys() == docs.keys() == checks.keys()
    assert articles.keys() == sites.keys()
    assert len({a["doi"].lower() for a in articles.values()}) == len(articles)
    evidence = defaultdict(dict)
    for link in rows("evidence"):
        fid, pid = link["id"], link["paper"]
        assert features[fid]["feature"] == link["feature"]
        assert pid not in evidence[fid]
        assert link["doi"] == articles[pid]["doi"]
        assert link["setting"] == sites[pid]["setting"]
        evidence[fid][pid] = link
    assert {pid for items in evidence.values() for pid in items} == set(articles)
    for fid, feature in features.items():
        assert feature["release"] in releases
        assert docs[fid]["feature"] == feature["feature"]
        assert docs[fid]["finding"] == feature["documentation"] == checks[fid]["finding"]
        for key, depths in [
            ("described", {"Described"}),
            ("named", {"Named"}),
            ("unconfirmed", {"Open", "Related"}),
        ]:
            actual = {p for p, e in evidence[fid].items() if e["depth"] in depths}
            assert actual == set(filter(None, feature[key].split(", "))), (fid, key)
    print("Release records", Counter(r["status"] for r in releases.values()))
    print("Study settings", Counter(a["setting"] for a in articles.values()))
    for current in rows("summary"):
        scope = current["scope"]
        totals = Counter()
        for fid, f in features.items():
            if scope not in ("Combined", f["scope"], f["domain"]):
                if scope != "Classic" or f["scope"] == "Preview":
                    continue
            totals["total"] += 1
            entries = list(evidence[fid].values())
            descriptions = [e for e in entries if e["depth"] == "Described"]
            direct = [e for e in entries if e["depth"] in ("Named", "Described")]
            if descriptions:
                totals["described"] += 1
                totals["distinct"] += any(e["setting"] == "Distinct" for e in descriptions)
                totals["separate_calibration"] += any(e["paper"] == "S33" for e in descriptions)
                totals["beyond_abstract"] += any(
                    "abstract" not in e["access"].lower() for e in descriptions
                )
            elif direct:
                totals["named_only"] += 1
            elif entries:
                totals["unconfirmed"] += 1
            else:
                totals["no_match"] += 1
            if direct:
                totals["direct"] += 1
                developers = {"Lead", "Coauthor"}
                roles = {e["role"] for e in direct}
                totals["developer_linked"] += bool(roles & developers)
                totals["both_roles"] += bool(roles & developers) and "User" in roles
                first = min(direct, key=lambda e: e["date"])
                assert first["paper"] in f["first"].split(", ")
                totals["developer_first"] += first["role"] in developers
                totals["user_first"] += first["role"] == "User"
            grade = docs[fid]["finding"]
            detailed = grade not in {"Partial", "Unlocated"}
            totals["substantive"] += detailed
            totals["described_and_substantive"] += detailed and bool(descriptions)
            totals[{
                "Reported test": "test", "Corroborated": "corroborated",
                "Manual only": "manual_only", "Issue caveat": "issue",
                "Documentation conflict": "conflict", "Partial": "partial",
                "Unlocated": "unlocated",
            }[grade]] += 1
        for key, value in current.items():
            if key != "scope":
                assert totals[key] == int(value), (scope, key, totals[key], value)
        print(scope, totals["total"], "families,", totals["described"],
              "described,", totals["substantive"], "with substantive guidance")


if __name__ == "__main__":
    main()
