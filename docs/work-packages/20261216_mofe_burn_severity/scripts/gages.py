"""Run beside pairing.csv. Prints agency station metadata and outlet distance."""
import math
import csv
import json
import sys
from urllib.request import urlopen
from pathlib import Path

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["runid", "station", "gage_name", "gage_lon", "gage_lat", "outlet_distance_m", "source"])
for row in csv.DictReader(Path(sys.argv[1]).open()):
    url = f"https://api.waterdata.usgs.gov/ogcapi/v0/collections/monitoring-locations/items/USGS-{row['gage']}?f=json"
    with urlopen(url, timeout=30) as response:
        station = json.load(response)
    lon, lat = station["geometry"]["coordinates"][:2]
    a, b, c, d = map(math.radians, [lon, lat, float(row["lon"]), float(row["lat"])])
    hav = math.sin((d-b)/2)**2 + math.cos(b)*math.cos(d)*math.sin((c-a)/2)**2
    distance = 2 * 6371008.8 * math.asin(math.sqrt(hav))
    writer.writerow([row["runid"], row["gage"], station["properties"]["monitoring_location_name"],
                     lon, lat, round(distance, 1), url])
