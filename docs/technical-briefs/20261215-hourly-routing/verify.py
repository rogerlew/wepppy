"""Check the review draft with Poppler and a local Git object store for the study."""

import csv
import hashlib
import io
import itertools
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


assert manifest["publication_status"] == "review_draft" and not manifest["approved_by"]
info = command("pdfinfo", pdf)
assert re.search(r"Pages:\s+6\b", info) and re.search(r"JavaScript:\s+no", info)
assert command("pdfdetach", "-list", pdf).startswith("0 embedded")
assert not re.search("Warning|Overfull|Underfull", pdf.with_suffix(".log").read_text())
pages = command("pdftotext", "-layout", pdf, "-").strip().split("\f")
assert len(pages) == 6
assert "Revision " + manifest["document_revision"] in pages[0]
assert "Blackwood" not in "".join(
    pages
) and "Replaying an existing project" not in "".join(pages)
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
assert len(links) == 16
for url in links:
    if url.startswith(prefix):
        evidence(url[len(prefix) :])
    else:
        assert url.startswith(
            (
                "https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/",
                "https://www.ars.usda.gov/",
                "mailto:rogerlew@uidaho.edu",
            )
        ), url


def table(path):
    return list(
        csv.DictReader(io.StringIO(evidence("docs/work-packages/" + path + ".csv")))
    )


def local(name):
    return list(csv.DictReader(io.StringIO((here / (name + ".csv")).read_text())))


def check(page, *anchors):
    text = " ".join(pages[page - 1].replace("−", "-").split())
    for anchor in anchors:
        assert anchor in text, (page, anchor)


for n in range(1, 7):
    check(n, f"Figure {n}.")
storms = local("storms")
assert [r["duration_h"] for r in storms] == ["1.3", "6", "12"]
for r in storms:
    d = r["duration_h"]
    hill = [m for m in local("hillslope") if m["duration_h"] == d]
    reach = [m for m in local("channel") if m["duration_h"] == d]
    assert [int(m["hour"]) for m in hill] == list(range(1, 25))
    assert [int(m["end_s"]) for m in reach] == list(range(600, 86401, 600))
    depths = [float(m["direct_mm"]) + float(m["return_mm"]) for m in hill]
    for h, m in zip(depths, hill):
        assert abs(float(m["hbp_m3"]) / 92.690359375 - h) < 0.00001
        assert float(m["hbp_m3"]) > 0 or float(m["hbp_kg"]) == 0
    assert abs(sum(depths) - float(r["depth_mm"])) < 0.00003
    assert abs(max(depths) - float(r["peak_mm_h"])) < 0.00001
    assert abs(sum(float(m["hbp_kg"]) for m in hill) - float(r["hills_kg"])) < 1e-7
    assert abs(sum(float(m["export_kg"]) for m in reach) - float(r["outlet_kg"])) < 1e-7
    assert (
        abs(sum(float(m["q_m3_s"]) * 600 for m in reach) - float(r["outlet_m3"]))
        < 0.001
    )
    assert max(float(m["q_m3_s"]) for m in reach) <= float(r["outlet_peak_m3_s"])
    assert abs(float(r["residual_kg"])) < 1e-8 and float(r["max_class_error_kg"]) < 1e-8
    assert (
        int(r["negative_coeff_reaches"]) and abs(float(r["water_residual_m3"])) < 0.007
    )
    check(
        1,
        f"{d} {float(r['depth_mm']):.2f} {float(r['peak_mm_h']):.2f} "
        f"{float(r['hills_kg']) / 1000:.2f} {float(r['outlet_peak_m3_s']):.3f} "
        f"{float(r['outlet_kg']) / 1000:.2f}",
    )
    if d == "6":
        check(
            2,
            *(
                f"{sum(float(m[k]) for m in hill):.2f}"
                for k in ["direct_mm", "return_mm"]
            ),
        )
        check(
            4,
            f"{float(hill[1]['hbp_m3']):,.0f}",
            f"{float(hill[1]['hbp_kg']):,.0f}",
            f"{sum(float(m['hbp_m3']) for m in hill[4:]):,.0f}",
        )
        assert all(float(m["hbp_kg"]) == 0 for m in hill[4:])
        check(
            6,
            f"{sum(float(m['water_weighted_kg']) for m in reach) / 1000:.2f}",
            *(
                f"{float(r[k]):,.2f}"
                for k in ["hills_kg", "deposited_kg", "released_kg", "outlet_kg"]
            ),
            f"{float(r['deposited_kg']) - float(r['released_kg']):,.2f}",
        )
