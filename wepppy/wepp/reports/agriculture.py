"""Summarize comparable agricultural hillslopes from completed Palouse runs."""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import hashlib
import logging
from math import isclose, isfinite
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from wepppy.wepp.interchange.hill_chemistry import SELECTION
from wepppy.wepp.management.managements import load_map

from .agriculture_chemistry import chemistry_series
from .agriculture_fertilizer import fertilizer_series


_LOG = logging.getLogger(__name__)
_METRICS = ("applied_n", "runoff", "sediment", "runoff_n", "sediment_n", "vertical_n",
            "runoff_p", "sediment_p", "vertical_p")

# One area/rate observation per mapped hillslope and physical year.
Series = dict[tuple[int, int], tuple[float, float]]


@dataclass
class _Target:
    key: str
    label: str
    assignments: dict
    mapping: dict[int, int]
    measures: dict[str, Series] = field(default_factory=lambda: {m: {} for m in _METRICS})
    phases: dict[str, Series] = field(default_factory=lambda: defaultdict(dict))
    management: dict[tuple[int, int], str] = field(default_factory=dict)
    phase_management: dict[str, dict[tuple[int, int], str]] = field(default_factory=lambda: defaultdict(dict))


def _artifact(root: Path, relative: str) -> Path | None:
    """Scenario overlays must never borrow a missing parent output or assignment."""
    path = root / relative
    return path if path.is_file() and path.resolve() == path else None


def _rows(path, columns):
    if path is None:
        return []
    try:
        return pq.ParquetFile(path).read(columns=columns).to_pylist()
    except (pa.ArrowInvalid, pa.ArrowNotImplementedError, OSError) as exc:
        _LOG.warning("Unavailable agriculture report table %s: %s", path, exc)
        return []


def _number(value):
    return isinstance(value, (float, int)) and isfinite(value)


def _assignments(root, catalog):
    result = {}
    ambiguous = set()
    mapping = {}
    path = _artifact(root, "landuse/landuse.parquet")
    for row in _rows(path, ["wepp_id", "topaz_id", "key", "_map"]):
        if row.get("_map") != "palouse-agriculture":
            continue
        hill = row.get("wepp_id")
        treatment = catalog.get(str(row.get("key")), {})
        if type(hill) is int and type(row.get("topaz_id")) is int and "FertilizerProgram" in treatment:
            if hill in result:
                ambiguous.add(hill)
            result[hill] = treatment
            mapping[hill] = row["topaz_id"]
    for hill in ambiguous:
        del result[hill], mapping[hill]
    return result, mapping


def project_treatment_label(root):
    """Describe the completed project's own agricultural landuse assignments."""
    assignments, _ = _assignments(root, load_map("palouse-agriculture"))
    labels = sorted({treatment["Description"] for treatment in assignments.values()})
    return "; ".join(labels) or "Project run (management unavailable)"


def _physical(target, root):
    fields = ["wepp_id", "year", "Hillslope Area", "Runoff Volume", "Sediment Yield"]
    path = _artifact(root, "wepp/output/interchange/loss_pw0.all_years.hill.parquet")
    areas = {}
    seen = set()
    for row in _rows(path, fields):
        hill, year, area = (row.get(k) for k in fields[:3])
        if hill not in target.assignments or type(year) is not int:
            continue
        key = hill, year
        if key in seen:
            areas.pop(key, None)
            target.measures["runoff"].pop(key, None)
            target.measures["sediment"].pop(key, None)
            continue
        seen.add(key)
        if not _number(area) or area <= 0:
            continue
        areas[key] = area
        volume = row.get("Runoff Volume")
        sediment = row.get("Sediment Yield")
        if _number(volume):
            target.measures["runoff"][key] = (area, volume / (10 * area))
        if _number(sediment):
            target.measures["sediment"][key] = (area, sediment / area)
    return areas


def _selected(root, candidates):
    """Read the completion receipt before using retained chemistry or schedules."""
    receipt = root / "wepp" / "runs" / SELECTION
    if not receipt.exists() and not receipt.is_symlink():
        return set(candidates)  # Legacy runs predate the receipt.
    if receipt.resolve() != receipt or not receipt.is_file():
        return set()
    try:
        words = receipt.read_text(encoding="ascii").split()
        if words == ["pending"]:
            return set()
        ids = {int(word) for word in words}
        if len(ids) != len(words) or any(hill < 1 for hill in ids):
            raise ValueError("invalid or duplicate selected hillslope")
    except (OSError, ValueError) as exc:
        _LOG.warning("Unavailable agriculture report selection %s: %s", receipt, exc)
        return set()
    return set(candidates) & ids


