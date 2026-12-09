"""Recover purchased nitrogen from executed Palouse inputs."""

from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from wepppy.wepp.interchange.hill_chemistry import _source
from wepppy.wepp.management.managements import WEPPPY_MAN_DIR, SectionType
from wepppy.wepp.management.pmetpara import _read_prepared_management
from wepppy.wepp.management.utils.rotation_stack import ManagementRotationSynth


def _local_file(directory: Path, name: str) -> Path:
    path = directory / name
    if Path(name).name != name or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular target-local management input.")
    return path


def _strip_layout(runs: Path, hill_id: int, manifest):
    """Validate the homogeneous cropped area and optional terminal grass strip."""
    count = int(manifest[16])
    if count < 1 or len(manifest) != 17 + 6 * count:
        raise ValueError("Incomplete Palouse OFE manifest.")
    schedules = [_local_file(runs, manifest[20 + 6 * index].strip()).read_text().splitlines()
                 for index in range(count)]
    grass = schedules[-1][2] == "Unfertilized grass"
    cropped = count - int(grass)
    if not cropped or any(schedule != schedules[0] for schedule in schedules[:cropped]):
        raise ValueError("Expected one common crop treatment on the cropped area.")
    if count > 1:
        physical, originals = _read_prepared_management(_local_file(runs, f"p{hill_id}.man"))
        if physical.nofe != count:
            raise ValueError("Management and chemistry have different OFE counts.")
        yearly = {loop.name: loop.data for loop in physical.years}
        for rotation in physical.man.loops:
            for year in rotation.years:
                crop = [r.loop_name for r in year[0].manindx]
                if any([r.loop_name for r in segment.manindx] != crop for segment in year[1:cropped]):
                    raise ValueError("Management differs across cropped OFEs.")
                if grass:
                    for ref in year[-1].manindx:
                        operation = yearly[ref.loop_name]
                        plant = operation.itype.loop_name
                        original = originals.get(plant, plant)
                        if operation.imngmt != 2 or original not in ("bromegr1", f"OFE{count}_bromegr1"):
                            raise ValueError("Expected an established grass toe in the executed management.")
    fraction = 1.0
    if grass:
        if len(schedules[-1]) != 10 or int(schedules[-1][6]) != 0:
            raise ValueError("Expected zero fertilizer operations on the toe.")
        from wepppy.topo.watershed_abstraction.slope_file import mofe_distance_fractions
        boundaries = mofe_distance_fractions(_local_file(runs, f"p{hill_id}.slp"))
        if len(boundaries) != count + 1 or not all(b > a for a, b in zip(boundaries, boundaries[1:])):
            raise ValueError("Invalid filter strip geometry.")
        fraction = float(boundaries[cropped])
    return schedules[0], fraction


def _applications(runs: Path, hill_id: int, cropped_fractions=None):
    manifest = _local_file(runs, f"p{hill_id}.wq").read_text().splitlines()
    schedule, fraction = _strip_layout(runs, hill_id, manifest)
    if cropped_fractions is not None:
        cropped_fractions[hill_id] = fraction
    grades = {}
    analyses = {}
    for index, line in enumerate(_local_file(runs, manifest[8].strip()).read_text().splitlines()[10:], 1):
        columns = line.split()
        if len(columns) != 10 or int(columns[0]) != index:
            raise ValueError("Invalid native fertilizer product table.")
        mineral_n = float(columns[2])
        organic_n = float(columns[4])
        if not (mineral_n >= 0 and organic_n >= 0 and mineral_n + organic_n <= 1):
            raise ValueError("Invalid product N fraction.")
        grades[index] = mineral_n + organic_n
        analyses[index] = tuple(columns[1:])

    if len(schedule) < 10 or int(schedule[6]) != len(schedule) - 10:
        raise ValueError("Incomplete dated fertilizer schedule.")
    events = {}
    for line in schedule[10:]:
        columns = line.split()
        if len(columns) != 15 or columns[4] != "3":
            raise ValueError("Unrecognized operation in the Palouse fertilizer schedule.")
        day = date(*map(int, columns[:3]))
        placement, product, dose = float(columns[5]), int(columns[6]), float(columns[7])
        if not 0 <= placement <= 1 or not math.isfinite(dose) or dose < 0:
            raise ValueError("Invalid fertilizer dose or placement.")
        key = day, product, placement
        events[key] = events.get(key, 0.0) + dose * grades[product]
        if not math.isfinite(events[key]):
            raise ValueError("Invalid total fertilizer N.")
    return events, analyses


