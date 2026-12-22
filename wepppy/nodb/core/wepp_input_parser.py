from __future__ import annotations

from wepppy.nodb.single_input_policy import require_wepp_input_policy
from .soil_anisotropy import parse_anisotropy_inputs
from wepppy.nodb.wepp_binary_policy import validate_project_wepp_binary_selection
from typing import TYPE_CHECKING, Any

from wepppy.all_your_base import isfloat, isint
from wepp_runner.wepp_runner import infer_pass_family_for_wepp_bin

if TYPE_CHECKING:
    from wepppy.nodb.core.wepp import Wepp


_TRUE_TOKENS = {"1", "true", "yes", "on"}
_FALSE_TOKENS = {"0", "false", "no", "off"}


def _coerce_optional_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        token = value.strip().lower()
        if token in _TRUE_TOKENS:
            return True
        if token in _FALSE_TOKENS:
            return False
    return None


class WeppInputParser:
    def parse(self, wepp: "Wepp", kwds: dict[str, Any]) -> None:
        anisotropy = parse_anisotropy_inputs(
            wepp, kwds, developer_mode=wepp.ron_instance.developer_mode
            if any(key in kwds for key in ("soil_anisotropy_upper", "soil_anisotropy_lower")) else False,
        )
        requested_binary = kwds.get("wepp_bin")
        if isinstance(requested_binary, (list, tuple, set)):
            requested_binary = next((item for item in requested_binary if item not in (None, "")), None)
        validate_project_wepp_binary_selection(wepp, requested_binary)
        require_wepp_input_policy(wepp, binary=requested_binary)
        from wepp_runner.forest_release import RELEASE
        effective = requested_binary or getattr(wepp, "wepp_bin", None)
        from .pollutants import legacy_phosphorus
        legacy = legacy_phosphorus(effective)
        if not legacy:
            from .forest import reject_legacy_phosphorus
            reject_legacy_phosphorus(kwds)
        if "pollutants" in kwds:
            from .pollutants import resolve
            if effective != RELEASE:
                raise ValueError("Choose a pollutant-capable WEPP executable.")
            panel = resolve(wepp, kwds)
            panel.pop("replace_spatial", None)
            wepp.pollutants = panel
        elif effective != RELEASE and isinstance(getattr(wepp, "pollutants", None), dict):
            wepp.pollutants = dict(wepp.pollutants, enabled=False)
        if "trace_hillslope_sediment" in kwds:
            wepp.trace_hillslope_sediment = kwds["trace_hillslope_sediment"]
        if "hillslope_event_threshold_kg" in kwds:
            wepp.hillslope_event_threshold_kg = kwds["hillslope_event_threshold_kg"]
        wepp.baseflow_opts.parse_inputs(kwds)
        if legacy:
            wepp.phosphorus_opts.parse_inputs(kwds)
        if hasattr(wepp, "tcr_opts"):
            wepp.tcr_opts.parse_inputs(kwds)

        if hasattr(wepp, "snow_opts"):
            wepp.snow_opts.parse_inputs(kwds)

        if hasattr(wepp, "frost_opts"):
            wepp.frost_opts.parse_inputs(kwds)
        else:
            from wepppy.nodb.core.wepp import FrostOpts

            wepp.frost_opts = FrostOpts()

        wepp._guard_unitized_bounds()

        _channel_critical_shear = kwds.get("channel_critical_shear", None)
        if isfloat(_channel_critical_shear):
            wepp._channel_critical_shear = float(_channel_critical_shear)
            wepp._channel_critical_shear_overridden = True

        _channel_erodibility = kwds.get("channel_erodibility", None)
        if isfloat(_channel_erodibility):
            wepp._channel_erodibility = float(_channel_erodibility)

        _channel_manning_roughness_coefficient_bare = kwds.get(
            "channel_manning_roughness_coefficient_bare", None
        )
        if isfloat(_channel_manning_roughness_coefficient_bare):
            wepp._channel_manning_roughness_coefficient_bare = float(
                _channel_manning_roughness_coefficient_bare
            )

        _channel_manning_roughness_coefficient_veg = kwds.get(
            "channel_manning_roughness_coefficient_veg", None
        )
        if isfloat(_channel_manning_roughness_coefficient_veg):
            wepp._channel_manning_roughness_coefficient_veg = float(
                _channel_manning_roughness_coefficient_veg
            )

        _minimum_channel_width_m = kwds.get("minimum_channel_width_m", None)
        if isfloat(_minimum_channel_width_m):
            wepp._minimum_channel_width_m = float(_minimum_channel_width_m)

        _pmet_kcb = kwds.get("pmet_kcb", None)
        if isfloat(_pmet_kcb):
            wepp._pmet_kcb = float(_pmet_kcb)

        _pmet_rawp = kwds.get("pmet_rawp", None)
        if isfloat(_pmet_rawp):
            wepp._pmet_rawp = float(_pmet_rawp)

        if "kslast" in kwds:
            _kslast = kwds["kslast"]
            if isinstance(_kslast, (list, tuple, set)):
                _kslast = next((item for item in _kslast if item not in (None, "")), "")
            if isfloat(_kslast):
                wepp._kslast = float(_kslast)
            else:
                if _kslast in (None, ""):
                    wepp._kslast = None
                elif isinstance(_kslast, str) and _kslast.strip().lower().startswith("none"):
                    wepp._kslast = None

        _wepp_bin = kwds.get("wepp_bin", None)
        if isinstance(_wepp_bin, (list, tuple, set)):
            _wepp_bin = next((item for item in _wepp_bin if item not in (None, "")), None)
        if _wepp_bin is not None:
            wepp._wepp_bin = _wepp_bin

        _pass_family = kwds.get("pass_family", None)
        if isinstance(_pass_family, (list, tuple, set)):
            _pass_family = next((item for item in _pass_family if item not in (None, "")), None)

        if _pass_family not in (None, ""):
            normalized_pass_family = str(_pass_family).strip().lower()
            if normalized_pass_family not in {"legacy_ascii", "hbp"}:
                raise ValueError("pass_family must be 'legacy_ascii' or 'hbp'")
            wepp._pass_family = normalized_pass_family
        elif _wepp_bin is not None:
            wepp._pass_family = infer_pass_family_for_wepp_bin(_wepp_bin)

        _dtchr_override = kwds.get("dtchr_override", None)
        if isfloat(_dtchr_override):
            _dtchr_override = int(_dtchr_override)
            if _dtchr_override < 60:
                raise ValueError("dtchr_override must be at least 60")
            wepp._dtchr_override = _dtchr_override

        _ichout_override = kwds.get("ichout_override", None)
        if _ichout_override is not None:
            if _ichout_override == "":
                wepp._ichout_override = None
            elif isint(_ichout_override):
                _ichout_value = int(_ichout_override)
                if _ichout_value not in (1, 3):
                    raise ValueError(
                        "ichout_override must be 1 (peak only) or 3 (full timestep hydrograph)"
                    )
                wepp._ichout_override = _ichout_value

        _chn_topaz_ids_of_interest = kwds.get("chn_topaz_ids_of_interest", None)
        if _chn_topaz_ids_of_interest is not None:
            values: list[int] = []
            if isinstance(_chn_topaz_ids_of_interest, (list, tuple, set)):
                for entry in _chn_topaz_ids_of_interest:
                    if entry in (None, ""):
                        continue
                    values.append(int(entry))
            else:
                tokens = str(_chn_topaz_ids_of_interest)
                if "," in tokens:
                    values = [int(v.strip()) for v in tokens.split(",") if v.strip()]
                elif " " in tokens:
                    values = [int(v.strip()) for v in tokens.split(" ") if v.strip()]
                else:
                    tokens = tokens.strip()
                    if tokens:
                        values = [int(tokens)]
            wepp._chn_topaz_ids_of_interest = values

        _delete_after_interchange = kwds.get("delete_after_interchange", None)
        if isinstance(_delete_after_interchange, (list, tuple, set)):
            _delete_after_interchange = next(
                (
                    item
                    for item in _delete_after_interchange
                    if item not in (None, "")
                ),
                None,
            )
        delete_after_interchange = _coerce_optional_bool(_delete_after_interchange)
        if delete_after_interchange is not None:
            # parse_inputs runs inside Wepp.parse_inputs() lock scope.
            # Setting the @nodb_setter property here would attempt to re-lock.
            wepp._delete_after_interchange = bool(delete_after_interchange)

        for name, value in anisotropy.items():
            setattr(wepp, "_" + name, value)
