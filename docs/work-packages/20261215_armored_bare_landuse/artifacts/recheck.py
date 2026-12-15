"""Recheck the national screen independently of land use or survey cover."""

import os
import sys
from pathlib import Path

import duckdb

source, output = [Path(arg).resolve() for arg in sys.argv[1:]]
os.chdir(source)
previous = (
    Path(__file__).resolve().parents[2] / "20261215_armored_bare_validation/artifacts"
)
db = duckdb.connect(config={"threads": 4})
audit = (previous / "audit.sql").read_text()
db.execute(audit)
db.read_csv(str(previous / "builds.csv")).create_view("builds")
db.read_csv(str(previous / "cases.csv")).create_view("cases")
db.execute("""
CREATE TEMP VIEW detection AS
SELECT u.mukey, u.muname, c.cokey, c.pct, c.r, c.br, c.at_zero
FROM units u JOIN components c USING(mukey)
WHERE u.strict_unit AND NOT u.disturbed_name
  AND c.rock AND c.major AND c.pct>50 AND (c.r OR c.br OR c.at_zero)
""")
assert db.sql("SELECT count(*),count(distinct mukey) FROM units").fetchone() == (
    331762,
    331762,
)
assert db.sql("SELECT count(*),count(distinct cokey) FROM components").fetchone() == (
    1204944,
    1204944,
)
assert db.sql("""
SELECT count(*) FROM detection FULL JOIN
 (SELECT mukey FROM cases WHERE unanchored_test) p USING(mukey)
WHERE detection.mukey IS NULL OR p.mukey IS NULL""").fetchone() == (0,)
db.execute("""
CREATE TEMP TABLE evidence AS
SELECT d.*, c.area, c.cover AS survey_cover, b.prior, b.same_component AS previous_cover_screen,
       b.selected_cokey,
       CASE WHEN b.built='invalid' THEN 'no valid soil'
            WHEN b.selected_cokey=d.cokey THEN 'match'
            ELSE 'different component' END AS base_status
FROM detection d JOIN components c USING(mukey,cokey) JOIN builds b USING(mukey)
WHERE b.matches
""")
assert db.sql("""
SELECT count(*),count(distinct mukey),count_if(prior),count_if(previous_cover_screen),
       count_if(base_status='match'),count_if(base_status='different component'),
       count_if(base_status='no valid soil'),count_if(survey_cover='Shrub cover'),
       count_if(survey_cover='Shrub cover' AND base_status='match')
FROM evidence""").fetchone() == (193, 193, 172, 60, 157, 5, 31, 6, 5)
assert db.sql("""
SELECT mukey,base_status FROM evidence WHERE mukey IN (80854,81806,82662,1406248,1652136)
ORDER BY mukey""").fetchall() == [
    (80854, "match"),
    (81806, "match"),
    (82662, "match"),
    (1406248, "no valid soil"),
    (1652136, "match"),
]
assert not db.sql(
    "SELECT * FROM evidence WHERE mukey IN (417993,446072,2586481,295681,355784,1652062,1652105)"
).fetchall()
# Survey area symbols describe this sample only. Runtime uses the run profile.
assert db.sql("""
SELECT count(*),count_if(base_status='match'),count_if(base_status='different component'),
       count_if(base_status='no valid soil')
FROM evidence WHERE left(area,2) NOT IN ('AK','HI','PR')
""").fetchone() == (182, 151, 5, 26)
# Reaggregate each counterfactual from component records and compare both IDs.
rebuild_units = audit[audit.index("CREATE TEMP TABLE units AS") :]
for cover, detail in [
    (None, None),
    ("Shrub cover", "Native shrubs"),
    ("Barren land", "Rock"),
]:
    db.execute("UPDATE components SET cover=?, detail=?", [cover, detail])
    db.execute("DROP TABLE units")
    db.execute(rebuild_units)
    assert db.sql("""
    SELECT count(*) FROM detection d FULL JOIN evidence e USING(mukey,cokey)
    WHERE d.mukey IS NULL OR e.mukey IS NULL""").fetchone() == (0,)
db.sql("SELECT * FROM evidence ORDER BY mukey").write_csv(str(output), header=True)
