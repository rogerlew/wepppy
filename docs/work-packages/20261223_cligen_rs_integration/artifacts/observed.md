# Observed generation in the first integration

[Package](../package.md) · [Call sites](touchpoints.md#execution-paths) · [Release readback](mapped-probe.md) · [Upstream specification](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/docs/specifications/SPEC-OBSERVED-PARQUET.md)

Both routes must work through actual project creation, queued regeneration,
publication, download, archive restore and a WEPP run. The operator approved these routes for implementation. Keep existing projects and defaults unchanged.

## Choose before acquisition

Use a project-owned `cligen_observed_input` policy, independent of
`cligen_binary`. Show the effective routes to all Builder authors. Omission
or `prn` means PRN wherever observed CLIGEN runs. Explicit `parquet` on
Rust means mapped input for the three supported producer families below,
with MACA and EDDE **declared PRN routes** even in this policy. Explain
these exceptions in preview and record the resolved route on the attempt.
Reject a mapped policy for a legacy generator. An unknown mode needs
classification before admission. Continuous generation and imported climate
files use neither observed route. No path, YAML upload or general run control.

Freeze policy and mapping revision in the snapshot. Resolve the effective
dataset, spatial method and input kind at admission, recheck at execution
and commit. Reject missing mapped data, partial years and incompatible
changes with an actionable message. Never choose based on filenames, cache
state or a failed conversion. A project configured for mapped GridMET needs
complete years even when the same dataset permits a provisional PRN year.

| Rust route | Preparation and runspec | Required products with quality enabled |
| --- | --- | --- |
| Existing `.prn` | Stage the actual `df_to_prn` result, including its rounding, sentinel, padding and end-year rules. Use `mode: observed`, `faithful_5_32_3`, `observed.prn` and Fourier interpolation. Preserve station adjustments and downstream replacements. | Raw `.cli`, provenance 1 and quality envelope 2 with metrics 3. Optional generator Parquet here is v1. |
| Mapped `.parquet` or `.prn.parquet` | Branch before PRN conversion mutates the working values. Stage one complete daily table per independently generated series with explicit `observed.columns`. Use `observed_parquet_v1`, `observed.parquet` and Fourier interpolation. | Raw `.cli` **and** `.cli.parquet` v2 plus provenance 2 and quality envelope 3 with metrics 3. Missing or inconsistent members fail the attempt. |

Use a server-owned `cligen_runspec: 1` YAML document. Capture exact station
bytes, simulation span, requested and effective burn, mapping, units, source
label, geometry, masks, content hashes and quality settings. A source label
only records provenance. Use `location: station` to retain donor geometry
unless a reviewed target supplies all of latitude, longitude and elevation.
Preserve donor ID, normals and `igcode`. Compare the actual weather, header
and station with the receipt. See the upstream
[example YAML](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/docs/work-packages/20261223-a3-observed-parquet/artifacts/gridmet.yaml).

## Producer matrix

Paths below start under `wepppy/`. For mapped producers use exact physical
names, explicitly materialize a date column, and declare conversions in the
mapping. Validate source alignment before interpolating pixels or joining
wind. Never join by row number. Keep acquisition receipts and adjustment
records so a restored project can explain all supplied fields.

| Dataset and owners | PRN and mapped work required |
| --- | --- |
| GridMetPRISM, `climates/gridmet/{gridmet_singlelocation_client,client}.py` and `nodb/core/climate_gridmet_multiple_build_service.py` | Test point and interpolated PRN. For mapped bind point `pr(mm/day)` or interpolated `pr(mm)`, `tmmn(degc)`, `tmmx(degc)`, `rmin(%)` and `rmax(%)` via `melodist_h4_v1`. Use `tdew(degc)` separately as the scalar. Bind `srad(l/day)`, `vs(m/s)` and `th(DegreesClockwisefromnorth)`. Retain and test solar factors 2.0645 (point) and 2.06362996638 (interpolated). Reject a trailing unpublished suffix for mapped generation. |
| Daymet including ObservedPRISM, `climates/daymet/daymet_singlelocation_client.py` and `nodb/core/climate_build_helpers.py` | Test point and interpolated PRN. For mapped bind `prcp(mm/day)`, `tmin(degc)`, `tmax(degc)`, `daily_tdew_v1` with supplied `tdew(degc)` and corrected `srad(l/day)`. Preserve radiation limits at the intended latitude and existing adjustment evidence. Include both wind columns when supplied, including aligned watershed GridMET wind for applicable interpolated runs. Omit both when generator wind is intended. |
| Historic Prism800m, `climates/prism/wepp_adapter.py` and `nodb/core/climate_prism_build.py` | Test centroid, revised hillslopes and deduplicated nearest cells. Keep PRN rounding and dew-point floor. For mapped bind `ppt` in mm, `tmin`, `tmax`, `tdmean` in °C via `daily_tdew_v1` and `soltotal` with `unit: MJ/m2/day`. Share watershed GridMET wind by date. Preserve PRISM daily labels, cell IDs and centroid mappings. Present acquisition supplies no VPD pair. |
| Future MACA, `downscaled_nmme_client.py` and `build_future` | Qualify Rust PRN with actual precipitation and temperature inputs. Specific humidity and vector wind cannot be assigned directly to the supported humidity and wind roles. |
| EDDE, `nodb/core/climate_edde_build.py` and `climates/edde/cligen.py` | Qualify explicit Rust PRN and replace the fixed Fortran identity assumption for selected Rust runs. Preserve strict supervision and replay manifests. PRECIP/T2MIN/T2MAX alone supply no mapped humidity. |

For generic fixtures test supplied RH pairs, daily TD, daily vapor pressure
(`daily_vp_v1`) and both VPD endpoints (`linear_vpd_v1`). Exercise explicit
unit conversion, scalar independence, saturation counts and missing or
invalid inputs. Let CLIGEN own humidity math. Currently supplied producer
fields determine which methods are scientifically available.

## Calendar and missingness

Before a scientific run record source calendar, normalized start and end,
expected axis and observed counts and actual mask counts. The complete-year
and Boolean mask rules below apply to mapped input. Keep PRN sentinel and
end-of-file rules specific to each caller. For mapped input require ordered
January 1 through December 31 daily dates including leap day. Use
`gregorian_v1` for complete observed forcing. For `masked_gregorian_v1`
carry an explicit Boolean `source_observed`, retaining valid forcing even
on false rows. A false row excludes its month and year from complete
observational summaries. Preserve all forcing days for simulation.

Use 2019–2021 for a bounded test. Full Gregorian inputs have 1,096 days
and 1,096 observed. For raw Daymet retain February 29, duplicate day 365
onto leap-year December 31 under the existing normalization and mark that
supplied day false. Expect 1,096 / 1,095, with December 2020 and 2020
ineligible for complete observations. Retain this distinction through
interpolation. Exercise both window edges, leap day, missing and repeated
dates, partial years, bad wind coverage, nulls, nonfinite values and a
non-Boolean mask. Reject invalid mapped input before publication. Never
treat PRN sentinels as measured weather.

## Scientific decisions

1. **Storm timing.** Pass the resolved burn unchanged and document
   [K10](../../../binary-lifecycle.md#cligen-seeds-and-storm-timing).
   Prove deterministic replay for each release separately.
2. **Station adjustment.** For PRN retain `adjust_mx_pt5` on quantized
   inches in `climates/cligen/cligen.py`. For mapped input recommend
   computing the monthly statistic directly from daily mm converted to
   inches, using complete observed months, preserving the current bounds
   and skip logic. Record eligible counts, factors and adjusted station hash.
   Review this numerical change against the existing calculation.
3. **PRISM and derivatives.** Recommend native mapped TD without a floor
   in the raw pair. Keep the [historic model rule](../../../schemas/prism-historic-climate-contract.md)
   for active text by applying the floor to the final serialized Tmin,
   recomputing from raw TD after hillslope revision. Approve and test a
   mapped-specific validator for unquantized forcing and text rounding.
   Do not apply wind, solar, humidity or scaling twice. Preserve current
   PRN rules and explicitly define the mapped wet-day baseline.
4. **Supervision.** Preserve the [existing timeout and retry policy](../../../dev-notes/cligen-observed-runtime-contract.md).
   Preserve caller overrides. Defaults are 20 seconds with three timeout
   retries. EDDE requires 120 seconds, zero retries, strict quality handling
   and no MX .5 P adjustment. Compare clean, recovered warning, exhausted
   and timeout cases. Legacy can warn before exhaustion. Recommend a documented Rust-specific rule
   using exhaustion for strict failure or a visible aggregate warning where
   silent pass is authorized. If identical warning detection is required,
   obtain an upstream signal first. Never count successful exit alone as proof.

Record operator choices, relevant ADRs and amended contracts before wiring.

## Acceptance and artifact ownership

Read each v2 independently with PyArrow. Check footer and Arrow version,
`cligen.climate_header`, date axis, mask, method, active and null humidity
fields, scalar origin, location, bounds, typed versus text wet days, run IDs,
embedded provenance and companion hashes. Quality analyzes rounded text.
Test trace events, including [0.02 mm rounded to zero](mapped-probe.md).
Preserve the raw pair and companions in a visible project attempt. Expose
and verify downloads, restore and lineage for each generated series.

Use separate identities for raw outputs and every revised or `scale_` text
file. Preserve the existing shared-storm behavior for derived hillslopes.
Never advertise parent v2 as the active scaled or revised weather. A
transformed v2 would need its own approved method and precision contract.
Read back active text through `climate/wepp_cli.parquet` and its
`wepppy_cli_source` receipt, peak intensity reports, `p<ID>.cli`, `pw0.cli`
and fresh WEPP results. Keep the report distinct from the generator's
v2 file. No WEPP Forest code change or direct v2 model input is proposed.
