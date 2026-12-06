"""Join current Palouse management to generated SSURGO soil during hillslope prep."""
from __future__ import annotations


def hillslope_tillage(wepp, soils) -> dict:
    """Resolve management once per prep, including assignments in Omni children."""
    from wepppy.nodb.core.soils import SoilsMode

    if soils.mode not in (SoilsMode.Gridded, SoilsMode.Single):
        return {}
    if wepp.config_get_str("landuse", "mapping") != "palouse-agriculture":
        return {}
    landuse = wepp.landuse_instance
    catalog = landuse._palouse_catalog()
    return {
        str(hill): catalog[str(key)].get("SoilTillage")
        for hill, key in landuse.domlc_d.items()
    }


def apply_surface_conductivity(soil, tillage: str) -> None:
    """Edit a per-hillslope in-memory copy of a generated soil before serialization."""
    if tillage == "no-till":
        return
    if tillage not in ("conventional", "mulch"):
        raise ValueError(f"Unknown Palouse soil tillage {tillage!r}")
    # Generated SSURGO carries this source label. STATSGO, built-in water/urban
    # replacements and other builders have different profile provenance.
    if "Source Data: Surgo" not in soil.obj["header"]:
        return
    if soil.datver != 7778 or len(soil.obj["ofes"]) != 1:
        raise ValueError("Palouse conductivity requires a generated single-OFE 7778 SSURGO soil")

    from wepppy.wepp.interchange._rust_interchange import require_wepppyo3_interchange

    native = require_wepppyo3_interchange("Palouse tillage conductivity", "palouse_surface_conductivity")
    horizons = soil.obj["ofes"][0]["horizons"]
    surface = [h for h in horizons if h["solthk"] <= 200]
    baseline = horizons[0]["ksat"]
    value = native.palouse_surface_conductivity(
        [(h["solthk"], h["sand"], h["clay"], h["cec"]) for h in surface],
        baseline, tillage,
    )
    for horizon in surface:
        horizon["ksat"] = value
    soil.obj["header"].append(
        f"Palouse {tillage} tillage, 0-200 mm: SSURGO {baseline:g}, applied {value:.6g} mm/h (ADR-0170)"
    )
