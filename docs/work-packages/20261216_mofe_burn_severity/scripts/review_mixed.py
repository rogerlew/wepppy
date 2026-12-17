"""Cross-check the count using WEPP hill IDs and archived management labels."""
import csv
import gzip
import re
from collections import Counter
from pathlib import Path

art = Path(__file__).resolve().parents[1] / "artifacts"
expected = {row["watershed"]: row for row in csv.DictReader((art/"mixed_hillslopes.csv").open())}
pooled = Counter()
def check(name, counts):
    for key, value in counts.items():
        assert int(expected[name][key]) == value, (name, key)
    for key in ("mixed_any", "mixed_burned"):
        for denom, suffix in [("hills","_pct"), ("multi_ofe","_pct_of_multi_ofe")]:
            assert abs(float(expected[name][key+suffix])-100*counts[key]/counts[denom]) < 0.000001

for pair in csv.DictReader((art/"pairing.csv").open()):
    hist = {}
    with gzip.open(art/"model"/(pair["runid"]+".csv.gz"),"rt") as stream:
        for row in csv.DictReader(stream):
            match = re.search(r'\b(low|moderate|high) sev fire\b',row['management_label'])
            cls = match[1] if match else "baseline"
            hist.setdefault(row["wepp_id"],Counter())[cls] += 1
    counts = Counter(hills=len(hist), multi_ofe=0, mixed_any=0, mixed_burned=0)
    for labels in hist.values():
        counts["multi_ofe"] += sum(labels.values())>1
        counts["mixed_any"] += len(labels)>1
        counts["mixed_burned"] += len(labels)-("baseline" in labels)>1
    if pair["layout"]=="single":
        assert counts["mixed_any"]==counts["multi_ofe"]==0
    else:
        check(pair["watershed"], counts)
        pooled.update(counts)
check("All seven (pooled hillslopes)", pooled)
print(dict(pooled))
