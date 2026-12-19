"""Prepare the Palouse chemistry files consumed by the Forest WEPP-WQ reader."""
import json
import hashlib
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from wepppy.wepp.interchange._rust_interchange import require_wepppyo3_interchange
from wepppy.wepp.management.managements import WEPPPY_MAN_DIR
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.soils.utils import WeppSoilUtil

from wepppy.nodb.mods.palouse_ag.calibration import calibration_snapshot, denitrification, measured_initial_pools, soil_chemistry, number
from .fertilizer import chemical_management


_DATA = Path(WEPPPY_MAN_DIR) / "Palouse" / "wq"


def _replace(path: Path, text: str) -> None:
    # Replacing the directory entry also detaches files inherited by a scenario.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(text)
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def _atmosphere(years: int) -> str:
    # ADR-0161 records the WA24 wet concentrations and Palouse Hills TDep means.
    records = ["Palouse Hills atmospheric nitrogen"] * 9 + ["1"]
    for species, dry, wet in (("nitrate", 0.00139015131, 0.10925226),
                              ("ammonium", 0.00021438479, 0.13446432)):
        records.extend([species, "Constant wet concentration", "Dry kg N/ha/day then wet mg N/L",
                        str(dry), str(wet), "0", "0", "Annual values (unused with method 1)",
                        " ".join(["0"] * years)])
    return "\n".join(records) + "\n"


def _soil_layers(path: Path, expected_ofes: int = 1) -> int:
    ofes = WeppSoilUtil(str(path)).obj["ofes"]
    counts = {_layer_count(ofe, path) for ofe in ofes}
    if len(ofes) != expected_ofes or len(counts) != 1:
        raise ValueError(f"Palouse WEPP-WQ requires matching OFEs and a common soil layer count in {path.name}.")
    return counts.pop()


