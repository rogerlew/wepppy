"""Bind AgFields plant loop assignments to WEPP's eight-character PMET lookup."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

from wepppy.wepp.management.managements import SectionType, read_management
from wepppy.wepp.management.pmetpara import _regular_destination, _replace_generated_text
from wepppy.wepp.management.utils import ManagementRotationSynth


def original_id(plant):
    return getattr(plant, "_pmet_identity", {}).get("original", plant.name)


def validate(values, ids):
    if not isinstance(values, dict):
        raise ValueError("Crop loop assignments must be an object.")
    if values and set(values) != set(ids):
        raise ValueError("Complete the PMET table for the currently mapped crop loops.")
    for loop_id, pair in values.items():
        if not isinstance(pair, dict) or set(pair) != {"kcb", "rawp"}:
            raise ValueError(f"Enter Kcb and RAWP for {loop_id}.")
        if any(type(v) not in (float, int) or abs(v) > sys.float_info.max or not math.isfinite(v) for v in pair.values()):
            raise ValueError(f"Enter finite numbers for {loop_id}.")
        if pair["kcb"] < 0 or not 0 <= pair["rawp"] <= 1:
            raise ValueError(f"{loop_id} requires Kcb ≥ 0 and RAWP between 0 and 1.")


def assign(management, values):
    for plant in management.plants:
        key = original_id(plant)
        plant._pmet_identity = {"original": key, **values[key]}


def alias(plant):
    identity = json.dumps([plant._pmet_identity, str(plant.landuse), str(plant.data), list(plant.description)], sort_keys=True)
    return "F" + hashlib.sha256(identity.encode()).hexdigest()[:7]


def bind(management):
    names = {}
    for plant in management.plants:
        target = getattr(plant, "_ag_fields_background_name", None) or alias(plant)
        if target in names.values():
            raise ValueError(f"Duplicate native crop alias {target} in synthesized management.")
        names[plant.name] = target
        plant.name = target
    ManagementRotationSynth([management])._remap_references(management, SectionType.Plant, names)
    management.setroot()


def inventory(paths):
    return {original_id(p) for path in set(paths) for p in read_management(str(path)).plants}


def write_field_table(directory, paths, values):
    path = Path(directory) / "pmetpara.txt"
    _regular_destination(path)
    if not values:
        path.unlink(missing_ok=True)
        return
    rows = {}
    for source in sorted(set(paths)):
        man = read_management(str(source))
        assign(man, values)
        for plant in man.plants:
            key = alias(plant)
            signature = (plant._pmet_identity, str(plant.landuse), str(plant.data), list(plant.description))
            if key in rows and rows[key] != signature:
                raise ValueError(f"Crop loop alias collision at {key}.")
            rows[key] = signature
    lines = [str(len(rows))]
    for i, (key, (record, *_)) in enumerate(sorted(rows.items()), 1):
        lines.append(f"{key},{record['kcb']},{record['rawp']},{i},ag_fields")
    _replace_generated_text(path, "\n".join(lines) + "\n")


def merge_parent_table(target_dir, field_dir):
    field_path = Path(field_dir) / "pmetpara.txt"
    if _regular_destination(field_path) is None:
        return
    path = Path(target_dir) / "pmetpara.txt"
    parent = table_rows(path) if _regular_destination(path) is not None else []
    fields = table_rows(field_path)
    parent_ids = {row.replace(",", " ").split()[0] for row in parent}
    if any(row.split(",")[0] in parent_ids for row in fields):
        raise ValueError("AgFields crop alias conflicts with the parent PMET table.")
    _replace_generated_text(path, "\n".join([str(len(parent) + len(fields)), *parent, *fields]) + "\n")


def table_rows(table_path):
    if _regular_destination(table_path) is None:
        raise FileNotFoundError(table_path)
    rows = table_path.read_text().splitlines()
    if not rows or int(rows[0]) != len(rows) - 1:
        raise ValueError(f"Incorrect PMET row count in {table_path}")
    names = set()
    for row in rows[1:]:
        tokens = next(csv.reader([row], skipinitialspace=True)) if "," in row else row.split(maxsplit=4)
        if len(tokens) != 5:
            raise ValueError(f"Expected five columns per PMET row in {table_path.name}.")
        name, kcb, rawp, index, _description = tokens
        if not name or len(name) > 8 or name in names or any(c.isspace() for c in name):
            raise ValueError(f"Invalid or duplicate native crop alias in {table_path.name}.")
        int(index)
        validate({name: {"kcb": float(kcb), "rawp": float(rawp)}}, [name])
        names.add(name)
    return rows[1:]


def verify_deck(management_path, table_path):
    if _regular_destination(management_path) is None:
        raise FileNotFoundError(management_path)
    pairs = {}
    for row in table_rows(table_path):
        name, kcb, rawp, *_ = row.replace(",", " ").split()
        if name in pairs:
            raise ValueError(f"Duplicate crop {name} in {table_path}")
        pairs[name] = (float(kcb), float(rawp))
    management = read_management(str(management_path))
    for plant in management.plants:
        name = plant.name[:8]
        if name not in pairs:
            raise ValueError(f"PMET table has no row for {name} in {management_path.name}")
        record = getattr(plant, "_pmet_identity", None)
        if record and pairs[name] != (record["kcb"], record["rawp"]):
            raise ValueError(f"PMET coefficients differ for {name} in {management_path.name}")


def write_deck(path, management):
    _replace_generated_text(Path(path), str(management) + "\n")
