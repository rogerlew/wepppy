# CLIGEN project selection and generation

CLIGEN-01, approved 2026-12-23 Pacific. Local implementation and [verification](../work-packages/20261223_cligen_rs_integration/artifacts/verification.md).
This is an additive agreement across project creation, climate builds and
artifact publication. No changes to authorization, queue topology, existing
defaults, WEPP executable selection or WEPP Forest readers.

[Builder guide](../ui-docs/cligen-generator.md) · [Operator steps](../binary-lifecycle.md#cligen-rust-installation)

## Creation is the selection boundary

All Config Builder creators can choose the same supported releases. The
authenticated description (v2) advertises a separate generator inventory
and observed policies. The optional Builder selections below map directly
to `[climate]` in project-owned config. Include explicit values in preview,
creation identity and manifest, with server validation before reservation.
Treat the inventory as part of registry freshness. Preserve old payloads
and stored graphs. No added role or runtime selection control.

| Optional key | Exact values and omission |
| --- | --- |
| `cligen_binary` | `cligen532` or `cligen-rs-6.0.0`. Absence retains the existing path. |
| `cligen_observed_input` | `prn` (also the default) or `parquet` (requires Rust). |

Pin the release and policy at creation. Switching requires a new project.
Copies, forks, restores, rebuilds, batch children, additive config updates
and capability refresh must preserve presence and value. Never backfill
an absent selection from a changed preset. Treat the flattened config as
authoritative under the [config contract](project-owned-config-contract.md).
Keep manifests and successful climate receipts as history. Reject drift,
stale requests and untrusted overrides, including query tokens, body aliases,
generic attributes, ordinary climate requests and queued replay. Never
execute request-supplied programs, paths, YAML or flags. No fallback on
missing binaries or invalid values, including empty, null and unknown IDs.
Keep the page, historical results and unrelated actions available. Reject
only dependent actions with actionable errors using existing response
contracts. Preserve read-only behavior and normal project access.

## Execution

Resolve the applicable policy from project config before destructive work.
Bind the server-derived selection at job admission, compare it at execution
and before publication, and propagate the same identity to every child.
Verify the [released pair](../binary-lifecycle.md#cligen-rust-installation)
on the worker. Run a fixed absolute command with a generated relative
runspec in a fresh project attempt. Use no shell or runtime downloads.
Retain actual command, requested and effective burn, release and input
identity, prepared station, logs, status, raw products and digests under
normal project permissions. Preserve existing station choice and donor
parameters unless the approved mode already adjusts them.

Cover Vanilla, modified PRISM, E-OBS and AGDC, each supported spatial and
catalog combination, observed generation, Future and EDDE. Use the
[seed contract](../ui-docs/contracts/climate-cligen-seed-contract.md).
Preserve legacy execution on omission and on legacy projects. Direct
nonproject helpers keep their defaults. Imported climates retain their
actual source. Deprecated storm creation stays disabled.

## Observed routing and outputs

Use [ADR-0190](../adrs/ADR-0190-cligen-observed.md) and the
[pinned specification](https://github.com/rogerlew/cligen-rs/blob/v6.0.0/docs/specifications/SPEC-OBSERVED-PARQUET.md).
The `prn` route consumes the existing staged, rounded PRN with current
padding and edits. Use `faithful_5_32_3` for continuous and PRN, Fourier
interpolation for observed, and keep provenance 1 and quality 2/3.
The `parquet` policy maps GridMET, Daymet (including ObservedPRISM) and
historic Prism800m before PRN conversion. MACA and EDDE explicitly use
PRN under either policy because they lack supported humidity. Preserve
[MACA](maca-cmip5-selection-contract.md), [EDDE client](edde-v2-experimental-client-contract.md)
and [EDDE project](edde-v2-weppcloud-contract.md) requirements including
strict EDDE supervision and scaling within publication. Show these
routes and seed differences before creation. Never infer a route from
files or silently recover a failed mapping with PRN.

Map one aligned Parquet per generated series using `observed_parquet_v1`.
Declare exact names, units, calendar, donor geometry, source and humidity.
Supplier joins by date precede invocation. Require complete ordered
Gregorian years and finite forcing on every day. Preserve source masks.
Verify matching raw text and `.cli.parquet` v2 with standalone climate
header, provenance 2 and quality 3/3. Quality describes text. Preserve
separate typed and rounded wet-day counts. Keep raw v2 accessible in the
project, including downloads and archives. Never present it as a revised
or scaled series. Preserve existing model-specific edits, including the
[PRISM floor](prism-historic-climate-contract.md), exactly once.

Honor [process supervision](../dev-notes/cligen-observed-runtime-contract.md)
including stricter caller settings. Failed or superseded work must leave
inspectable evidence and preserve prior committed outputs up to the existing
commit boundary. Preserve staged centroid semantics. Publish only accepted
active products, with separate raw and derivative identities. Verify existing
[report lineage](climate-parquet-lineage-contract.md) and WEPP inputs against
the selected text. Test restoration with the program absent, stale jobs,
bad metadata, timeouts, partial output, access denial and conflicting edits.

## gridMET temperature ordering

[ADR-0193](../adrs/ADR-0193-gridmet-temperature-ordering.md) accepted.
[Verified locally](../work-packages/20261225_gridmet_temperature_ordering/artifacts/20261226_correctness_review.md).

For point and interpolated gridMET, correct derived daily temperatures
before whole-Fahrenheit PRN conversion or mapped forcing submission.
Apply the same rule when replacing both temperatures from gridMET in
DEP NEXRAD text. For each finite pair with Tmax < Tmin, set both to
Tmax/2 + Tmin/2 in °C. Log the series and corrected day count for each
affected output. Leave ordered and equal pairs unchanged. Preserve
existing nonfinite and missing-data handling.

Keep original acquisition and interpolated Parquet values, including
the original Tmin used by the dew point rules below. Keep NetCDF,
other fields, generator selection, rounding and PRISM validation unchanged.

## gridMET dew point

[Locally verified](../work-packages/20261224_gridmet_dewpoint/artifacts/verification.md). [ADR-0192](../adrs/ADR-0192-gridmet-dewpoint.md)
keeps dry-day humidity available for comparison while preserving the
default Jimf text treatment. This preference cannot select an executable
or change the observed input policy.

For point and interpolated gridMET, retain RHmin and RHmax after ordinary
spatial selection. Keep the MetPy dew point (TD) derived from arithmetic
mean temperature and mean RH without flooring it at the daily minimum
temperature (Tmin). Preserve existing columns, units, timestamps, missing
values and precision. Keep PRN conversions off the acquisition table.
Older files may already be floored. Prepare fresh inputs for comparisons.

| Route | Required behavior |
| --- | --- |
| Jimf `cligen532`, including legacy omission resolving to Jimf, observed gridMET | Checked writes max(TD, original gridMET Tmin) in °C during text replacement. Unchecked writes TD. Preserve text precision and generated suffixes. |
| Rust mapped gridMET | Send unfloored TD and both RH extrema through mapped forcing and v2. Preserve the generated text without this adjustment. |
| Rust PRN | Keep existing PRN text edits, including the historical gridMET floor. The Jimf checkbox has no effect. |
| GridMET supplements for SNOTEL and DEP NEXRAD | Keep historical text replacement behavior independent of the checkbox. |
| Other sources and modes | No change to Daymet, PRISM, wind-only use, stochastic generation or imported climates. |

### Jimf advanced option

In **Climate → Advanced options**, show **Clip dew point to Tmin** only
when the resolved executable is Jimf and the active mode is observed
gridMET (`GridMetPRISM`, mode 11). Cover single and multiple builds,
including watershed and hillslope series. Use the standard accessible
checkbox and associate this hint with it programmatically.

> Clipping dew point to the daily minimum temperature generally improves seasonal evapotranspiration (ET). Clear this option to keep lower gridMET dew points.

A checked box raises only values below Tmin. It never lowers a higher
value. Use the original °C minimum before PRN rounding. Apply the setting
once at text replacement, after generation. Leave PRN encoding unchanged.

Persist the run-scoped Boolean `clip_dewpoint_to_tmin` on Climate.
Absent state means true for new and existing projects. Preserve explicit
false across reload and rebuild. Hiding the option does not reset it.
Respect read-only access. Saving affects the next build and leaves
previous outputs intact. On a failed save, show the error and restore
the last confirmed state. Preserve unrelated controls and reject invalid
writes without changing the saved preference.

Capture one effective value for the build and propagate it to all workers
and retries. Recheck it before publishing Jimf outputs so a concurrent edit
cannot produce mixed or stale results. A hidden or forged preference cannot
alter a different generator's behavior.

### gridMET build files

Use the existing climate Browse and archive boundary. Point acquisition
writes `climate/gridmet_<start>-<end>.parquet`. Interpolation writes
`gridmet_observed_<series>_<start>-<end>.parquet` alongside NetCDF inputs
and, on PRN routes, the matching PRN files. Keep the accepted watershed
and hillslope text, scaling derivatives and `wepp_cli.parquet` in
`climate/`. Rust generation records remain in `cligen-build-*/`.

Like Daymet, retain working and failed point and Jimf interpolated
attempts under `climate/gridmet-build-*/`, including available acquisition,
PRN, CLI and diagnostic files. Revision attempts use
`gridmet-build-revision-*/`. Inspect `build-status.json` for working or
failed state. A successful publication removes the redundant staging copy.
Preserve the existing centroid publication before a separate hillslope
revision. A failed stage must leave the last accepted files at that
stage intact. Include attempts and accepted files in project archives.

## Paired Forest qualification

Reserve `[climate].observed_reconstruction` for the
[R9 project job](../work-packages/20261226_forest_rs_soils/artifacts/r9.md).
Omission retains the existing contract. In the isolated profile, daily
requires observed_parquet_v1 and a typed v2 climate. Hourly requires
observed_hourly_parquet_v1 and a typed v3 climate with bounded_smooth_v1
air. Require the same humidity pair and observation mask for both. Pass
the standalone product directly to each hill and the channel. Reject this
selection on a legacy job or a worker missing either reader. No Builder
setting or new installed version is approved here.

## Disturbed OSS qualification exception

The isolated [Disturbed OSS recipe](../schemas/disturbed-oss.md) governs
the optional creation-only selection and paired project artifacts. Keep
ordinary choices, jobs and stored projects unchanged. Implemented for local qualification.
