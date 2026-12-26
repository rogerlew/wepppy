# gridMET temperature contract decision

Starting implementation is WEPPpy 00d3f87608edc35b3d0ae56185edd8788595de2f.
The operator requested the fix and integration after the midpoint proposal
for both generator routes. This corrects a gap in CLIGEN-01. The intended
numerical change is recorded in [ADR-0193](../../../adrs/ADR-0193-gridmet-temperature-ordering.md).

## Failure class and evidence

- Point series soft-boiled-copying on 2010-12-28 crossed before conversion.
  PRN 31/32 °F gave Jimf −0.6/0.0 °C and invalid PRISM input.
- Interpolated misty-eyed-divorcee TOPAZ 132 on 2002-11-09 crossed
  despite 56 ordered source cells. Mapped CLIGEN-RS rejected row 313.
- Interpolated mdobre-undimmed-cellulite TOPAZ 11751 on 2023-08-30
  inherited an inversion. Prepared p2785.cli retained 13.3/13.9 °C.

## Scope and compatibility

[CLIGEN-01](../../../schemas/cligen-executable-selection-contract.md#gridmet-temperature-ordering)
adds a finite-pair midpoint rule and correction logging for derived point,
interpolated and direct DEP NEXRAD gridMET temperatures. Check both PRN
and mapped routes before rounding and preserve acquisition. SNOTEL uses
supplemental fields without replacing both temperature extrema.
[Parquet lineage](../../../schemas/climate-parquet-lineage-contract.md),
[PRISM spatialization](../../../schemas/prism-spatialization-temperature-contract.md)
and [admission](../../../schemas/gridmet-redis-admission-contract.md) retain
their current behavior. No schema, settings, permissions, executable,
security or deployment changes. Existing files stay readable.

Test exact corrections, valid days, equality, missing data, source identity,
dew point and counts. Replay both generators and verify actual downstream
climate records. Security impact is none.

## Independent review

2026-12-26 06:07 UTC — Separate read-only correctness and QA reviewers
approved the amendment against the starting revision. Both verified the
writer inventory and preservation boundaries. Neither found blockers.
Both requested the arithmetic midpoint wording now in ADR-0193 and
explicit compatibility evidence.

The correction precedes full precision °C mapping under
[ADR-0190](../../../adrs/ADR-0190-cligen-observed.md). Keep
[ADR-0192](../../../adrs/ADR-0192-gridmet-dewpoint.md)'s checked Jimf
floor at original Tmin even above the corrected midpoint. Include that
case and a missing PRN suffix under
[ADR-0026](../../../adrs/ADR-0026-partial-year-observed-climate-restoration.md)
in regression tests.
