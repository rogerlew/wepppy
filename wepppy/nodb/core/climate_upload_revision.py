"""Sample PRISM normals and stage verified hillslope climates for an upload."""
import calendar
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform
from rasterio.windows import Window

from wepppy.climates.cligen import ClimateFile
from wepppy.nodb.core import climate_build_helpers as helpers


def _pixel(dataset, point):
    lon, lat = point
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError(f"Invalid PRISM reference or hillslope coordinates: {point}")
    x, y = transform("EPSG:4326", dataset.crs, [lon], [lat])
    return dataset.index(x[0], y[0])


def _sample(paths, point):
    normals = []
    for path in paths:
        with rasterio.open(path) as dataset:
            row, col = _pixel(dataset, point)
            if not (0 <= col < dataset.width and 0 <= row < dataset.height):
                raise ValueError(f"{point} outside {path.name} coverage")
            values = dataset.read(window=Window(col, row, 1, 1), masked=True).reshape(-1)
            if values.size != 12 or np.any(values.mask) or not np.all(np.isfinite(values)):
                raise ValueError(f"Incomplete PRISM monthly normals at {point} in {path.name}")
            normals.append(values.data.astype(float))
    ppt, high, low = normals
    if (ppt < 0).any() or (low > high).any():
        raise ValueError(f"Invalid PRISM precipitation or temperature normals at {point}")
    return normals


def _reference_paths(climate, paths, point):
    with rasterio.open(paths[0]) as dataset:
        row, col = _pixel(dataset, point)
        if 0 <= row < dataset.height and 0 <= col < dataset.width:
            return paths
        # Request a small window on the same projected grid, however far the station is.
        left, top = dataset.transform * (col - 1, row - 1)
        right, bottom = dataset.transform * (col + 2, row + 2)
        bounds = [left, bottom, right, top]
        crs = dataset.crs
        cellsize = dataset.res[0]
        grid = dataset.transform
    options = {"extent_crs": crs.to_string()}
    if int(climate.wmesque_version) == 1:
        x, y = transform(crs, "EPSG:4326", [left, right], [top, bottom])
        bounds, options = [x[0], y[1], x[1], y[0]], {}
    station_paths = []
    for path in paths:
        station = path.with_name("reference-" + path.name)
        meta = Path(str(path) + ".meta")
        variable_options = options.copy()
        if int(climate.wmesque_version) == 2 and meta.is_file():
            revision = json.loads(meta.read_text()).get("wmesque", {}).get("revision")
            variable_options["expected_revision"] = revision
        helpers.wmesque_retrieve(
            "prism/" + path.stem, bounds, str(station), cellsize,
            resample="bilinear" if path.stem == "ppt" else "cubic",
            v=climate.wmesque_version, wmesque_endpoint=climate.wmesque_endpoint, **variable_options,
        )
        with rasterio.open(station) as tile:
            # Legacy geographic requests can select a different UTM zone.
            offset = (~grid) * (tile.transform.c, tile.transform.f)
            if (tile.crs != crs or not np.allclose(tile.res, (cellsize, cellsize))
                    or not np.allclose(offset, np.round(offset), atol=1e-4, rtol=0)):
                raise ValueError("PRISM station tile is on a different grid. Use projected WMesque v2 sampling.")
        station_paths.append(station)
    return station_paths


def _validate_breakpoints(cli):
    """Check explicit event times and cumulative depths, including all-zero dry events."""
    last_time = last_depth = 0.0
    for line in cli.lines[cli.data0line:]:
        fields = line.split()
        if len(fields) != 2:
            last_time = last_depth = 0.0
            continue
        time, depth = map(float, fields)
        if not (np.isfinite(time) and np.isfinite(depth) and time >= last_time and depth >= last_depth):
            raise ValueError("Invalid breakpoint time or cumulative precipitation.")
        last_time, last_depth = time, depth


def _summary(details):
    assignments = [(row["precipitation_ratio"], key, row["month"])
                   for key, data in details.items() for row in data["months"]]
    low, high = min(assignments), max(assignments)
    message = (f"Monthly precipitation factors range from {low[0]:.3g} (hillslope {low[1]}, "
               f"{calendar.month_name[low[2]]}) to {high[0]:.3g} (hillslope {high[1]}, "
               f"{calendar.month_name[high[2]]}).")
    for key, data in details.items():
        for row in data["months"]:
            effects = []
            if row["reference_floor"] or row["hillslope_floor"]:
                effects.append("the precipitation floor was used")
            for field, label in (("repaired_days", "temperature inversions repaired"),
                                 ("rounded_dry_days", "wet days rounded to zero"),
                                 ("dewpoint_above_tmax_days", "days with dewpoint above Tmax")):
                if row[field]:
                    effects.append(f"{row[field]} {label}")
            if effects:
                return f"{message} Review hillslope {key} in {calendar.month_name[row['month']]}: " + ", ".join(effects) + "."
    return message


