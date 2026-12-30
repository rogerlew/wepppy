"""Continental coverage for offline replay and the paired Forest job."""

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import evidence, project

POLICY = "rock-mineral-v2"
MANIFEST = "06cca8cb0daaeb5e442ef71f5c4fbc4881fb3156ddf85f2d7e6ea30f824c3c2c"
GAP = "unmapped"


@dataclass(frozen=True)
class Catalog:
    pool: object
    identity: str
    source: Path
    parts: dict

    def partition(self, name):
        if name not in self.parts:
            raise ValueError("unknown coverage partition")
        raw = (self.source / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.parts[name]:
            raise ValueError(f"coverage partition drift {name}")
        return raw.decode()

    def resolve(self, name):
        """Use the verified single-map-unit projections, retaining unmodified source data."""
        text = self.partition(name)
        records = json.loads(self.pool.derive(text))
        source = {}
        for line in text.splitlines():
            tables = json.loads(line)
            key = tables["mapunit"][0]["mukey"]
            source[key] = tables
        if source.keys() != records.keys():
            raise ValueError("coverage survey identity mismatch")
        records[GAP] = json.loads(self.pool.unmapped())
        return Units(self.identity, records, source)


def catalog(directory, native, *, reverse=False):
    directory = Path(directory)
    raw = (directory / "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("unqualified coverage manifest")
    parts = json.loads(raw)["parts"]
    pool = native.SurveyCatalog.continental()
    if native.SURVEY_API_VERSION != 2 or pool.policy != POLICY:
        raise ValueError("incompatible coverage module")
    binary = project.digest(Path(native.__file__))
    result = Catalog(
        pool, evidence.digest([MANIFEST, binary, POLICY]), directory, parts
    )
    for name in reversed(parts) if reverse else parts:
        pool.add(result.partition(name))
    if pool.freeze() != 331762:
        raise ValueError("incomplete continental inventory")
    return result


@dataclass
class Units:
    identity: str
    records: dict
    source: dict

    def merge(self, other):
        if self.identity != other.identity:
            raise ValueError("mixed coverage catalogs")
        self.records.update(other.records)
        self.source.update(other.source)


def _plane(total, areas, units, saturation):
    if (
        not math.isfinite(total)
        or total <= 0
        or any(not math.isfinite(a) or a <= 0 for a in areas.values())
    ):
        raise ValueError("invalid footprint")
    areas = dict(areas)
    mapped = math.fsum(areas.values())
    if GAP in areas or (
        mapped > total and not math.isclose(mapped, total, rel_tol=1e-12)
    ):
        raise ValueError("invalid mapped area")
    if mapped < total and not math.isclose(mapped, total, rel_tol=1e-12):
        areas[GAP] = total - mapped
    candidates = []
    rock = []
    rubble = []
    for key, a in sorted(areas.items()):
        unit = units.records[key]
        if (
            unit["mukey"] != key
            or unit["policy"] != POLICY
            or unit["status"] != "candidate"
            or not 0 <= unit["rock_pct"] <= 100
            or unit["total_pct"] != 100
        ):
            raise ValueError(f"invalid coverage unit {key}")
        rock.append(a * unit["bedrock_pct"] / 100)
        rubble.append(a * unit["rubble_pct"] / 100)
        if unit["rock_pct"] < 100:
            candidates.append((a * (100 - unit["rock_pct"]) / 100, key))
    mineral_area = math.fsum(a for a, _ in candidates)
    if candidates:
        _, key = min(candidates, key=lambda c: (-c[0], c[1] == GAP, len(c[1]), c[1]))
        mineral = dict(
            units.records[key]["mineral"], initial_saturation_fraction=saturation
        )
        fraction = (
            math.fsum(areas[k] * units.records[k]["rock_pct"] / 100 for k in areas)
            / total
        )
        if not 0 <= fraction < 1:
            raise ValueError("unrepresentable mineral fraction")
    else:
        key = min(areas, key=int)
        mineral = None
        fraction = 1.0
    if not math.isclose(mineral_area + total * fraction, total, rel_tol=1e-12):
        raise ValueError("coverage lost footprint area")
    return (
        {"source_key": key, "rock_area_fraction": fraction, "mineral": mineral},
        {
            "area_m2": total,
            "weights_m2": areas,
            "leader": key if candidates else None,
            "bedrock_m2": math.fsum(rock),
            "rubble_m2": math.fsum(rubble),
            "mineral_m2": mineral_area,
        },
    )


def _stage(path, footprints, units, catalog_id, *, saturation, frost, raster_sha256):
    if (
        not footprints
        or not 0 <= saturation <= 1
        or type(frost) is not bool
        or units.identity != catalog_id
    ):
        raise ValueError("invalid coverage preparation")
    planes, rows = zip(
        *(_plane(total, areas, units, saturation) for total, areas in footprints)
    )
    base = {
        "schema": "wepp-forest-soil-v2",
        "frost_and_conductivity_adjustment": frost,
        "ofes": planes,
    }
    keys = {k for r in rows for k in r["weights_m2"]}
    receipt = {
        "schema": "forest-evidence-v2",
        "policy": POLICY,
        "base_sha256": evidence.digest(base),
        "metadata_sha256": evidence.METADATA,
        "manifest_sha256": MANIFEST,
        "catalog": catalog_id,
        "raster_sha256": raster_sha256,
        "footprints": rows,
        "units": {k: units.records[k] for k in keys},
        "source": {k: units.source[k] for k in keys if k != GAP},
    }
    evidence.publish(path.with_suffix(".evidence.json"), receipt)
    evidence.publish(path, base)
    return receipt


def build(directory, hills, units, lookup_path, raster_sha256, *, saturation, frost):
    inventory = SimpleNamespace(
        catalog=units.identity, mapping_sha=project.digest(project.MAPPING)
    )
    project._build(
        directory,
        hills,
        units,
        inventory,
        lookup_path,
        raster_sha256,
        saturation=saturation,
        frost=frost,
        stage=_stage,
    )


def _sources(tables):
    """Split a verified API batch by map unit. Several units can share a legend."""
    result = {r["mukey"]: {k: [] for k in tables} for r in tables["mapunit"]}
    legends = {r["lkey"]: r for r in tables["legend"]}
    for row in tables["mapunit"]:
        target = result[row["mukey"]]
        target["mapunit"].append(row)
        target["legend"].append(legends[row["lkey"]])

    owners = {"mukey": {key: key for key in result}}
    for name, parent, child in (
        ("component", "mukey", "cokey"),
        ("corestrictions", "cokey", None),
        ("chorizon", "cokey", "chkey"),
        ("chfrags", "chkey", None),
        ("chtexturegrp", "chkey", "chtgkey"),
        ("chtexture", "chtgkey", "chtkey"),
        ("chtexturemod", "chtkey", None),
    ):
        if child:
            owners[child] = {}
        for row in tables[name]:
            key = owners[parent][row[parent]]
            result[key][name].append(row)
            if child:
                owners[child][row[child]] = key
    return result


def resolve(groups, catalog, keys):
    """Require an exact survey response for every mapped key before filling gaps."""
    pool, identity = catalog
    if pool.policy != POLICY:
        raise ValueError("Expected the continental soil policy")
    source = {}
    for tables in groups:
        split = _sources(tables)
        if source.keys() & split.keys():
            raise ValueError("Duplicate survey map unit")
        source.update(split)
    if source.keys() != keys:
        raise ValueError("Survey keys differ from project footprints")
    records = evidence.resolve(groups, pool)
    records[GAP] = json.loads(pool.unmapped())
    return Units(identity, records, source)
