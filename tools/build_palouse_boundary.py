"""Rebuild the regional map outline from the LFS-managed CAF raster."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.windows import Window
from shapely.geometry import MultiPoint, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "wepppy/nodb/mods/palouse_ag/data/dynamicAec_20180307.tif"
OUTPUT = ROOT / "wepppy/weppcloud/static/mods/palouse/palouse-hills.geojson"
SOURCE_SHA = "a2ca2fc893c591ae20304de6fa0b3741362c818c665277137a3caf6350c897c2"
CLASSES = (11, 12, 13, 111, 112, 113)


def source_hull():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Expected the hydrated CAF 2017 source raster")
    points = []
    with rasterio.open(SOURCE) as ds:
        # A row's first and last selected cells contain all its hull candidates.
        for offset in range(0, ds.height, 128):
            block = ds.read(1, window=Window(0, offset, ds.width, min(128, ds.height - offset)))
            selected = np.isin(block, CLASSES)
            for row in np.flatnonzero(selected.any(axis=1)):
                cols = np.flatnonzero(selected[row])
                for col in (cols[0], cols[-1] + 1):
                    for edge in (offset + row, offset + row + 1):
                        points.append(ds.transform * (col, edge))
        project = Transformer.from_crs(ds.crs, 4326, always_xy=True)
    native = MultiPoint(points).convex_hull
    return transform(project.transform, native.segmentize(100)).convex_hull


def simplified_outline(hull):
    # Local metres for regional simplification. Affine scaling preserves convexity
    # and straight edges in the longitude/latitude coordinates used by the gate.
    scale = np.array([111320 * np.cos(np.radians(hull.centroid.y)), 111320])
    origin = np.array(hull.centroid.coords[0])
    vertices = (np.array(hull.exterior.coords[:-1]) - origin) * scale
    source_metric = Polygon(vertices)
    guide = orient(source_metric.simplify(30), sign=1)
    ring = np.asarray(guide.exterior.coords)
    edges = np.diff(ring, axis=0)
    normals = np.column_stack((edges[:, 1], -edges[:, 0]))
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    # Each guide edge slides out just far enough to include every source
    # vertex. One metre covers serialization and subsegment projection error.
    offsets = [np.max(vertices @ normal) + 1 for normal in normals]
    corners = []
    for i in range(len(normals)):
        xy = np.linalg.solve(normals[[i-1, i]], [offsets[i-1], offsets[i]])
        corners.append(np.round(origin + xy / scale, 7).tolist())
    outline = Polygon(corners)
    published_metric = Polygon((np.asarray(outline.exterior.coords) - origin) * scale)
    if not (outline.is_valid and outline.equals(outline.convex_hull) and
            outline.covers(hull) and outline.area < 1.0001 * hull.area and
            len(corners) <= 64 and published_metric.hausdorff_distance(source_metric) <= 45):
        raise ValueError("Simplified boundary failed the geographic contract")
    return outline


def generate():
    hull = source_hull()
    outline = simplified_outline(hull)
    feature = {"type": "Feature", "properties": {
        "name": "Palouse Agriculture boundary", "source": SOURCE.name,
        "source_sha256": SOURCE_SHA, "classes": CLASSES,
    }, "geometry": outline.__geo_interface__}
    collection = {"type": "FeatureCollection", "features": [feature]}
    print(f"{len(hull.exterior.coords)-1} map hull vertices, "
          f"{len(outline.exterior.coords)-1} simplified, "
          f"{100*(outline.area/hull.area-1):.4f}% added area")
    return json.dumps(collection, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare against the shipped asset")
    args = parser.parse_args()
    result = generate()
    if args.check:
        if result != OUTPUT.read_text():
            raise SystemExit("Shipped boundary differs from regenerated geometry")
    else:
        OUTPUT.write_text(result)
