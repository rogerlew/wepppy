"""Opt-in adapter. Keep native imports out of project deserialization."""

import json


def configured(owner):
    if not isinstance(getattr(owner, "_config", None), str):
        return False
    parser = owner._configparser
    if not parser.has_option("soils", "producer"):
        return False
    if parser.get("soils", "producer").strip() not in (
        "forest_rs",
        '"forest_rs"',
        "'forest_rs'",
    ):
        raise ValueError("Unknown [soils] producer")
    return True


def selected(soils):
    return getattr(soils, "forest_rs_soils", False) is True


def kernel():
    try:
        from wepppyo3 import forest_soils
    except ImportError as exc:
        raise RuntimeError(
            "Install wepppyo3.forest_soils API 1 for this project"
        ) from exc
    if getattr(forest_soils, "API_VERSION", None) != 1:
        raise RuntimeError("Expected wepppyo3.forest_soils API 1")
    if getattr(forest_soils, "ROSETTA_PTF_VERSION", None) != "0.1.0":
        raise RuntimeError("Install wepppyo3.forest_soils with native rosetta-ptf 0.1.0")
    return forest_soils


def preflight(soils, gridded):
    if isinstance(getattr(soils, "_config", None), str) and soils._configparser.has_section("forest"):
        raise ValueError("Use the paired Disturbed OSS soil builder.")
    from wepppy.nodb.core.forest import selected as forest_binary
    from wepppy.nodb.project_config_capabilities import resolve_run_capability_authority

    from .profiles import check_exporter

    locales = resolve_run_capability_authority(soils).runtime_tokens or tuple(
        soils.locales or ()
    )

    if not (
        gridded
        and "disturbed" in soils.mods
        and forest_binary(soils.wepp_instance)
        and soils.config_get_float("disturbed", "sol_ver") == 7778
        and soils.soil_input_capacity in (10, 23)
        and soils.soils_map is None
        and soils.ssurgo_db != "isric"
        and not soils.uses_esdac()
        and not soils.config_stem.startswith("ak")
        and not {"ChileCayumanque", "au", "eu"}.intersection(locales)
    ):
        raise ValueError(
            "forest_rs soils require gridded SSURGO, Disturbed V7778 and the supported Forest-RS release"
        )
    kernel()
    check_exporter()


def batch(operation, jobs):
    if not jobs:
        return {}
    try:
        response = getattr(kernel(), operation)(json.dumps(jobs, allow_nan=False))
        rows = json.loads(response)
        keys = [key for key, _ in jobs]
        if [key for key, _ in rows] != keys or len(set(keys)) != len(keys):
            raise ValueError("output identities differ from requests")
        return dict(rows)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"wepppyo3.forest_soils {operation} failed: {exc}") from exc


def build_collection(soils, collection, **kwargs):
    if not selected(soils):
        return collection.makeWeppSoils(**kwargs)
    from .survey import build

    build(
        collection, kwargs["initial_sat"], kwargs["ksflag"], soils.soil_input_capacity
    )
