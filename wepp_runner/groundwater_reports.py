"""Report accepted recharge, routed water and gauge discharge on distinct supports."""

from __future__ import annotations

import datetime as dt
import json
import struct

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from . import forest_recharge as gw
from .forest_release import digest

# GW7a field order. The replay checks these against interfaces.json.
FILES = {
    "ledger": "reach_groundwater",
    "gauge": "gauge_groundwater",
    "interval": "gauge_interval",
}
COLUMNS = {
    "ledger": "reach_id capacity_m3 opening_shallow_m3 opening_spill_m3 hill_recharge_m3 channel_recharge_m3 spring_m3 spill_admitted_m3 deep_seepage_m3 channel_intake_m3 channel_soil_return_m3 closing_shallow_m3 closing_spill_m3 shallow_residual_m3",
    "gauge": "basin_area_m2 opening_deep_aquifer_m3 deep_seepage_m3 closing_deep_aquifer_m3 deep_aquifer_residual_m3 routed_m3 gauge_m3 routed_peak_m3_s gauge_peak_m3_s sediment_kg class_kg concentration_mg_l mass_without_water basin_residual_m3",
    "interval": "start_s routed_m3 gauge_m3 sediment_kg class_kg concentration_mg_l mass_without_water",
}
TYPES = {
    "reach_id": pa.uint32(),
    "start_s": pa.uint32(),
    "mass_without_water": pa.bool_(),
    "class_kg": gw.PROJECTION.field("class_kg").type,
}


def schema(role):
    return pa.schema(
        [pa.field("date", pa.date32(), nullable=False)]
        + [
            pa.field(k, TYPES.get(k, pa.float64()), nullable=k == "concentration_mg_l")
            for k in COLUMNS[role].split()
        ],
        metadata={"schema": gw.SCHEMAS[role]},
    )


def verify(output, accepted, launch, count, inputs, router):
    """Require the expected receipt, exact routing key and complete report set."""
    receipt = json.loads((accepted / "H.recharge.json").read_bytes())
    state = json.loads((output / "groundwater.restart.json").read_bytes())
    key = gw._record(
        [
            "wepp-forest-recharge-cache-v2",
            receipt["receipt"]["sha256"],
            *(
                gw.SCHEMAS[k]
                for k in ("watershed", "channel", "ledger", "gauge", "interval")
            ),
            digest(router),
            [[role, digest(path)] for role, path in sorted(inputs.items())],
        ]
    )
    saved = state["restart"]["values"]
    if (
        len(saved) != 7
        or state["watershed"] != key
        or state["restart"] != gw._record(saved)
        or saved[:3]
        != [
            gw.SCHEMAS["restart"],
            key["sha256"],
            (launch.last + dt.timedelta(days=1)).isoformat(),
        ]
        or len(saved[3]) != count
        or len(saved[4]) != count
        or saved[6] != digest(output / "channel.replay.json")
    ):
        raise ValueError("Mismatched groundwater routing or checkpoint receipt")
    days = (launch.last - launch.first).days + 1
    tables = output / "interchange"
    for role, per_day in [("ledger", count), ("gauge", 1), ("interval", 144)]:
        file = pq.ParquetFile(tables / (FILES[role] + ".parquet"))
        if file.metadata.num_rows != days * per_day or not schema(role).equals(
            file.schema_arrow, check_metadata=True
        ):
            raise ValueError(f"Incomplete or incompatible groundwater {role} report")
    data = pq.read_table(tables / "gauge_groundwater.parquet")
    closing = data["closing_deep_aquifer_m3"][-1].as_py()
    if (
        not data["gauge_m3"].equals(data["routed_m3"])
        or not data["gauge_peak_m3_s"].equals(data["routed_peak_m3_s"])
        or struct.pack(">d", closing).hex() != saved[5]
    ):
        raise ValueError("Gauge or deep aquifer history disagrees with routing")
    result = {
        name: pc.sum(data[name]).as_py()
        for name in ("routed_m3", "deep_seepage_m3", "gauge_m3", "sediment_kg")
    }
    result["closing_deep_aquifer_m3"] = closing
    for name in ("routed_peak_m3_s", "gauge_peak_m3_s"):
        result[name] = pc.max(data[name]).as_py()
    result["concentration_mg_l"] = (
        1000 * result["sediment_kg"] / result["gauge_m3"]
        if result["gauge_m3"]
        else None
    )
    result["mass_without_water"] = pc.any(data["mass_without_water"]).as_py()
    (output / "groundwater-summary.json").write_bytes(
        gw._compact(
            dict(
                schema="wepppy-groundwater-summary-v2",
                watershed=key["sha256"],
                first=launch.first.isoformat(),
                last=launch.last.isoformat(),
                **result,
            )
        )
    )
