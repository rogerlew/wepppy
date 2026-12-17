"""Run on wepp1 with Python 3; reads only. Redirect stdout to pairing.csv."""
import csv
import hashlib
import json
import sys
from pathlib import Path

pairs = [
    ("Gate Creek", "14163000", "ebon-singlet", "suppressive-dove"),
    ("Fish Creek", "14209700", "neat-collodion", "tweedy-coordinate"),
    ("Quartz Creek", "14162450", "proof-carbonation", "patrician-ambivalence"),
    ("North Fork Quartz Creek", "14162050", "poetic-crosier", "carved-letter"),
    ("Lookout Creek", "14161500", "uneasy-antinomian", "tough-woodshed"),
    ("Bull Creek", "14198400", "elegant-footrace", "horned-reference"),
    ("South Fork Bull Run River", "14139800", "slashing-adenopathy", "secretarial-paraphilia"),
]

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow("watershed gage layout runid project scenario config lon lat hillslope_area_m2 channels_area_m2 sbs_sources structure_sha256 coverage_noburn coverage_low coverage_moderate coverage_high burn_grass burn_shrubs".split())
for name, gage, single, multiple in pairs:
    for layout, rid in (("single", single), ("multiple", multiple)):
        root = Path("/geodata/wc1/runs") / rid[:2] / rid
        ron, ws = [json.loads((root / fn).read_text())["py/state"] for fn in ("ron.nodb", "watershed.nodb")]
        xy = ws["_outlet"]["actual_loc"]["py/tuple"]
        sources = sorted(p.name for p in (root / "disturbed").glob("*.tif")
                         if p.name not in ("baer.cropped.tif", "sbs_4class.tif") and not p.name.endswith(".wgs.tif"))
        dist = json.loads((root / "disturbed.nodb").read_text())["py/state"]
        coverage = dist.get("sbs_coverage") or {}
        structure = (root / "watershed/structure.json").read_bytes()
        writer.writerow([name, gage, layout, rid, ron["_name"], ron["_scenario"], ron["_config"],
                         *xy, ws["_sub_area"], ws["_chn_area"], "|".join(sources), hashlib.sha256(structure).hexdigest(),
                         *[coverage.get(key) for key in ("noburn", "low", "moderate", "high")],
                         dist.get("_burn_grass"), dist.get("_burn_shrubs")])
