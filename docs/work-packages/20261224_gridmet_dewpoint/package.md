# Preserve gridMET dew point through CLIGEN

Opened 2026-12-24 14:56 UTC. Owner and decision maker is the WEPPpy operator.
Codex implements this package on `fix/gridmet-unclipped-dewpoint`.
See the [tracker](tracker.md) and [execution plan](prompts/active/implementation.md).

## Goal and scope

A4b-STOCH in cligen-rs needs the independent daily RH endpoints and the
unfloored scalar dew point for diagnosis. WEPPpy derives that scalar from
mean temperature and RH. Point retrieval and spatial preparation currently
replace every value below Tmin with Tmin. Keep the existing interpolation,
derivation, units, file paths, visibility, archive rules and columns. Move
the legacy adjustment to gridMET text replacement. Exclude other sources,
Rust releases, observation acquisition for calibration and project migrations.
The complexity budget is one internal helper, existing dependencies and
existing artifacts. Security impact is low. This changes local numerical
processing only and requires no dedicated security review.

## Compatibility and regression plan

New acquisitions preserve below-Tmin values. Existing Parquet remains readable
and may contain floored data. Require fresh preparation from source for the
calibration handoff. Never infer clipping from equality alone. Legacy PRN
text replacement keeps the original gridMET Celsius minimum, including for
the SNOTEL supplement and DEP NEXRAD overrides. Preserve unpublished suffixes.
Mapped builds must supply the original scalar and RH pair to cligen-rs and
retain them in v2. Use real point and interpolated writers with controlled
inputs, then read acquisition Parquet, mapped forcing, generated v2 and model
text. Include dry and humid cases, a leap year and the legacy PRN paths.
Close after documenting readback, environment limits and correctness review.
