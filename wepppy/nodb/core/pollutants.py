"""POL-01 project settings. The physical deck uses the six native fields only."""
from __future__ import annotations

import math
from pathlib import Path

from wepp_runner.forest_release import RELEASE
from wepp_runner.pollutants import CONCENTRATIONS
from wepp_runner.wepp_binary_capabilities import get_pollutant_mode, pollutant_modes

CATALOG_REVISION = 1
# ADR-0184. Name and pathway coefficients in CONCENTRATIONS order.
EXAMPLES = {
    "TP": ["Total phosphorus as P", 0.003, 0.004, 0.005, 1000.0],
    "NO3_N": ["Nitrate as N", 0.5, 1.2, 0.8, 0.0],
    "NH4_N": ["Ammonium as N", 0.32, 0.07, 0, 0],
    "PO4_P": ["Phosphate as P", 0.09, 0.01, 0, 0],
    "Ca": ["Calcium", 12, 55, 0, 0],
    "Cl": ["Chloride", 8, 30, 0, 0],
    "Mg": ["Magnesium", 2, 16, 0, 0],
    "K": ["Potassium", 7, 11, 0, 0],
    "Na": ["Sodium", 4, 28, 0, 0],
    "SO4_S": ["Sulfate as S", 7, 76, 0, 0],
    "As": ["Arsenic", 0, 0, 0, 1.75],
    "Cd": ["Cadmium", 0, 0, 0, 0.135],
    "Cr": ["Chromium", 0, 0, 0, 36.8],
    "Cu": ["Copper", 0, 0, 0, 24.3],
    "Fe": ["Iron", 0, 0, 0, 37700],
    "Mn": ["Manganese", 0, 0, 0, 812.5],
    "Ni": ["Nickel", 0, 0, 0, 16.8],
    "Pb": ["Lead", 0, 0, 0, 27.7],
    "Zn": ["Zinc", 0, 0, 0, 78.15]
}
SOIL_EXAMPLES = ("As", "Cd", "Cr", "Cu", "Fe", "Mn", "Ni", "Pb", "Zn")


def _text(value, label: str) -> str:
    if not isinstance(value, str) or "\x00" in value:
        raise ValueError(f"{label} must be text.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{label} must be valid UTF-8.") from exc
    return value.strip()


def _row(item, index: int, enabled: bool) -> dict:
    label = f"Constituent {index}"
    if not isinstance(item, dict) or item.keys() - {"example", "id", "name", *CONCENTRATIONS}:
        raise ValueError(f"{label} has invalid fields.")
    key = _text(item.get("id", ""), f"{label} ID")
    name = _text(item.get("name", ""), f"{label} name")
    if enabled and not (key and name):
        raise ValueError(f"{label} needs an ID and a name.")
    example = item.get("example")
    if example is not None and (not isinstance(example, str) or example not in EXAMPLES
                                or key != example or name != EXAMPLES[example][0]):
        raise ValueError(f"{label} does not match its example.")
    row = dict(id=key, name=name, example=example)
    for field in CONCENTRATIONS:
        value = item.get(field)
        if value is None and not enabled:
            row[field] = None
            continue
        if type(value) not in (int, float):
            raise ValueError(f"{label} needs a number for {field}.")
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError(f"{label} {field} is too large.") from exc
        if not math.isfinite(value) or (enabled and value < 0):
            raise ValueError(f"{label} {field} needs a finite, nonnegative concentration.")
        row[field] = value
    return row


def normalize(panel) -> dict:
    """Normalize a raw JSON panel before any scalar/list normalization."""
    if not isinstance(panel, dict) or panel.keys() - {"enabled", "constituents", "replace_spatial"}:
        raise ValueError("Invalid pollutants settings.")
    enabled = panel.get("enabled")
    entries = panel.get("constituents")
    if type(enabled) is not bool or not isinstance(entries, list):
        raise ValueError("Pollutants requires a Boolean enabled flag and a constituent list.")
    if enabled and not entries:
        raise ValueError("Add a constituent or turn off Run pollutants.")
    rows = [_row(item, i, enabled) for i, item in enumerate(entries, 1)]
    if enabled and len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Constituent IDs must be unique.")
    result = dict(enabled=enabled, constituents=rows)
    if "replace_spatial" in panel:
        token = _text(panel["replace_spatial"], "Spatial replacement fingerprint")
        if not token:
            raise ValueError("Missing spatial replacement fingerprint.")
        result["replace_spatial"] = token
    return result


def legacy_phosphorus(binary) -> bool:
    """Keep the positional default alias for projects without an explicit release."""
    if binary in (None, "", "wepp"):
        return True
    if binary == RELEASE or not isinstance(binary, str):
        return False
    return pollutant_modes([binary])[binary] == "legacy"


def resolve(wepp, payload=None) -> dict:
    """Resolve current or proposed settings for a normal preparation."""
    proposed = payload or {}
    binary = proposed.get("wepp_bin", getattr(wepp, "wepp_bin", None))
    explicit = "pollutants" in proposed
    if explicit:
        wd = Path(getattr(wepp, "wd", None) or ".")
        if wd.match("_pups/omni/scenarios/*") or wd.match("_pups/omni/contrasts/*"):
            raise ValueError("Edit the pollutant list in the parent project.")
    empty = {"enabled": False, "constituents": []}
    if binary != RELEASE or get_pollutant_mode(binary) != "v1":
        if explicit:
            raise ValueError("The selected WEPP Exec does not support pollutants.")
        return empty
    panel = normalize(proposed["pollutants"] if explicit else getattr(wepp, "pollutants", empty))
    if not explicit:
        panel.pop("replace_spatial", None)
    if panel["enabled"] and not proposed.get("checkbox_hourly_seepage", getattr(wepp, "run_wepp_ui", False)):
        raise ValueError("Select hourly seepage under WEPP UI or turn off Run pollutants.")
    return panel


def editor_context(wepp, choices) -> dict:
    """Expose safe page state even when a saved optional draft is malformed."""
    empty = {"enabled": False, "constituents": []}
    invalid = False
    try:
        panel = normalize(getattr(wepp, "pollutants", empty))
        panel.pop("replace_spatial", None)
    except ValueError:
        panel = empty
        invalid = True
    return dict(panel=panel, modes=pollutant_modes(choices), invalid=invalid,
                examples=EXAMPLES, soil_examples=SOIL_EXAMPLES)
