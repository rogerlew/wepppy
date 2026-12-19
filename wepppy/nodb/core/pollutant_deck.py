"""Bind a project tracer configuration to native inputs and executed results."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json
from pathlib import Path
import tempfile

from wepp_runner.pollutants import CONCENTRATIONS, panel_text
from . import pollutants


# Scenario preparation runs inline. Keep spatial overrides out of child NoDb.
_scenario = ContextVar("omni_pollutant_source", default=None)


@contextmanager
def scenario_inputs(wd, snapshot):
    token = _scenario.set((Path(wd), snapshot))
    try:
        yield
    finally:
        _scenario.reset(token)


def effective(wepp, payload=None):
    inherited = _scenario.get()
    if inherited and inherited[0] == Path(wepp.wd):
        return inherited[1]
    panel = pollutants.resolve(wepp, payload)
    if not panel["enabled"]:
        return {}
    rows = sorted(panel["constituents"], key=lambda row: row["id"])
    return {"catalog": pollutants.CATALOG_REVISION, "rows": rows, "overrides": {}}


def _native(rows):
    return [{k: r[k] for k in ("id", "name", *CONCENTRATIONS)} for r in rows]


def _manifest(runs):
    return runs.parent / "pollutant-preparation.json"


def prepare(wepp, ids, *, hourly):
    """Write a document per hill before the referencing controls."""
    from . import forest

    runs = Path(wepp.runs_dir)
    if runs.is_symlink() or runs.parent.is_symlink():
        raise ValueError("Unsafe pollutant staging directory")
    definition = effective(wepp)
    if not definition:
        if _manifest(runs).is_file():
            for i in ids:
                (runs / f"p{i}.pollutants.toml").unlink(missing_ok=True)
        _manifest(runs).unlink(missing_ok=True)
        return False
    if not hourly:
        raise ValueError("Pollutants require hourly seepage")
    rows = _native(definition["rows"])
    common = panel_text(rows)
    overrides = definition["overrides"]
    for i in ids:
        path = runs / f"p{i}.pollutants.toml"
        if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
            raise ValueError(f"Expected a regular, unlinked input at {path.name}")
        text = panel_text(overrides[str(i)]) if str(i) in overrides else common
        with tempfile.NamedTemporaryFile(dir=runs, mode="w", encoding="utf-8", delete=False) as stream:
            tmp = Path(stream.name)
            try:
                stream.write(text)
                stream.close()
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
    forest._write(_manifest(runs), definition)
    return True


def snapshot(runs, panels):
    """Store one common list and only the actual per-hill deviations."""
    if not panels:
        return {}
    manifest = _manifest(runs)
    if manifest.is_symlink():
        raise ValueError("Invalid pollutant input provenance")
    first = next(iter(panels.values()))
    root = runs.parents[1]
    current = manifest.is_file()
    if current and (root / ".git").is_dir():
        from .pollutant_bootstrap import _git
        # The preparation record is local to main, outside the Git checkout.
        head, main = _git(root, "rev-parse", "HEAD", "refs/heads/main").splitlines()
        current = head == main
    if current:
        definition = json.loads(manifest.read_bytes())
        common = _native(definition["rows"])
        if [(r["id"], r["name"]) for r in common] != [(r["id"], r["name"]) for r in first]:
            raise ValueError("The prepared constituent list changed. Prepare the hillslopes again.")
    else:
        # A historical checkout can predate the local preparation record.
        definition = {"catalog": None, "rows": first}
        common = first
    definition["overrides"] = {str(i): rows for i, rows in panels.items() if rows != common}
    return definition


def labels(definition):
    result = []
    for row in definition["rows"]:
        example = row.get("example")
        edited = bool(example and [row["name"], *(row[c] for c in CONCENTRATIONS)]
                      != pollutants.EXAMPLES.get(example))
        result.append(dict(id=row["id"], name=row["name"], example=example, edited=edited))
    return result


def _mapping_files(wd):
    root = Path(wd)
    if root.parts[-4:-2] == ("_pups", "omni"):
        root = root.parents[3]
    for name in ("hillslopes.parquet", "channels.parquet"):
        path = root / "watershed" / name
        if path.is_file():
            yield path


def geometry(wd):
    from .forest import digest, file_identity

    return {p.name: [file_identity(p), digest(p)] for p in _mapping_files(wd)}


def current_geometry(wd, saved):
    """Verify mapping content on restore without rescanning on normal reads."""
    from .forest import digest, file_identity

    paths = {p.name: p for p in _mapping_files(wd)}
    if paths.keys() != saved.keys():
        return False
    return all(file_identity(paths[name]) == identity or digest(paths[name]) == expected
               for name, (identity, expected) in saved.items())
