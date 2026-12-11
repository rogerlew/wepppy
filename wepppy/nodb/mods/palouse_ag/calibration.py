"""Resolve Palouse calibration from an immutable read of the project-local lookup."""
import hashlib
import json
import math
import os
import re
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

DEFAULT_LOOKUP = Path(__file__).parent / "data/calibration.json"


def calibration_snapshot(wd):
    directory = Path(wd) / "palouse_ag"
    directory.mkdir(exist_ok=True)
    target = directory / "calibration.json"
    if not target.exists():
        # Publish a complete seed once. Another concurrent prep may win the link.
        with NamedTemporaryFile(dir=directory) as temp:
            temp.write(DEFAULT_LOOKUP.read_bytes())
            temp.flush()
            os.chmod(temp.name, 0o644)
            try:
                os.link(temp.name, target)
            except FileExistsError:
                pass
    content = target.read_bytes()
    lookup = json.loads(content)
    if lookup["schema_version"] != 1:
        raise ValueError("Unsupported Palouse calibration schema.")
    return lookup, hashlib.sha256(content).hexdigest()


def number(value, *, maximum=None):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid Palouse calibration value {value!r}")
    if maximum is not None and value > maximum:
        raise ValueError(f"Palouse calibration value exceeds {maximum}: {value}")
    return value


def denitrification(lookup):
    gas = lookup["denitrification"]
    model = gas["model"]
    if model not in ("stock", "soiln"):
        raise ValueError(f"Unsupported denitrification model {model!r}")
    return [f'model = "{model}"', f'stock_rate = {number(gas["stock_rate"])}',
            f'soiln_rate = {number(gas["soiln_rate"])}']


def soil_chemistry(lookup, profile, key, layers, measured=None):
    # The executed .sol carries the profile name for every OFE.
    row = lookup["profiles"].get(profile, {})
    treatment = row.get("managements", {}).get(key, {})
    parameters = {**lookup["soil_defaults"], **row.get("parameters", {}),
                  **treatment.get("parameters", {})}
    if parameters.keys() != {"rtn", "rtof", "cmn"}:
        raise ValueError("Expected rtn, rtof and cmn for Palouse soil chemistry.")
    lines = ["schema_version = 1", "", "[parameters]"]
    for name, value in parameters.items():
        lines.append(f"{name} = {number(value, maximum=1)}")
    pools = {**row.get("initial", {}), **treatment.get("initial", {})}
    if measured:
        pools.update(measured)
    if pools:
        lines.extend(["", "[initial]"])
    for name, values in pools.items():
        if name not in ("nitrate_n", "ammonium_n", "organic_n", "labile_p", "organic_p"):
            raise ValueError(f"Unknown Palouse initial pool {name!r}")
        if len(values) != layers:
            raise ValueError(f"Expected {layers} initial {name} values for {profile}")
        concentrations = [-1 if v == -1 else number(v) for v in values]
        lines.append(f"{name} = {concentrations}")
    return "\n".join(lines) + "\n"


def _calibrated_surface_ksat(ofe, key, lookup, catalog):
    """Apply an absolute 0–200 mm override to a qualified SSURGO segment."""
    if catalog[str(key)].get("SoilTillage") not in ("conventional", "mulch"):
        return False
    profile = lookup["profiles"].get(ofe["slid"], {})
    treatment = profile.get("managements", {}).get(str(key), {})
    if "surface_ksat_mm_h" not in treatment:
        return False
    value = number(treatment["surface_ksat_mm_h"])
    if value <= 0:
        raise ValueError("Calibrated surface conductivity must be positive in mm/h.")
    surface = [h for h in ofe["horizons"] if h["solthk"] <= 200]
    if not surface or surface[-1]["solthk"] != 200:
        raise ValueError("Palouse surface conductivity requires the 200 mm input boundary.")
    for horizon in surface:
        horizon["ksat"] = value
    return True


