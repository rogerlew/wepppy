"""Live executable availability without changing project-owned geometry or config."""
from __future__ import annotations

from wepp_runner.wepp_binary_capabilities import get_compatible_wepp_bin_opts
from wepppy.nodb.project_config_capabilities import capability_authority, capability_ids
from wepppy.nodb.single_input_policy import single_input_uploads_enabled

__all__ = ['project_wepp_binary_options', 'validate_project_wepp_binary_selection']


def project_wepp_binary_options(config, *, multi_ofe=None, backend=None):
    """Return governed live choices, or None for ordinary legacy selection."""
    getter = getattr(config, 'config_get_bool', None)
    flattened = bool(getter('config', 'flattened', False)) if getter else False
    uploads = single_input_uploads_enabled(config)
    multiple = bool(getattr(config, 'multi_ofe', False)) if multi_ofe is None else multi_ofe
    if not flattened and not uploads and not multiple:
        return None
    # Validate stored metadata, but geometry never determines executable support.
    # Builder geometry authorization is enforced separately from this selector.
    capability_authority(config)
    for axis in ('wepp_binaries', 'delineation_backends', 'watershed_representations'):
        capability_ids(config, axis)
    return get_compatible_wepp_bin_opts(multi_ofe=multiple, single_user_defined_inputs=uploads)


def validate_project_wepp_binary_selection(wepp, requested, *, backend=None):
    """Preserve omission/current legacy state; validate explicit changes before writes."""
    from wepp_runner.forest_release import SIDECARS
    from wepp_runner.wepp_runner import get_linux_wepp_bin_opts
    effective = getattr(wepp, "wepp_bin", None) if requested is None else requested
    if isinstance(effective, str) and (effective in SIDECARS or "/" in effective or "\\" in effective):
        if effective not in get_linux_wepp_bin_opts():
            raise ValueError("WEPP executable is not installed or does not support this project: " + repr(effective))
    if requested is None or requested == getattr(wepp, 'wepp_bin', None):
        return
    choices = project_wepp_binary_options(wepp, backend=backend)
    if choices is not None and requested not in choices:
        raise ValueError('WEPP executable is not installed or does not support this project: ' + repr(requested))


def require_execution_binary(wepp, requested=None, *, payload=None):
    """Check the live inventory for execution, including unchanged saved selections."""
    from wepp_runner.wepp_runner import get_linux_wepp_bin_opts
    if isinstance(requested, (list, tuple, set)):
        requested = next((v for v in requested if v not in (None, "")), None)
    effective = getattr(wepp, "wepp_bin", None) if requested is None else requested
    if effective is None:
        effective = "wepp"  # Legacy default alias.
    if not isinstance(effective, str) or effective not in ("wepp", *get_linux_wepp_bin_opts()):
        raise ValueError("WEPP executable is not installed or does not support this project: " + repr(effective))
    import os
    from wepp_runner.wepp_runner import get_linux_wepp_bin_role_paths
    paths = get_linux_wepp_bin_role_paths(effective)
    if any(not os.path.isfile(path) or not os.access(path, os.X_OK) for path in paths):
        raise ValueError(f"WEPP role unavailable for {effective!r}")
    choices = project_wepp_binary_options(wepp)
    if choices is not None and effective not in choices:
        raise ValueError("WEPP executable does not support this project: " + repr(effective))
    from wepppy.nodb.core import forest
    if effective == forest.RELEASE:
        from pathlib import Path
        from wepp_runner.forest_release import verify_pair
        forest.require_compatible(wepp, payload)
        verify_pair(Path(paths[0]).parent)
    return effective


def submission_metadata(wepp, payload, *, prepared, watershed_only):
    from wepppy.nodb.core import forest
    effective = require_execution_binary(wepp, payload.get("wepp_bin"), payload=payload)
    if not prepared and not watershed_only:
        forest.require_manual_support(wepp, effective)
    if "pollutants" in payload and (prepared or watershed_only or effective != forest.RELEASE):
        raise ValueError("Pollutants require full preparation with a compatible WEPP executable.")
    bootstrap = getattr(wepp, "bootstrap_enabled", False)
    if ("replace_pollutant_spatial" in payload and
            (effective == forest.RELEASE or prepared or watershed_only or not bootstrap)):
        raise ValueError("Unexpected spatial replacement confirmation.")
    if not bootstrap and "replace_spatial" in payload.get("pollutants", {}):
        raise ValueError("No Bootstrap pollutant inputs to replace.")
    meta = {"wepp_binary": effective}
    if not prepared and bootstrap:
        from wepppy.nodb.core import pollutant_bootstrap
        pollutant_bootstrap.admit(wepp, payload, meta, watershed_only=watershed_only)
    if effective == forest.RELEASE:
        meta["forest"] = forest.admission(wepp, prepared=prepared, watershed_only=watershed_only,
                                           requested=effective, payload=payload)
    return meta


def verify_submission(wepp, job, *, prepared=False, watershed_only=False):
    """Validate the submitted engine and project before worker-side mutation."""
    from wepppy.nodb.core import forest
    effective = require_execution_binary(wepp)
    if not prepared and not watershed_only:
        forest.require_manual_support(wepp, effective)
    meta = getattr(job, "meta", {})
    if "wepp_binary" in meta and meta["wepp_binary"] != effective:
        raise ValueError("WEPP executable changed after submission")
    if "forest" in meta:
        current = forest.admission(wepp, prepared=prepared, watershed_only=watershed_only)
        if current != meta["forest"]:
            raise ValueError("Forest checkout changed after submission")
