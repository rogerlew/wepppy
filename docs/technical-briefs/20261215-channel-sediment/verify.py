"""Check the review draft with Poppler and a local Git object store for the study."""

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

here = Path(__file__).resolve().parent
pdf = here / "build/main.pdf"
manifest = json.loads((here / "publication-manifest.json").read_text())
commit = manifest["change_commit"]
prefix = f"https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/{commit}/"
files = {}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def command(*args):
    return subprocess.check_output(args, text=True)


def evidence(path):
    data = subprocess.check_output(
        ["git", "-C", sys.argv[1], "show", commit + ":" + path]
    )
    files[path] = digest(data)
    return data.decode()


def rows(path):
    return list(
        csv.DictReader(
            io.StringIO(
                evidence("docs/work-packages/20261215_channel_" + path + ".csv")
            )
        )
    )


assert manifest["publication_status"] == "review_draft" and not manifest["approved_by"]
info = command("pdfinfo", pdf)
assert re.search(r"Pages:\s+7\b", info) and re.search(r"JavaScript:\s+no", info)
assert command("pdfdetach", "-list", pdf).startswith("0 embedded")
assert not re.search("Warning|Overfull|Underfull", pdf.with_suffix(".log").read_text())
pages = command("pdftotext", "-layout", pdf, "-").strip().split("\f")
assert len(pages) == 7
for page in pages:
    assert manifest["brief_id"] in page and "PUBLICATION APPROVAL PENDING" in page
    assert not any(x in page for x in ("[?]", "/workdir/", "/home/", "TODO"))
for page in ET.fromstring(command("pdftotext", "-bbox", pdf, "-")).findall(
    ".//{*}page"
):
    for word in page.findall(".//{*}word"):
        x, y, u, v = map(float, [word.get(k) for k in ("xMin", "yMin", "xMax", "yMax")])
        assert 0 <= x <= u <= float(page.get("width")) and 0 <= y <= v <= float(
            page.get("height")
        )
links = {line.split()[-1] for line in command("pdfinfo", "-url", pdf).splitlines()[1:]}
assert len(links) == 12
for link in links:
    if link.startswith(prefix):
        evidence(link.removeprefix(prefix))
    else:
        assert link.startswith(
            (
                "https://doi.org/",
                "https://waterdata.usgs.gov/",
                "https://www.ars.usda.gov/",
                "mailto:rogerlew@uidaho.edu",
            )
        )

audit = "armoring/flow/"
study = "sediment_storage/"
cal = study + "calibration/"
delivery = rows(audit + "delivery")[0]
assert (
    f"{100 * float(delivery['zero_k_export_kg']) / float(delivery['hill_kg']):.5f}%"
    in pages[1]
)
events = [
    r
    for r in rows(audit + "events")
    if r["period"] == "test" and r["group"] == "observed"
]


def total(k):
    return sum(float(r[k]) for r in events)


assert len(events) == 17 and total("segments") == 268990 and total("class_at_cap") == 0
for token in [
    f"{total('capacity_t'):,.0f}",
    f"{total('export_t'):,.1f}",
    f"{total('measured_t'):,.1f}",
    f"{100 * total('export_t') / total('capacity_t'):.2f}%",
    f"{total('x10_t') - total('export_t'):.2f}",
]:
    assert token in pages[1], token
for row in rows(cal + "flow"):
    if row["precip_pct"] in ("100", "115"):
        values = " ".join(f"{float(row[k]):.3f}" for k in ("kge", "nse", "r"))
        values += f" {float(row['bias_pct']):.1f}%"
        assert values in " ".join(pages[3].replace("−", "-").split()), values
scores = rows(cal + "scores")
selection = "q115_d0.1_r0.5_k1_t19"
for case in ("daily115", "q115_d1_r1_k1_t19", selection, "q115_d0.01_r0.5_k1_t19"):
    fit, test = sorted(
        [r for r in scores if r["case"] == case], key=lambda r: r["period"]
    )
    line = f"{fit['hits']}/19 {test['hits']}/17 {float(test['event_t']):,.1f} {float(test['outside_t']):,.1f} {test['unmatched']}"
    assert line in " ".join(pages[4].split()), line
balances = rows(cal + "balances")
assert len(balances) == 41 and max(float(r["max_error_kg"]) for r in balances) < 1.2e-9
selected = next(r for r in balances if r["case"] == selection)
for k in ("hills_t", "fresh_t", "export_t", "dep_t", "release_t", "bed_t"):
    assert f"{float(selected[k]):,.1f}" in pages[5], k
assert f"{float(selected['hill_delivery_pct']):.2f}%" in pages[5]
for path in ["settling", "sources"]:
    rows(audit + path)
for path in ["events", "scores", "budgets"]:
    rows(study + path)
for path in ["annual", "stability", "windows", "peaks", "sources", "events"]:
    rows(cal + path)
assert files == {e["path"]: e["sha256"] for e in manifest["evidence"]}
print(
    f"Checked 7 pages, {len(links)} unique link targets, {len(files)} study files and both fit tables."
)
print("Draft SHA256", digest(pdf.read_bytes()))
