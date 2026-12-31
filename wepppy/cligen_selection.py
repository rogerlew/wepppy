"""Project CLIGEN policy. Keep controller state and launch arguments out of configuration."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Mapping

_admitted = ContextVar("admitted_cligen_selection", default=None)
_capture = ContextVar("capture_cligen_inputs", default=None)
_STALE = "The queued CLIGEN selection is stale. Rebuild climate."


def _generation_inputs(climate):
    return {
        "climate_mode": int(climate.climate_mode),
        "climate_spatialmode": int(climate.climate_spatialmode),
        "cligen_seed": climate.cligen_seed,
    }


def parse_for_admission(climate, payload):
    """Capture the effective seed and modes inside the parser's mutation lock."""
    selection = project_selection(climate)
    if not selection:
        climate.parse_inputs(payload)
        return {}
    inputs = {}
    token = _capture.set(inputs)
    try:
        climate.parse_inputs(payload)
    finally:
        _capture.reset(token)
    if not inputs:
        raise ValueError("CLIGEN inputs were not captured. Rebuild climate.")
    return {"cligen_selection": selection, "cligen_inputs": inputs}


def check_parsed_inputs(climate):
    """Run before persistence so a stale replay rolls back the whole parse."""
    capture = _capture.get()
    if capture is not None:
        capture.update(_generation_inputs(climate))
    check_admission(climate)


@contextmanager
def admitted_selection(climate, metadata, payload):
    """Keep queued identity bound through replay and generation."""
    expected = metadata.get("cligen_selection", {})
    if expected and payload is None:
        raise ValueError(_STALE)
    token = _admitted.set((expected, metadata.get("cligen_inputs")))
    try:
        check_admission(climate)
        yield
    finally:
        _admitted.reset(token)


def check_admission(climate):
    if _admitted.get() is not None:
        project_selection(climate)


CLIGEN_INVENTORY = {
    "binaries": ["cligen532", "cligen-rs-6.0.0"],
    "observed_inputs": ["prn", "parquet"],
}
KEYS = ("cligen_binary", "cligen_observed_input")
RECONSTRUCTION = "observed_reconstruction"


def validate_selection(binary: str | None, observed: str | None) -> None:
    for name, value, choices in (
        (KEYS[0], binary, CLIGEN_INVENTORY["binaries"]),
        (KEYS[1], observed, CLIGEN_INVENTORY["observed_inputs"]),
    ):
        if value is not None and (not isinstance(value, str) or value not in choices):
            raise ValueError(f"Invalid {name}. Select a supported CLIGEN option.")
    if observed == "parquet" and binary != "cligen-rs-6.0.0":
        raise ValueError("Mapped observed input requires CLIGEN Rust 6.0.0.")


def reserved_selection_key(key: str) -> bool:
    return str(key).lower().replace(":", ".").rsplit(".", 1)[-1].strip().lstrip("_") in (*KEYS, RECONSTRUCTION)


def validate_config_sections(config: Mapping[str, Mapping[str, object]]) -> None:
    """Prevent inherited or misplaced settings from becoming an unrecorded selection."""
    for section, options in config.items():
        for key in options:
            if reserved_selection_key(key) and (section != "climate" or key not in KEYS):
                raise ValueError("CLIGEN selections must use their exact names in [climate].")


def reject_overrides(values: Any) -> None:
    if values and any(reserved_selection_key(key) for key in values):
        raise ValueError("CLIGEN settings are fixed at project creation.")


def _read_selection(climate: Any, *, paired=False) -> dict[str, str]:
    """Read effective project-owned config, preserving the absence of either key."""
    if not hasattr(type(climate), "_configparser") or not hasattr(climate, "_config"):
        return {}
    parser = climate._configparser
    if any(reserved_selection_key(key) for key in parser.defaults()):
        raise ValueError("CLIGEN selections must be explicit in [climate].")
    values = {}
    for name in (*KEYS, RECONSTRUCTION):
        if parser.has_option("climate", name):
            raw = parser.get("climate", name, raw=True)
            if raw is None:
                raise ValueError(f"Empty {name} in project configuration.")
            if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"'):
                raw = raw[1:-1]
            values[name] = raw
    if values and climate.project_config_status.mode != "flattened":
        raise ValueError("CLIGEN selection requires project-owned flattened configuration.")
    if RECONSTRUCTION in values:
        if not paired or values[RECONSTRUCTION] not in ("daily", "hourly") or values.get(
            "cligen_observed_input"
        ) != "parquet":
            raise ValueError("Reconstruction requires paired Forest admission")
        return values
    validate_selection(*(values.get(key) for key in KEYS))
    return values


def project_selection(climate: Any) -> dict[str, str]:
    """Check current project authority against any job bound to this worker."""
    values = _read_selection(climate)
    admitted = _admitted.get()
    if admitted is not None:
        expected, inputs = admitted
        if expected != values or (values and inputs != _generation_inputs(climate)):
            raise ValueError(_STALE)
    return values
