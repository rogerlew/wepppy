"""Forest TOML v1 project layout and workload checks shared by launch and RQ."""
from __future__ import annotations

from hashlib import sha256
import math
import os
import stat
from pathlib import Path
import tempfile
import tomllib

import toml

from .forest_release import SCHEMAS, digest
from .pollutants import parse_panel

MAX_WATERSHED_BYTES = 8 * 1024 * 1024  # ADR-0183, including CRLF at 50,000 hills
PHYSICAL = {"management": "man", "slope": "slp", "soil": "sol", "climate": "cli"}
CHANNEL = {"channel": "pw0.chn", "structure": "pw0.str", "chaninp": "chan.inp"}
OPTIONAL = {"frost": "frost.txt", "pmetpara": "pmetpara.txt", "gwcoeff": "gwcoeff.txt"}


def trace_threshold(control: dict) -> float | None:
    """None means disabled. Zero labels every event, including after a reroute."""
    routing = control.get("routing", {})
    allowed = {"source_sampling", "trace_hillslope_sediment", "hillslope_event_threshold_kg"}
    if not isinstance(routing, dict) or set(routing) - allowed:
        raise ValueError("Unqualified Forest routing override")
    enabled = routing.get("trace_hillslope_sediment", False)
    cutoff = routing.get("hillslope_event_threshold_kg", 0)
    if (type(enabled) is not bool or type(cutoff) not in (float, int)
            or cutoff < 0 or not math.isfinite(cutoff)):
        raise ValueError("Invalid Forest sediment tracing settings")
    return float(cutoff) if enabled else None


def read_watershed(runs: Path) -> dict:
    path = runs / "pw0.run.toml"
    if runs.is_symlink() or path.is_symlink() or not path.is_file() or os.path.lexists(runs / "pw0.run"):
        raise ValueError("Require one regular pw0.run.toml without a competing positional control")
    with path.open("rb") as stream:
        raw = stream.read(MAX_WATERSHED_BYTES + 1)
    if len(raw) > MAX_WATERSHED_BYTES:
        raise ValueError("Watershed timeout input pw0.run.toml exceeds 8 MiB.")
    control = tomllib.loads(raw.decode("utf-8"))
    inputs = control.get("inputs")
    blocks = inputs.get("hillslopes_block") if isinstance(inputs, dict) else None
    years = control.get("years")
    if (control.get("schema") != SCHEMAS["watershed"] or type(years) is not int or years < 1
            or not isinstance(blocks, list) or not blocks):
        raise ValueError("Invalid Forest watershed schema, years or hillslopes_block")
    ids = [b.get("hillslope_id") for b in blocks if isinstance(b, dict)]
    if any(type(i) is not int for i in ids) or sorted(ids) != list(range(1, len(blocks) + 1)):
        raise ValueError("Expected unique, contiguous Forest hillslope IDs from one")
    return control


def write_control(runs: Path, stem: str, control: dict) -> None:
    path = runs / (stem + ".run.toml")
    if runs.is_symlink() or path.is_symlink() or os.path.lexists(runs / (stem + ".run")):
        raise ValueError(f"Unsafe or competing control for {stem}")
    data = toml.dumps(control)
    if tomllib.loads(data) != control:
        raise ValueError("Lossy TOML control serialization")
    with tempfile.NamedTemporaryFile(dir=runs, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data.encode())
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def make_control(*, years: int, options: dict, hill: int | None = None,
                 ids=(), hourly: bool = False, chemistry: bool = False,
                 inline: bool = False, pollutants: bool = False) -> tuple[str, dict]:
    """Render effective settings without scanning stale project inputs."""
    if type(years) is not int or years <= 0 or (hill is not None and (type(hill) is not int or hill <= 0)):
        raise ValueError("Invalid Forest years or hillslope ID")
    role = "hillslope" if hill is not None else "watershed"
    stem = f"p{hill}" if hill is not None else "pw0"
    inputs = {key: f"{stem}.{suffix}" for key, suffix in PHYSICAL.items()}
    inputs.update(options)
    outputs = {"format": "parquet"}
    control = dict(schema=SCHEMAS[role], run_name=stem, unit_system="metric",
                   years=years, inputs=inputs, outputs=outputs)
    if pollutants:
        if hill is None or not hourly:
            raise ValueError("Pollutants require hourly hillslope inputs")
        inputs["pollutants"] = stem + ".pollutants.toml"
    if hill is not None:
        control.update(hillslope_id=hill, water_balance="hourly" if hourly else "daily")
        outputs.update({"pass": f"H{hill}.hbp", "totalwatsed3": inline})
        if chemistry:
            control["water_quality"] = {"config": stem + ".wq"}
    else:
        ids = sorted(ids)
        if not ids or any(type(i) is not int for i in ids) or ids != list(range(1, len(ids) + 1)):
            raise ValueError("Invalid Forest watershed selection")
        inputs.update(CHANNEL)
        inputs["hillslopes_block"] = [
            {"hillslope_id": i, "pass_file": f"../output/H{i}.hbp"} for i in ids
        ]
    return stem, control


def input_target(runs: Path, name: str) -> Path:
    """Allow links only within the admitted input tree."""
    if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError(f"Unsafe Forest input path {name!r}")
    path = runs / name
    target = path.resolve(strict=True)
    if not target.is_relative_to(runs) or not target.is_file():
        raise ValueError(f"Forest input outside runs: {name}")
    return target


def input_identity(runs: Path, name: str, identities: dict) -> Path:
    """Record each shared input once per inspection."""
    if not isinstance(name, str) or name not in identities:
        target = input_target(runs, name)
        identities[name] = [str(target.relative_to(runs)), digest(target)]
    return runs / name