assert storms[0]["negative_raw_reaches"] == "1"
check(
    1,
    f"{float(storms[0]['peak_mm_h']) / float(storms[2]['peak_mm_h']):.2f}-fold",
    f"{float(storms[0]['depth_mm']) / float(storms[2]['depth_mm']) - 1:.1%}",
)
for r in table("20261214_hourly_runoff_trial/peaks"):
    if r["sample"] in ("mixed", "storm") and r["model"] in (
        "260430",
        "261010",
        "hourly",
    ):
        k = "median" if r["sample"] == "mixed" else "p99"
        check(2, f"{int(r['n']):,}", f"{float(r[k]):.2f}")
profiles = table("20261214_hourly_sediment/profiles")
assert profiles == local("profiles") and len(profiles) == 60
ratio = sum(float(r["byhour"]) for r in profiles) / sum(
    float(r["day"]) for r in profiles
)
check(
    3,
    f"{1 - ratio:.1%}",
    f"{sum(float(r['byhour']) > float(r['oct10']) for r in profiles)} of 60",
)
for arm in ("day", "byhour"):
    rows = [r for r in table("20261214_hourly_sediment/histories") if r["arm"] == arm]
    check(3, f"{sum(int(r['events']) for r in rows):,}")
multi = [
    r
    for r in table("20261214_hourly_event/verified")
    if r["balance"] == "hourly" and int(r["ofes"]) > 1
]
larger = sum(
    float(r["sed_leave_kg_m_hourly_total"]) > float(r["sed_leave_kg_m_prior_total"])
    for r in multi
)
check(3, f"{larger} of {len(multi)}")
sample = next(r for r in multi if r["id"] == "1143")
check(
    3,
    f"{float(sample['sed_leave_kg_m_prior']):.3f}",
    f"{float(sample['sed_leave_kg_m_hourly']):,.0f}",
)
h60 = table("20261214_hourly_event/delivery")[-1]
check(4, f"{float(h60['delivered_kg']) - float(h60['admitted_kg']):.2f}")
consumers = local("consumers")
for r in consumers:
    assert r["daily_rows"] == r["standard_parquet"] == r["agfields_parquet"] == "365"
    assert (r["weighted_routing"] == "rejected") == (r["profile"] == "paired")
assert consumers[0]["runvol"] == consumers[1]["runvol"]
check(
    4,
    f"{float(consumers[0]['peakro']):.4f}",
    f"{float(consumers[0]['runvol']):,.0f}",
    *(f"{float(r['dur']):,.0f}" for r in consumers[:2]),
)
check(4, "one event summary per day")
check(5, "double exponential", "2.67", f"{float(consumers[2]['peakro']):.3f}")
flow = local("outlet_flow")
assert [int(row["end_s"]) for row in flow] == list(range(0, 86401, 600))
stats = {row["mode"]: row for row in local("outlet_stats")}
assert set(stats) == {"daily", "hourly", "matched"}
for mode, summary in stats.items():
    q = [float(r[mode]) for r in flow]
    assert min(q) >= 0 and max(q) == float(summary["peak_m3_s"])
    assert q.index(max(q)) * 600 == int(summary["time_s"])
    volumes = [300 * (a + b) for a, b in itertools.pairwise(q)]
    assert abs(sum(volumes) - float(summary["outflow_m3"])) < 0.001
    assert abs(float(summary["residual_m3"])) < 0.005
    check(5, f"{max(q):.3f}")
    if mode != "daily":
        check(5, f"{sum(volumes[:12]):,.0f}")
    if mode != "matched":
        seconds = int(summary["time_s"])
        check(
            5, f"{seconds // 3600} h {seconds % 3600 // 60} min", f"{sum(volumes):,.0f}"
        )
    if mode == "hourly":
        by_hour = [
            float(r["q_m3_s"]) for r in local("channel") if r["duration_h"] == "6"
        ]
        assert all(
            abs(a / 600 - b) < 1e-6 for a, b in zip(volumes, by_hour, strict=True)
        )
assert stats["hourly"]["inflow_m3"] == stats["matched"]["inflow_m3"]
assert flow[0]["hourly"] == flow[0]["matched"]
delay = int(stats["matched"]["time_s"]) - int(stats["hourly"]["time_s"])
change = float(stats["hourly"]["outflow_m3"]) / float(stats["daily"]["outflow_m3"]) - 1
check(5, f"{delay // 60} minutes later", f"{change:.1%}")
for path in (
    "examples/run-files/pw0.run.toml",
    "src/continuous/hourly.rs",
    "src/continuous/erosion.rs",
    "src/pass_store.rs",
    "src/channel_storage.rs",
):
    evidence(path)
assert files == {e["path"]: e["sha256"] for e in manifest["evidence"]}
for path, sha in manifest["local_evidence"].items():
    assert digest((here / path).read_bytes()) == sha, path
print(
    f"Checked {len(pages)} pages, {len(links)} link targets and {len(files)} model files."
)
print("Draft SHA256", digest(pdf.read_bytes()))