def _layer_count(ofe, path):
    depth = ofe["horizons"][-1]["solthk"]
    if depth < 200:
        raise ValueError(f"Unsupported Palouse soil profile below 200 mm: {path.name}")
    # input.for extends the bottom by 200 mm before capping it at 1800 mm.
    # tilage.for splits the first model layer for these Palouse treatments.
    return min(9, int(depth + 200.5) // 200) + 1


def _crop_references(runs, selected):
    references = {}
    for row in (_DATA / "cropReferenceNumbers.dat").read_text().splitlines():
        name, crop_id = row.split()
        references[name.strip("'")] = int(crop_id)
    prepared = dict(references)
    for hill_id in selected:
        _, originals = _read_prepared_management(runs / f"p{hill_id}.man")
        for alias, original in originals.items():
            source_name = re.sub(r"^OFE[0-9]+_", "", original)
            crop_id = references.get(source_name[:8])
            if crop_id is None:  # Residue-only plant definitions have no WQ crop.
                continue
            if prepared.setdefault(alias, crop_id) != crop_id:
                raise ValueError(f"Conflicting WEPP-WQ crop reference for {alias}.")
    return "".join(f"'{name}' {crop_id}\n" for name, crop_id in prepared.items())


def prepare_inputs(wepp, landuse, watershed, translator, runs: Path, soil_prefix: str, climate) -> dict:
    if landuse.source_mapping != "palouse-agriculture" or landuse.custom_mapping_relpath:
        raise ValueError("Management-owned WEPP-WQ requires Palouse Agriculture assignments.")
    from wepppy.nodb.core import forest
    if forest.selected(wepp):
        forest.require_installed(wepp)
    elif wepp.wepp_bin != "wepp_261210_wqbeta6":
        raise ValueError(
            "Select wepp_261210_wqbeta6 in WEPP Advanced Options "
            "and rerun the parent and its Agriculture scenarios."
        )
    interchange = require_wepppyo3_interchange("Palouse Gregorian HBP export", "hbp_physical_day_calendar")
    if interchange.hbp_physical_day_calendar() != "wepp-gregorian-v1":
        raise ValueError("Palouse Agriculture requires Gregorian HBP support in wepppyo3.")
    catalog = landuse.get_mapping_dict()
    selected = {}
    selected_keys = {}
    for hill in watershed._subs_summary:
        key = str(landuse.domlc_d[hill])
        if key not in catalog:
            raise ValueError(f"Hillslope {hill} has unknown Palouse treatment {key}.")
        if "FertilizerProgram" in catalog[key]:
            if wepp.multi_ofe:
                assignments = landuse.domlc_mofe_d[str(hill)]
                indices = [str(i) for i in range(1, int(watershed.mofe_nsegments[str(hill)]) + 1)]
                if set(indices) != set(assignments):
                    raise ValueError(f"Palouse landuse and watershed OFEs differ for hillslope {hill}.")
                keys = [str(assignments[index]) for index in indices]
            else:
                keys = [key]
            programs = []
            for segment in keys:
                if segment == "200":
                    programs.append(None)
                elif "FertilizerProgram" in catalog.get(segment, {}):
                    programs.append(catalog[segment]["FertilizerProgram"])
                else:
                    raise ValueError(f"Hillslope {hill} has unsupported crop or buffer management {segment}.")
            hill_id = int(translator.wepp(top=int(hill)))
            selected[hill_id] = programs
            selected_keys[hill_id] = keys

    controls = {}
    active_schedules = set()
    if selected:
        lookup, lookup_hash = calibration_snapshot(runs.parents[1])
        receipts = {}
        start, years = climate.year0, climate.input_years
        if not start or years < 1:
            raise ValueError("Palouse Agriculture needs the climate start year and simulation length.")
        _replace(runs / "cropReferenceNumbers.dat", _crop_references(runs, selected))
        for name in ("crop", "fert", "pest"):
            text = (_DATA / name).read_text(encoding="utf-8")
            if name == "crop" and lookup["grain_n_fraction"]:
                rows = text.splitlines()
                by_id = {row.split()[0]: i for i, row in enumerate(rows) if i >= 10}
                for crop_id, value in lookup["grain_n_fraction"].items():
                    fields = rows[by_id[crop_id]].split()
                    fields[15] = str(number(value, maximum=1))
                    rows[by_id[crop_id]] = " ".join(fields)
                text = "\n".join(rows) + "\n"
            _replace(runs / name, text)
        _replace(runs / "palouse.air", _atmosphere(years))
        fractions = {int(row.split()[0]): float(row.split()[2])
                     for row in (_DATA / "fert").read_text().splitlines()[10:]}
        for hill_id, programs in selected.items():
            stem = f"p{hill_id}"
            soil = runs / soil_prefix / f"{stem}.sol"
            layers = _soil_layers(soil, len(programs))
            profiles = WeppSoilUtil(str(soil)).obj["ofes"]
            receipts[stem] = {"soil_sha256": hashlib.sha256(soil.read_bytes()).hexdigest(), "ofes": []}
            records = [
                "schema_version = 1", "", "[files]", 'crop_database = "crop"',
                'pesticide_database = "pest"', 'fertilizer_database = "fert"',
                'atmospheric_deposition = "palouse.air"', "", "[denitrification]", *denitrification(lookup),
            ]
            burial = [1] + [0] * (layers - 1)
            for index, program in enumerate(programs, 1):
                schedule = f"{stem}.chmmgt" if index == 1 else f"{stem}.ofe{index}.chmmgt"
                active_schedules.add(schedule)
                if program is None:
                    program = {"level": "Unfertilized grass", "phases": [{"applications": []}]}
                _replace(runs / schedule, chemical_management(program, start, years, fractions))
                chemistry = f"{Path(schedule).stem}.chm"
                active_schedules.add(chemistry)
                profile = profiles[index - 1]["slid"]
                key = selected_keys[hill_id][index - 1]
                start_record = lookup.get("measured_starts", {}).get(stem, {}).get(str(index))
                measured = None
                if start_record is not None:
                    measured = measured_initial_pools(
                        start_record, start_year=start, soil_sha256=receipts[stem]["soil_sha256"],
                        management_sha256=hashlib.sha256((runs / f"{stem}.man").read_bytes()).hexdigest(),
                        layers=layers, key=key,
                    )
                chm = soil_chemistry(lookup, profile, key, layers, measured)
                _replace(runs / chemistry, chm)
                receipts[stem]["ofes"].append({"id": index, "profile": profile, "management": key,
                                               "chemistry_sha256": hashlib.sha256(chm.encode()).hexdigest()})
                records.extend([
                    "", "[[ofe]]", f"id = {index}", f'management = "{schedule}"',
                    f'soil_chemistry = "{chemistry}"', f"buried_residue_fractions = {burial}",
                ])
            dest = runs / f"{stem}.wq"
            text = "\n".join(records) + "\n"
            if forest.selected(wepp):
                from . import WeppWq
                text = WeppWq.forest_manifest(text)
            _replace(dest, text)
            controls[hill_id] = str(dest)

        _replace(runs / "palouse-calibration.json", json.dumps({"lookup_sha256": lookup_hash, "hillslopes": receipts}, indent=2) + "\n")
    else:
        (runs / "palouse-calibration.json").unlink(missing_ok=True)

    # Reconcile old managed hillslopes, retired delineation IDs and inherited output links.
    suffixes = ("wq", "chm", "chmmgt")
    if not forest.selected(wepp):
        suffixes += ("wq.dailyChemicals.txt", "wq.chemgraph.txt")
    for suffix in suffixes:
        for path in runs.glob(f"p[0-9]*.{suffix}"):
            ident = path.name[1:-(len(suffix) + 1)]
            if ident.isascii() and ident.isdecimal() and (int(ident) not in selected or suffix.startswith("wq.")):
                path.unlink()
    for path in runs.glob("p*.ofe*.chm*"):
        if re.fullmatch(r"p[0-9]+\.ofe[0-9]+\.chm(?:mgt)?", path.name) and path.name not in active_schedules:
            path.unlink()
    return controls
