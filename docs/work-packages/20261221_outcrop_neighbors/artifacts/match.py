"""One actual polygon contact per outcrop, before examining soil properties."""

import csv
import hashlib
import os
import sqlite3
from pathlib import Path

import shapely as sh
from pyproj import Geod

D = Path(os.environ["D"])
db = sqlite3.connect("file:" + os.environ["DB"] + "?mode=ro&immutable=1", uri=True)
geod = Geod(ellps="WGS84")
catalog = {
    int(r["mukey"]): int(r["cokey"])
    for r in csv.DictReader(
        open("wepppy/nodb/mods/disturbed/data/ssurgo_outcrop_20261001.csv")
    )
}
prior = Path("docs/work-packages/20261215_armored_bare_validation/artifacts/builds.csv")
eligible = {
    int(r["mukey"])
    for r in csv.DictReader(prior.open())
    if r["matching_rock"] == "true"
}
areas = {
    key: db.execute(
        "select areasymbol from mupolygon where mukey=?", (key,)
    ).fetchone()[0]
    for key in sorted(catalog.keys() & eligible)
}
order = sorted(
    (k for k in areas if areas[k][:2] not in ("HI", "PR", "AK")),
    key=lambda k: (
        k != 1652136,
        hashlib.sha256(f"outcrop-20261221-{k}".encode()).digest(),
    ),
)
sites = []
for n in (2, 5):
    for k in order:
        if len(sites) < 48 and areas[k][:n] not in {areas[x][:n] for x in sites}:
            sites.append(k)
print("sampling", len(catalog), len(areas), len(order), len(sites), flush=True)


def geom(blob):
    offset = 8 + (0, 32, 48, 48, 64)[(blob[3] >> 1) & 7]
    return sh.from_wkb(blob[offset:])


def match(k):
    area = areas[k]
    blob = db.execute("select shape from mupolygon where mukey=?", (k,)).fetchone()[0]
    rock = max(geom(blob).geoms, key=lambda g: abs(geod.geometry_area_perimeter(g)[0]))
    assert rock.is_valid
    possible = []
    for other, data in db.execute(
        "select mukey,shape from mupolygon where areasymbol=? and mukey<>?", (area, k)
    ):
        parts = sh.get_parts(geom(data))
        touching = sh.STRtree(parts).query(rock, predicate="touches")
        if not len(touching):
            continue
        comps = db.execute(
            "select compname,compkind,majcompflag,comppct_r,cokey from component where mukey=? order by comppct_r desc,cokey",
            (other,),
        ).fetchall()
        if not comps or any("outcrop" in str(c[0]).lower() for c in comps):
            continue
        name, kind, major, pct, ck = comps[0]
        if major != "Yes" or kind in (None, "Miscellaneous area") or not pct:
            continue
        for ix in touching:
            soil = parts[ix]
            border = sh.intersection(rock.boundary, soil.boundary)
            merged = sh.line_merge(border)
            if merged.is_empty:
                continue
            arc = max(sh.get_parts(merged), key=geod.geometry_length)
            length = geod.geometry_length(arc)
            if length > 0:
                possible.append((length, other, ck, arc, soil))
    row = dict(
        outcrop=k,
        outcrop_cokey=catalog[k],
        survey=area,
        eligible_contacts=len(possible),
    )
    if not possible:
        return row
    length, other, ck, arc, soil = max(possible, key=lambda r: (r[0], -r[1]))
    point = arc.interpolate(0.5, normalized=True)
    assert point.distance(rock.boundary) < 1e-9 and point.distance(soil.boundary) < 1e-9
    row.update(neighbor=other, dominant_neighbor_cokey=ck, edge_m=round(length, 2))
    for tag, p in [
        ("site", point),
        ("rock", rock.representative_point()),
        ("soil", soil.representative_point()),
    ]:
        row[tag + "_lon"] = round(p.x, 8)
        row[tag + "_lat"] = round(p.y, 8)
    return row


with (D / "pairs.csv").open("x") as f:
    for i, k in enumerate(sites):
        r = match(k)
        if not i:
            w = csv.DictWriter(f, fieldnames=list(r))
            w.writeheader()
        w.writerow(r)
        f.flush()
        print(i, k, areas[k], r.get("neighbor"), flush=True)
