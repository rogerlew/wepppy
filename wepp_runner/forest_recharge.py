"""HBP 3.0 consumer qualification. No production runner selects this profile.

Forest-RS GW2 (6dcb3050) fixes the profile, key order and interchange schema.
Only the native extension interprets pass bytes. Upstream resolves the deck
dependencies and verifies binary/sidecar provenance before preflight.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pyarrow as pa
import pyarrow.parquet as pq

from .forest_release import digest

PROFILE = {
    "major": 3,
    "minor": 0,
    "producer": "wepp-forest-rs/interval-recharge-v1",
    "day_minor": 0,
}
SCHEMAS = {
    "hill": "wepp-forest-hillslope-runfile-v2",
    "watershed": "wepp-forest-watershed-runfile-v2",
    "channel": "wepp-forest-channel-groundwater-v1",
    "projection": "wepp-forest-hill-recharge-v1",
    "ledger": "wepp-forest-reach-groundwater-v1",
    "gauge": "wepp-forest-gauge-groundwater-v1",
    "interval": "wepp-forest-gauge-interval-v1",
    "restart": "wepp-forest-recharge-restart-v1",
}
WIRE = "2603c3f6d2e39ca5ecdf4c26964def05b129ac57df706c16db07860d099c5f46"
REGISTRY = "f8f756cc25a5f7ee9184e0225402b330f3b729642a05c303038a3d2c0536e9e0"
PROJECTION = pa.schema(
    [
        pa.field("hillslope_id", pa.uint32(), nullable=False),
        pa.field("date", pa.date32(), nullable=False),
        pa.field("kind", pa.uint8(), nullable=False),
        *[
            pa.field(name, pa.float64(), nullable=False)
            for name in (
                "surface_m3",
                "lateral_m3",
                "tile_m3",
                "bottom_drainage_m3",
                "sediment_kg",
            )
        ],
        pa.field(
            "class_kg",
            pa.list_(pa.field("element", pa.float64(), nullable=False), 5),
            nullable=False,
        ),
    ],
    metadata={"schema": SCHEMAS["projection"]},
)


def _compact(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode("ascii")


def _record(values):
    return {"values": values, "sha256": hashlib.sha256(_compact(values)).hexdigest()}


def _require(label, declaration, capability, names):
    if not isinstance(declaration, dict):
        declaration = {}
    profiles = declaration.get(capability)
    schemas = declaration.get("recharge_schemas")
    if (
        not isinstance(profiles, list)
        or not any(
            isinstance(p, dict)
            and p == PROFILE
            and all(type(p[k]) is type(v) for k, v in PROFILE.items())
            for p in profiles
        )
        or not isinstance(schemas, dict)
        or any(schemas.get(name) != SCHEMAS[name] for name in names)
    ):
        raise ValueError(
            f"{label} requires HBP 3.0 and {names} support. Install matching readers."
        )


def preflight(*, writer, writer_sidecar, router, router_sidecar, extension):
    """Require both CLI declarations, their role sidecars and the installed reader."""
    for label, info in [("hill", writer), ("hill sidecar", writer_sidecar)]:
        _require(label, info, "hbp_write_profiles", ("hill", "projection"))
    for label, info in [("watershed", router), ("watershed sidecar", router_sidecar)]:
        _require(
            label,
            info,
            "hbp_read_profiles",
            ("watershed", "channel", "ledger", "gauge", "interval", "restart"),
        )
    if not all(
        callable(getattr(extension, k, None))
        for k in (
            "recharge_capabilities",
            "read_recharge_hbp",
            "read_recharge_hbp_bytes",
        )
    ):
        raise ValueError("Install wepppyo3 with HBP 3.0 read support")
    _require(
        "wepppyo3",
        extension.recharge_capabilities(),
        "hbp_read_profiles",
        ("projection",),
    )
    return extension


@dataclass(frozen=True)
class HillInputs:
    """One immutable launch identity, including all resolved input digests."""

    first: dt.date
    last: dt.date
    hills: tuple[int, ...]
    key: dict

    @classmethod
    def resolve(
        cls,
        first_year: int,
        years: int,
        writer: Path,
        inputs: dict[int, dict[str, Path]],
    ):
        first = dt.date(first_year, 1, 1)
        last = dt.date(first_year + years - 1, 12, 31)
        hills = tuple(sorted(inputs))
        if years < 1 or not hills or hills != tuple(range(1, len(hills) + 1)):
            raise ValueError("Expected a complete hill set and positive history length")
        inventory = []
        for hill, files in sorted(inputs.items()):
            if type(hill) is not int or "run" not in files:
                raise ValueError(f"Invalid hill ID or missing hill run file for {hill}")
            inventory.append([hill, [[k, digest(v)] for k, v in sorted(files.items())]])
        key = _record(
            [
                "wepp-forest-recharge-cache-v1",
                list(PROFILE.values()),
                WIRE,
                REGISTRY,
                SCHEMAS["hill"],
                SCHEMAS["projection"],
                digest(writer),
                ["wepp-gregorian-v1", first.isoformat(), last.isoformat()],
                inventory,
            ]
        )
        return cls(first, last, hills, key)

    def receipt(self, passes, projections):
        return {
            "hill": self.key,
            "receipt": _record(
                [
                    "wepp-forest-recharge-receipt-v1",
                    self.key["sha256"],
                    passes,
                    projections,
                ]
            ),
        }


def publish(root: Path, launch: HillInputs, sources, reader) -> Path:
    """Stage a whole set beside its predecessor, then replace one small pointer."""
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as scratch:
        work = Path(scratch)
        generation = work / uuid4().hex
        stage(generation, launch, sources, reader)
        dest = root / generation.name
        pointer = work / "current"
        pointer.write_text(dest.name, encoding="ascii")
        generation.rename(dest)
        os.replace(pointer, root / "current")
        return dest


def stage(generation: Path, launch: HillInputs, sources, reader) -> None:
    """Write one verified set inside the caller's private transaction."""
    paths = {}
    for hill, source in sources:
        if type(hill) is not int or hill in paths or source.name != f"H{hill}.hbp":
            raise ValueError(
                f"Duplicate or misnamed recharge pass for hill {hill} at {source}"
            )
        paths[hill] = source
    if tuple(sorted(paths)) != launch.hills:
        raise ValueError("Incomplete or unexpected HBP set. Regenerate every hill.")
    tables = generation / "interchange"
    tables.mkdir(parents=True)
    passes, projections = [], []
    for hill in launch.hills:
        source = paths[hill]
        data = source.read_bytes()
        try:
            values = reader.read_recharge_hbp_bytes(data, hill)
        except ValueError as exc:
            raise ValueError(
                f"{source} hill {hill} requires HBP 3.0. Regenerate passes. {exc}"
            ) from exc
        dates = values["date"]
        # Native validation guarantees ordered, gapless physical dates.
        if (
            dates[0] != launch.first.isoformat()
            or dates[-1] != launch.last.isoformat()
        ):
            raise ValueError(
                f"{source} wrong calendar for hill {hill}. Regenerate passes."
            )
        values["date"] = [dt.date.fromisoformat(s) for s in dates]
        table = pa.Table.from_pydict(values, schema=PROJECTION)
        (generation / source.name).write_bytes(data)
        passes.append([hill, hashlib.sha256(data).hexdigest()])
        projection = tables / f"H{hill}.recharge.parquet"
        pq.write_table(table, projection, compression="snappy")
        projections.append([hill, digest(projection)])
    receipt = launch.receipt(passes, projections)
    (generation / "H.recharge.json").write_bytes(_compact(receipt))


def current(root: Path, expected: HillInputs) -> Path:
    """Readers resolve the pointer once and verify a single immutable generation."""
    name = (root / "current").read_text(encoding="ascii")
    if len(name) != 32 or any(ch not in "0123456789abcdef" for ch in name):
        raise ValueError("Invalid recharge generation identifier")
    return verify_generation(root / name, expected)


def verify_generation(generation: Path, expected: HillInputs) -> Path:
    """Check a specific set before a watershed-only run."""
    if generation.is_symlink() or (generation / "interchange").is_symlink():
        raise ValueError("Linked recharge generation")
    passes = [[i, digest(generation / f"H{i}.hbp")] for i in expected.hills]
    projections = [
        [i, digest(generation / "interchange" / f"H{i}.recharge.parquet")]
        for i in expected.hills
    ]
    receipt = expected.receipt(passes, projections)
    if (generation / "H.recharge.json").read_bytes() != _compact(receipt):
        raise ValueError(
            f"Stale recharge receipt in {generation}. Regenerate the hill set."
        )
    return generation
