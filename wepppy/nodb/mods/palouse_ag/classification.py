"""Count native CAF pixel centers inside both the watershed and class-82 cropland."""
import fiona
import numpy as np
import rasterio
from rasterio.errors import WindowError
from rasterio.features import geometry_mask, geometry_window
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_geom

CLASSES = {"annual": (11, 111), "occasional-fallow": (12, 112), "alternate-year-fallow": (13, 113)}


def classify_cropland(source, landcover, boundary, has_generic):
    counts = {name: 0 for name in CLASSES}
    if not has_generic:
        return dict(counts=counts, family=None, reason="no-generic-cropland")
    with rasterio.open(source) as aec, fiona.open(boundary) as polygons, rasterio.open(landcover) as lc:
        if not polygons.crs or not lc.crs or not aec.crs:
            raise ValueError("Palouse classification requires spatial reference metadata.")
        shapes = []
        for feature in polygons:
            geom = feature.geometry
            if geom is None or geom.type not in ("Polygon", "MultiPolygon"):
                raise ValueError("Expected polygonal watershed boundary.")
            shapes.append(transform_geom(polygons.crs, aec.crs, geom))
        if not shapes:
            raise ValueError("Empty watershed boundary.")
        try:
            window = geometry_window(aec, shapes)
        except WindowError:
            return dict(counts=counts, family="annual", reason="no-eligible-pixels")

        with WarpedVRT(lc, crs=aec.crs, transform=aec.transform, width=aec.width,
                       height=aec.height, resampling=Resampling.nearest) as aligned:
            # Bounded strips avoid materializing a regional watershed's full rectangle.
            for row in range(int(window.row_off), int(window.row_off + window.height), 256):
                height = min(256, int(window.row_off + window.height) - row)
                strip = rasterio.windows.Window(window.col_off, row, window.width, height)
                inside = geometry_mask(shapes, (height, int(window.width)), aec.window_transform(strip),
                                       invert=True, all_touched=False)
                crops = aligned.read(1, window=strip, masked=True)
                eligible = inside & (crops == 82).filled(False)
                values = aec.read(1, window=strip, masked=True)[eligible].compressed()
                histogram = np.bincount(values, minlength=256)
                for name, (stable, dynamic) in CLASSES.items():
                    counts[name] += int(histogram[stable] + histogram[dynamic])
    peak = max(counts.values())
    winners = [name for name, count in counts.items() if count == peak]
    if not peak or len(winners) > 1:
        return dict(counts=counts, family="annual", reason="tie" if peak else "no-eligible-pixels")
    return dict(counts=counts, family=winners[0], reason="plurality")
