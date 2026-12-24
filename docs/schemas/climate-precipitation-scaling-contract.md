# Climate precipitation scaling defaults and scale-map authority

## Authority and scope

The spatial precipitation scale map is configuration-owned and immutable to
browser/API climate submissions. This contract covers the new-project
`Climate.precip_scaling_mode` default, `Climate.precip_scale_factor_map`,
the persisted `_precip_scale_factor_map`, and the corresponding climate control.
It does not change scalar/monthly scaling, raster values, or climate dataset selection.

## Resolution and persistence

For new projects, after resolving all configured scaling factors, maps and an
explicit `precip_scale_mode` using existing precedence, an otherwise unset mode
MUST be stored as `ClimatePrecipScalingMode.NoScaling` (0). The climate control
MUST render "No scaling" checked for that default. Configured modes and factors
retain their meaning. This decision does not migrate existing stored `None`
values or change their established unscaled execution behavior.

The operator approved this default on 2026-10-16 to eliminate the blank radio
selection in new projects. Explicit initialization was chosen over a template
fallback so persisted state and presentation agree. Constructor, persistence
and rendered-radio conformance are locally validated; production deployment
is pending. See [ADR-0096](../adrs/ADR-0096-new-project-no-scaling-default.md).

This initialization default applies only after existing configuration readers
and mode parsing succeed. Missing or reader-admitted empty settings that leave
the mode unset select NoScaling. Invalid configured modes retain explicit parse
failure; invalid factor/map inputs retain their existing reader and selected-mode
validation behavior. Do not catch configuration failures to select NoScaling.

Resolve the effective map using the run's canonical configuration reader and
path-token expansion. Preserve the existing initialization precedence: the first
non-`None` value among `daymet_precip_scale_factor_map`,
`gridmet_precip_scale_factor_map`, and `precip_scale_factor_map` wins. This is
legacy precedence, not a new dataset-dependent selection algorithm.

If no map is configured, the effective value is `None`. Never substitute a
submitted map, scalar multiplier, or stale persisted string. Configuration
reader failures remain explicit failures.

`Climate.precip_scale_factor_map` MUST return the configured value regardless
of stale persisted state. A successful climate input parse MUST synchronize
`_precip_scale_factor_map` to that configured value within the existing NoDb
lock/rollback transaction. A failed parse retains the existing rollback contract.

## Browser and API compatibility

The map control displays the resolved configured path and cannot be edited or
submitted by the current browser form. Older forms/API callers may still send
`precip_scale_factor_map`; accept and ignore that compatibility field rather
than failing an otherwise valid rebuild. Never assign it to controller state.
Configured and previously corrupted runs retain their existing climate-mode
requirements. An unconfigured map is valid for non-spatial scaling. Spatial
scaling without a configured map retains the existing explicit validation
failure `ValueError("precip_scale_factor_map is None")`; do not fall back to a
client path or scalar. Legacy custom-map callers are transport-compatible but
must configure their map before spatial scaling can run.

## Decision and rationale

On 2026-09-09 the operator directed that Marta's `portland-10-mofe` runs use
the configured `/geodata/extended_mods_data/wepppy-locations-portland/daymet_scale.tif`
and that the map remain immutable. Read-only HTML still submits a field;
trusting it allowed a submitted scalar string `"1.1"` to overwrite the
map. The operator reported an earlier scalar-display bug; the inspected
deployed template already bound the map property. Server-side configuration authority also handles stale pages and corrupted
NoDb snapshots. Rejecting old payloads was rejected because an ignored display
field should not block a valid climate rebuild.

Implementation and live repair evidence are recorded in the repair package:
`docs/work-packages/20260909_climate_scale_map_authority/`.

## Multiple Scaling Reference Location

For a user-defined upload with effective Multiple spatial mode, Advanced Options exposes **Multiple Scaling Reference Location** with **Watershed Centroid** (default) and **Climate File Location**. An adjacent descriptive User Summary link opens the matching heading in climate-options.md. The form sends the choice with the upload. A successful revision persists it and reload renders it. A missing stored field or omitted request selects centroid, including an omitted field after a previous file-location upload. Disabled, irrelevant controls have no effect. The selection is independent of precipitation scaling and applies on the next upload. Runtime conformance pending.

The optional multipart field `multiple_scaling_reference_location` accepts `watershed_centroid` or `climate_file_location`. Reject malformed or duplicate supplied values via the existing upload validation envelope before staging. Use the effective spatial mode for the upload. Existing authorization, admission, attempt identity and stale-job protections govern both choices.

WEPPpy obtains twelve PRISM normals for precipitation, Tmax and Tmin at each hillslope and at the chosen source. Use the watershed centroid or the actual uploaded longitude/latitude, including stations outside the watershed footprint with valid product coverage. Sample matching datasets with the established units, grid and resampling. Invalid coordinates, nodata, incomplete or nonfinite arrays, negative precipitation or inverted normals fail explicitly. Never substitute a clamped edge pixel. Preserve the daily writer's existing 0.01 precipitation floor for finite nonnegative normals and flag affected assignments. For breakpoint files a zero reference fails before division. Preserve valid zero target behavior for each writer. No range clamp is applied.

For each month, scale daily depths by hillslope/reference precipitation and add separate hillslope-minus-reference temperature differences in Celsius. Both choices use the same numeric revision. Record the selected point, normals, factors and offsets by month and hillslope with the revision. Surface a concise summary in the climate report including consequential assignments or observed anomalies with their location/month. Flag objective effects such as a floor or a repaired temperature inversion. Keep numerical warning cutoffs evidence-based. Outside-range alone is valid. Validate generated records before publishing them. On invalid input or output preserve the prior successful climate and its reference. Retried successful uploads yield coherent artifacts. Other climate build modes retain their established behavior.

When the new field is supplied, bind the persisted spatial mode at admission. A browser selection inconsistent with that mode must be retried after the spatial setting is saved. Reject a change of bound mode before publication. An omitted field retains legacy worker-time spatial resolution. Single ignores a valid selection and retains the last successful Multiple preference. Apply the existing upload record classification, including one-record files that already enter the Multiple revision path. Daily effective precipitation ratio is max(hillslope_mm, 0.01) / max(reference_mm, 0.01), with numerator and denominator floor events distinguishable. Breakpoint ratio uses the raw values. Rounding a small positive revised storm to zero is a separate effect.

## CLIGEN-01

[CLIGEN project selection](cligen-executable-selection-contract.md) governs this extension. Implementation conformance pending. Preserve raw generator pairs unchanged and track scaled text separately. Never advertise raw v2 as scaled.
