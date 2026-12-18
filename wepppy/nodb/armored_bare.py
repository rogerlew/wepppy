"""Opt-in outcrop pilot. Soil evidence and selected management are separate decisions."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from functools import lru_cache, wraps
from pathlib import Path

import numpy as np
import rasterio

from wepppy.soils.ssurgo.selection import validate_selection
from wepppy.soils.ssurgo.source import read_artifact_provenance

CLASS = "armored bare"
RELEASE = "forest-us-ssurgo-20261001-statsgo2-20161013-v1"
_DIGEST = "b971fea0a1a40cad85a28b24b33eaeef1a850723cb993a2260a7f37548df11a2"
_TABLE = Path(__file__).parent / "mods/disturbed/data/ssurgo_outcrop_20261001.csv"


def config_flag(controller, section, name):
    value = controller.config_get_raw(section, name, None)
    if value is None:
        return False
    token = str(value).strip().lower()
    if token not in ("true", "false"):
        raise ValueError(f"[{section}] {name} requires true or false")
    return token == "true"


def in_scope(controller):
    from wepppy.nodb.project_config_capabilities import resolve_run_capability_authority

    return (
        "disturbed" in (controller.mods or ())
        and resolve_run_capability_authority(controller).locale_profile
        == "continental-us"
    )


def unavailable(soils, landuse, mode):
    from wepppy.nodb.core.landuse import LanduseMode
    from wepppy.nodb.core.soils import SoilsMode

    if not in_scope(soils):
        return "Armored Bare requires Continental United States with Disturbed."
    if (
        mode != SoilsMode.Gridded
        or soils.soils_map
        or not str(soils.ssurgo_db).startswith("ssurgo/")
    ):
        return "Choose gridded SSURGO soils to use Armored Bare."
    source = soils.soil_data_source
    if source["profile"] != "wepppy-json-v1" or source["release"] != RELEASE:
        return "Armored Bare requires the October 2026 SSURGO mirror."
    if (
        not landuse
        or not landuse.domlc_d
        or not landuse.managements
        or (landuse.multi_ofe and not landuse.domlc_mofe_d)
    ):
        return "Build land use before enabling Armored Bare."
    if landuse.mode not in (LanduseMode.Gridded, LanduseMode.Single):
        return "Choose gridded land use or a single management to use Armored Bare."
    return None


def admission(soils, landuse, enabled):
    """Compare server state at admission and execution without sending run data to RQ."""
    from wepppy.nodb.core.soils import SoilsMode

    reason = unavailable(soils, landuse, SoilsMode.Gridded)
    state = [reason, getattr(landuse, "_armored_bare_origins", {})]
    if not reason:
        state.extend(
            [
                soils.soil_data_source,
                soils.soil_data_policy,
                soils.ssurgo_db,
                landuse.mode,
                landuse.domlc_d,
                getattr(landuse, "domlc_mofe_d", None),
                getattr(landuse, "_armored_bare_selections", {}),
                landuse.get_mapping_dict(),
            ]
        )
        for path in [Path(landuse.wd) / "landuse.nodb", Path(landuse.lc_fn)]:
            if path.is_file():
                info = path.stat()
                state.append((info.st_mtime_ns, info.st_size))
    signature = hashlib.sha256(json.dumps(state, sort_keys=True).encode())
    return {"enabled": enabled, "signature": signature.hexdigest()}


@lru_cache(maxsize=1)
def _survey():
    # Generated from the October 2026 national survey, see ADR-0179.
    raw = _TABLE.read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "775dd667ac7e69c9fb17133a4a3e7af47fc5da4d73b306549c3a172d06ff5a48"
    ):
        raise ValueError("Armored Bare survey evidence failed verification")
    return {row["mukey"]: row for row in csv.DictReader(io.StringIO(raw.decode()))}


def _profile(soils, key, evidence):
    """Validate the actual base artifact once per eligible MUKEY, before remapping."""
    if key not in soils.soils:
        return "no_base_soil", None
    filename = f"{key}.sol"
    if soils.soils[key].fname != filename:
        return "substituted_file", None
    record = read_artifact_provenance(str(Path(soils.soils_dir) / filename))
    if record["schema_version"] != 1 or record["mukey"] != int(key):
        raise ValueError("Armored Bare soil identity mismatch")
    source = record["source"]
    binding = source["binding"]
    if binding["schema_version"] != 1:
        raise ValueError("Unknown Armored Bare source binding")
    actual = binding["identity"]
    primary = soils.soil_data_source
    if "selection" in record:
        event = record["selection"]
        validate_selection(event, actual)
        if (
            event["configured_primary"] != primary
            or event["historical_rows_unknown"] != binding["historical_rows_unknown"]
        ):
            raise ValueError("Armored Bare primary supplier mismatch")
        if actual != primary:
            return "fallback_supplier", None
    elif soils.soil_data_policy == "mirror-first":
        raise ValueError("Missing Armored Bare soil selection event")
    if (
        actual != primary
        or actual["release"] != RELEASE
        or binding["historical_rows_unknown"] is not False
    ):
        raise ValueError("Armored Bare survey release mismatch")
    if not any(
        f["table"] == "component" and f["row_count"] > 0 for f in source["fetches"]
    ):
        raise ValueError("Missing Armored Bare source history")
    for fetch in source["fetches"]:
        manifest = fetch["metadata"]["release_manifest"]
        hashes = [
            item["sha256"]
            for item in manifest["datasets"]
            if item["dataset"] == "SSURGO"
        ]
        if (
            fetch["identity"] != actual
            or manifest["id"] != RELEASE
            or hashes != [_DIGEST]
        ):
            raise ValueError("Armored Bare survey provenance mismatch")
    built = record["cokey"]
    with (Path(soils.soils_dir) / filename).open("rb") as stream:
        header = stream.read(4096)
    match = re.search(rb"^# Major Component: (\d+)\b", header, re.MULTILINE)
    if (
        not match
        or int(match[1]) != built
        or f"# Mukey: {key}".encode() not in header.splitlines()
    ):
        raise ValueError("Armored Bare soil header differs from provenance")
    return (
        "matched" if built == int(evidence["cokey"]) else "component_mismatch"
    ), built


def _units(landuse):
    if not landuse:
        return
    if landuse.multi_ofe:
        for hill, segments in (landuse.domlc_mofe_d or {}).items():
            for segment, key in segments.items():
                yield str(hill), str(segment), str(key)
    else:
        for hill, key in (landuse.domlc_d or {}).items():
            yield str(hill), "0", str(key)


def _overlap(soils, landuse, candidates):
    """Count aligned cells in bounded windows. Missing source pixels never vote yes."""
    from wepppy.nodb.core.landuse import LanduseMode

    watershed = soils.watershed_instance
    with ExitStack() as stack:

        def opened(path):
            return stack.enter_context(rasterio.open(path))

        hills = opened(watershed.subwta)
        sources = [opened(soils.ssurgo_fn)]
        if landuse.multi_ofe:
            sources.append(opened(watershed.mofe_map))
        if landuse.mode == LanduseMode.Gridded:
            sources.append(opened(landuse.lc_fn))
        if not hills.crs or any(
            (r.shape, r.crs, r.transform) != (hills.shape, hills.crs, hills.transform)
            for r in sources
        ):
            raise ValueError(
                "Armored Bare requires aligned land use, watershed and soil rasters"
            )

        # Lookup by (hillslope, segment), allowing arbitrary positive IDs.
        keys = np.array(sorted(candidates), dtype=np.int64)
        stride = int(keys[:, 1].max()) + 1
        ids = keys[:, 0] * stride + keys[:, 1]
        target = np.array([candidates[tuple(key)] for key in keys], dtype=np.int64)
        cells, soil_cells, mapped_cells, mapped_joint = np.zeros(
            (4, len(keys)), dtype=np.int64
        )
        for _, window in hills.block_windows(1):

            def read(dataset, window=window):
                values = dataset.read(1, window=window, masked=True)
                # Float rasters may encode missing cells as NaN or extreme fill values.
                # Mask first so a missing value cannot turn into a valid integer ID.
                data = values.data
                valid = ~np.ma.getmaskarray(values)
                if data.dtype.kind == "f":
                    valid &= (
                        np.isfinite(data)
                        & (data >= 0)
                        & (data < 2**53)
                        & (data == np.floor(data))
                    )
                result = np.full(values.shape, -1, dtype=np.int64)
                result[valid] = data[valid]
                return result

            hill = read(hills)
            segment = read(sources[1]) if landuse.multi_ofe else np.zeros_like(hill)
            unit = hill * stride + segment
            index = np.searchsorted(ids, unit).clip(max=len(ids) - 1)
            selected = (unit == ids[index]) & (segment >= 0) & (segment < stride)
            if not selected.any():
                continue
            positions = index[selected]
            expected = target[positions]
            soil = read(sources[0])[selected] == expected[:, 0]
            cells += np.bincount(positions, minlength=len(ids))
            soil_cells += np.bincount(positions[soil], minlength=len(ids))
            if landuse.mode == LanduseMode.Gridded:
                mapped = read(sources[-1])[selected] == expected[:, 1]
                mapped_cells += np.bincount(positions[mapped], minlength=len(ids))
                mapped_joint += np.bincount(positions[soil & mapped], minlength=len(ids))

    counts = {}
    for i, key in enumerate(keys):
        row = {"cells": int(cells[i]), "soil_cells": int(soil_cells[i])}
        if landuse.mode == LanduseMode.Gridded:
            row.update(mapped_cells=int(mapped_cells[i]), mapped_joint=int(mapped_joint[i]))
        counts[tuple(key)] = row
    return counts


def _decisions(soils, landuse, enabled):
    from wepppy.nodb.mods.disturbed.disturbed import armored_bare_exclusion

    original = getattr(landuse, "_armored_bare_origins", {})
    explicit = getattr(landuse, "_armored_bare_selections", {})
    why = unavailable(soils, landuse, soils.mode) if enabled else "off"
    if why and not original:
        return {}, {}
    evidence = _survey() if not why else {}
    mapping = landuse.get_mapping_dict() if not why else {}
    baseline = mapping
    if mapping and getattr(landuse, "custom_mapping_relpath", None):
        from wepppy.wepp.management import load_map

        baseline = load_map(landuse.source_mapping)
    targets = [
        key for key, row in mapping.items() if row.get("DisturbedClass") == CLASS
    ]
    profiles, candidates, records = {}, {}, {}
    for hill, segment, current in _units(landuse):
        unit = f"{hill}:{segment}"
        previous = original.get(unit)
        selected = (
            previous["selected"]
            if previous and current == previous["effective"]
            else current
        )
        if hill.endswith("4"):
            continue
        raw = str((soils.raw_ssurgo_domsoil_d or {}).get(hill, ""))
        row = evidence.get(raw)
        record = records[unit] = {
            "selected": selected,
            "effective": selected,
            "mukey": raw,
            "evidence": row,
            "reason": why or "outside_screen",
        }
        if not row:
            continue
        if getattr(soils, "_armored_bare_statsgo", False):
            record["reason"] = "statsgo_fallback"
            continue
        if hill in soils.ssurgo_substitution_d or str(soils.domsoil_d.get(hill)) != raw:
            record["reason"] = "substituted_soil"
            continue
        if raw not in profiles:
            profiles[raw] = _profile(soils, raw, row)
        reason, component = profiles[raw]
        record.update(reason=reason, built_cokey=component)
        if reason != "matched":
            continue
        if (
            landuse.multi_ofe
            and not hill.endswith("1")
            and soils.watershed_instance.mofe_buffer
            and int(segment) == int(soils.watershed_instance.mofe_nsegments[hill])
        ):
            record["reason"] = "buffer"
            continue
        exclusion = armored_bare_exclusion(landuse, mapping, baseline, selected)
        if exclusion:
            record["reason"] = exclusion
            continue
        if not selected.isdecimal():
            record["reason"] = "unsupported_raster_key"
            continue
        candidates[int(hill), int(segment)] = (int(raw), int(selected))

    origins = {}
    if candidates:
        for (hill, segment), counts in _overlap(soils, landuse, candidates).items():
            unit = f"{hill}:{segment}"
            record = records[unit]
            # Preserve the historical joint count for whole-unit choices.
            joint = counts["soil_cells"]
            if "mapped_joint" in counts and explicit.get(unit) != record["selected"]:
                joint = counts["mapped_joint"]
            record.update(counts, joint=joint, reason="insufficient_overlap")
            # The selected management already applies to the entire footprint.
            if counts["soil_cells"] * 2 <= counts["cells"]:
                continue
            if len(targets) != 1:
                raise ValueError(
                    "Armored Bare requires exactly one management in the active map"
                )
            if armored_bare_exclusion(
                landuse, mapping, baseline, targets[0], target=True
            ):
                record["reason"] = "management_override"
                continue
            record.update(effective=targets[0], reason="applied")
            origins[unit] = {"selected": record["selected"], "effective": targets[0]}
    return records, origins


def record_selection(landuse, hill, segment, key):
    """Called only inside the owning Landuse mutation, even for same-key edits."""
    if "disturbed" not in (getattr(landuse, "mods", None) or ()) and not getattr(
        landuse, "_armored_bare_origins", {}
    ):
        return
    unit = f"{hill}:{segment}"
    getattr(landuse, "_armored_bare_origins", {}).pop(unit, None)
    if not hasattr(landuse, "_armored_bare_selections"):
        landuse._armored_bare_selections = {}
    landuse._armored_bare_selections[unit] = str(key)


def _assignments(landuse):
    return getattr(landuse, "domlc_d", None), getattr(landuse, "domlc_mofe_d", None)


def _current(controller):
    from wepppy.nodb.base import NoDbBase

    if isinstance(controller, NoDbBase):
        valid, _ = controller._cache_instance_matches_file_signature(
            instance=controller, filepath=controller._nodb
        )
        if not valid:
            raise RuntimeError("Project changed during Armored Bare reconciliation")


def _publish(landuse, before, after, expected_origins, origins, selections):
    with landuse.locked():
        _current(landuse)
        if (
            getattr(landuse, "_armored_bare_selections", {}) != selections
            or _assignments(landuse) != before
            or getattr(landuse, "_armored_bare_origins", {}) != expected_origins
        ):
            raise RuntimeError("Land use changed during Armored Bare reconciliation")
        landuse.domlc_d, landuse.domlc_mofe_d = deepcopy(after)
        landuse._armored_bare_origins = origins
    if landuse.multi_ofe:
        landuse._build_multiple_ofe(domlc_mofe_override=after[1])
    # Preserve unrelated manual cover and treatment overrides.
    landuse.build_managements(applied_treatments=set(landuse.managements))


@contextmanager
def reconcile(soils):
    """Wrap the normal soil-completion event, retaining reversible assignment origins."""
    enabled = soils.armored_bare_enabled
    landuse = soils.landuse_instance
    before = deepcopy(_assignments(landuse))
    old = deepcopy(getattr(landuse, "_armored_bare_origins", {}))
    selections = deepcopy(getattr(landuse, "_armored_bare_selections", {}))
    after = deepcopy(before)
    publishing = False
    done = False
    try:
        records, origins = _decisions(soils, landuse, enabled)
        for unit, row in records.items():
            hill, segment = unit.split(":")
            if segment == "0":
                after[0][hill] = row["effective"]
            else:
                after[1][hill][segment] = row["effective"]
        if after != before or origins != old:
            publishing = True
            _publish(landuse, before, after, old, origins, selections)
        yield
        if (
            _assignments(landuse) != after
            or soils.armored_bare_enabled != enabled
            or getattr(landuse, "_armored_bare_origins", {}) != origins
            or getattr(landuse, "_armored_bare_selections", {}) != selections
        ):
            raise RuntimeError("Inputs changed during Armored Bare reconciliation")
        area = (
            sum(records[unit]["cells"] for unit in origins)
            * landuse.ron_instance.cellsize**2
            / 10000
            if origins
            else 0.0
        )
        result = {
            "enabled": enabled,
            "release": RELEASE,
            "inactive_reason": unavailable(soils, landuse, soils.mode)
            if enabled
            else "off",
            "applied": len(origins),
            "area_ha": float(area),
            "detected": sum(row["evidence"] is not None for row in records.values()),
            "reasons": dict(Counter(r["reason"] for r in records.values())),
            "units": records,
        }
        with soils.locked():
            _current(landuse)
            _current(soils)
            soils._armored_bare_result = result
            soils._armored_bare_attempt = "completed"
        done = True
    finally:
        if not done and (
            publishing
            and _assignments(landuse) == after
            and getattr(landuse, "_armored_bare_origins", {}) == origins
            and getattr(landuse, "_armored_bare_selections", {}) == selections
        ):
            _publish(landuse, after, before, origins, old, selections)


def observe_build(build):
    """Include early supplier failures and builders without a completion event."""

    @wraps(build)
    def observed(soils, *args, **kwargs):
        if not (
            getattr(soils, "armored_bare_enabled", False)
            or getattr(soils, "armored_bare_result", {}).get("enabled")
        ):
            return build(soils, *args, **kwargs)
        with soils.locked():
            _current(soils)
            soils._armored_bare_attempt = "pending"
        success = False
        try:
            result = build(soils, *args, **kwargs)
            if soils.armored_bare_attempt == "pending":
                with reconcile(soils):
                    pass
            success = True
            return result
        finally:
            if not success:
                with soils.locked():
                    _current(soils)
                    soils._armored_bare_attempt = "failed"

    return observed
