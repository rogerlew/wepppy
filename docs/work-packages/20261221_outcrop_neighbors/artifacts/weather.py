"""One 100-year unlocalized station sequence per contact, identical across treatments."""

import csv
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from wepppy.climates.cligen import Cligen, CligenStationsManager

d = Path(os.environ["D"])
m = CligenStationsManager("2015")
assert len(m.stations) == 2765
jobs = []
for r in csv.DictReader((d / "pairs.csv").open()):
    if not r["neighbor"]:
        continue
    s = m.get_closest_station((float(r["site_lon"]), float(r["site_lat"])))
    jobs.append((r, s, s.distance))


def weather(job):
    r, s, dist = job
    folder = d / "weather" / r["outcrop"]
    folder.mkdir(parents=True)
    Cligen(s, str(folder), cliver="5.3.2").run_multiple_year(100, randseed=12345)
    f = folder / "wepp.cli"
    data = f.read_bytes()
    lines = data.decode("latin1").splitlines()
    meta = lines[4].split()
    assert meta[4:6] == ["1", "100"] and s.par in lines[4]
    days = [l.split()[:4] for l in lines[15:] if l.strip()]
    assert len(days) == 36524 and days[-1][:3] == ["31", "12", "100"]
    annual = sum(float(l[3]) for l in days) / 100
    return dict(
        **r,
        station=s.id,
        station_name=s.desc.strip(),
        station_lon=s.longitude,
        station_lat=s.latitude,
        station_elev_m=meta[2],
        km=round(dist, 3),
        precip_mm_yr=round(annual, 4),
        cli_sha256=hashlib.sha256(data).hexdigest(),
        par_sha256=hashlib.sha256((folder / s.par).read_bytes()).hexdigest(),
    )


with ThreadPoolExecutor(5) as pool:
    rows = list(pool.map(weather, jobs))
with (d / "stations.csv").open("x") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
