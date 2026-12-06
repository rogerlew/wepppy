"""Prepare the Palouse single-OFE chemistry files consumed by the Forest WEPP-WQ reader."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from wepppy.wepp.interchange._rust_interchange import require_wepppyo3_interchange
from wepppy.wepp.management.managements import WEPPPY_MAN_DIR
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.soils.utils import WeppSoilUtil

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


def _soil_layers(path: Path) -> int:
    ofes = WeppSoilUtil(str(path)).obj["ofes"]
    if len(ofes) != 1:
        raise ValueError(f"Palouse Agriculture requires a single-OFE soil: {path.name}")
    depth = ofes[0]["horizons"][-1]["solthk"]
    if depth < 200:
        raise ValueError(f"Unsupported Palouse soil profile below 200 mm: {path.name}")
    # input.for extends the bottom by 200 mm before capping it at 1800 mm.
    # tilage.for splits the first model layer for these Palouse treatments.
    return min(9, int(depth + 200.5) // 200) + 1


def _soil_chemistry(layers: int) -> str:
    records = ["Palouse soil chemistry"] * 8
    records += ["0.02", "0.5"] + ["-1"] * 9  # native coefficient defaults
    records += ["Native initialization per active Forest layer"] * 7
    for pool in ("nitrate", "ammonium", "organic N", "labile P", "organic P"):
        records.append(pool + ": " + " ".join(["-1"] * layers))
    records += ["No pesticide applications or initial residues"] * 7
    return "\n".join(records) + "\n"


def _crop_references(runs, selected):
    references = {}
    for row in (_DATA / "cropReferenceNumbers.dat").read_text().splitlines():
        name, crop_id = row.split()
        references[name.strip("'")] = int(crop_id)
    prepared = dict(references)
    for hill_id in selected:
        _, originals = _read_prepared_management(runs / f"p{hill_id}.man")
        for alias, original in originals.items():
            crop_id = references.get(original[:8])
            if crop_id is None:  # Residue-only plant definitions have no WQ crop.
                continue
            if prepared.setdefault(alias, crop_id) != crop_id:
                raise ValueError(f"Conflicting WEPP-WQ crop reference for {alias}.")
    return "".join(f"'{name}' {crop_id}\n" for name, crop_id in prepared.items())


def prepare_inputs(wepp, landuse, watershed, translator, runs: Path, soil_prefix: str, climate) -> dict:
    if wepp.multi_ofe or landuse.source_mapping != "palouse-agriculture" or landuse.custom_mapping_relpath:
        raise ValueError("Management-owned WEPP-WQ requires single-OFE Palouse Agriculture assignments.")
    if wepp.wepp_bin not in {"wepp_261202_wqbeta4", "wepp_261204_wqbeta5"}:
        raise ValueError(
            "Select wepp_261204_wqbeta5 in WEPP Advanced Options "
            "and rerun the parent and its Agriculture scenarios."
        )
    interchange = require_wepppyo3_interchange("Palouse Gregorian HBP export", "hbp_physical_day_calendar")
    if interchange.hbp_physical_day_calendar() != "wepp-gregorian-v1":
        raise ValueError("Palouse Agriculture requires Gregorian HBP support in wepppyo3.")
    catalog = landuse.get_mapping_dict()
    selected = {}
    for hill in watershed._subs_summary:
        key = str(landuse.domlc_d[hill])
        if key not in catalog:
            raise ValueError(f"Hillslope {hill} has unknown Palouse treatment {key}.")
        if "FertilizerProgram" in catalog[key]:
            selected[int(translator.wepp(top=int(hill)))] = catalog[key]["FertilizerProgram"]

    controls = {}
    if selected:
        start, years = climate.year0, climate.input_years
        if not start or years < 1:
            raise ValueError("Palouse Agriculture needs the climate start year and simulation length.")
        _replace(runs / "cropReferenceNumbers.dat", _crop_references(runs, selected))
        for name in ("crop", "fert", "pest"):
            _replace(runs / name, (_DATA / name).read_text(encoding="utf-8"))
        _replace(runs / "palouse.air", _atmosphere(years))
        fractions = {int(row.split()[0]): float(row.split()[2])
                     for row in (_DATA / "fert").read_text().splitlines()[10:]}
        for hill_id, program in selected.items():
            stem = f"p{hill_id}"
            layers = _soil_layers(runs / soil_prefix / f"{stem}.sol")
            _replace(runs / f"{stem}.chm", _soil_chemistry(layers))
            _replace(runs / f"{stem}.chmmgt", chemical_management(program, start, years, fractions))
            records = (["Palouse Agriculture WEPP-WQ"] * 6 + ["crop", "pest", "fert"]
                       + ["Atmospheric deposition"] * 3 + ["palouse.air"]
                       + ["Number of OFEs"] * 3 + ["1"] + ["Management, soil and buried residue"] * 3
                       + [f"{stem}.chmmgt", f"{stem}.chm", " ".join(["1"] + ["0"] * (layers - 1))])
            dest = runs / f"{stem}.wq"
            _replace(dest, "\n".join(records) + "\n")
            controls[hill_id] = str(dest)

    # Reconcile old managed hillslopes, retired delineation IDs and inherited output links.
    for suffix in ("wq", "chm", "chmmgt", "wq.dailyChemicals.txt", "wq.chemgraph.txt"):
        for path in runs.glob(f"p[0-9]*.{suffix}"):
            ident = path.name[1:-(len(suffix) + 1)]
            if ident.isascii() and ident.isdecimal() and (int(ident) not in selected or suffix.startswith("wq.")):
                path.unlink()
    return controls
