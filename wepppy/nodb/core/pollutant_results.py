"""Read tracer products only through the current application's publication."""
from __future__ import annotations

import json
from pathlib import Path

from wepp_runner.pollutant_tables import CHANNEL, HILL, OUTLET
from . import forest
from .pollutant_deck import current_geometry, labels


def _verify(path, expected, identity):
    if forest.file_identity(path) != identity and forest.digest(path) != expected:
        raise ValueError("Changed pollutant results. Rerun WEPP.")


def _source(root):
    """Resolve the already authorized run target. Never use a parent's results."""
    state = forest._state(root)
    if root.parts[-4:-2] == ("_pups", "omni"):
        from wepppy.nodb.mods.omni import omni_forest
        from wepppy.nodb.mods.omni.omni import Omni
        parent = root.parents[3]
        kind, name = root.parts[-2:]
        if omni_forest.child_root(parent, kind, name) != root:
            return None
        omni = Omni.getInstance(str(parent))
        if kind == "contrasts":
            state = root / "wepp/forest-contrast.json"
            if state.is_symlink() or not name.isdecimal():
                return None
            saved = json.loads(state.read_bytes())
            if not saved.get("tracers"):
                return None
            if omni_forest.contrast_status(omni, int(name), saved["forest"]["name"], historical=True) != "up_to_date":
                return None
            return state, saved["tracers"]
        if kind != "scenarios" or not omni_forest.current_child(omni, name):
            return None
    data = forest._read(state, allow_previous=True)
    record = data["record"]
    if not data.get("completed") or not record.get("pollutants"):
        return None
    rows = data["tracers"]
    if data["tracer_digest"] != forest._fingerprint(rows):
        return None
    return state, dict(geometry=data["geometry"], generation=data["publication"], constituents=labels(rows),
                       spatial=bool(rows.get("overrides")), years=record["pollutants"]["years"],
                       ids=record["pollutants"]["ids"],
                       hashes={HILL: record["hashes"]["interchange/" + HILL], **data["routed"]},
                       identities={HILL: record["identities"]["interchange/" + HILL], **data["routed_identities"]})


def current(wd):
    """Missing, stale or damaged optional output must not break the run page."""
    root = Path(wd)
    base = root / "wepp"
    folder = base / "output/interchange"
    try:
        if (not (folder / OUTLET).is_file() or base.is_symlink()
                or folder.parent.is_symlink() or folder.is_symlink()):
            return None
        state = base / ("forest-contrast.json" if root.parts[-4:-1] == ("_pups", "omni", "contrasts")
                        else "forest-generation.json")
        token = forest.file_identity(state)
        result = _source(root)
        if result is None:
            return None
        path, info = result
        if not current_geometry(root, info["geometry"]):
            return None
        if [row["id"] for row in info["constituents"]] != info["ids"]:
            return None
        tables = {"hill": folder / HILL, "channel": folder / CHANNEL, "outlet": folder / OUTLET}
        for table in tables.values():
            _verify(table, info["hashes"][table.name], info["identities"][table.name])
        if state != path or token != forest.file_identity(path):
            return None
        return {key: info[key] for key in ("generation", "constituents", "years", "spatial")} | {"tables": tables}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError):
        return None
