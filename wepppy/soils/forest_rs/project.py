"""Publish R7 evidence separately from the effective Disturbed specialization."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from wepp_runner.forest_release import digest

from . import evidence, profiles

MAPPING = (
    Path(__file__).resolve().parents[2] / "wepp/management/data/disturbed-oss-v1.json"
)


def assignment(selection, mapping):
    """Use the effective management chosen by the existing Armored Bare policy."""
    selected, effective = selection["selected"], selection["effective"]
    if selected not in mapping or effective not in mapping:
        raise ValueError("Unknown Disturbed management")
    if selected != effective and (selected, effective, selection["authority"]) != (
        "31",
        "998",
        "armored_bare",
    ):
        raise ValueError("Only screened natural Bare may be remapped to Armored Bare")
    if selection["authority"] not in ("manual", "landcover", "armored_bare"):
        raise ValueError("Missing management authority")
    return mapping[effective]["DisturbedClass"]


def build(
    directory, hills, units, inventory, lookup_path, raster_sha256, *, saturation, frost
):
    _build(
        directory,
        hills,
        units,
        inventory,
        lookup_path,
        raster_sha256,
        saturation=saturation,
        frost=frost,
        stage=evidence.stage,
    )


def _build(
    directory,
    hills,
    units,
    inventory,
    lookup_path,
    raster_sha256,
    *,
    saturation,
    frost,
    stage,
):
    from wepppy.nodb.mods.disturbed.disturbed import (
        lookup_disturbed_class,
        read_disturbed_land_soil_lookup,
    )
    from wepppy.wepp.soils.utils import simple_texture

    directory.mkdir()
    mapping = json.loads(MAPPING.read_bytes())
    lookup = read_disturbed_land_soil_lookup(str(lookup_path))
    lookup_sha = digest(lookup_path)
    rows = []
    for hill, planes in hills.items():
        base = directory / f"p{hill}.base.yaml"
        footprints = [(p["area_m2"], p["weights_m2"]) for p in planes]
        receipt = stage(
            base,
            footprints,
            units,
            inventory.catalog,
            saturation=saturation,
            frost=frost,
            raster_sha256=raster_sha256,
        )
        doc = json.loads(base.read_bytes())
        receipt_sha = evidence.digest(receipt)
        pending = []
        for index, (plane, ofe) in enumerate(zip(planes, doc["ofes"], strict=True), 1):
            label = assignment(plane, mapping)
            mineral = ofe["mineral"]
            if mineral is None:
                if receipt["schema"] != "forest-evidence-v2":
                    raise ValueError("Fully exposed OFE needs R8 sediment review")
            else:
                top = mineral["layers"][0]
                texture = simple_texture(clay=top["clay_pct"], sand=top["sand_pct"])
                key = lookup_disturbed_class(label)
                replacements = lookup.get((texture, key))
                if replacements is None and key == "armored bare":
                    raise ValueError("Missing Armored Bare soil lookup")
                if replacements is not None:
                    ofe["specialization"] = profiles._specialization(
                        {
                            "sol_ver": 7778,
                            "land_use": label,
                            "texture": texture,
                            "lookup_class": key,
                            "replacements": replacements,
                        }
                    )
            pending.append(
                {
                    "hillslope_id": int(hill),
                    "ofe": index,
                    "mukey": ofe["source_key"],
                    "rock_area_fraction": ofe["rock_area_fraction"],
                    "landuse": plane["effective"],
                    "selected": plane["selected"],
                    "authority": plane["authority"],
                    "base_sha256": receipt["base_sha256"],
                    "evidence_sha256": receipt_sha,
                    "mapping_sha256": inventory.mapping_sha,
                    "lookup_sha256": lookup_sha,
                }
            )
        evidence.publish(directory / f"p{hill}.soil.yaml", doc)
        soil_sha = evidence.digest(doc)
        rows.extend(dict(row, soil_sha256=soil_sha) for row in pending)
    pq.write_table(pa.Table.from_pylist(rows), directory / "soils.parquet")
