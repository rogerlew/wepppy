"""Run the paired Forest CLI in a prepared project. See Forest docs/run-files/v1/batch.md."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import os
import math
import re
from pathlib import Path
import selectors
import stat
import subprocess
import tempfile
import time

import pyarrow as pa
import pyarrow.parquet as pq

from . import pollutant_tables as tracers
from .forest_controls import inspect_controls, read_watershed, trace_threshold
from .forest_release import RELEASE, digest, installed, verify_pair


# Keep the final batch diagnosis without accumulating an error per failed hill.
STDERR_LIMIT = 64 * 1024  # bytes per process
SOURCES = {"H." + name + ".parquet" for name in ("wat", "soil", "element", "pass", "wat.annual")}
HILL_TABLES = SOURCES | {"H.peak.parquet", "H.loss.parquet", "H.ebe.parquet"}
DAILY = "sediment.channel.daily.parquet"
ANNUAL = "sediment_delivery.hill.parquet"
WATERSHED_TABLES = {DAILY} | {name + ".parquet" for name in (
    "ebe_pw0", "chan.out", "chanwb", "chnwb", "soil_pw0",
    "loss_pw0.hill", "loss_pw0.out", "loss_pw0.chn", "loss_pw0.class_data",
    "loss_pw0.all_years.hill", "loss_pw0.all_years.out",
    "loss_pw0.all_years.chn", "loss_pw0.all_years.class_data",
)}


def watershed_tables(pollutants, threshold=None):
    tables = WATERSHED_TABLES | tracers.ROUTED if pollutants else WATERSHED_TABLES
    return tables | {ANNUAL} if threshold is not None else tables


def _check_sediment(path, source, threshold):
    # Read the footer already opened for publication. Scientific calculations
    # and row-level mass balance belong to the producer and fixture tests.
    schema = source.schema_arrow
    metadata = schema.metadata or {}
    fields = {"year": pa.int16(), "wepp_id": pa.int32()}
    if path.name == DAILY:
        fields["julian"] = pa.int16()
        values = ("sediment_export_kg", "bed_deposition_kg", "bed_remobilization_kg", "bed_storage_end_kg")
        if metadata.get(b"sediment_mode") not in (b"daily", b"hourly"):
            raise ValueError("Invalid channel sediment mode")
    else:
        values = ("gross_detachment_kg", "hillslope_export_kg", "outlet_delivery_kg",
                  "hillslope_to_outlet_sdr", "channel_delivery_ratio")
        if float(metadata.get(b"hillslope_event_threshold_kg", b"nan")) != threshold:
            raise ValueError("Unexpected Forest sediment threshold")
    fields.update(dict.fromkeys(values, pa.float64()))
    if (metadata.get(b"schema_version") != b"1" or not source.metadata.num_rows
            or any(schema.get_field_index(key) < 0 or schema.field(key).type != kind
                   for key, kind in fields.items())):
        raise ValueError(f"Invalid Forest sediment publication {path.name}")


def _check_routed_table(path, threshold):
    if path.name in WATERSHED_TABLES or path.name == ANNUAL:
        with pq.ParquetFile(path) as source:
            if path.name in (DAILY, ANNUAL):
                _check_sediment(path, source, threshold)


def _check_annual(tables, threshold):
    if os.path.lexists(tables / ANNUAL) != (threshold is not None):
        raise ValueError("Unexpected or missing Forest annual sediment delivery")


def sediment_current(tables: Path, data: dict) -> bool:
    """Use the publication identity until a replacement or archive restore."""
    cutoff = data["trace_threshold_kg"]
    if cutoff is not None and (type(cutoff) not in (int, float) or not math.isfinite(cutoff) or cutoff < 0):
        return False
    hashes = data["routed"]
    identities = data["routed_identities"]
    if (ANNUAL in hashes) != (cutoff is not None):
        return False
    _check_annual(tables, cutoff)
    for name in (DAILY, ANNUAL) if cutoff is not None else (DAILY,):
        path = tables / name
        if not re.fullmatch("[0-9a-f]{64}", hashes[name]):
            return False
        if file_identity(path) != identities.get(name) and digest(path) != hashes[name]:
            return False
    return True


def _check_tracer_files(tables, *, hill, routed):
    expected = {tracers.HILL} if hill else set()
    if routed:
        expected.update(tracers.ROUTED)
    if {p.name for p in tables.glob("pollutant.*.parquet")} != expected:
        raise ValueError("Unexpected or missing Forest pollutant products")


def _execute(argv, runs, *, deadline, cancelled):
    """Supervise a quiet CLI. Only a failing command exposes stderr diagnostics."""
    def expired():
        return time.monotonic() >= deadline or cancelled()

    if expired():
        raise TimeoutError("Forest cancelled before dispatch")
    with selectors.DefaultSelector() as streams, subprocess.Popen(
        argv, cwd=runs, env={}, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    ) as process:
        streams.register(process.stderr, selectors.EVENT_READ)
        tail = bytearray()
        truncated = False
        stop = None
        try:
            while streams.get_map() or process.poll() is None:
                if stop is None and expired():
                    stop = time.monotonic()
                    process.terminate()
                elif stop is not None and time.monotonic() - stop >= 5:  # cooperative shutdown grace in seconds
                    process.kill()
                for key, _ in streams.select(timeout=0.25):
                    data = os.read(key.fd, STDERR_LIMIT)
                    if not data:
                        streams.unregister(key.fileobj)
                    else:
                        tail.extend(data)
                        if len(tail) > STDERR_LIMIT:
                            del tail[:-STDERR_LIMIT]
                            truncated = True
            if stop is not None:
                raise TimeoutError(f"Forest {argv[1]} cancelled or deadline exceeded")
            if process.returncode:
                detail = tail.decode(errors="replace").strip()
                if truncated:
                    detail = "[stderr truncated] " + detail
                message = f"Forest {argv[1]} failed (exit {process.returncode})"
                raise RuntimeError(f"{message}: {detail}" if detail else message)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def file_identity(path: Path) -> list[int]:
    """Persist the identity of a hashed regular file across RQ workers."""
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular file at {path}")
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


@dataclass(frozen=True)
class Generation:
    ids: tuple[int, ...]
    receipt: str
    hashes: dict[str, str]
    generation: str
    identities: dict[str, list[int]] = field(default_factory=dict)
    pollutants: dict = field(default_factory=dict)

    def check_inventory(self, output: Path):
        tables = output / "interchange"
        if (output.is_symlink() or tables.is_symlink()
                or {p.name for p in output.glob("H*.hbp")} != {f"H{i}.hbp" for i in self.ids}):
            raise ValueError("Incomplete Forest publication or conflicting passes")
        expected_names = {f"H{i}.hbp" for i in self.ids} | {"interchange/interchange_version.json"}
        expected_names.update("interchange/" + name for name in HILL_TABLES)
        if (tables / "H.wq.daily.parquet").exists():
            expected_names.add("interchange/H.wq.daily.parquet")
        if self.pollutants:
            expected_names.add("interchange/" + tracers.HILL)
        # Routing may run alongside a hill consumer. Check routed files only
        # at their own publication boundary, or reject them entirely when off.
        published = {p.name for p in tables.glob("*.parquet")
                     if p.name.startswith(("H.", "pollutant."))
                     and not (self.pollutants and p.name in tracers.ROUTED)}
        if (not self.ids or any(type(i) is not int or i <= 0 for i in self.ids)
                or self.ids != tuple(sorted(set(self.ids))) or set(self.hashes) != expected_names
                or published != {Path(name).name for name in expected_names if name.endswith(".parquet")}):
            raise ValueError("Incorrect Forest generation inventory")

    def verify(self, output: Path):
        self.check_inventory(output)
        for name, expected in self.hashes.items():
            path = output / name
            if file_identity(path) != self.identities.get(name) and digest(path) != expected:
                raise ValueError(f"Changed Forest source {name}")
        if digest(output / "interchange/H.reporting.json") != self.receipt:
            raise ValueError("Forest receipt changed")


def _published(output: Path, ids, controls, panels=None):
    tables = output / "interchange"
    receipt = tables / "H.reporting.json"
    if output.is_symlink() or tables.is_symlink() or receipt.is_symlink() or not receipt.is_file():
        raise ValueError("Invalid Forest receipt location")
    raw = receipt.read_bytes()
    data = json.loads(raw)
    encoded = raw.removeprefix(b'{"generation":').rpartition(b',"digest":')[0]
    g = data["generation"]
    if (g["version"] != 1 or [row["id"] for row in g["hills"]] != list(ids)
            or sha256(encoded).hexdigest() != data["digest"]):
        raise ValueError("Invalid Forest generation")
    versions = tables / "interchange_version.json"
    identities = {"interchange/interchange_version.json": file_identity(versions)}
    version_bytes = versions.read_bytes()
    if json.loads(version_bytes) != {"major": 1, "minor": 2, "version": "1.2"}:
        raise ValueError("Invalid Forest interchange version")
    if set(g["sha256"]) != SOURCES:
        raise ValueError("Incomplete Forest receipt")
    expected = HILL_TABLES.copy()
    _check_tracer_files(tables, hill=bool(panels), routed=False)
    if panels:
        expected.add(tracers.HILL)
    if any("water_quality" in c for c in controls.values()):
        expected.add("H.wq.daily.parquet")
    hashes = {"interchange/interchange_version.json": sha256(version_bytes).hexdigest()}
    for name in expected:
        path = tables / name
        key = "interchange/" + name
        identities[key] = file_identity(path)
        hashes[key] = digest(path)
        if name in SOURCES and hashes[key] != g["sha256"][name]:
            raise ValueError(f"Forest receipt mismatch for {name}")
        if name == tracers.HILL:
            continue  # Full schema and calendar checks below.
        meta = pq.ParquetFile(path)
        if meta.schema_arrow.metadata.get(b"field_definitions_version") != b"1":
            raise ValueError("Missing Forest schema")
        if name in ("H.peak.parquet", "H.pass.parquet") and meta.metadata.num_rows != sum(
                h["days"] for h in g["hills"]):
            raise ValueError("Incorrect Forest day count")
    for i in ids:
        path = output / f"H{i}.hbp"
        identities[path.name] = file_identity(path)
        minor = 2 if controls[f"p{i}"]["water_balance"] == "hourly" else 0
        if panels:
            minor = 3
        with path.open("rb") as stream:
            if stream.read(12) != b"WFPHBP01\x02\x00" + bytes((minor, 0)):
                raise ValueError("Unexpected Forest pass layout")
        hashes[path.name] = digest(path)
    pollutants = {}
    if panels:
        first = ids[0]
        pollutants = tracers.check_hills(tables, ids, panels[first], controls[f"p{first}"]["years"])
    generation = Generation(ids, sha256(raw).hexdigest(), hashes, data["digest"], identities, pollutants)
    if any(output.glob(".interchange-*")):
        raise ValueError("Staging residue after Forest hillslopes")
    generation.check_inventory(output)
    return generation


def retained_report(path: Path) -> bool:
    """Legacy return-period JSON can coexist with a fresh native publication."""
    return (path.name == "return_periods.json" or path.match("return_periods__*.json")) and (
        not path.is_symlink() and path.is_file()
    )


class ForestRunner:
    """Use the released pair directly for an isolated, fresh working set."""

    def __init__(self, directory, runs, *, threads, deadline, cancelled):
        if type(threads) is not int or not 1 <= threads <= 16:
            raise ValueError("Forest accepts 1 through 16 threads")
        self.directory = Path(directory).resolve(strict=True)
        self.runs = Path(runs).absolute()
        self.output = self.runs.parent / "output"
        self.threads = threads
        self.deadline = deadline
        self.cancelled = cancelled

    def _run(self, argv):
        _execute(argv, self.runs, deadline=self.deadline, cancelled=self.cancelled)

    def hillslopes(self, selection, *, admitted: dict):
        ids = tuple(sorted(selection))
        if not ids or any(type(i) is not int or i < 1 for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("Invalid Forest selection")
        _, binary = verify_pair(self.directory)
        if inspect_controls(self.runs, ids) != admitted:
            raise ValueError("Forest input changed since admission")
        if self.output.exists() and any(not retained_report(p) for p in self.output.iterdir()):
            raise ValueError("Forest requires a fresh output directory")
        argv = [binary, "hillslopes", "../output", *(f"p{i}.run.toml" for i in ids),
                "--threads", str(self.threads)]
        self._run(argv)
        for name in admitted["diagnostics"]:
            path = self.runs / name
            if path.is_symlink() or not path.stat().st_size:
                raise ValueError("Missing Forest diagnostic")
        return _published(self.output, ids, admitted["controls"], admitted.get("pollutants"))

    def _run_watershed(self, binary: Path) -> None:
        self._run([
            binary, "watershed", "pw0.run.toml", "../output",
            "--pass-memory-mib", "6144", "--threads", str(self.threads),
        ])

    def contrast(self, *, pollutants=None):
        """Route a fresh Omni workspace with authorized passes from other runs."""
        # Reuse the installed pair check while the release files are unchanged.
        if not installed(self.directory):
            raise ValueError("Forest contrast requires the installed pair")
        binary = self.directory / RELEASE
        if self.output.is_symlink() or self.output.exists() and any(self.output.iterdir()):
            raise ValueError("Expected fresh Forest contrast output")
        threshold = trace_threshold(read_watershed(self.runs))
        self._run_watershed(binary)
        tables = self.output / "interchange"
        _check_tracer_files(tables, hill=False, routed=bool(pollutants))
        _check_annual(tables, threshold)
        for name in watershed_tables(pollutants, threshold) | {"interchange_version.json"}:
            path = tables / name
            file_identity(path)
            _check_routed_table(path, threshold)
        if pollutants:
            tracers.check_routed(tables, pollutants)
            return {name: digest(tables / name) for name in tracers.ROUTED}
        return {}

    def watershed(self, generation, *, admitted: dict, identities=None):
        binary, _ = verify_pair(self.directory)
        if inspect_controls(self.runs, generation.ids, watershed=True) != admitted:
            raise ValueError("Forest watershed input changed since admission")
        generation.verify(self.output)
        _check_tracer_files(self.output / "interchange", hill=bool(generation.pollutants), routed=False)
        if any(os.path.lexists(self.output / "interchange" / name) for name in WATERSHED_TABLES | {ANNUAL}):
            raise ValueError("Previous Forest watershed files require explicit retirement")
        self._run_watershed(binary)
        generation.verify(self.output)
        return self.watershed_hashes(self.output, identities=identities, pollutants=generation.pollutants,
                                     threshold=trace_threshold(admitted["controls"]["pw0"]))

    @staticmethod
    def watershed_hashes(output, *, identities=None, pollutants=None, threshold=None):
        tables = output / "interchange"
        _check_tracer_files(tables, hill=bool(pollutants), routed=bool(pollutants))
        hashes = {}
        _check_annual(tables, threshold)
        for name in watershed_tables(pollutants, threshold):
            path = output / "interchange" / name
            if identities is not None:
                identities[name] = file_identity(path)
            hashes[name] = digest(path)
            _check_routed_table(path, threshold)
        if pollutants:
            tracers.check_routed(tables, pollutants)
        return hashes

    def totalwatsed3(self, generation, *, selection=None, destination=None):
        binary, _ = verify_pair(self.directory)
        generation.verify(self.output)
        ids = generation.ids
        argv = [binary, "totalwatsed3", "../output"]
        if selection is None:
            if destination is not None:
                raise ValueError("Unexpected Forest subset destination")
            path = self.output / "interchange/totalwatsed3.parquet"
            if os.path.lexists(path):
                raise ValueError("Previous Forest summary requires explicit retirement")
            self._run(argv)
        else:
            ids = tuple(sorted(set(selection)))
            if not ids or any(type(i) is not int for i in ids) or not set(ids).issubset(generation.ids):
                raise ValueError("Unknown or empty Forest subset")
            path = Path(destination).absolute()
            if path.suffix != ".parquet" or path.parent.resolve() != self.runs.parent / "export" or os.path.lexists(path):
                raise ValueError("Require a fresh subset destination under wepp/export")
            with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".toml", mode="w") as control:
                control.write('schema = "wepp-forest-totalwatsed3-subset-v1"\nwepp_ids = ' + json.dumps(ids))
                control.flush()
                self._run([*argv, control.name, path])
        generation.verify(self.output)
        self.verify_summary(generation, path, ids)
        return path

    @staticmethod
    def verify_summary(generation, path, ids):
        if path.is_symlink():
            raise ValueError("Unexpected Forest summary link")
        meta = pq.read_schema(path).metadata
        key = sha256(json.dumps(ids, separators=(",", ":")).encode()).hexdigest()
        if (meta[b"generation_sha256"].decode() != generation.generation
                or meta[b"selection_sha256"].decode() != key
                or meta[b"totalwatsed3_schema"] != b"wepp-forest-totalwatsed3-v1"):
            raise ValueError("Unbound Forest summary")
        return path