def stage_revision(climate, cli, stage, location):
    watershed = climate.watershed_instance
    point = (cli.lng, cli.lat) if location == "climate_file_location" else watershed.centroid
    paths = [stage / name for name in ("ppt.tif", "tmax.tif", "tmin.tif")]
    helpers._retrieve_prism_revision_tiles(climate, climate.ron_instance.map,
                                          str(paths[0]), str(paths[2]), str(paths[1]))
    ref = _sample(_reference_paths(climate, paths, point), point)
    if cli.breakpoint and (ref[0] == 0).any():
        raise ValueError("Breakpoint scaling requires positive reference precipitation in every month.")
    if cli.breakpoint:
        _validate_breakpoints(cli)
    source = cli.as_dataframe()
    months = source.mo.to_numpy(dtype=int) - 1
    dates = ["year", "mo", "da"]
    hills = list(watershed.centroid_hillslope_iter())

    def revise(item):
        key, coords = item
        filename = f"_{key}.cli"
        if filename == Path(cli.cli_fn).name:
            raise ValueError("Rename the uploaded climate file; its name is reserved for a hillslope.")
        dest = stage / filename
        hill = _sample(paths, coords)
        ratio = (hill[0] / ref[0] if cli.breakpoint else
                 np.maximum(hill[0], 0.01) / np.maximum(ref[0], 0.01))
        high, low = hill[1] - ref[1], hill[2] - ref[2]
        helpers.revise_with_normals(cli.cli_fn, cli.breakpoint, *ref, *hill, str(dest))
        try:
            output = ClimateFile(str(dest))
            if cli.breakpoint:
                _validate_breakpoints(output)
            result = output.as_dataframe()
        except (ValueError, AssertionError, IndexError) as exc:
            raise ValueError(f"Unreadable revised climate on hillslope {key}; check the reference and storm depths.") from exc
        expected_high, expected_low, _ = helpers.repair_temperature_ordering(
            source.tmax.to_numpy() + high[months], source.tmin.to_numpy() + low[months])
        if (not source[dates].equals(result[dates])
                or not np.isfinite(result[["prcp", "tmax", "tmin"]]).all().all()
                or not np.allclose(result.prcp, source.prcp * ratio[months], rtol=0, atol=0.051)
                or not np.allclose(result.tmax, expected_high, rtol=0, atol=0.051)
                or not np.allclose(result.tmin, expected_low, rtol=0, atol=0.051)
                or (result.prcp < 0).any() or (result.tmin > result.tmax).any()):
            raise ValueError(f"Invalid revised weather records on hillslope {key}")
        inverted = (source.tmax.to_numpy() + high[months] < source.tmin.to_numpy() + low[months])
        wet_rounded_dry = (source.prcp.to_numpy() > 0) & (result.prcp.to_numpy() == 0) & (ratio[months] > 0)
        above_max = result.tdew.to_numpy() > result.tmax.to_numpy()
        freezing_crossings = (source.tmax.to_numpy() > 0) != (result.tmax.to_numpy() > 0)
        intensities = np.divide(result.prcp, result.dur, out=np.zeros(len(result)), where=result.dur > 0)
        rows = []
        for i in range(12):
            days = months == i
            rows.append(dict(month=i + 1, precipitation_ratio=ratio[i], tmax_offset_c=high[i],
                             tmin_offset_c=low[i], reference_floor=bool(not cli.breakpoint and ref[0][i] < .01),
                             hillslope_floor=bool(not cli.breakpoint and hill[0][i] < .01),
                             repaired_days=int(inverted[days].sum()),
                             rounded_dry_days=int(wet_rounded_dry[days].sum()),
                             dewpoint_above_tmax_days=int(above_max[days].sum()),
                             tmax_freezing_crossings=int(freezing_crossings[days].sum()),
                             largest_daily_depth_mm=float(result.prcp[days].max()) if days.any() else None,
                             highest_depth_per_duration_mm_hr=float(intensities[days].max()) if days.any() and not cli.breakpoint else None))
        return key, filename, dict(coordinates=list(coords), normals=[a.tolist() for a in hill], months=rows)

    details, files = {}, {}
    with ThreadPoolExecutor(max_workers=helpers.NCPU) as executor:
        for key, filename, record in executor.map(revise, hills):
            details[str(key)] = record
            files[str(key)] = filename
    if not files:
        raise ValueError("Delineate hillslopes before uploading a Multiple climate.")
    with Path(cli.cli_fn).open("rb") as stream:
        source_digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = dict(reference_location=location, coordinates=list(point), source="PRISM monthly normals",
                  climate_file=Path(cli.cli_fn).name, climate_sha256=source_digest,
                  normal_fields=["precipitation_mm", "Tmax_C", "Tmin_C"],
                  normals=[a.tolist() for a in ref], hillslopes=details)
    (stage / "multiple-scaling-reference.json").write_text(json.dumps(report, allow_nan=False))
    return files, _summary(details)
