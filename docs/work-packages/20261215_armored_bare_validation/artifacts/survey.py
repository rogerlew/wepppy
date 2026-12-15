"""Extract disjoint component, horizon and restriction records for audit."""

from collect import db, write

write(
    "source.csv",
    [
        "mukey",
        "cokey",
        "compname",
        "pct",
        "muname",
        "kind",
        "major",
        "mukind",
        "area",
        "cover",
        "detail",
        "phase",
        "acres",
        "aggname",
    ],
    db.execute("""SELECT m.mukey,c.cokey,c.compname,c.comppct_r,m.muname,c.compkind,c.majcompflag,m.mukind,
      l.areasymbol,c.earthcovkind1,c.earthcovkind2,c.localphase,m.muacres,a.muname
      FROM component c JOIN mapunit m USING(mukey) JOIN legend l USING(lkey)
      LEFT JOIN muaggatt a USING(mukey)"""),
)
write(
    "restrictions.csv",
    ["cokey", "reskind", "depth"],
    db.execute("SELECT cokey,reskind,resdept_r FROM corestrictions"),
)
write(
    "surface.csv",
    ["cokey", "chkey", "hzname", "master", "br", "nonbr", "textures"],
    db.execute("""SELECT h.cokey,h.chkey,h.hzname,h.desgnmaster,
      max(CASE WHEN t.rvindicator='Yes' AND t.texture='BR' THEN 1 ELSE 0 END),
      max(CASE WHEN t.rvindicator='Yes' AND t.texture!='BR' THEN 1 ELSE 0 END),
      count(t.chtgkey)
      FROM chorizon h LEFT JOIN chtexturegrp t USING(chkey)
      WHERE h.hzdept_r=0 GROUP BY h.chkey"""),
)
