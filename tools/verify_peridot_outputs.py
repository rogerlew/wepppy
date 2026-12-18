"""Exercise the installed Peridot executables on disposable copies of upstream fixtures."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from osgeo import gdal

from peridot_release import ROOT, check

FIXTURES = Path("/workdir/peridot/tests/fixtures")


def verify(run: Path) -> dict:
    gdal.UseExceptions()
    commit = check(ROOT)
    topaz = run / "topaz"
    wbt = run / "wbt"
    shutil.copytree(FIXTURES / "watershed_abstraction/mdobre-scarce-belch/dem", topaz / "dem")
    shutil.copytree(FIXTURES / "wbt/amiss-polyhedron/dem", wbt / "dem")
    commands = ROOT / "bin"
    subprocess.run([commands / "abstract_watershed", topaz, "--skip-flowpaths"], check=True)
    subprocess.run([commands / "wbt_abstract_watershed", wbt, "--bieger2015-widths"], check=True)
    counts = {}
    for path, tables in [
        (topaz, ["channels", "hillslopes"]),
        (wbt, ["channels", "hillslopes", "flowpaths"]),
    ]:
        for table in tables:
            data = pd.read_parquet(path / "watershed" / f"{table}.parquet")
            if data.empty or data[["centroid_lon", "centroid_lat"]].isna().any().any():
                raise ValueError(f"Empty table or missing centroid in {path.name}/{table}")
            counts[f"{path.name}/{table}"] = len(data)

    watershed = wbt / "watershed"
    features = json.loads((watershed / "channels.geojson").read_text())["features"]
    (outlet,) = [f["properties"] for f in features if f["properties"]["topaz_id"] == 24]
    slope = (watershed / "slope_files/channels.slp").read_text().splitlines()[-3]
    # amiss-polyhedron outlet has 2316 upstream 30 m cells.
    if outlet["areaup"] != 2084400 or slope.split()[1] != "1.7":
        raise ValueError("Unexpected outlet area or Bieger channel width")

    # One synthetic field covering all hillslope cells.
    dem = wbt / "dem/wbt"
    fields = wbt / "ag_fields"
    fields.mkdir()
    source = gdal.Open(str(dem / "subwta.tif"))
    grid = source.ReadAsArray()
    field = gdal.GetDriverByName("GTiff").CreateCopy(str(fields / "field_boundaries.tif"), source)
    hillslopes = grid > 0
    hillslopes[hillslopes] = grid[hillslopes] % 10 != 4
    field.GetRasterBand(1).WriteArray(hillslopes.astype("int32"))
    field = None
    subprocess.run([commands / "sub_fields_abstraction", wbt], check=True)
    out = fields / "sub_fields"
    detail = out / "connectivity.json"
    subprocess.run(
        [
            commands / "subfield_channel_connectivity",
            "--sub-field-map", out / "sub_field_id_map.tif",
            "--subwta", dem / "subwta.tif",
            "--wbt-flovec", dem / "flovec.tif",
            "--out-json", out / "summary.json",
            "--out-subfields-json", detail,
        ],
        check=True,
    )
    report = json.loads(detail.read_text())
    summary = json.loads((out / "summary.json").read_text())
    if summary["metrics"] != report["metrics"] or report["metrics"]["direct_channel_outlet_cells"] != 145:
        raise ValueError("Unexpected direct channel connectivity")
    counts["fields"] = len(pd.read_csv(out / "fields.csv"))
    counts["field_flowpaths"] = len(pd.read_csv(out / "field_flowpaths.csv"))
    if not (counts["fields"] == len(report["subfields"]) == report["metrics"]["subfields_total"] == 17):
        raise ValueError("Subfield and connectivity results disagree")
    if not (counts["field_flowpaths"] == counts["wbt/flowpaths"] == 2291 and counts["wbt/channels"] == 7):
        raise ValueError("Unexpected fixture flowpath or channel count")
    return {"source_commit": commit, "rows": counts, "connectivity": report["metrics"]}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(verify(Path(tmp)), indent=2))
