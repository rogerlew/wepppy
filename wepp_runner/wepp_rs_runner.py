"""Run the paired Forest CLI in a prepared project. See Forest docs/run-files/v1/batch.md."""
from __future__ import annotations

from calendar import isleap
from dataclasses import dataclass, field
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


# JSON escaping may expand each of the 4096 diagnostic bytes to six ASCII bytes.
# Reserve a further 4096 bytes for the fixed protocol fields and generated filenames.
MAX_PROGRESS_BYTES = 4096 * 7
SOURCES = {"H." + name + ".parquet" for name in ("wat", "soil", "element", "pass", "wat.annual")}
HILL_TABLES = SOURCES | {"H.peak.parquet", "H.loss.parquet", "H.ebe.parquet"}
WATERSHED_TABLES = {name + ".parquet" for name in (
    "ebe_pw0", "chan.out", "chanwb", "chnwb", "soil_pw0",
    "loss_pw0.hill", "loss_pw0.out", "loss_pw0.chn", "loss_pw0.class_data",
    "loss_pw0.all_years.hill", "loss_pw0.all_years.out",
    "loss_pw0.all_years.chn", "loss_pw0.all_years.class_data",
)}


@dataclass
class Aggregate:
    verified: set = field(default_factory=set)
    finalized: bool = False

    def accept(self, record):
        event = record["event"]
        table = record["table"]
        if event == "finalize":
            if self.finalized or table != "totalwatsed3.parquet":
                raise ValueError("Invalid Forest aggregation finalization")
            self.finalized = True
            return True
        counter = {"fingerprint": "bytes", "aggregate": "rows", "verify": "bytes"}[event]
        if type(record[counter]) is not int or record[counter] < 0:
            raise ValueError("Invalid Forest aggregation progress")
        if event == "verify":
            if not self.finalized or table not in SOURCES:
                raise ValueError("Invalid Forest aggregation verification")
            self.verified.add(table)
        return True

    def finish(self, code):
        if code or not self.finalized or self.verified != SOURCES:
            raise RuntimeError("Incomplete Forest aggregation")


@dataclass
class Batch:
    ids: tuple[int, ...]
    threads: int
    terminals: dict = field(default_factory=dict)
    failures: dict = field(default_factory=dict)
    maxima: dict = field(default_factory=dict)
    summary: dict | None = None
    started: bool = False

    def accept(self, record: dict) -> bool:
        """Keep attempt outcomes separate from progress and repeated diagnostics."""
        if self.summary is not None or type(record.get("v")) is not int or record["v"] != 1:
            raise ValueError("Invalid Forest progress framing")
        event = record["event"]
        if event == "batch":
            if (self.started or type(record["selected"]) is not int or record["selected"] != len(self.ids)
                    or type(record["threads"]) is not int or record["threads"] != self.threads):
                raise ValueError("Unexpected Forest selection")
            self.started = True
            return True
        if not self.started:
            raise ValueError("Missing Forest batch header")
        if event == "summary":
            self.summary = record
            return True
        if event in ("terminal", "failure", "start"):
            index = record["index"]
            if type(index) is not int or not 0 <= index < len(self.ids):
                raise ValueError("Invalid Forest control index")
            hill = self.ids[index]
            if record["id"] is not None and (type(record["id"]) is not int or record["id"] != hill):
                raise ValueError("Incorrect Forest hill ID")
            if event == "start":
                return True
            if record["control"] != f"p{hill}.run.toml":
                raise ValueError("Incorrect Forest control")
            if event == "failure":
                original = self.terminals.get(index)
                if (index in self.failures or not original or original["status"] != "failed"
                        or any(original[k] != record[k] for k in ("control", "stage", "cause", "id"))):
                    raise ValueError("Inconsistent Forest failure")
                self.failures[index] = record
                return False
            if index in self.terminals or record["status"] not in ("succeeded", "failed", "unattempted"):
                raise ValueError("Invalid or duplicate Forest terminal")
            if record["status"] == "succeeded" and (record["id"] is None or record["cause"] is not None):
                raise ValueError("Ambiguous Forest terminal")
            self.terminals[index] = record
            return True
        if event == "waiting":
            return False
        counters = {"simulation": "days", "pass": "bytes", "consolidate": "rows",
                    "fingerprint": "bytes", "aggregate": "rows", "publish": "entries"}
        if event == "validation":
            metric, = (key for key in ("read", "checked", "validated") if key in record)
        elif event == "finalize":
            metric = "table"
        elif event in counters:
            metric = counters[event]
        else:
            raise ValueError(f"Unknown Forest event {event}")
        key = (event, record.get("id"), record.get("table"), metric)
        value = 1 if event == "finalize" else record[metric]
        if type(value) is not int or value < 0:
            raise ValueError("Invalid Forest counter")
        if value <= self.maxima.get(key, -1):
            return False
        self.maxima[key] = value
        return True

    def finish(self, code):
        n = len(self.ids)
        counts = {key: sum(t["status"] == key for t in self.terminals.values())
                  for key in ("succeeded", "failed", "unattempted")}
        counts.update(selected=n, attempted=n - counts["unattempted"])
        s = self.summary
        if (not s or len(self.terminals) != n or len(self.failures) != counts["failed"]
                or any(type(s.get(k)) is not int or s[k] != v for k, v in counts.items())):
            unknown = [hill for i, hill in enumerate(self.ids) if i not in self.terminals]
            raise RuntimeError(f"Incomplete Forest accounting, unknown hills {unknown}, outcomes {self.terminals}")
        if code or counts["succeeded"] != n or s.get("published") is not True or s["error"] is not None:
            errors = [t for t in self.terminals.values() if t["status"] != "succeeded"]
            raise RuntimeError(f"Forest failed ({code}), {errors}, summary {s}")


