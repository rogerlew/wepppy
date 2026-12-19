"""WEPP-Forest v1 hillslope tracer input, independent of the project UI."""
from __future__ import annotations

import json
import math
import tomllib



SCHEMA = "wepp-forest-pollutants-v1"
CONCENTRATIONS = ("surface_mg_l", "lateral_mg_l", "baseflow_mg_l", "sediment_mg_kg")
_FIELDS = {"id", "name", *CONCENTRATIONS}


def validate_panel(rows: list[dict]) -> list[dict]:
    """Return native fields in the same case-sensitive ID order as Forest."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Add at least one pollutant constituent")
    by_id = {}
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != _FIELDS:
            raise ValueError(f"Pollutant row {index} requires id, name and four concentrations")
        for field in ("id", "name"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(f"Pollutant row {index} requires a nonblank {field}")
            row[field].encode("utf-8")  # Reject unpaired surrogates before writing any inputs.
        key = row["id"]
        if key in by_id:
            raise ValueError(f"Duplicate pollutant ID {key}")
        native = {"id": key, "name": row["name"]}
        for field in CONCENTRATIONS:
            value = row[field]
            try:
                valid = type(value) in (float, int) and math.isfinite(value) and value >= 0
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError(f"Pollutant {key} requires a finite nonnegative {field}")
            native[field] = float(value)
        by_id[key] = native
    return [by_id[key] for key in sorted(by_id)]


def parse_panel(raw: bytes) -> list[dict]:
    try:
        document = tomllib.loads(raw.decode("utf-8"))
    except RecursionError as exc:
        raise ValueError("Excessive pollutant TOML nesting") from exc
    if document.keys() != {"schema", "constituent"} or document.get("schema") != SCHEMA:
        raise ValueError(f"Expected {SCHEMA} and constituent entries only")
    return validate_panel(document["constituent"])


def panel_text(rows: list[dict]) -> str:
    panel = validate_panel(rows)
    # TOML basic strings share JSON's escapes except for a literal DEL.
    # toml.dumps rewrites literal backslash-x and nonbreaking spaces.
    lines = [f'schema = "{SCHEMA}"']
    for row in panel:
        lines.append("[[constituent]]")
        for key, value in row.items():
            literal = json.dumps(value, ensure_ascii=False).replace(chr(127), r"\u007f")
            lines.append(f"{key} = {literal}")
        lines.append("")
    return "\n".join(lines)