def _read_target(args, catalog):
    key, label, path = args
    root = Path(path).resolve()
    target = _Target(key, label, *_assignments(root, catalog))
    if not target.assignments:
        return target
    areas = _physical(target, root)
    selected = _selected(root, target.assignments)
    if not selected:
        return target
    wq = _artifact(root, "wepp/output/interchange/H.wq.daily.parquet")
    if wq:
        try:
            chemistry = chemistry_series(wq, selected)
        except (duckdb.Error, OSError) as exc:
            _LOG.warning("Unavailable agriculture report chemistry %s: %s", wq, exc)
            chemistry = {}
        for hill, observations in chemistry.items():
            for year, record in observations.items():
                area = record["area_ha"]
                for measure, value in record.items():
                    if measure != "area_ha":
                        target.measures[measure][hill, year] = area, value
                areas.setdefault((hill, year), area)

    supported_years = defaultdict(list)
    for hill, year in areas:
        if hill in selected:
            supported_years[hill].append(year)
    for hill, years in supported_years.items():
        signatures = {}
        cropped_fractions = {}
        yearly = {}
        annual, phases, _ = fertilizer_series(
            root, hill, target.assignments[hill], sorted(years),
            phase_identities=signatures, annual_identities=yearly, cropped_fractions=cropped_fractions,
        )
        for year, rate in annual.items():
            if (hill, year) in areas:
                target.measures["applied_n"][hill, year] = areas[hill, year] * cropped_fractions.get(hill, 1.0), rate
                if year in yearly:
                    target.management[hill, year] = yearly[year]
        for (year, crop), rate in phases.items():
            if (hill, year) in areas:
                target.phases[crop][hill, year] = areas[hill, year] * cropped_fractions.get(hill, 1.0), rate
                if (year, crop) in signatures:
                    target.phase_management[crop][hill, year] = signatures[year, crop]
    return target


def _summarize(series, mapping, *, crop_phase=False):
    """Apply the same footprint to all available targets of a measure."""
    candidates = {hill for assignments in mapping for hill in assignments}
    active = [records for records in series if records]
    active_maps = [assignment for assignment, records in zip(mapping, series) if records]
    matched = set.intersection(*(set(records) for records in active)) if active else set()
    unique_areas = {}
    invalid_hills = {hill for hill, _ in matched
                     if any(m[hill] != active_maps[0][hill] for m in active_maps)}
    for hill, year in sorted(matched):
        area = unique_areas.setdefault(hill, active[0][hill, year][0])
        # The annual loss table prints hectares to three decimal places. A
        # chemistry-only area's extra precision is still the same modeled area.
        if any(not isclose(records[hill, year][0], area, rel_tol=0, abs_tol=0.00051)
               for records in active):
            invalid_hills.add(hill)
    if crop_phase:
        matched = {point for point in matched if point[0] not in invalid_hills}
    else:
        common_years = set.intersection(*({year for _, year in records} for records in active)) if active else set()
        complete = {hill for hill in unique_areas if hill not in invalid_hills and
                    all((hill, year) in matched for year in common_years)}
        matched = {(hill, year) for hill in complete for year in common_years}
    support = sorted(matched)
    hills = {hill for hill, _ in support}
    area = sum(unique_areas[hill] for hill in hills)
    denominator = sum(unique_areas[hill] for hill, _ in support)
    coverage = {
        "hillslopes": len(hills), "area_ha": area,
        "years": sorted({year for _, year in support}),
        "excluded_hillslopes": len(candidates - hills),
    }
    if crop_phase:
        coverage["occurrence_area_ha"] = denominator
    values = [
        sum(unique_areas[hill] * records[hill, year][1] for hill, year in support) / denominator
        if denominator and records else None
        for records in series
    ]
    return values, coverage, support


def _identity(signatures, support):
    # Pair different rates only when every contributing hill/occurrence has
    # the same verified physical management and non-dose application details.
    if not support or any(key not in signatures for key in support):
        return None
    digest = hashlib.sha256()
    for key in sorted(support):
        digest.update(f"{key}:{signatures[key]}\n".encode("utf-8"))
    return digest.hexdigest()


def build_report(targets):
    """Build a compact, price-independent payload from trusted (key, label, wd) entries."""
    catalog = load_map("palouse-agriculture")
    # Bound simultaneous native scans while overlapping I/O on the large daily files.
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs = list(pool.map(lambda item: _read_target(item, catalog), targets))
    rows = []
    for run in runs:
        descriptions = sorted({record["Description"] for record in run.assignments.values()})
        rows.append({"id": run.key, "label": run.label, "treatment": "; ".join(descriptions),
                     "management_id": None,
                     "phase_n_kg_ha": {}, "phase_management_ids": {}, "values": {}})
    mapping = [r.mapping for r in runs]
    coverage = {}
    for measure in _METRICS:
        values, coverage[measure], support = _summarize([r.measures[measure] for r in runs], mapping)
        for run, row, value in zip(runs, rows, values):
            row["values"][measure] = value
            if measure == "applied_n" and value is not None:
                row["management_id"] = _identity(run.management, support)
    phase_coverage = {}
    for crop in sorted({crop for target in runs for crop in target.phases}):
        values, phase_coverage[crop], support = _summarize(
            [r.phases.get(crop, {}) for r in runs], mapping, crop_phase=True
        )
        for run, row, value in zip(runs, rows, values):
            if value is not None:
                row["phase_n_kg_ha"][crop] = value
                row["phase_management_ids"][crop] = _identity(run.phase_management[crop], support)
    # An empty intersection describes the comparison. Individually usable
    # targets remain selectable so users can choose a compatible reference.
    available = [target.key for target in runs if any(target.measures.values())]
    reference = "base" if "base" in available else next(iter(available), None)
    phase_labels = {crop: ("spring legume" if crop == "spring lentil" else crop) for crop in phase_coverage}
    return {"targets": rows, "coverage": coverage, "phase_coverage": phase_coverage,
            "phase_labels": phase_labels, "reference": reference}
