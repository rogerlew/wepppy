"""Run the paired Forest CLI in a prepared project. See Forest docs/run-files/v1/batch.md."""
from __future__ import annotations

from calendar import isleap
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time

import pyarrow.parquet as pq

from .forest_controls import inspect_controls
from .forest_release import digest, verify_pair


# Keep the final batch diagnosis without accumulating an error per failed hill.
STDERR_LIMIT = 64 * 1024  # bytes per process
SOURCES = {"H." + name + ".parquet" for name in ("wat", "soil", "element", "pass", "wat.annual")}
HILL_TABLES = SOURCES | {"H.peak.parquet", "H.loss.parquet", "H.ebe.parquet"}
WATERSHED_TABLES = {name + ".parquet" for name in (
    "ebe_pw0", "chan.out", "chanwb", "chnwb", "soil_pw0",
    "loss_pw0.hill", "loss_pw0.out", "loss_pw0.chn", "loss_pw0.class_data",
    "loss_pw0.all_years.hill", "loss_pw0.all_years.out",
    "loss_pw0.all_years.chn", "loss_pw0.all_years.class_data",
)}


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


@dataclass(frozen=True)
class Generation:
    ids: tuple[int, ...]
    receipt: str
    hashes: dict[str, str]
    generation: str

    def verify(self, output: Path):
        tables = output / "interchange"
        if (output.is_symlink() or tables.is_symlink()
                or {p.name for p in output.glob("H*.hbp")} != {f"H{i}.hbp" for i in self.ids}):
            raise ValueError("Incomplete Forest publication or conflicting passes")
        expected_names = {f"H{i}.hbp" for i in self.ids} | {"interchange/interchange_version.json"}
        expected_names.update("interchange/" + name for name in HILL_TABLES)
        if (tables / "H.wq.daily.parquet").exists():
            expected_names.add("interchange/H.wq.daily.parquet")
        if (not self.ids or any(type(i) is not int or i <= 0 for i in self.ids)
                or self.ids != tuple(sorted(set(self.ids))) or set(self.hashes) != expected_names
                or {p.name for p in tables.glob("H.*.parquet")} !=
                {Path(name).name for name in expected_names if name.endswith(".parquet")}):
            raise ValueError("Incorrect Forest generation inventory")
        for name, expected in self.hashes.items():
            path = output / name
            if path.is_symlink() or digest(path) != expected:
                raise ValueError(f"Changed Forest source {name}")
        if digest(tables / "H.reporting.json") != self.receipt:
            raise ValueError("Forest receipt changed")


def _published(output: Path, ids, controls):
    tables = output / "interchange"
    receipt = tables / "H.reporting.json"
    if tables.is_symlink() or receipt.is_symlink() or not receipt.is_file():
        raise ValueError("Invalid Forest receipt location")
    raw = receipt.read_bytes()
    data = json.loads(raw)
    encoded = raw.removeprefix(b'{"generation":').rpartition(b',"digest":')[0]
    g = data["generation"]
    if (g["version"] != 1 or [row["id"] for row in g["hills"]] != list(ids)
            or sha256(encoded).hexdigest() != data["digest"]):
        raise ValueError("Invalid Forest generation")
    versions = tables / "interchange_version.json"
    if json.loads(versions.read_bytes()) != {"major": 1, "minor": 2, "version": "1.2"}:
        raise ValueError("Invalid Forest interchange version")
    expected = SOURCES.copy()
    if set(g["sha256"]) != expected:
        raise ValueError("Incomplete Forest receipt")
    for name, expected_hash in g["sha256"].items():
        if digest(tables / name) != expected_hash:
            raise ValueError(f"Forest receipt mismatch for {name}")
    expected.update(("H.peak.parquet", "H.loss.parquet", "H.ebe.parquet"))
    if any("water_quality" in c for c in controls.values()):
        expected.add("H.wq.daily.parquet")
    if {p.name for p in tables.glob("H.*.parquet")} != expected:
        raise ValueError("Incorrect Forest table inventory")
    hashes = {}
    for name in expected:
        path = tables / name
        meta = pq.ParquetFile(path)
        if meta.schema_arrow.metadata.get(b"field_definitions_version") != b"1":
            raise ValueError("Missing Forest schema")
        if name in ("H.peak.parquet", "H.pass.parquet") and meta.metadata.num_rows != sum(
                h["days"] for h in g["hills"]):
            raise ValueError("Incorrect Forest day count")
        hashes["interchange/" + name] = digest(path)
    from wepppy.wepp.interchange._rust_interchange import require_wepppyo3_interchange
    reader = require_wepppyo3_interchange("Forest passes", "hillslope_pass_to_columns")
    columns = ["wepp_id", "year", "julian", "sim_day_index", "event", "peakro"]
    # Stream consolidated rows in declared ID order without rescanning the file per hill.
    rows = (row for chunk in pq.ParquetFile(tables / "H.pass.parquet").iter_batches(columns=columns)
            for row in chunk.to_pylist())
    for hill in g["hills"]:
        i = hill["id"]
        path = output / f"H{i}.hbp"
        minor = 2 if controls[f"p{i}"]["water_balance"] == "hourly" else 0
        with path.open("rb") as stream:
            if stream.read(12) != b"WFPHBP01\x02\x00" + bytes((minor, 0)):
                raise ValueError("Unexpected Forest pass layout")
        hashes[path.name] = digest(path)
        decoded = reader.hillslope_pass_to_columns(str(path), i, 0, pass_family="hbp")
        if len(decoded["wepp_id"]) != hill["days"]:
            raise ValueError("Forest pass day count mismatch")
        year, julian = decoded["year"][0], 1
        for day in range(hill["days"]):
            row = next(rows)
            if ((row["wepp_id"], row["year"], row["julian"]) != (i, year, julian)
                    or any(row[key] != decoded[key][day] for key in columns)):
                raise ValueError("Forest pass calendar or identity mismatch")
            julian += 1
            if julian > 365 + isleap(year):
                year, julian = year + 1, 1
    hashes["interchange/interchange_version.json"] = digest(versions)
    generation = Generation(ids, digest(receipt), hashes, data["digest"])
    if any(output.glob(".interchange-*")):
        raise ValueError("Staging residue after Forest hillslopes")
    generation.verify(output)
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
        return _published(self.output, ids, admitted["controls"])

    def watershed(self, generation, *, admitted: dict):
        binary, _ = verify_pair(self.directory)
        if inspect_controls(self.runs, generation.ids, watershed=True) != admitted:
            raise ValueError("Forest watershed input changed since admission")
        generation.verify(self.output)
        if any(os.path.lexists(self.output / "interchange" / name) for name in WATERSHED_TABLES):
            raise ValueError("Previous Forest watershed files require explicit retirement")
        argv = [binary, "watershed", "pw0.run.toml", "../output", "--threads", str(self.threads)]
        self._run(argv)
        generation.verify(self.output)
        return self.watershed_hashes(self.output)

    @staticmethod
    def watershed_hashes(output):
        hashes = {}
        for name in WATERSHED_TABLES:
            path = output / "interchange" / name
            hashes[name] = digest(path)
            pq.ParquetFile(path)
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
