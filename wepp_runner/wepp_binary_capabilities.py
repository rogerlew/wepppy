"""Installed release capabilities shared by Builder and run-time selection."""
from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path

from .wepp_runner import (
    _collect_binary_identity,
    get_linux_wepp_bin_opts,
    get_linux_wepp_bin_role_paths,
)

__all__ = ['get_pollutant_mode', 'pollutant_modes', 'read_binary_capabilities', 'get_binary_capabilities', 'get_compatible_wepp_bin_opts', 'binary_selection_revision', 'get_soil_input_capacity', 'read_soil_input_capacity']
FEATURES = ('mofe_supported', 'single_user_defined_inputs_supported')


# Positional releases already supporting the legacy adapter at the POL-01
# checkpoint. A missing declaration on a new executable conveys no capability.
_LEGACY_PHOSPHORUS = frozenset("""
latest wepp_02a7043 wepp_050dd9d wepp_127f751 wepp_201e020 wepp_250915 wepp_251003 wepp_260319 wepp_260324
wepp_260409 wepp_260414 wepp_260417 wepp_260418 wepp_260419 wepp_260420 wepp_260421 wepp_260421b
wepp_260425 wepp_260426 wepp_260427 wepp_260428 wepp_260429 wepp_260430 wepp_260514 wepp_260515d_hill_c015
wepp_260525 wepp_260606 wepp_260714 wepp_260723 wepp_260725 wepp_260726 wepp_260803 wepp_261010
wepp_261021 wepp_261026 wepp_261029 wepp_261118 wepp_261121 wepp_261207 wepp_261210 wepp_2708301
wepp_30ae9f7 wepp_31131a7 wepp_347f3bd wepp_4f63445 wepp_548fe07 wepp_57943e5 wepp_57afbc8 wepp_580097
wepp_64bf5aa wepp_6714fc wepp_6e47b5a wepp_726fbd5 wepp_726fbd5_debug wepp_81fd281 wepp_8c6b313
wepp_a557997 wepp_aa57a1d wepp_bcf2ac5 wepp_bd16b69 wepp_da205e9 wepp_da7e67f wepp_dbc4b57 wepp_dcc52a6
wepp_de244d1 wepp_e4cdc93 wepp_eeaed4b wepp_reveg wepp_reveg_0b83dee wepp_reveg_1fcd1e8 wepp_reveg_2e59287
wepp_reveg_447f8a9 wepp_reveg_4ada0c6 wepp_reveg_5acde3e wepp_reveg_8e0b643 wepp_reveg_a4a7678
wepp_reveg_d3da1f6 wepp_reveg_d724fbd wepp_reveg_ea925d5
""".split())


def _pollutant_mode(features: dict, *, native: bool) -> str | None:
    keys = {"pollutants_supported", "pollutants_version", "pollutants_hbp_schema", "phosphorus_txt_supported"}
    if not keys.intersection(features):
        return None
    legacy = features.get("phosphorus_txt_supported", False)
    if (features.get("pollutants_supported", False) is False and type(legacy) is bool
            and not {"pollutants_version", "pollutants_hbp_schema"}.intersection(features)):
        return "legacy" if legacy and not native else "none"
    if (native and features.get("pollutants_supported") is True
            and features.get("phosphorus_txt_supported") is False
            and type(features.get("pollutants_version")) is int and features["pollutants_version"] == 1
            and features.get("pollutants_hbp_schema") == "2.3" and features.get("hbp_supported") is True):
        return "v1"
    raise ValueError("Unsupported WEPP pollutant declaration")


def _installed_mode(binary_id: str) -> str:
    modes = []
    _read_release_capabilities(*get_linux_wepp_bin_role_paths(binary_id), modes=modes)
    if modes[0] != modes[1]:
        raise ValueError("WEPP pollutant declarations disagree")
    return modes[0] or ("legacy" if binary_id in _LEGACY_PHOSPHORUS else "none")


def get_pollutant_mode(binary_id: str) -> str:
    """Resolve the pollutant adapter separately from the boolean selection API."""
    if binary_id not in get_linux_wepp_bin_opts():
        raise ValueError("WEPP executable is unavailable")
    return _installed_mode(binary_id)


def pollutant_modes(choices) -> dict[str, str]:
    """One broken optional release must not prevent the run page loading."""
    installed = set(get_linux_wepp_bin_opts())
    result = {}
    for name in choices:
        try:
            result[name] = _installed_mode(name) if name in installed else "unavailable"
        except (ValueError, OSError):
            result[name] = "unavailable"
    return result


def read_binary_capabilities(watershed_path: str, hillslope_path: str) -> dict[str, bool]:
    """Validate fresh role sidecars; preserve the boolean selection-feature API."""
    features, _ = _read_release_capabilities(watershed_path, hillslope_path)
    return features


def read_soil_input_capacity(watershed_path: str, hillslope_path: str) -> int:
    """Return the validated paired input capacity; legacy declarations mean ten."""
    _, capacity = _read_release_capabilities(watershed_path, hillslope_path)
    return capacity