def _year_signatures(management):
    """Fingerprint only the physical definitions used in a particular year."""
    walker = ManagementRotationSynth([management])
    sections = {
        SectionType.Plant: management.plants, SectionType.Op: management.ops,
        SectionType.Surf: management.surfs, SectionType.Ini: management.inis,
        SectionType.Contour: management.contours, SectionType.Drain: management.drains,
        SectionType.Year: management.years,
    }
    by_name = {(kind, item.name): item for kind, items in sections.items() for item in items}

    @lru_cache(maxsize=None)
    def signature(kind, name):
        item = by_name[kind, name]
        digest = hashlib.sha256(repr(walker._scenario_signature(item.data)).encode())
        for ref in walker._iter_references(item.data):
            if ref.section_type is not None and ref.loop_name:
                digest.update(signature(ref.section_type, ref.loop_name))
        return digest.digest()

    initial = management.man.ofeindx[0]
    base = signature(initial.section_type, initial.loop_name)
    return [
        hashlib.sha256(base + b"".join(signature(ref.section_type, ref.loop_name)
                                        for ref in year[0].manindx)).digest()
        for rotation in management.man.loops for year in rotation.years
    ]


def _calendar(path, year_signatures=None):
    """Identify the actual plant, planting and harvest for each scenario in each year."""
    management, identities = _read_prepared_management(path)
    if year_signatures is not None:
        year_signatures.extend(_year_signatures(management))
    years_by_name = {}
    used = {ref.loop_name for rotation in management.man.loops
            for year in rotation.years for ref in year[0].manindx}
    for year in management.years:
        if year.name not in used:
            continue
        operation = year.data
        plant = operation.itype.loop_name
        years_by_name[year.name] = (
            identities.get(plant, plant), operation.imngmt,
            str(operation.annualfallow.jdplt), str(operation.annualfallow.jdharv),
        )
    return [
        tuple(years_by_name[ref.loop_name] for ref in year[0].manindx)
        for rotation in management.man.loops for year in rotation.years
    ]


@lru_cache(maxsize=16)
def _catalog_calendar(management_file):
    root = Path(WEPPPY_MAN_DIR) / "Palouse"
    path = Path(WEPPPY_MAN_DIR) / management_file
    if path.parent != root:
        raise ValueError("Unrecognized catalog management.")
    return _calendar(_local_file(root, path.name))


def _event_identity(key, analyses):
    day, product, placement = key
    product_definition = " ".join(analyses[product])
    return f"{day.isoformat()} {product} {product_definition} {placement.hex()}\n".encode()


def _executed_calendar(runs, hill_id, driver):
    """Read the run duration and actual local or parent-owned CLIGEN start."""
    leaf = f"p{hill_id}.cli"
    wd = runs.parents[1]
    climate_record = driver[-5]
    if climate_record == leaf:
        _local_file(runs, leaf)
    elif (wd.parts[-4:-1] == ("_pups", "omni", "scenarios")
          and climate_record == f"../../../../../../wepp/runs/{leaf}"):
        parent = wd.parents[3]
        parent_runs = parent / "wepp" / "runs"
        if parent_runs.is_symlink() or parent_runs.parent.is_symlink():
            raise ValueError("Parent climate directory is linked.")
        _local_file(parent_runs, leaf)
    else:
        raise ValueError("Unexpected physical climate path.")
    _, _, start, duration, _ = _source(runs / f"p{hill_id}.wq")
    return start, duration


