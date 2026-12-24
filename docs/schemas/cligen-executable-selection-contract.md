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

For point and interpolated GridMET, preserve RHmin and RHmax and the
unfloored MetPy dew point derived from mean temperature and mean RH.
Use those values in acquisition Parquet, mapped forcing and v2. Keep
mapped text as generated. Only legacy text replacement (including PRN
with either executable, SNOTEL supplements and DEP NEXRAD overrides)
uses max(dew point, original GridMET Tmin) in °C. Older acquisitions may
already be floored. Reacquire from source for unfloored comparisons.
See [ADR-0192](../adrs/ADR-0192-gridmet-dewpoint.md).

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