def _read_release_capabilities(watershed_path: str, hillslope_path: str, *, modes=None):
    """Validate boolean features and integer input capacity in one metadata read."""
    declarations = []
    formats = []
    releases = []
    capacities = []
    for role, executable in (('watershed', watershed_path), ('hillslope', hillslope_path)):
        if not Path(executable).is_file() or not os.access(executable, os.X_OK):
            raise ValueError(f'WEPP {role} executable is unavailable: {executable}')
        sidecar = Path(str(executable) + '.json')
        try:
            raw = sidecar.read_text(encoding='utf-8')
        except FileNotFoundError:
            if modes is not None:
                modes.append(None)
            declarations.append(dict.fromkeys(FEATURES))
            formats.append(False)
            releases.append(None)
            capacities.append(None)
            continue
        except OSError as exc:
            raise ValueError(f'Cannot read WEPP {role} release capabilities: {sidecar}') from exc
        try:
            payload = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise ValueError(f'Invalid WEPP {role} release metadata: {sidecar}') from exc
        if not isinstance(payload, dict) or payload.get('schema') != 'wepp-binary-release-metadata-v1':
            raise ValueError(f'Invalid WEPP {role} release metadata schema: {sidecar}')
        if payload.get('binary_role') != role:
            raise ValueError(f'WEPP release sidecar has incorrect binary_role: {sidecar}')
        if payload.get('binary_name') != Path(executable).resolve().name:
            raise ValueError(f'WEPP release sidecar has incorrect binary_name: {sidecar}')
        release = tuple(payload.get(key) for key in ('release_tag', 'source_repo', 'source_branch', 'source_commit'))
        releases.append(release)
        features = payload.get('features')
        if not isinstance(features, dict):
            raise ValueError(f'WEPP release sidecar features must be an object: {sidecar}')
        native = any(key in features for key in ("run_file_version", "run_file_schemas", "run_file_format"))
        formats.append(native)
        if native:
            from .forest_release import SCHEMAS
            if (features.get("run_file_format") != "toml" or type(features.get("run_file_version")) is not int
                    or features["run_file_version"] != 1 or features.get("run_file_schemas") != SCHEMAS):
                raise ValueError("Unsupported WEPP run file declaration")
        if modes is not None:
            modes.append(_pollutant_mode(features, native=native))
        identity = _collect_binary_identity(executable)
        if identity['binary_identity_status'] != 'ok' or payload.get('sha256') != identity['binary_sha256']:
            raise ValueError(f'WEPP release sidecar sha256 does not match executable: {sidecar}')
        capacity = features.get('soil_input_capacity')
        if 'soil_input_capacity' in features and (type(capacity) is not int or not 1 <= capacity <= 23):
            raise ValueError(f'WEPP soil_input_capacity must be an integer from 1 through 23: {sidecar}')
        capacities.append(capacity)
        selected = {key: features.get(key) for key in FEATURES}
        if any(key in features and type(features[key]) is not bool for key in FEATURES):
            raise ValueError(f'WEPP release capability declarations must be boolean: {sidecar}')
        if (capacity is not None or any(value is True for value in selected.values())) and not all(isinstance(value, str) and value for value in release):
            raise ValueError(f'WEPP declared capabilities require release/source identity: {sidecar}')
        declarations.append(selected)
    if any(formats):
        from .forest_release import RELEASE, installed
        directory = Path(watershed_path).parent
        if not all(formats) or (Path(watershed_path), Path(hillslope_path)) != (
                directory / RELEASE, directory / (RELEASE + "_hill")):
            raise ValueError("Expected matching published WEPP TOML roles")
        if not installed(directory):
            raise ValueError("Unverified Forest executable pair")
    if capacities[0] != capacities[1]:
        raise ValueError("WEPP watershed and hillslope soil input capacities disagree.")
    if declarations[0] != declarations[1]:
        raise ValueError('WEPP watershed and hillslope release capability declarations disagree.')
    if all(release is not None for release in releases) and releases[0] != releases[1]:
        raise ValueError('WEPP watershed and hillslope release/source identities disagree.')
    return {key: value is True for key, value in declarations[0].items()}, capacities[0] or 10


def get_binary_capabilities(binary_id: str) -> dict[str, bool]:
    """Resolve only exact installed provider IDs, never user-supplied paths."""
    if binary_id not in get_linux_wepp_bin_opts():
        raise ValueError(f'WEPP executable is not installed: {binary_id!r}')
    return read_binary_capabilities(*get_linux_wepp_bin_role_paths(binary_id))


def get_soil_input_capacity(binary_id: str | None) -> int:
    """Resolve capacity for the same matched role paths used by the runner."""
    if binary_id is not None and binary_id not in get_linux_wepp_bin_opts():
        raise ValueError(f'WEPP executable is not installed: {binary_id!r}')
    return read_soil_input_capacity(*get_linux_wepp_bin_role_paths(binary_id))


def get_compatible_wepp_bin_opts(*, multi_ofe: bool = False,
                                single_user_defined_inputs: bool = False) -> tuple[str, ...]:
    """Return current provider choices satisfying the requested input capabilities."""
    choices = []
    for binary_id in dict.fromkeys(get_linux_wepp_bin_opts()):
        capabilities = get_binary_capabilities(binary_id)
        if multi_ofe and not capabilities['mofe_supported']:
            continue
        if single_user_defined_inputs and not capabilities['single_user_defined_inputs_supported']:
            continue
        choices.append(binary_id)
    return tuple(choices)


def sidecar_revision(paths) -> str:
    """Hash actual sidecar bytes even when changed metadata has the same booleans."""
    hashes = []
    for path in paths:
        try:
            hashes.append(hashlib.sha256(Path(str(path) + ".json").read_bytes()).hexdigest())
        except FileNotFoundError:
            hashes.append(None)
    return hashlib.sha256(json.dumps(hashes).encode()).hexdigest()


def binary_selection_revision(binary_ids: tuple[str, ...]) -> str:
    """Bind effective choice metadata to current executable role bytes."""
    payload = {
        binary_id: {
            'features': get_binary_capabilities(binary_id),
            'soil_input_capacity': get_soil_input_capacity(binary_id),
            'sidecars': sidecar_revision(get_linux_wepp_bin_role_paths(binary_id)),
            'roles': [_collect_binary_identity(path)['binary_sha256']
                      for path in get_linux_wepp_bin_role_paths(binary_id)],
        }
        for binary_id in binary_ids
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode('utf-8')).hexdigest()