def _crop_phases(runs, hill_id, treatment, years, events, analyses, phase_identities, annual_identities):
    name = f"p{hill_id}.man"
    lines = _local_file(runs, f"p{hill_id}.run").read_text().splitlines()
    driver = [record for line in lines if (record := line.partition("#")[0].strip())]
    if len(driver) < 7 or driver[-7] != name:
        raise ValueError("Unverified physical management or simulation duration.")
    start, duration = _executed_calendar(runs, hill_id, driver)
    end = start + duration - 1
    supported = set(years)
    management = _local_file(runs, name)
    catalog = _catalog_calendar(treatment["ManagementFile"])
    physical = [] if phase_identities is not None or annual_identities is not None else None
    calendar = _calendar(management, physical)
    phases = treatment["FertilizerProgram"]["phases"]
    if len(catalog) < len(phases) or len(calendar) != duration or not phases:
        raise ValueError("Incomplete management calendar.")
    uncertain_years = {
        start + i for i, year in enumerate(calendar) if year != catalog[i % len(phases)]
    }
    expected = set()
    occurrences = {}
    missing_event_years = set()
    # The last simulated autumn can sow wheat for a harvest outside the period.
    for idx, harvest_year in enumerate(range(start, end + 2)):
        phase = phases[idx % len(phases)]
        complete = harvest_year <= end
        keys = []
        for app in phase["applications"]:
            year = harvest_year + app["year_offset"]
            if not start <= year <= end:
                complete = False
                continue
            day = date(year, 1, 1) + timedelta(days=app["model_day"] - 1)
            key = day, app["product_id"], app["surface_fraction"]
            if key in expected:
                uncertain_years.add(year)
            expected.add(key)
            if key not in events:
                missing_event_years.add(year)
                complete = False
            keys.append(key)
        if complete:
            occurrences[harvest_year, phase["crop"]] = keys
    # An unassigned event could affect the crop occupying that calendar year
    # or the following harvest if the winter crop was planted in autumn.
    uncertain_years.update(day.year for day, _, _ in events.keys() - expected)

    result = {}
    for occurrence, keys in occurrences.items():
        active_years = {occurrence[0], *(day.year for day, _, _ in keys)}
        if active_years & uncertain_years or not active_years.issubset(supported):
            continue
        result[occurrence] = sum(events[key] for key in keys)
        if phase_identities is not None:
            signature = hashlib.sha256(treatment["ManagementFile"].encode())
            for year in sorted(active_years):
                signature.update(physical[year - start])
            for key in sorted(keys):
                signature.update(_event_identity(key, analyses))
            phase_identities[occurrence] = signature.hexdigest()

    if annual_identities is not None:
        verified_years = supported.intersection(range(start, end + 1)) - uncertain_years - missing_event_years
        yearly = {}
        for year in verified_years:
            signature = hashlib.sha256(treatment["ManagementFile"].encode())
            signature.update(physical[year - start])
            yearly[year] = signature
        for key in sorted(events):
            if key[0].year in yearly:
                yearly[key[0].year].update(_event_identity(key, analyses))
        annual_identities.update((year, signature.hexdigest()) for year, signature in yearly.items())

    if uncertain_years or missing_event_years:
        return result, None
    # Keep the full-run signature for callers comparing entire treatments.
    signature = hashlib.sha256(management.read_bytes())
    for key in sorted(events):
        signature.update(_event_identity(key, analyses))
    return result, signature.hexdigest()


def fertilizer_series(
    wd: Path, hill_id: int, treatment: dict, years: list[int],
    *, phase_identities: dict[tuple[int, str], str] | None = None,
    annual_identities: dict[int, str] | None = None,
    cropped_fractions: dict[int, float] | None = None,
) -> tuple[dict[int, float], dict[tuple[int, str], float], str | None]:
    """Return kg N/ha per calendar year and complete receiving-crop occurrence.

    Rates describe the cropped area of a uniform Palouse treatment.
    Missing or malformed inputs yield missing economics. Annual expenditure can
    still be verified when the crop phase or physical management is ambiguous.
    Optional identities describe the physical management and fertilizer operations
    within each verified calendar year or complete receiving-crop occurrence.
    """
    if phase_identities is not None:
        phase_identities.clear()
    if annual_identities is not None:
        annual_identities.clear()
    wd = Path(wd)
    runs = wd / "wepp" / "runs"
    if (wd / "wepp").is_symlink() or runs.is_symlink() or not years:
        return {}, {}, None
    try:
        events, analyses = _applications(runs, hill_id, cropped_fractions)
    except (OSError, UnicodeError, ValueError, IndexError, KeyError):
        return {}, {}, None
    annual = dict.fromkeys(years, 0.0)
    for (day, _, _), amount in events.items():
        if day.year in annual:
            annual[day.year] += amount

    try:
        phases, identity = _crop_phases(runs, hill_id, treatment, years, events, analyses,
                                      phase_identities, annual_identities)
    except (OSError, ValueError, IndexError, KeyError, AttributeError, TypeError, AssertionError):
        # The native management parser uses assertions for malformed crop records.
        # Its failure affects only crop attribution and N-only pair eligibility.
        return annual, {}, None
    return annual, phases, identity
