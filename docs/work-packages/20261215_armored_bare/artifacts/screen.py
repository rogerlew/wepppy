"""Read-only national component screen and Blackwood overlap audit."""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

db = Path(
    "/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg"
)
project = Path("/wc1/runs/th/throbbing-sylvan")
sql = """
WITH c AS (
  SELECT mukey, cokey, comppct_r AS pct,
         lower(trim(compname)) = 'rock outcrop' AS named,
         compkind = 'Miscellaneous area' AS misc,
         majcompflag = 'Yes' AS major
  FROM component
), stats AS (
  SELECT mukey, count(*) AS n,
         count(DISTINCT cokey) = count(*) AND
         count(pct) = count(*) AND min(pct) >= 0 AND
         max(pct) <= 100 AND sum(pct) = 100 AS complete,
         sum(CASE WHEN named THEN pct ELSE 0 END) AS exact_pct,
         sum(CASE WHEN named AND misc THEN pct ELSE 0 END) AS rock_pct,
         max(CASE WHEN named AND misc AND major THEN 1 ELSE 0 END) AS major_rock,
         sum(CASE WHEN major THEN 1 ELSE 0 END) AS majors,
         count(major) = count(*) AS flags
  FROM c GROUP BY mukey
)
SELECT m.mukey, m.muname, m.mukind, s.n, s.complete, s.exact_pct, s.rock_pct, s.major_rock, s.majors, s.flags FROM mapunit m
LEFT JOIN stats s USING (mukey)
"""
with sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True) as conn:
    units = pd.read_sql_query(sql, conn)
units = units.set_index("mukey", verify_integrity=True)
name = units.muname.str.contains("outcrop", case=False, na=False)
any_rock = units.rock_pct > 0
major = units.major_rock == 1
majority = (units.complete == 1) & (units.rock_pct > 50)
candidate = (
    majority
    & major
    & (units["flags"] == 1)
    & (units.majors == 1)
    & (units.mukind == "Consociation")
)
anchored = units.muname.str.strip().str.match(r"(?i)^rock outcrop(?:,|$)", na=False)
proxy = (units.complete == 1) & (units.exact_pct > 50) & anchored
print("units", len(units), "components", int(units.n.sum()))
for label, test in [
    ("map name contains outcrop", name),
    ("exact component name", units.exact_pct > 0),
    ("exact and miscellaneous", any_rock),
    ("major rock", major),
    ("complete and majority rock", majority),
    ("strict candidate", candidate),
    ("exact majority and anchored map name", proxy),
    ("proxy outside strict", proxy & ~candidate),
    ("strict outside proxy", candidate & ~proxy),
    ("strict and anchored", candidate & anchored),
    (
        "strict with quarry in map name",
        candidate & units.muname.str.contains("quarr", case=False, na=False),
    ),
    ("strict absent from map name", candidate & ~name),
    (
        "map name match with <=50% rock and complete",
        name & (units.complete == 1) & (units.rock_pct <= 50),
    ),
    (
        "exact >50% complete without kind test",
        (units.complete == 1) & (units.exact_pct > 50),
    ),
]:
    print(label, int(test.sum()))
layers = []
reference = None
for path in ["dem/wbt/subwta", "landuse/nlcd", "soils/ssurgo"]:
    with rasterio.open(project / (path + ".tif")) as ds:
        grid = (ds.shape, ds.crs, ds.transform)
        if layers:
            assert grid == reference
        reference = grid
        layers.append(ds.read(1, masked=True))
sub, cover, soil = layers
land = pd.read_parquet(project / "landuse/landuse.parquet")
profiles = pd.read_parquet(project / "soils/soils.parquet")
hills = land.merge(profiles, on=["topaz_id", "wepp_id"], validate="one_to_one")
assert len(hills) == len(land) == len(profiles) == 586
domain = np.isin(sub.filled(-1), hills.topaz_id)
assert not any(np.ma.getmaskarray(r)[domain].any() for r in layers)
rock = np.isin(soil.data, units.index[candidate])
bare = cover.data == 31
keys = np.unique(soil.data[domain])
print("unmatched keys", np.setdiff1d(keys, units.index))
print("strict keys", np.intersect1d(keys, units.index[candidate]))
print(
    units.loc[
        units.index.isin(keys) & any_rock, ["muname", "rock_pct", "major_rock"]
    ].to_string(index_names=False)
)
print(
    "covered hillslope cells, barren, rock unit, both",
    domain.sum(),
    (domain & bare).sum(),
    (domain & rock).sum(),
    (domain & rock & bare).sum(),
)
print("rock unit by cover", np.unique(cover.data[domain & rock], return_counts=True))
print("WEPP TOPAZ key cells bare rock_unit both")
selected = []
for h in hills.sort_values("wepp_id").itertuples():
    ix = sub.data == h.topaz_id
    if (
        (ix & rock).sum() > ix.sum() / 2
        or h.key == 31
        or h.mukey.startswith("1652136-")
    ):
        print(
            h.wepp_id,
            h.topaz_id,
            h.key,
            ix.sum(),
            (ix & bare).sum(),
            (ix & rock).sum(),
            (ix & rock & bare).sum(),
        )
    if h.key == 31 and h.disturbed_class == "bare" and (ix & rock).sum() > ix.sum() / 2:
        selected.append(h.wepp_id)
print("bare and majority rock-unit footprint", selected)
assert selected == [334, 547, 556]
joint = []
for h in hills[hills.key == 31].sort_values("wepp_id").itertuples():
    ix = sub.data == h.topaz_id
    if (ix & rock & bare).sum() > ix.sum() / 2:
        joint.append(h.wepp_id)
print("majority joint footprint", joint)
assert joint == [547]
print(
    "strict without outcrop in name",
    sorted(units.loc[candidate & ~name, "muname"].unique()),
)
with sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True) as conn:
    profile = pd.read_sql_query(
        """
        SELECT c.mukey, c.cokey, c.compname, c.localphase, c.comppct_r, c.hydgrp, c.runoff,
               h.hzname, h.hzdept_r, h.hzdepb_r, h.ksat_r, t.texture, r.reskind, r.resdept_r,
               (SELECT count(*) FROM cosurffrags s WHERE s.cokey=c.cokey) AS fragment_rows
        FROM component c LEFT JOIN chorizon h ON c.cokey=h.cokey AND h.hzdept_r=0
        LEFT JOIN chtexturegrp t ON h.chkey=t.chkey AND t.rvindicator='Yes'
        LEFT JOIN corestrictions r ON c.cokey=r.cokey AND r.resdept_r=0
        WHERE c.mukey IN ("""
        + ",".join(str(int(k)) for k in units.index[candidate])
        + """)
          AND c.majcompflag='Yes'
        """,
        conn,
    )
print(profile[profile.mukey == 1652136].to_string(index=False))
print(
    "candidates with top R, top BR, zero-depth lithic restriction, group D, very high runoff, any surface fragment rows"
)
for test in [
    profile.hzname == "R",
    profile.texture == "BR",
    profile.reskind == "Lithic bedrock",
    profile.hydgrp == "D",
    profile.runoff == "Very high",
    profile.fragment_rows > 0,
]:
    print(profile.loc[test, "mukey"].nunique())
print(
    "strict, anchored and corroborated by surface bedrock",
    profile.loc[
        profile.mukey.isin(units.index[proxy])
        & (
            (profile.hzname == "R")
            | (profile.texture == "BR")
            | (profile.reskind == "Lithic bedrock")
        ),
        "mukey",
    ].nunique(),
)
