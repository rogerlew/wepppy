"""Publish the selected continuous-run chemistry as a run-local dataset."""
from pathlib import Path
import re
from uuid import uuid4

from wepppy.query_engine import request_catalog_refresh
from wepppy.wepp.wq_manifest import ordered_ofes, parse_wq_manifest
from ._rust_interchange import call_wepppyo3_interchange, version_args

DATASET = "H.wq.daily.parquet"
SELECTION = "wq-selected-hillslopes.txt"


def write_chemistry_selection(receipt: Path, ids: list[int] | None) -> None:
    """Publish the IDs used by a completed native run, or mark execution pending."""
    stage = receipt.with_suffix(f".{uuid4().hex}.tmp")
    try:
        data = "pending\n" if ids is None else "".join(f"{hill}\n" for hill in sorted(ids))
        stage.write_text(data, encoding="ascii")
        stage.replace(receipt)
    finally:
        stage.unlink(missing_ok=True)


def chemistry_driver(control: Path) -> tuple[str, str, int]:
    """Read the management, climate and duration from the executed hill control."""
    native = control.with_suffix(".run.toml")
    legacy = control.with_suffix(".run")
    if native.is_symlink() or legacy.is_symlink() or (native.exists() and legacy.exists()):
        raise ValueError("Ambiguous chemistry run control")
    if native.exists():
        import tomllib
        from wepp_runner.forest_release import SCHEMAS
        data = tomllib.loads(native.read_text())
        if (data.get("schema") != SCHEMAS["hillslope"] or data.get("hillslope_id") != int(control.stem[1:])
                or data.get("water_quality", {}).get("config") != control.name
                or type(data.get("years")) is not int or data["years"] < 1):
            raise ValueError("Invalid Forest chemistry control")
        return data["inputs"]["management"], data["inputs"]["climate"], data["years"]
    records = [line.partition("#")[0].strip() for line in legacy.read_text().splitlines()]
    records = [line for line in records if line]
    return records[-7] if len(records) >= 7 else "", records[-5], int(records[-2])


def _source(control: Path) -> tuple[int, str, int, int, list[int]]:
    hill = int(control.stem[1:])
    runs = control.parent
    daily = control.with_suffix(".wq.dailyChemicals.txt")
    if control.is_symlink() or daily.is_symlink():
        raise ValueError(f"Hillslope {hill}, {daily}, record 1: selected chemistry must be run-local")
    source = control
    try:
        layers = []
        for ofe in ordered_ofes(parse_wq_manifest(control.read_text())):
            fractions = ofe.get("buried_residue_fractions")
            if not isinstance(fractions, list) or not fractions:
                raise ValueError("Expected buried_residue_fractions for every OFE.")
            layers.append(len(fractions))
        _, climate, years = chemistry_driver(control)
        source = runs / climate
        # A child may consume its parent's climate via the run deck.
        from wepppy.query_engine.activate import _is_allowed_target
        if source.suffix.lower() != ".cli" or not _is_allowed_target(runs.parents[1].resolve(), source.resolve()):
            raise ValueError("climate input is outside the project climate scope")
        with source.open() as stream:
            # Forest infile.for skips the descriptive headings. Both supported
            # CLIGEN layouts place the simulation start on the fifth record.
            version = float(next(stream).split()[0])
            next(stream)
            next(stream)
            next(stream)
            station = next(stream)
            start = int(station[20:23] if 0 < version <= 2 else station.split()[4])
    except (IndexError, OSError, StopIteration, ValueError) as exc:
        raise ValueError(f"Hillslope {hill}, {source}, invalid run or control record: {exc}") from exc
    return hill, str(daily), start, years, layers


def withdraw_chemistry(output: Path | str, *, refresh_missing: bool = False) -> None:
    target = Path(output).absolute() / "interchange" / DATASET
    if target.exists() or target.is_symlink():
        target.unlink()
    elif not refresh_missing:
        return
    request_catalog_refresh(target.parents[3], str(target))


def finalize_chemistry(output: Path) -> None:
    runs = output.parent / "runs"
    target = output / "interchange" / DATASET
    receipt = runs / SELECTION
    try:
        if receipt.is_file() and not receipt.is_symlink():
            selected = receipt.read_text().split()
            if selected == ["pending"]:
                raise ValueError(f"Native hillslope run is incomplete: {receipt}")
            ids = [int(key) for key in selected]
            if len(ids) != len(set(ids)) or any(i < 1 for i in ids):
                raise ValueError(f"Invalid hillslope selection in {receipt}")
            controls = [runs / f"p{i}.wq" for i in sorted(ids)]
        else:
            # Older clones may link parent controls. Selected native runs materialize local copies.
            controls = sorted(p for p in runs.glob("p*.wq")
                              if re.fullmatch(r"p[1-9][0-9]*", p.stem) and not p.is_symlink())
        if not controls:
            withdraw_chemistry(output)
            return
        sources = [_source(control) for control in controls]
        if target.is_symlink():
            target.unlink()  # Detach an inherited scenario link before publication.
        call_wepppyo3_interchange(
            "daily hillslope chemistry", "hillslope_chemistry_to_parquet", sources, str(target), *version_args()
        )
    except (OSError, RuntimeError, ValueError):
        withdraw_chemistry(output, refresh_missing=True)
        raise