def _execute(argv, runs, *, deadline, cancelled, progress, log, batch=None):
    """Drain both streams until EOF, including after a cooperative cancellation."""
    def expired():
        return time.monotonic() >= deadline or cancelled()

    if expired():
        raise TimeoutError("Forest cancelled before dispatch")
    # RQ supplies an absolute monotonic deadline. Poll for cancellation even on silent stages.
    with selectors.DefaultSelector() as streams, subprocess.Popen(
        argv, cwd=runs, env={}, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ) as process:
        streams.register(process.stdout, selectors.EVENT_READ)
        streams.register(process.stderr, selectors.EVENT_READ)
        pending = b""
        stop = None
        try:
            while streams.get_map() or process.poll() is None:
                if stop is None and expired():
                    stop = time.monotonic()
                    process.terminate()
                elif stop is not None and time.monotonic() - stop >= 5:  # seconds to flush terminal records
                    process.kill()
                for key, _ in streams.select(timeout=0.25):
                    data = os.read(key.fd, 65536)
                    if not data:
                        streams.unregister(key.fileobj)
                    elif key.fileobj is process.stderr:
                        log(data)
                    else:
                        *lines, pending = (pending + data).split(b"\n")
                        if len(pending) > MAX_PROGRESS_BYTES or any(len(s) > MAX_PROGRESS_BYTES for s in lines):
                            raise ValueError("Oversize Forest progress record")
                        for line in lines:
                            record = json.loads(line)
                            if not isinstance(record, dict) or type(record.get("v")) is not int or record["v"] != 1:
                                raise ValueError("Invalid Forest progress")
                            if batch is None or batch.accept(record):
                                progress(record)
            if pending:
                raise ValueError("Incomplete Forest progress record")
            if stop is not None:
                raise TimeoutError(f"Forest cancellation or deadline, outcomes {getattr(batch, 'terminals', None)}")
            if batch is not None:
                batch.finish(process.returncode)
            elif process.returncode:
                raise subprocess.CalledProcessError(process.returncode, argv)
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

    def __init__(self, directory, runs, *, threads, deadline, cancelled, progress, log):
        if type(threads) is not int or not 1 <= threads <= 16:
            raise ValueError("Forest accepts 1 through 16 threads")
        self.directory = Path(directory).resolve(strict=True)
        self.runs = Path(runs).absolute()
        self.output = self.runs.parent / "output"
        self.threads = threads
        self.callbacks = dict(deadline=deadline, cancelled=cancelled, progress=progress, log=log)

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
                "--threads", str(self.threads), "--progress-json"]
        _execute(argv, self.runs, batch=Batch(ids, self.threads), **self.callbacks)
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
        _execute(argv, self.runs, **self.callbacks)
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
            _execute([*argv, "--progress-json"], self.runs, batch=Aggregate(), **self.callbacks)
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
                _execute([*argv, control.name, path], self.runs, **self.callbacks)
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