def _hill_panel(runs: Path, stem: str, control: dict):
    name = stem + ".pollutants.toml"
    if control["inputs"]["pollutants"] != name or control["water_balance"] != "hourly":
        raise ValueError(f"Expected hourly hillslope with pollutant input {name}")
    try:
        # Inspect the opened file to prevent a link swap or blocking on a FIFO.
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(runs / name, flags), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("Expected a regular pollutant file without links")
            raw = stream.read()
        return parse_panel(raw), [name, sha256(raw).hexdigest()]
    except (OSError, ValueError) as exc:
        raise ValueError(f"Expected a regular pollutant file at {name}: {exc}") from exc


def inspect_controls(runs: Path, ids: tuple[int, ...], *, watershed=False, owned_csv=None) -> dict:
    """Bind the reviewed v1 input locations, including nested chemistry files."""
    if runs.is_symlink() or runs.parent.is_symlink() or runs.name != "runs":
        raise ValueError("Expected a real project runs directory")
    runs = runs.resolve(strict=True)
    output = runs.parent / "output"
    if output.is_symlink() or (output / "interchange").is_symlink():
        raise ValueError("Unsafe Forest output root")
    identities = {}
    diagnostics = set()
    controls = {}
    panels = {}
    panel_files = {}
    first_names = None
    for i in ((None,) if watershed else ids):
        stem = "pw0" if i is None else f"p{i}"
        if watershed:
            c = read_watershed(runs)
        path = input_identity(runs, stem + ".run.toml", identities)
        if path.is_symlink() or os.path.lexists(runs / (stem + ".run")):
            raise ValueError(f"Conflicting or linked Forest control {stem}")
        if not watershed:
            c = tomllib.loads(path.read_text(encoding="utf-8"))
        if type(c["years"]) is not int or c["years"] <= 0 or c["unit_system"] != "metric":
            raise ValueError("Invalid Forest years or units")
        keys = {"schema", "years", "unit_system", "inputs", "outputs", "run_name"}
        keys.update({"routing"} if watershed else {"water_quality", "water_balance", "hillslope_id"})
        if set(c) - keys or c["outputs"].get("format") != "parquet":
            raise ValueError("Unexpected Forest control or report type")
        if watershed:
            trace_threshold(c)
        if not watershed and (c["water_balance"] not in ("daily", "hourly")
                              or c["outputs"].get("totalwatsed3") is not False):
            raise ValueError("Require explicit water balance and standalone aggregation")
        controls[stem] = c
        inputs = c["inputs"]
        outputs = c["outputs"]
        allowed = set(PHYSICAL) | set(OPTIONAL) | {"snow"}
        if watershed:
            allowed.update(CHANNEL)
            allowed.add("hillslopes_block")
            bindings = {b["hillslope_id"]: b["pass_file"] for b in inputs["hillslopes_block"]}
            if bindings != {j: f"../output/H{j}.hbp" for j in ids}:
                raise ValueError("Pass bindings disagree with the admitted selection")
        elif (c["schema"] != SCHEMAS["hillslope"] or c["hillslope_id"] != i
              or type(c["hillslope_id"]) is not int or outputs.get("pass") != f"H{i}.hbp"):
            raise ValueError("Forest hill identity mismatch")
        if not watershed and "pollutants" in inputs:
            allowed.add("pollutants")
            panel, identity = _hill_panel(runs, stem, c)
            name = identity[0]
            names = [(r["id"], r["name"]) for r in panel]
            if first_names is not None and names != first_names:
                raise ValueError(f"Pollutant IDs or names differ in {name}")
            first_names = names
            panels[i] = panel
            panel_files[name] = identity
        required = set(PHYSICAL) | (set(CHANNEL) if watershed else set())
        reports = {"format"} if watershed else {"pass", "format", "totalwatsed3"}
        if set(inputs) - allowed or not required.issubset(inputs) or set(outputs) != reports:
            raise ValueError("Unqualified Forest input or report location")
        for key in set(inputs) & (set(PHYSICAL) | set(OPTIONAL) | set(CHANNEL)):
            input_identity(runs, inputs[key], identities)
        if "water_quality" in c:
            wq = c["water_quality"]
            if set(wq) - {"config", "budget", "layers", "carbon", "surface"}:
                raise ValueError("Unsupported Forest chemistry destination")
            config = input_identity(runs, wq["config"], identities)
            if config.parent != runs or config.is_symlink():
                raise ValueError("Expected a staged WQ manifest in runs")
            manifest = tomllib.loads(config.read_text(encoding="utf-8"))
            for name in [*manifest["files"].values(), "cropReferenceNumbers.dat"]:
                input_identity(runs, name, identities)
            for plane in manifest["ofe"]:
                for key in ("management", "soil_chemistry"):
                    input_identity(runs, plane[key], identities)
            names = [wq.get("budget", config.name + ".csv")]
            names.extend(wq[k] for k in ("layers", "carbon", "surface") if k in wq)
            for name in names:
                if (not name.endswith(".csv") or Path(name).name != name or name in diagnostics
                        or (os.path.lexists(runs / name) and
                            (not owned_csv or digest(runs / name) != owned_csv.get(name)))):
                    raise ValueError("Unsafe or occupied WQ diagnostic destination")
                diagnostics.add(name)
    if diagnostics.intersection(target for target, _ in identities.values()):
        raise ValueError("Forest diagnostic aliases an input")
    result = dict(files=identities, controls=controls, diagnostics=sorted(diagnostics))
    if panels:
        if len(panels) != len(ids):
            raise ValueError("All Forest hills must have the same pollutant selection")
        if any(target in panel_files for target, _ in identities.values()):
            raise ValueError("Forest input aliases a pollutant file")
        identities.update(panel_files)
        result["pollutants"] = panels
    return result
