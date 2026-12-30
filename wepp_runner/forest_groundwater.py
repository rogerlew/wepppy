"""Prepare HBP 3.0 generations with a pinned GW7a executable pair."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import toml

from . import forest_recharge as gw
from .channel_soil import generated_7778
from .forest_controls import inspect_controls, read_watershed, write_control
from .forest_release import digest
from .wepp_rs_runner import _execute


@dataclass(frozen=True)
class Candidate:
    """Operator pins from outside the project. Never execute a project-supplied binary."""

    router: Path
    sha256: str
    commit: str
    reader_sha256: str

    @property
    def writer(self):
        return self.router.with_name(self.router.name + "_hill")

    def check(self):
        from wepppyo3.wepp_interchange import wepp_interchange_rust as native

        if not self.router.is_absolute():
            raise ValueError("Expected an absolute staged executable path")
        if digest(Path(native.__file__)) != self.reader_sha256:
            raise ValueError("Install the qualified wepppyo3 interchange reader")
        claims = {}
        for role, path in [("hillslope", self.writer), ("watershed", self.router)]:
            sidecar = path.with_name(path.name + ".json")
            if sidecar.is_symlink() or digest(path) != self.sha256:
                raise ValueError(f"Untrusted Forest {role} artifact")
            info = json.loads(sidecar.read_bytes())
            expected = {
                "schema": "wepp-binary-release-metadata-v1",
                "binary_name": path.name,
                "binary_role": role,
                "source_commit": self.commit,
                "sha256": self.sha256,
                "source_repo": "wepp-in-the-woods/wepp-forest-rs",
                "validation": {"status": "candidate"},
            }
            if any(info.get(k) != v for k, v in expected.items()):
                raise ValueError(f"Wrong Forest {role} sidecar")
            actual = json.loads(
                subprocess.check_output(
                    [path.absolute(), "capabilities", "--json"], timeout=10, env={}
                )
            )
            if json.dumps(actual, sort_keys=True) != json.dumps(
                info["features"], sort_keys=True
            ):
                raise ValueError(f"Stale Forest {role} capabilities")
            claims[role] = actual, info["features"]
        return gw.preflight(
            writer=claims["hillslope"][0],
            writer_sidecar=claims["hillslope"][1],
            router=claims["watershed"][0],
            router_sidecar=claims["watershed"][1],
            extension=native,
        )


def _real(value, *, positive=False, fraction=False):
    import math

    if (
        type(value) not in (int, float)
        or not math.isfinite(value)
        or value < 0
        or (positive and value == 0)
        or (fraction and value > 1)
    ):
        raise ValueError(f"Invalid groundwater value {value!r}")


def _parameters(reaches):
    if reaches is None:
        return  # Forest computes capacities from verified hill and channel areas.
    if not reaches:
        raise ValueError("Missing channel groundwater definitions")
    names = {
        "drainable_depth_m",
        "shallow_turnover_days",
        "initial_shallow_fraction",
        "local_return_fraction",
    }
    for i, row in enumerate(reaches, 1):
        if (
            set(row) != names | {"reach_id"}
            or type(row["reach_id"]) is not int
            or row["reach_id"] != i
        ):
            raise ValueError(
                "Expected one explicit groundwater row per reach in slope order"
            )
        for key in names:
            fraction = key.endswith("_fraction")
            _real(row[key], fraction=fraction, positive=not fraction)


def _preserve_legacy_snow(inputs):
    """261222 has no phase or pack selectors. Preserve its historical behavior."""
    snow = inputs.setdefault("snow", {})
    if "precipitation_phase" not in snow and "snowpack_model" not in snow:
        snow.update(precipitation_phase="legacy_rst", snowpack_model="legacy_forest")


def _count(path):
    with path.open() as channel:
        if channel.readline().strip() != "99.1":
            raise ValueError("Expected 99.1 channel hydraulics")
        count = int(channel.readline())
        if count <= 0:
            raise ValueError("Expected positive channel count")
        return count


def _stage(source, runs, *, reaches=None, generated_bed, migrate_261222=False):
    """Copy the admitted v1 inputs. Never modify an old project, even on success."""
    _parameters(reaches)
    watershed = read_watershed(source)
    ids = tuple(range(1, len(watershed["inputs"]["hillslopes_block"]) + 1))
    hills = inspect_controls(source, ids)
    network = inspect_controls(source, ids, watershed=True)
    watershed = network["controls"]["pw0"]
    years = watershed["years"]
    controls = [*hills["controls"].values(), watershed]
    retired = {c["inputs"]["gwcoeff"] for c in controls if "gwcoeff" in c["inputs"]}
    runs.mkdir()
    for name, (resolved, expected) in (hills["files"] | network["files"]).items():
        if name.endswith(".run.toml") or name in retired:
            continue
        target = runs / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / resolved, target)
        if digest(target) != expected:
            raise ValueError(f"Input changed during staging: {name}")
    files = {}
    for i in ids:
        stem = f"p{i}"
        control = hills["controls"][stem]
        inp = control["inputs"]
        if (
            control["years"] != years
            or control["water_balance"] != "hourly"
            or "pollutants" in inp
            or "water_quality" in control
        ):
            raise ValueError(
                "Recharge requires matching hourly histories without water quality"
            )
        inp.pop("gwcoeff", None)
        if migrate_261222:
            _preserve_legacy_snow(inp)
        control.update(schema=gw.SCHEMAS["hill"], distributed_hydrology=True)
        control["outputs"].pop("totalwatsed3")
        control["outputs"]["pass_layout"] = "interval_recharge"
        write_control(runs, stem, control)
        files[i] = _dependencies(runs, stem, inp)
    incoming = watershed["inputs"]
    incoming.pop("gwcoeff", None)
    if migrate_261222:
        _preserve_legacy_snow(incoming)
    if generated_bed is not None:
        # Only a declared WEPPpy producer can replace its own synthetic footer.
        count = len(reaches) if reaches else _count(runs / incoming["channel"])
        erodibility, shear = generated_bed
        _real(erodibility)
        _real(shear)
        soil = runs / incoming["soil"]
        if (
            soil.read_bytes()
            != generated_7778(count, erodibility, shear).encode()
        ):
            raise ValueError("Channel soil differs from the declared generated profile")
        # The original file might also be a hillslope input. Give the
        # new channel soil a dedicated path even in that case.
        incoming["soil"] = "pw0.channel.sol"
        with (runs / incoming["soil"]).open("x") as stream:
            stream.write(
                generated_7778(count, erodibility, shear, recharge=True)
            )
    definition = {
        "schema": gw.SCHEMAS["channel"],
        "hydraulics": incoming["channel"],
    }
    if reaches is not None:
        definition["reaches"] = reaches
    with (runs / "pw0.channel.toml").open("x") as stream:
        toml.dump(definition, stream)
    incoming["channel"] = "pw0.channel.toml"
    watershed["schema"] = gw.SCHEMAS["watershed"]
    return files, watershed, definition


def _dependencies(runs, stem, inputs):
    # inspect_controls bounds this prepared profile to top-level file roles.
    files = {key: runs / name for key, name in inputs.items() if isinstance(name, str)}
    return dict(files, run=runs / (stem + ".run.toml"))


def _existing(root, name):
    if (
        len(name) != 32
        or any(c not in "0123456789abcdef" for c in name)
        or (root / name).is_symlink()
    ):
        raise ValueError("Invalid generation name")
    return root / name


def _select(root, name):
    with TemporaryDirectory(dir=root) as work:
        next_pointer = Path(work) / "current"
        next_pointer.write_text(name)
        os.replace(next_pointer, root / "current")


def _check_hill_projection(writer_output, accepted, ids):
    import pyarrow.parquet as pq

    for i in ids:
        name = f"H{i}.recharge.parquet"
        native = pq.read_table(writer_output / "interchange" / name)
        published = pq.read_table(accepted / "interchange" / name)
        if not native.equals(published, check_metadata=True):
            raise ValueError(f"Native and reporting projections disagree for hill {i}")


def run(
    source: Path,
    root: Path,
    candidate: Candidate,
    *,
    first_year: int,
    reaches: list[dict] | None = None,
    migrate_261222: bool = False,
    generated_bed: tuple | None,
    threads: int,
    deadline: float,
    cancelled,
    reuse=False,
):
    """Publish only after routing and report validation. Return the immutable generation."""
    from .groundwater_reports import verify

    if type(threads) is not int or not 1 <= threads <= 16:
        raise ValueError("Forest accepts 1 through 16 threads")
    if (
        source.is_symlink()
        or root.is_symlink()
        or root.resolve().is_relative_to(source.resolve())
    ):
        raise ValueError(
            "Keep private generations separate from the source runs directory"
        )
    reader = candidate.check()
    root.mkdir(exist_ok=True, parents=True)
    root = root.resolve()
    name = uuid4().hex
    with TemporaryDirectory(dir=root) as temp:
        work = Path(temp)
        runs = work / "runs"
        files, network, definition = _stage(
            source.resolve(),
            runs,
            migrate_261222=migrate_261222,
            reaches=reaches,
            generated_bed=generated_bed,
        )
        launch = gw.HillInputs.resolve(
            first_year, network["years"], candidate.writer, files
        )

        def execute(argv):
            _execute(
                [*argv, "--threads", str(threads)],
                runs,
                deadline=deadline,
                cancelled=cancelled,
            )

        if reuse:
            old = _existing(root, (root / "current").read_text())
            owner = (old / "hill-owner").read_text()
            accepted = gw.verify_generation(_existing(root, owner) / "passes", launch)
        else:
            owner = name
            execute(
                [
                    candidate.writer,
                    "hillslopes",
                    "../native",
                    *(f"p{i}.run.toml" for i in launch.hills),
                ]
            )
            sources = [(i, work / "native" / f"H{i}.hbp") for i in launch.hills]
            accepted = work / "passes"
            gw.stage(accepted, launch, sources, reader)
            _check_hill_projection(work / "native", accepted, launch.hills)
        (work / "hill-owner").write_text(owner)
        incoming = network["inputs"]
        for row in incoming["hillslopes_block"]:
            row["pass_file"] = os.path.relpath(
                accepted / f"H{row['hillslope_id']}.hbp", runs
            )
        write_control(runs, "pw0", network)
        execute([candidate.router, "watershed", "pw0.run.toml", "../output"])
        deps = _dependencies(runs, "pw0", incoming)
        deps["channel.hydraulics"] = runs / definition["hydraulics"]
        count = len(reaches) if reaches else _count(deps["channel.hydraulics"])
        verify(work / "output", accepted, launch, count, deps, candidate.router)
        dest = root / name
        work.rename(dest)
        _select(root, name)
        return dest


@dataclass(frozen=True)
class LegacySnapshot:
    """The original project remains in place while private versions are evaluated."""

    project: Path
    binaries: Path
    files: dict[str, str]

    @classmethod
    def capture(cls, project, binaries):
        from .forest_release import verify_pair
        from .wepp_rs_runner import ForestRunner, _published

        verify_pair(binaries)
        source = project / "runs"
        output = project / "output"
        controls = read_watershed(source)
        ids = tuple(range(1, len(controls["inputs"]["hillslopes_block"]) + 1))
        hill = inspect_controls(source, ids)
        network = inspect_controls(source, ids, watershed=True)
        generation = _published(output, ids, hill["controls"])
        generation.verify(output)
        ForestRunner.watershed_hashes(output)
        files = {
            "runs/" + k: sha
            for k, (_, sha) in (hill["files"] | network["files"]).items()
        }
        files.update(
            {
                str(p.relative_to(project)): digest(p)
                for p in output.rglob("*")
                if p.is_file()
            }
        )
        return cls(project, binaries, files)

    def rollback(self, root):
        """Withdraw the private selection only after verifying the full legacy inventory."""
        if self.capture(self.project, self.binaries) != self:
            raise ValueError(
                "Original Forest generation changed. Recover the pinned backup."
            )
        (root / "current").unlink()
        return self.project
