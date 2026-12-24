from __future__ import annotations

from enum import Enum
from os.path import exists as _exists
from typing import TYPE_CHECKING, Any

from wepppy.all_your_base import isfloat, isint

if TYPE_CHECKING:
    from wepppy.nodb.core.climate import Climate


class _ParserAuthorization(Enum):
    PERSISTED_CURRENT_SPATIAL = "persisted-current-spatial"


PERSISTED_CURRENT_SPATIAL_CARVEOUT = _ParserAuthorization.PERSISTED_CURRENT_SPATIAL


class ClimateInputParsingService:
    """Parse and validate incoming climate payloads for the ``Climate`` facade."""

    def parse_inputs(self, climate: "Climate", kwds: dict[str, Any]) -> None:
        from wepppy.cligen_selection import check_parsed_inputs, reject_overrides

        reject_overrides(kwds)
        # Keep parsing and state mutation under one lock scope so NoDb persists
        # once per parse_inputs() call.
        with climate.locked():
            # Resolve before any payload mutation: configuration IO failures must
            # not leave a partially parsed controller behind.
            configured_scale_map = climate.precip_scale_factor_map
            mutable_fields = {
                "_catalog_id", "_orig_cli_fn", "_climate_mode", "_climate_spatialmode",
                "_climatestation_mode",
                "_input_years", "_climate_daily_temp_ds", "_precip_scaling_mode",
                "_precip_scale_factor", "_precip_monthly_scale_factors",
                "_precip_scaling_reference", "_precip_scale_factor_map",
                "_observed_start_year", "_observed_end_year", "_future_start_year",
                "_future_end_year", "_ss_storm_date", "_ss_design_storm_amount_inches",
                "_ss_duration_of_storm_in_hours", "_ss_max_intensity_inches_per_hour",
                "_ss_time_to_peak_intensity_pct", "_ss_batch", "_cligen_seed_override",
                "_edde_projection", "_edde_provenance", "_maca_projection",
            }
            snapshot = {
                key: climate.__dict__[key]
                for key in mutable_fields
                if key in climate.__dict__
            }
            try:
                climate_mode = self._parse_core_inputs(climate, kwds)
                self._parse_mode_specific_inputs(climate, kwds, climate_mode)
                climate._precip_scale_factor_map = configured_scale_map
                check_parsed_inputs(climate)
            except (AssertionError, KeyError, TypeError, ValueError):
                for key in mutable_fields.difference(snapshot):
                    climate.__dict__.pop(key, None)
                climate.__dict__.update(snapshot)
                raise

    def _parse_core_inputs(self, climate: "Climate", kwds: dict[str, Any]) -> Any:
        from wepppy.nodb.core.climate import (
            CLIMATE_MAX_YEARS,
            ClimateMode,
            ClimatePrecipScalingMode,
            ClimateSpatialMode,
            ClimateStationMode,
            _assert_supported_climate_mode,
        )

        raw_climate_mode = kwds.get("climate_mode")
        catalog_id = kwds.get("climate_catalog_id") or kwds.get("catalog_id")
        catalog_dataset = None
        if catalog_id:
            catalog_dataset = climate._resolve_catalog_dataset(str(catalog_id))
            if catalog_dataset is None:
                raise ValueError(f"Unknown or unavailable climate catalog id: {catalog_id}")
            climate_mode = ClimateMode(int(catalog_dataset.climate_mode))
            climate._catalog_id = catalog_dataset.catalog_id
        else:
            if raw_climate_mode is None:
                raise ValueError("climate_mode not provided")
            climate_mode = ClimateMode(int(raw_climate_mode))
            climate._catalog_id = None
        _assert_supported_climate_mode(climate_mode)
        if climate_mode == ClimateMode.EddeV2 and catalog_dataset is None:
            catalog_dataset = climate._resolve_catalog_dataset("future_edde_v2")
            if catalog_dataset is None:
                raise ValueError("Future EDDE is unavailable under this project's saved capabilities")
            climate._catalog_id = catalog_dataset.catalog_id

        climate_spatialmode = kwds.get("climate_spatialmode", ClimateSpatialMode.Single)
        if catalog_dataset is not None:
            if climate_spatialmode in (None, "", "None"):
                climate_spatialmode = catalog_dataset.default_spatial_mode
            spatialmode_value = int(climate_spatialmode)
            allows_persisted_current = (
                kwds.get("_persisted_current_spatial_carveout")
                is PERSISTED_CURRENT_SPATIAL_CARVEOUT
            )
            if (
                catalog_dataset.spatial_modes
                and spatialmode_value not in catalog_dataset.spatial_modes
                and not allows_persisted_current
            ):
                raise ValueError(
                    f"Unsupported spatial mode {spatialmode_value} for catalog dataset {catalog_dataset.catalog_id}"
                )
            climate_spatialmode = ClimateSpatialMode(spatialmode_value)
        else:
            climate_spatialmode = ClimateSpatialMode(int(climate_spatialmode))

        if climate_mode == ClimateMode.SingleStorm:
            climate_spatialmode = ClimateSpatialMode.Single

        raw_station_mode = kwds.get("climatestation_mode")
        climatestation_mode = None
        if raw_station_mode not in (None, ""):
            climatestation_mode = ClimateStationMode(int(raw_station_mode))

        input_years = kwds.get("input_years", None)
        if isint(input_years):
            input_years = int(input_years)

        if climate_mode in (ClimateMode.Vanilla, ClimateMode.PRISM, ClimateMode.EOBS, ClimateMode.AGDC):
            from wepppy.cligen_selection import project_selection
            from .climate_generator import validate_continuous_years

            validate_continuous_years(project_selection(climate), climate_mode, input_years)

        if climate_mode in [ClimateMode.Vanilla]:
            assert isint(input_years)
            assert input_years > 0
            assert input_years <= CLIMATE_MAX_YEARS

        if climate_mode in [ClimateMode.ObservedDb, ClimateMode.FutureDb]:
            if climate_mode == ClimateMode.ObservedDb:
                cli_path = kwds["climate_observed_selection"]
            else:
                cli_path = kwds["climate_future_selection"]
            assert _exists(cli_path)
            climate._orig_cli_fn = cli_path

        validator = getattr(climate, "_validate_station_catalog_constraints", None)
        if callable(validator):
            validator(
                climate_mode=climate_mode,
                climate_spatialmode=climate_spatialmode,
                climatestation_mode=climatestation_mode,
            )

        if climate_mode != ClimateMode.EddeV2:
            climate._edde_provenance = None
        climate._climate_mode = climate_mode
        climate._climate_spatialmode = climate_spatialmode
        if climatestation_mode is not None:
            climate._climatestation_mode = climatestation_mode
        if climate_mode != ClimateMode.EddeV2:
            climate._input_years = input_years

        climate._climate_daily_temp_ds = kwds.get("climate_daily_temp_ds", None)

        if "cligen_seed" in kwds:
            climate._cligen_seed_override = self._parse_cligen_seed(kwds["cligen_seed"])

        if kwds.get("precip_scaling_mode", None) is not None:
            climate._precip_scaling_mode = ClimatePrecipScalingMode(int(kwds["precip_scaling_mode"]))

        if kwds.get("precip_scale_factor", None) is not None:
            if isfloat(kwds["precip_scale_factor"]):
                climate._precip_scale_factor = float(kwds["precip_scale_factor"])

        if kwds.get("precip_monthly_scale_factors_7", None) is not None:
            precip_monthly_scale_factors = []
            for i in range(12):
                v = None
                try:
                    v = float(kwds.get(f"precip_monthly_scale_factors_{i}"))
                    if v < 0.0:
                        v = 0.0
                except ValueError:
                    pass
                if v is not None:
                    precip_monthly_scale_factors.append(float(v))

            climate._precip_monthly_scale_factors = precip_monthly_scale_factors

        if kwds.get("precip_scale_reference", None) is not None:
            climate._precip_scaling_reference = kwds["precip_scale_reference"]

        return climate_mode

    @staticmethod
    def _parse_cligen_seed(value: Any) -> int | None:
        if value is None:
            return None
        if isinstance(value, bool):
            raise ValueError("cligen_seed must be an integer from 0 through 99999")
        if isinstance(value, int):
            seed = value
        elif isinstance(value, str):
            normalized = value.strip()
            if normalized == "":
                return None
            if not normalized.isascii() or not normalized.isdigit():
                raise ValueError("cligen_seed must contain only ASCII digits")
            seed = int(normalized)
        else:
            raise ValueError("cligen_seed must be an integer from 0 through 99999")

        if not 0 <= seed <= 99999:
            raise ValueError("cligen_seed must be between 0 and 99999")
        return seed

    def _parse_mode_specific_inputs(
        self,
        climate: "Climate",
        kwds: dict[str, Any],
        climate_mode: Any,
    ) -> None:
        from wepppy.nodb.core.climate import ClimateMode

        observed_required_modes = {
            ClimateMode.Observed,
            ClimateMode.ObservedPRISM,
            ClimateMode.GridMetPRISM,
            ClimateMode.Prism800m,
            ClimateMode.DepNexrad,
        }
        future_required_modes = {
            ClimateMode.Future,
            ClimateMode.EddeV2,
        }

        if climate_mode in future_required_modes:
            future_pars = self._resolve_year_bounds(
                kwds=kwds,
                start_key="future_start_year",
                end_key="future_end_year",
                required=True,
            )
            if climate_mode == ClimateMode.EddeV2:
                from .climate_edde_inputs import validate_edde_selection
                projection = kwds.get("edde_projection", climate.edde_projection)
                _, _, start, end = validate_edde_selection(
                    projection, future_pars['start_year'], future_pars['end_year'],
                    locales=climate.locales, spatial_mode=climate.climate_spatialmode,
                    scaling_mode=climate.precip_scaling_mode,
                )
                climate._edde_projection = projection
                climate._future_start_year, climate._future_end_year = start, end
            else:
                from wepppy.climates.maca_catalog import parse_projection

                projection = kwds.get("maca_projection", climate.maca_projection)
                parse_projection(projection)
                climate._maca_projection = projection
                climate._set_future_pars_without_lock(**future_pars)
            self._clear_year_bounds(
                climate=climate,
                start_attr="_observed_start_year",
                end_attr="_observed_end_year",
            )
        else:
            observed_pars = self._resolve_year_bounds(
                kwds=kwds,
                start_key="observed_start_year",
                end_key="observed_end_year",
                required=climate_mode in observed_required_modes,
            )
            if observed_pars is not None:
                climate._set_observed_pars_without_lock(**observed_pars)
            else:
                self._clear_year_bounds(
                    climate=climate,
                    start_attr="_observed_start_year",
                    end_attr="_observed_end_year",
                )
            self._clear_year_bounds(
                climate=climate,
                start_attr="_future_start_year",
                end_attr="_future_end_year",
            )

        if climate_mode in (
            ClimateMode.SingleStorm,
            ClimateMode.SingleStormBatch,
            ClimateMode.UserDefinedSingleStorm,
        ):
            single_storm_required_fields = (
                "ss_storm_date",
                "ss_design_storm_amount_inches",
                "ss_duration_of_storm_in_hours",
                "ss_time_to_peak_intensity_pct",
                "ss_max_intensity_inches_per_hour",
            )
            missing = [
                field
                for field in single_storm_required_fields
                if kwds.get(field) in (None, "")
            ]
            if missing:
                raise ValueError(
                    f"Missing required climate field(s): {', '.join(missing)}"
                )
            single_storm_payload = dict(kwds)
            single_storm_payload.setdefault("ss_batch", "")
            climate._set_single_storm_pars_without_lock(**single_storm_payload)

    @staticmethod
    def _resolve_year_bounds(
        *,
        kwds: dict[str, Any],
        start_key: str,
        end_key: str,
        required: bool,
    ) -> dict[str, Any] | None:
        start_value = kwds.get(start_key)
        end_value = kwds.get(end_key)

        missing = [
            key
            for key, value in ((start_key, start_value), (end_key, end_value))
            if value in (None, "")
        ]
        if missing:
            if required:
                raise ValueError(f"Missing required climate field(s): {', '.join(missing)}")
            if len(missing) == 1:
                raise ValueError(f"Missing required climate field(s): {', '.join(missing)}")
            return None

        return {
            "start_year": start_value,
            "end_year": end_value,
        }

    @staticmethod
    def _clear_year_bounds(
        *,
        climate: "Climate",
        start_attr: str,
        end_attr: str,
    ) -> None:
        setattr(climate, start_attr, "")
        setattr(climate, end_attr, "")