def apply_prepared_calibration(runs, hill_id, keys, lookup, *, source_soil=None):
    """Apply physical overrides to prepared inputs before native PMET alias generation."""
    from wepppy.wepp.management.managements import WEPPPY_MAN_DIR, load_map
    from wepppy.wepp.management.pmetpara import _read_prepared_management, _replace_generated_text
    from wepppy.wepp.soils.utils import WeppSoilUtil

    if not lookup.get("beinp") and not lookup["profiles"]:
        return
    runs = Path(runs)
    soil_path = runs / f"p{hill_id}.sol"
    soil = WeppSoilUtil(str(soil_path), compute_conductivity=False, compute_erodibilities=False,
                        max_horizons=23)
    ofes = soil.obj["ofes"]
    if len(ofes) != len(keys):
        raise ValueError(f"{soil_path.name} and Palouse assignments disagree on OFE count.")
    catalog = load_map("palouse-agriculture")
    # Stacking drops the original SSURGO header. Check the same dominant
    # source used to build the stack before applying any physical override.
    source = soil if source_soil is None else WeppSoilUtil(str(source_soil), max_horizons=23)
    if source.datver == soil.datver == 7778 and "Source Data: Surgo" in source.obj["header"]:
        source_names = {o["slid"] for o in source.obj["ofes"]}
        changed = False
        for ofe, key in zip(ofes, keys):
            if ofe["slid"] in source_names:
                changed |= _calibrated_surface_ksat(ofe, key, lookup, catalog)
        if changed:
            _replace_generated_text(soil_path, str(soil))
    path = runs / f"p{hill_id}.man"
    crop_rates = []
    for ofe, key in zip(ofes, keys):
        profile = lookup["profiles"].get(ofe["slid"], {})
        treatment = profile.get("managements", {}).get(str(key), {})
        rates = {**lookup.get("beinp", {}), **profile.get("beinp", {}), **treatment.get("beinp", {})}
        crop_rates.append(rates if "FertilizerProgram" in catalog[str(key)] else {})
    if not any(crop_rates):
        return
    man, originals = _read_prepared_management(path)
    if man.nofe != len(keys):
        raise ValueError(f"{path.name} and Palouse assignments disagree on OFE count.")
    crop_table = Path(WEPPPY_MAN_DIR) / "Palouse/wq/cropReferenceNumbers.dat"
    ids = {name.strip("'"): cid for name, cid in (line.split() for line in crop_table.read_text().splitlines())}
    plants = {p.name: p for p in man.plants}
    crops = {y.name: y.data.itype.loop_name for y in man.years}
    values = {}
    for rotation in man.man.loops:
        for year in rotation.years:
            for index, segment in enumerate(year):
                for ref in segment.manindx:
                    plant_name = crops[ref.loop_name]
                    if plant_name not in plants or not hasattr(plants[plant_name].data, "beinp"):
                        continue
                    original = originals.get(plant_name, plant_name)
                    crop_id = ids.get(re.sub(r"^OFE[0-9]+_", "", original)[:8])
                    value = crop_rates[index].get(crop_id, plants[plant_name].data.beinp)
                    if values.setdefault(plant_name, value) != value:
                        raise ValueError(f"Conflicting BEINP on shared crop definition {plant_name} in {path.name}")
    changed = False
    for name, value in values.items():
        if plants[name].data.beinp != value:
            plants[name].data.beinp = number(value)
            changed = True
    if changed:
        _replace_generated_text(path, str(man))


def measured_initial_pools(record, *, start_year, soil_sha256, management_sha256, layers, key):
    """Apportion dated areal samples using the observed native initialization geometry.

    A partially sampled model layer needs a separately documented background
    concentration for its uncovered thickness. Untouched layers use native defaults.
    """
    if (record["soil_sha256"] != soil_sha256 or record["management_sha256"] != management_sha256
            or str(record["management_key"]) != str(key)):
        raise ValueError("Measured start belongs to different soil or management inputs.")
    if date.fromisoformat(record["sample_date"]) != date(start_year, 1, 1):
        raise ValueError("Measured initialization must apply on the first simulation day.")
    if not record["site"] or not record["source"] or not record["geometry_source"]:
        raise ValueError("Measured starts require site, sample source and native geometry source.")
    bottoms = record["layer_bottom_mm"]
    density = record["layer_dry_bulk_density_mg_m3"]
    if len(bottoms) != layers or len(density) != layers:
        raise ValueError("Measured-start model geometry disagrees with the active layer count.")
    tops = [0.0, *bottoms[:-1]]
    for a, b, rho in zip(tops, bottoms, density):
        if number(b) <= a or number(rho) <= 0:
            raise ValueError("Measured-start geometry requires increasing depths and positive densities.")
    result = {}
    for pool, samples in record["intervals"].items():
        if pool not in ("nitrate_n", "ammonium_n", "organic_n", "labile_p", "organic_p"):
            raise ValueError(f"Unknown measured pool {pool}")
        covered = [0.0] * layers
        mass = [0.0] * layers
        previous_bottom = 0.0
        for sample in sorted(samples, key=lambda item: item["top_mm"]):
            top, bottom = number(sample["top_mm"]), number(sample["bottom_mm"])
            inventory = number(sample["kg_ha"])
            if top < previous_bottom or bottom <= top or bottom > bottoms[-1]:
                raise ValueError("Measured intervals overlap, are reversed or exceed soil depth.")
            previous_bottom = bottom
            for i, (a, b) in enumerate(zip(tops, bottoms)):
                overlap = max(0.0, min(b, bottom) - max(a, top))
                covered[i] += overlap
                mass[i] += inventory * overlap / (bottom - top)
        values = []
        for i, (a, b, rho) in enumerate(zip(tops, bottoms, density)):
            if covered[i] == 0:
                values.append(-1)
                continue
            thickness = b - a
            unmeasured = thickness - covered[i]
            if unmeasured > 1e-8:
                background = record.get("background_mg_kg", {}).get(pool, {}).get(str(i + 1))
                if background is None or not record.get("background_source"):
                    raise ValueError(f"Partial {pool} coverage in layer {i+1} requires a sourced background.")
                mass[i] += number(background) * rho * unmeasured / 100
            values.append(mass[i] * 100 / (rho * thickness))
        result[pool] = values
    return result
