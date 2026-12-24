"""Run the pinned Rust generator in independent, inspectable project attempts."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess
import tempfile
import time

import yaml


@dataclass(frozen=True)
class RustBuild:
    executable: Path
    root: Path
    mapped: bool
    seed: int | None
    stage: Path | None = None
    selection: tuple[tuple[str, str], ...] = ()
    mode: int | None = None


_build: ContextVar[RustBuild | None] = ContextVar("cligen_build", default=None)


def current_build() -> RustBuild | None:
    return _build.get()


@contextmanager
def build_scope(build):
    token = _build.set(build)
    try:
        yield
    finally:
        _build.reset(token)


def _worker(build, function, *args, **kwargs):
    with build_scope(build):
        return function(*args, **kwargs)


def submit_generator(executor, function, *args, **kwargs):
    """Carry the selection through both fork and spawn process pools."""
    build = current_build()
    if build is None:
        return executor.submit(function, *args, **kwargs)
    return executor.submit(_worker, build, function, *args, **kwargs)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_status(path, **fields):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf8", delete=False) as f:
        pending = Path(f.name)
        try:
            json.dump(fields, f, sort_keys=True, indent=2)
            f.close()
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def _regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular CLIGEN file: {path.name}")
    return path


def _check_products(directory, spec):
    """Check identity at the file handoff. The generator owns weather validation."""
    cli = _regular(directory / "weather.cli")
    provenance = json.loads(_regular(directory / "weather.cli.provenance.json").read_bytes())
    quality = json.loads(_regular(directory / "weather.cli.quality.json").read_bytes())
    observed = spec.get("observed", {})
    mapped = "parquet" in observed
    if (provenance["provenance_schema_version"] != (2 if mapped else 1)
            or quality["quality_report_schema_version"] != (3 if mapped else 2)
            or quality["metrics_version"] != 3
            or quality["identity"]["provenance"] != provenance
            or provenance["artifact"]["content_sha256"] != digest(cli)
            or provenance["station"]["input_sha256"] != digest(directory / "station.par")
            or provenance["generation"]["burn_per_stream"] != spec.get("rng", {}).get("burn", 0)
            or provenance["generation"]["mode"] != spec["mode"]
            or provenance["actual"]["emitted_day_count"] <= 0):
        raise ValueError("Mismatched CLIGEN output or companions.")
    if observed:
        source = directory / (observed.get("parquet") or observed["prn"])
        if provenance["observed_input"]["input_sha256"] != digest(source):
            raise ValueError("CLIGEN observed input changed during generation.")
    if mapped:
        import pyarrow.parquet as pq

        with pq.ParquetFile(_regular(directory / "weather.cli.parquet")) as f:
            meta = f.metadata.metadata
            header = json.loads(meta[b"cligen.climate_header"])
            embedded = json.loads(meta[b"cligen.provenance"])
            artifact = embedded["artifact"]
            if (meta[b"cligen.output_schema_version"] != b"2"
                    or hashlib.sha256(meta[b"cligen.climate_header"]).hexdigest()
                    != provenance["diagnostics"]["climate_header_sha256"]
                    or artifact["output_schema"] != {"id": "org.openwepp.cligen.cli.parquet", "version": "2"}
                    or artifact["media_type"] != "application/vnd.apache.parquet"
                    or artifact["content_sha256"] is not None
                    or header["begin_year"] != provenance["actual"]["first_date"]["year"]
                    or f.metadata.num_rows != provenance["actual"]["emitted_day_count"]
                    or dict(embedded, artifact=provenance["artifact"]) != provenance):
                raise ValueError("Mismatched CLIGEN v2 climate.")
    return provenance, bool(quality["process"]["cap_give_ups"])


def _execute(command, directory, timeout):
    with (directory / "process.log").open("xb") as log:
        with subprocess.Popen(command, cwd=directory, stdout=log, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, start_new_session=True) as process:
            try:
                result = process.wait(timeout=timeout)
            finally:
                if process.poll() is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass  # Exited between poll and kill.
                    process.wait()
    if result:
        raise subprocess.CalledProcessError(result, command)


def _publish_copy(source, destination):
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp) / destination.name
        shutil.copyfile(source, staged)
        os.replace(staged, destination)


def _station_bytes(original):
    """Preserve all numeric columns, including blank padding (SPEC-PAR)."""
    prepared = original.replace(b"\r\n", b"\n")
    if prepared.isascii():
        return prepared
    # Tenerife includes UTF-8 names and BOMs. Only the first A41 is
    # display text. Preserve byte positions, even for multibyte names.
    line, separator, rest = prepared.partition(b"\n")
    name = line[:41]
    name.decode("utf8")
    label = re.sub(rb"[\x80-\xff]", b"?", name.replace(b"\xef\xbb\xbf", b"   ", 1))
    return label + line[41:] + separator + rest


def generate(wd, station, cli_name, *, burn, years=None, prn=None, mapped=None,
             timeout=20, retries=3, silent=False, log=None, mx_adjustment=None):
    """Return whether an observed quality warning was bypassed."""
    from .rust_release import RELEASE_SHA256, SIDECAR_SHA256

    build = current_build()
    if build is None:
        raise RuntimeError("CLIGEN Rust requires a project build.")
    if Path(cli_name).name != cli_name or not cli_name.endswith(".cli"):
        raise ValueError("Expected a local climate filename.")
    if burn is not None and (type(burn) is not int or not 0 <= burn <= 99999):
        raise ValueError("Invalid CLIGEN burn.")
    if (mapped is not None) != (years is None and build.mapped):
        raise ValueError("Observed forcing does not match the project CLIGEN policy.")
    if timeout <= 0 or retries < 0:
        raise ValueError("CLIGEN needs a positive timeout and nonnegative retry count.")
    command = [str(build.executable), "run", "inp.yaml"]
    wd = Path(wd)
    for attempt in range(retries + 1):
        directory = Path(tempfile.mkdtemp(prefix="series-", dir=build.root))
        status = directory / "status.json"
        info = dict(command=[build.executable.name, *command[1:]], executable_sha256=RELEASE_SHA256, sidecar_sha256=SIDECAR_SHA256,
                    release="cligen-rs-6.0.0", requested_seed=build.seed, effective_burn=burn,
                    destination=cli_name, attempt=attempt + 1)
        write_status(status, state="working", **info)
        state = "failed"
        try:
            original = _regular(Path(station)).read_bytes()
            prepared = _station_bytes(original)
            if mx_adjustment is not None:
                info["mx_adjustment"] = dict(mx_adjustment, adjusted_station_sha256=hashlib.sha256(prepared).hexdigest())
            if prepared != original:
                (directory / "original.par").write_bytes(original)
                info["station_normalization"] = "lf" if original.isascii() else "lf_and_ascii_label"
                info["original_station_sha256"] = hashlib.sha256(original).hexdigest()
            (directory / "station.par").write_bytes(prepared)
            spec = {"cligen_runspec": 1, "station": {"par": "station.par"},
                    "mode": "continuous" if years is not None else "observed",
                    "output": {"cli": "weather.cli", "quality": True}}
            if burn is not None:
                spec["rng"] = {"burn": burn}
            if years is not None:
                spec["simulation"] = {"begin_year": 1, "years": int(years)}
            else:
                spec["simulation"] = {"interpolation": "fourier"}
                if mapped is None:
                    shutil.copyfile(_regular(Path(prn)), directory / "daily.prn")
                    spec["observed"] = {"prn": "daily.prn"}
                else:
                    table, mapping = mapped
                    table.to_parquet(directory / "daily.prn.parquet", index=False, engine="pyarrow")
                    spec.update(generation_profile="observed_parquet_v1", observed=mapping)
                    spec["output"]["parquet"] = "weather.cli.parquet"
            (directory / "inp.yaml").write_text(yaml.safe_dump(spec), encoding="utf8")
            _execute(command, directory, timeout)
            info["exit_code"] = 0
            provenance, exhausted = _check_products(directory, spec)
            info.update(effective_burn=provenance["generation"]["burn_per_stream"],
                        cli_sha256=provenance["artifact"]["content_sha256"],
                        run_id=provenance["effective_runspec_sha256"], exhausted=exhausted)
            if mapped is not None:
                info["parquet_sha256"] = digest(directory / "weather.cli.parquet")
            if exhausted and years is None and not silent:
                raise RuntimeError("cligen run_observed quality guard tripped; Rust retry cap exhausted")
            _publish_copy(directory / "weather.cli", wd / cli_name)
            state = "complete"
            return exhausted
        except subprocess.CalledProcessError as exc:
            info["exit_code"] = exc.returncode
            raise RuntimeError(f"CLIGEN Rust exited {exc.returncode}. See {directory.name}/process.log.") from exc
        except subprocess.TimeoutExpired as exc:
            state = "timed_out"
            if attempt == retries:
                raise TimeoutError(f"CLIGEN Rust timeout after {attempt + 1} attempts") from exc
            time.sleep(min(5, 0.5 * 2 ** attempt) + random.uniform(0, 0.5))
        finally:
            write_status(status, state=state, **info)
            if log is not None:
                log.write(status.read_text() + "\n")
            else:
                _publish_copy(status, wd / f"cligen_{cli_name[:-4]}.log")
