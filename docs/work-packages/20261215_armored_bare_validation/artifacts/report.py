"""Generate auditable membership lists and measure disagreements, never field truth."""

import hashlib
import json
import os
import sys
from pathlib import Path

import duckdb

here = Path(__file__).resolve().parent
os.chdir(sys.argv[1])
first, second = [
    json.loads(Path(f).read_text()) for f in ["metadata.json", "profile_metadata.json"]
]
for key in ["release_manifest", "server_code_revision_observed"]:
    assert first[key] == second[key]
db = duckdb.connect(config={"threads": 4})
db.execute((here / "compare.sql").read_text())


def scalar(query):
    return db.execute(query).fetchone()[0]


def write(file, sql):
    db.execute(f"COPY ({sql}) TO '{file}.csv' (HEADER)")


assert (
    scalar("select count(*) from components where muname is distinct from aggname") == 0
)
assert scalar("select count(*) from live") == 1204944
assert scalar("select count(*) from differences") == 0
assert scalar("select count(*) from comparison") == 331762
assert scalar("select count(*) from comparison where prior") == 172
assert (
    scalar(
        """select count(*) from comparison where prior AND api_guarded AND corroborated AND mukey=1652136"""
    )
    == 1
)
assert (
    scalar(
        """select count(*) from comparison where (prior OR api_guarded) AND mukey in (1652062,1652063,1652064,1652105,1652106,1652107,417993,465510,295681,355784)"""
    )
    == 0
)
assert (
    scalar(
        """select count(*) from comparison where api_loose and not api_surface and not prior and mukey in (295681,355784)"""
    )
    == 2
)
assert scalar("""select count(*) from comparison where prior and contradictory""") == 4
assert scalar("select count(*) from comparison where api_guarded and not prior") == 0
# None of the component keys able to pass the live name gate lack profile requests.
scope = """u.name_pct>50 OR u.broad_pct>50 OR u.anchored OR u.physical_check OR u.cover_check OR
       u.mukey IN (1652105,1652106,1652107,1652062,1652063,1652064)"""
assert (
    scalar(f"select count(*) from comparison u where api_simple and not ({scope})") == 0
)
assert (
    scalar(
        f"""select count(*) from components c join comparison u using(mukey) where ({scope})"""
    )
    == 5608
)
db.execute(
    f"""create temp view assessed as select u.* from comparison u where {scope}"""
)
# Check the retained request-key digests against the exact sorted survey populations.
for table, query in {
    "component": "select mukey from comparison order by mukey",
    "chorizon": "select c.cokey from components c join assessed using(mukey) order by c.cokey",
    "corestrictions": "select c.cokey from components c join assessed using(mukey) order by c.cokey",
    "chtexturegrp": "select chkey from 'horizons.csv' where top=0 order by chkey",
}.items():
    keys = [r[0] for r in db.execute(query).fetchall()]
    chunks = [keys[i : i + 800] for i in range(0, len(keys), 800)]
    expected = sorted(
        (len(b), hashlib.sha256(str(b).encode()).hexdigest()) for b in chunks
    )
    observed = db.execute(
        """select keys,keys_sha256 from read_csv_auto(['requests.csv','profile_requests.csv'])
    where "table"=? order by 1,2""",
        [table],
    ).fetchall()
    assert expected == observed, table
assert scalar("select count(*) from comparison where same_component") == 60
assert scalar("select count(*) from comparison where same_component and prior") == 52
assert (
    scalar("select count(*) from comparison where same_component and contradictory")
    == 0
)
assert (
    scalar("select count(*) from comparison where same_component and mukey=1652136")
    == 1
)
assert (
    scalar("""select count(*) from comparison where same_component and mukey in
(1652105,1652062,417993,446072,2586481,465510,1406248,80854,81806,82662,295681,355784,464673)""")
    == 0
)
assert (
    scalar("""select count(*) from comparison where same_component and not prior and mukey in
(423342,425551,426367,426555,464212,376377,696629,2370782)""")
    == 8
)
write(
    "checks",
    """select 'all units' as measure,count(*) as n from comparison
union all select 'parsed component records',count(*) from live
union all select 'key, name or share differences',count(*) from differences
union all select 'profile map units',count(*) from assessed
union all select 'profile components',count(*) from components join assessed using(mukey)
union all select 'profile horizons',count(*) from 'horizons.csv'
union all select 'surface textures',count(*) from 'textures.csv'
union all select 'restriction kinds',count(*) from 'limits.csv'
union all select 'majority rock with incomplete share',count(*) from comparison where rock_pct>50 and not complete
union all select 'majority rock with incomplete share and physical majority',count(*) from comparison where rock_pct>50 and not complete and physical>50
union all select 'strict, no name anchor, physical majority',count(*) from comparison where strict_unit and not anchored and physical_check
union all select 'strict, anchored, fails profile check',count(*) from comparison where strict_unit and anchored and not prior
union all select 'of which no majority surface horizon',count(*) from comparison where strict_unit and anchored and not prior and missing_top_pct>50
union all select 'prior based on restriction only',count(*) from comparison where prior and major_rbr_pct=0
union all select 'prior missing majority cover',count(*) from comparison where prior and no_cover>50
union all select 'majority rock cover in strict natural units',count(*) from comparison where corroborated
union all select 'prior misses, cover corroborated, majority missing top',count(*) from comparison where corroborated and not prior and missing_top_pct>50
union all select 'prior misses, cover corroborated, physically supported',count(*) from comparison where corroborated and not prior and physical_check""",
)
methods = [
    "prior",
    "api_simple",
    "api_surface",
    "api_loose",
    "api_guarded",
    "unanchored_test",
    "same_component",
]
write(
    "metrics",
    " UNION ALL ".join(
        f"""
SELECT '{key}' AS method, count_if({key}) AS selected,
count_if({key} AND prior) AS overlap,
count_if({key} AND NOT prior) AS extra,
count_if(NOT {key} AND prior) AS missed,
count_if({key} AND barren_rock>50) AS cover_supported,
count_if({key} AND conflicting_cover>50) AS cover_conflicts,
count_if({key} AND mukind!='Consociation') AS mixed,
count_if({key} AND disturbed_name) AS extraction_risk
FROM comparison"""
        for key in methods
    ),
)
write(
    "cases",
    """select mukey,area,muname,mukind,total::int total_pct,rock_pct::int rock_pct,
physical::int surface_pct,barren_rock::int barren_rock_pct,conflicting_cover::int conflict_pct,
no_cover::int unknown_cover_pct,missing_top_pct::int missing_top_pct,
strict_unit,anchored,prior,api_simple,api_surface,api_loose,api_guarded,unanchored_test,corroborated,contradictory,same_component
from assessed order by mukey""",
)
write(
    "examples",
    """select c.mukey,c.cokey,c.area,c.muname,c.compname,c.pct,c.major,c.kind,c.cover,c.detail,
 h.hzname,h.top,t.texture AS first_texture,r.reskind,r.depth,
 u.prior,u.api_guarded,u.same_component
from components c join comparison u using(mukey)
left join 'horizons.csv' h on c.cokey=h.cokey and h.top=0
left join 'textures.csv' t on h.chkey=t.chkey
left join 'restrictions.csv' r on c.cokey=r.cokey
where c.mukey in (1652136,1652062,1652105,54128,59735,71296,80854,81806,82662,1406248,295681,355784,417993,423342,464673,465510,446072,2586481,464212,376377,425551,426367,426555,696629,2370782)
and c.compname ilike '%outcrop%'
order by c.mukey,c.cokey,h.chkey,r.depth""",
)
