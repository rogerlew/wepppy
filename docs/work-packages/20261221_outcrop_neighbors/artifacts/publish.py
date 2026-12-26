"""Collect compact evidence and a host-local climate archive."""

import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

import pandas as pd

d = Path(os.environ["D"])
a = Path(__file__).parent
sites = pd.read_csv(d / "sites.csv")
runs = pd.read_csv(d / "metrics.csv")
assert len(runs) == 408 and runs.closure_mm_y.notna().all()
assert len(sites) == 38 and sites.neighbor.nunique() == 38 and (sites.edge_m > 0).all()
assert (sites.test_both_q == sites.fixed_rock_bare_q).all()
features = []
for r in sites.itertuples():
    features.append(
        dict(
            type="Feature",
            geometry=dict(type="Point", coordinates=[r.site_lon, r.site_lat]),
            properties={
                k: getattr(r, k)
                for k in (
                    "outcrop",
                    "neighbor",
                    "survey",
                    "edge_m",
                    "station",
                    "station_name",
                    "station_lon",
                    "station_lat",
                    "km",
                    "precip_mm_yr",
                    "fixed_pilot_delta",
                    "fixed_same_bare_delta",
                )
            },
        )
    )
(d / "sites.geojson").write_text(
    json.dumps(
        dict(type="FeatureCollection", features=features), indent=2, allow_nan=False
    )
    + "\n"
)
for name in [
    "pairs.csv",
    "survey.csv",
    "sites.csv",
    "metrics.csv",
    "annual.csv",
    "contrasts.csv",
    "runoff.png",
    "sites.geojson",
]:
    src = d / name
    if src.suffix == ".csv":
        (a / name).write_text(src.read_text())
    else:
        shutil.copyfile(src, a / name)
with zipfile.ZipFile(
    d / "outcrop-climates.zip", "w", compression=zipfile.ZIP_DEFLATED
) as archive:
    archive.write(d / "sites.csv", "sites.csv")
    archive.write(d / "sites.geojson", "sites.geojson")
    for r in sites.itertuples():
        folder = d / "weather" / str(r.outcrop)
        for f, sha in [
            (folder / "wepp.cli", r.cli_sha256),
            (folder / (r.station + ".par"), r.par_sha256),
        ]:
            assert hashlib.sha256(f.read_bytes()).hexdigest() == sha
            archive.write(f, f"{r.outcrop}/{f.name}")
with zipfile.ZipFile(d / "outcrop-climates.zip") as archive:
    assert archive.testzip() is None and len(archive.namelist()) == 78
