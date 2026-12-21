"""Independent readback of published coordinate, climate and paired summaries."""

import json
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from wepppy.climates.cligen import CligenStationsManager

d = Path(os.environ["D"])
a = Path(__file__).parent
sites = pd.read_csv(a / "sites.csv").set_index("outcrop")
stations = CligenStationsManager("2015").stations
lon, lat = np.deg2rad([(s.longitude, s.latitude) for s in stations]).T
annual = pd.read_csv(a / "annual.csv", index_col="year")
assert annual.shape == (100, 408)
assert annual.index.tolist() == list(range(1, 101))
evidence = pd.read_csv(a / "survey.csv").set_index(["pair", "role"])
assert len(evidence) == 76
with zipfile.ZipFile(d / "outcrop-climates.zip") as z:
    assert z.testzip() is None
    assert z.read("sites.csv") == (a / "sites.csv").read_bytes()
    assert len(json.loads(z.read("sites.geojson"))["features"]) == 38
    for k, row in sites.iterrows():
        x, y = np.deg2rad([row.site_lon, row.site_lat])
        angular = (
            np.sin((y - lat) / 2) ** 2
            + np.cos(y) * np.cos(lat) * np.sin((x - lon) / 2) ** 2
        )
        assert stations[angular.argmin()].id == row.station
        record = z.read(f"{k}/wepp.cli").decode("latin1").splitlines()[15:]
        dates = [tuple(map(int, l.split()[:3])) for l in record if l.strip()]
        assert len(dates) == len(set(dates)) == 36524
        assert {v[2] for v in dates} == set(range(1, 101))
        for side in ("outcrop", "neighbor"):
            assert evidence.loc[(k, side), "mukey"] == (
                k if side == "outcrop" else row.neighbor
            )
        # A 100 by 10 m plane gives 1 m³ of runoff for each mm.
        for case in ("outcrop-998", "outcrop-31", "neighbor-31", "neighbor-998"):
            key = f"{k}-{case}"
            flow = pd.read_parquet(
                d / "hills" / key / "out/interchange/H.pass.parquet",
                columns=["year", "runvol"],
            )
            assert np.allclose(
                flow.groupby("year").runvol.sum(), annual[key], rtol=1e-6, atol=1e-6
            )
        for tag, code in [("pilot", 998), ("same_bare", 31)]:
            paired = annual[f"{k}-outcrop-{code}"] - annual[f"{k}-neighbor-31"]
            assert abs(paired.mean() - row[f"fixed_{tag}_delta"]) < 0.001
print(
    "Verified 38 station choices, paired climate records and 152 fixed-grade runoff series."
)
