"""Publication checks for the three optional Forest tracer products.

Validate keys against independent, admitted sources. Read only the key columns
once, at publication. Subsequent consumers use the trusted generation hashes.
"""
from __future__ import annotations

import calendar
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


HILL = "pollutant.hill.parquet"
CHANNEL = "pollutant.channel.parquet"
OUTLET = "pollutant.outlet.parquet"
ROUTED = {CHANNEL, OUTLET}

# Forest 1.3.0 src/interchange/pollutants.rs
_ID = {"wepp_id": pa.int32(), "constituent_id": pa.string()}
_ANNUAL = {"year": pa.int16(), **_ID}
_DAY = {"year": pa.int16(), "julian": pa.int16(), "water_year": pa.int16(), **_ID}
_EXPORTS = {"dissolved_kg": "kg", "particulate_kg": "kg", "total_kg": "kg"}
_UNITS = {
    HILL: {"area_ha": "ha", "surface_kg": "kg", "lateral_kg": "kg", "baseflow_kg": "kg",
           **_EXPORTS, "yield_kg_ha": "kg/ha"},
    CHANNEL: {"hillslope_sediment_end_kg": "kg", "hillslope_sediment_change_kg": "kg",
              "discharge_m3": "m^3", **_EXPORTS},
    OUTLET: {"discharge_m3": "m^3", "sediment_kg": "kg", **_EXPORTS,
             "dissolved_mg_l": "mg/L", "total_mg_l": "mg/L"},
}


def _check_schema(name, schema):
    units = _UNITS[name]
    keys = _DAY if name == OUTLET else _ANNUAL
    fields = {**keys, **dict.fromkeys(units, pa.float64())}
    meta = schema.metadata or {}
    if (meta.get(b"field_definitions_version") != b"1" or meta.get(b"dataset_version") != b"1.2"
            or schema.names != list(fields)):
        raise ValueError(f"Invalid Forest schema for {name}")
    for field in schema:
        definition = field.metadata or {}
        unit = definition.get(b"units", b"")
        if (field.type != fields[field.name] or field.nullable != field.name.endswith("_mg_l")
                or not definition.get(b"description") or unit != units.get(field.name, "").encode()):
            raise ValueError(f"Invalid Forest field {name}: {field.name}")


def _coverage(tables, name, elements, panel):
    """Index each key into one byte per expected row, independent of row order."""
    source = pq.ParquetFile(tables / name)
    _check_schema(name, source.schema_arrow)
    years = pa.array(panel["years"], type=pa.int16())
    ids = pa.array(panel["ids"], type=pa.string())
    elements = pa.array(elements, type=pa.int32())
    dimensions = {"year": years, "wepp_id": elements, "constituent_id": ids}
    periods = len(years)
    if name == OUTLET:
        lengths = np.array([365 + calendar.isleap(year) for year in panel["years"]])
        offsets = lengths.cumsum() - lengths
        periods = int(lengths.sum())
    count = periods * len(ids) * len(elements)
    if not count or source.metadata.num_rows != count:
        raise ValueError(f"Unexpected Forest row count for {name}")
    seen = np.zeros(count, dtype=bool)
    columns = list(dimensions) + (["julian"] if name == OUTLET else [])
    for batch in source.iter_batches(columns=columns):
        positions = []
        for field, domain in dimensions.items():
            index = pc.index_in(batch.column(field), value_set=domain)
            if index.null_count:
                raise ValueError(f"Unknown {field} in {name}")
            positions.append(index.to_numpy())
        period, element, tracer = positions
        if name == OUTLET:
            day = batch.column("julian").to_numpy()
            if np.any((day < 1) | (day > lengths[period])):
                raise ValueError("Invalid pollutant outlet calendar day")
            period = offsets[period] + day - 1
        slots = (period.astype(np.int64) * len(elements) + element) * len(ids) + tracer
        seen[slots] = True
    if not seen.all():
        raise ValueError(f"Duplicate or missing Forest keys in {name}")


def check_hills(tables: Path, ids, panel, years: int) -> dict:
    # The ordinary pass table is already bound to the native receipt. Its footer
    # supplies the simulation calendar without decoding any hydrologic records.
    passes = pq.ParquetFile(tables / "H.pass.parquet")
    column = passes.schema_arrow.get_field_index("year")
    stats = [passes.metadata.row_group(i).column(column).statistics for i in range(passes.num_row_groups)]
    if not stats or any(not stat or not stat.has_min_max for stat in stats):
        raise ValueError("Missing Forest calendar")
    start = min(stat.min for stat in stats)
    if max(stat.max for stat in stats) != start + years - 1:
        raise ValueError("Inconsistent Forest calendar")
    metadata = {"years": list(range(start, start + years)), "ids": [row["id"] for row in panel]}
    _coverage(tables, HILL, ids, metadata)
    return metadata


def check_routed(tables: Path, panel: dict):
    # Use reach element IDs, not channel enumeration. EBE identifies the outlet.
    channels = pq.ParquetFile(tables / "loss_pw0.chn.parquet").read(columns=["wepp_id"])
    reaches = channels["wepp_id"].to_pylist()
    terminal = pq.ParquetFile(tables / "ebe_pw0.parquet").read(columns=["element_id"])
    outlets = terminal["element_id"].unique().to_pylist()
    if (None in reaches or len(set(reaches)) != len(reaches) or len(outlets) != 1
            or outlets[0] not in reaches):
        raise ValueError("Inconsistent Forest reach mapping")
    _coverage(tables, CHANNEL, reaches, panel)
    _coverage(tables, OUTLET, outlets, panel)
