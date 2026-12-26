"""Extract evidence on the exact components used in the prepared inputs."""

import csv
import os
import sqlite3
from pathlib import Path

import pandas as pd

d = Path(os.environ["D"])
db = sqlite3.connect("file:" + os.environ["DB"] + "?mode=ro&immutable=1", uri=True)
db.row_factory = sqlite3.Row
selected = pd.read_csv(d / "builds.csv").set_index("mukey")
rows = []
for site in csv.DictReader((d / "stations.csv").open()):
    for side in ["outcrop", "neighbor"]:
        k = int(site[side])
        ck = int(selected.loc[k, "cokey"])
        assert ck == int(
            site["outcrop_cokey" if side == "outcrop" else "dominant_neighbor_cokey"]
        )
        comp = dict(
            db.execute(
                """select m.muname, c.compname, c.comppct_r, c.runoff, c.hydgrp,
                       c.slope_r, c.elev_r from component c join mapunit m using(mukey)
                       where c.mukey=? and c.cokey=?""",
                (k, ck),
            ).fetchone()
        )
        horizons = db.execute(
            """select chkey,hzname,hzdept_r,hzdepb_r,ksat_r,awc_r,sandtotal_r,claytotal_r
                   from chorizon where cokey=? order by hzdept_r,chkey""",
            (ck,),
        ).fetchall()
        top = horizons[0]
        tags = [
            x[0]
            for x in db.execute(
                "select texture from chtexturegrp where rvindicator='Yes' and chkey=?",
                (top["chkey"],),
            )
        ]
        res = db.execute(
            """select reskind,resdept_r from corestrictions where cokey=? and
            reskind like '%bedrock%' and resdept_r is not null order by resdept_r""",
            (ck,),
        ).fetchall()
        surface = top["hzdept_r"] == 0 and (top["hzname"] == "R" or "BR" in tags)
        contact = 0 if surface else (res[0][1] if res else None)
        if side == "outcrop":
            assert contact == 0 and comp["compname"].strip().lower() == "rock outcrop"
        rows.append(
            dict(
                pair=site["outcrop"],
                role=side,
                mukey=k,
                cokey=ck,
                **comp,
                surface_hz=top["hzname"],
                texture="|".join(tags),
                survey_contact_cm=contact,
                restriction=res[0][0] if res else "",
                restriction_cm=res[0][1] if res else None,
                surface_ksat_um_s=top["ksat_r"],
                surface_awc=top["awc_r"],
                surface_sand=top["sandtotal_r"],
                surface_clay=top["claytotal_r"],
                last_record_cm=horizons[-1]["hzdepb_r"],
            )
        )
f = pd.DataFrame(rows)
f.to_csv(d / "survey.csv", index=False)
print(
    f.groupby("role")[
        [
            "survey_contact_cm",
            "restriction_cm",
            "surface_ksat_um_s",
            "surface_awc",
            "surface_sand",
            "surface_clay",
            "slope_r",
        ]
    ]
    .count()
    .to_string()
)
print(f.groupby(["role", "runoff"], dropna=False).size())
print(f.groupby(["role", "hydgrp"], dropna=False).size())
print(f.groupby("role")[["slope_r", "survey_contact_cm", "restriction_cm"]].median())
