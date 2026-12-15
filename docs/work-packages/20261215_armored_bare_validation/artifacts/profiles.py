"""Read surface evidence through the live WEPPpy extraction path."""

import json

import duckdb
from collect import client, fetch, out, receipts, ssurgo, write

db = duckdb.connect(config={"threads": 4})
db.execute(
    "CREATE VIEW c AS FROM read_parquet('" + str(out / "components.parquet") + "')"
)
db.execute("CREATE VIEW u AS FROM read_parquet('" + str(out / "units.parquet") + "')")
# Fetch complete candidate units, including minor components and negative controls.
keys = [
    r[0]
    for r in db.execute("""
 SELECT c.cokey FROM c JOIN u USING(mukey)
 WHERE u.name_pct>50 OR u.broad_pct>50 OR u.anchored OR u.physical_check OR u.cover_check OR
       u.mukey IN (1652105,1652106,1652107,1652062,1652063,1652064)
 ORDER BY c.cokey""").fetchall()
]
print("profile keys", len(keys), flush=True)
horizons = list(fetch(ssurgo._fetch_chorizon, keys, "chorizon"))
write(
    "horizons.csv",
    ["cokey", "chkey", "hzname", "top"],
    ((r[0], r[1], r[2], r[4]) for r in horizons),
)
tops = sorted(r[1] for r in horizons if r[4] == 0)
write(
    "textures.csv",
    ["chkey", "texture"],
    fetch(ssurgo._fetch_chtexturegrp, tops, "chtexturegrp"),
)
write(
    "limits.csv",
    ["cokey", "reskind"],
    fetch(ssurgo._fetch_corestrictions, keys, "corestrictions"),
)
write(
    "profile_requests.csv",
    ["table", "keys", "parsed_rows", "keys_sha256", "response_sha256", "utc"],
    receipts,
)
(out / "profile_metadata.json").write_text(json.dumps(client.metadata, indent=2) + "\n")
