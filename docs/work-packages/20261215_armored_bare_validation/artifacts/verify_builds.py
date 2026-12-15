"""Check paired cold and warm results, publication bytes and survey component identity."""

import os
import sys
from pathlib import Path

import duckdb

from wepppy.soils.ssurgo.source import read_artifact_provenance

os.chdir(sys.argv[1])
db = duckdb.connect(config={"threads": 4})
db.execute("""
CREATE TEMP TABLE paired AS
SELECT b.mukey,b.built,b.selected_cokey,b.selected_name,b.selected_pct,w.reason,
       b.sha256 AS cold_hash,w.sha256 AS warm_hash,
       b.built=w.built AND b.selected_cokey IS NOT DISTINCT FROM w.selected_cokey
       AND b.selected_name IS NOT DISTINCT FROM w.selected_name AND b.selected_pct IS NOT DISTINCT FROM w.selected_pct AS matches
FROM 'builder.csv' b FULL JOIN 'warm_builder.csv' w USING(mukey);
CREATE TEMP TABLE checked AS
SELECT p.*,u.prior,u.same_component,u.api_guarded,
       coalesce(c.rock AND c.major AND c.pct>50 AND (c.r OR c.br OR c.at_zero),false) AS matching_rock
FROM paired p JOIN 'cases.csv' u USING(mukey)
LEFT JOIN 'components.parquet' c ON p.mukey=c.mukey AND p.selected_cokey=c.cokey;
""")
assert db.execute(
    "select count(*),count_if(matches),count(distinct mukey) from paired"
).fetchone() == (349, 349, 349)
assert db.execute("select count(*) from checked").fetchone() == (349,)


def normalized(path):
    lines = path.read_bytes().splitlines(keepends=True)
    assert sum(line.startswith(b"#   Build Date:") for line in lines) == 1
    return [line for line in lines if not line.startswith(b"#   Build Date:")]


for key, status, cokey, h1, h2 in db.execute(
    "select mukey,built,selected_cokey,cold_hash,warm_hash from checked"
).fetchall():
    files = [Path(name) / f"{key}.sol" for name in ["base", "warm_base"]]
    if status == "invalid":
        assert not any(path.exists() for path in files)
        continue
    for path, digest in zip(files, [h1, h2]):
        record = read_artifact_provenance(str(path))
        if cokey is None:
            assert key == 507881 and b"'water_7778_2'" in path.read_bytes()
        else:
            assert f"# Major Component: {cokey} ".encode() in path.read_bytes()
        assert (
            record["mukey"] == key
            and record["cokey"] == cokey
            and record["soil_sha256"] == digest
        )
    assert normalized(files[0]) == normalized(files[1]), key
assert db.execute(
    "select matching_rock from checked where mukey=1652136"
).fetchone() == (True,)
assert db.execute(
    "select count_if(prior and matching_rock),count_if(same_component and matching_rock),count_if(api_guarded and matching_rock) from checked"
).fetchone() == (137, 51, 102)
assert db.execute("select count(*) from checked where built='invalid'").fetchone() == (
    138,
)
db.execute("COPY (from checked order by mukey) TO 'builds.csv' (HEADER)")
print(
    db.execute("""SELECT built,reason,count(*) n,count_if(prior) n_prior,count_if(api_guarded) n_api,
count_if(same_component) n_same,count_if(same_component and matching_rock) n_matching
FROM checked GROUP BY ALL ORDER BY built,reason""")
    .df()
    .to_string(index=False)
)
