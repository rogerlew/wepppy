# WEPP Output Scope Contract

**Conformance pending.** The [Forest native contract](forest-native-contract.md#reporting) takes precedence for its scope. Apply the native schema, generation and coverage rules to Rust. Historical layouts remain specific to their original producers.

> Authoritative contract for report `output_scope` selection and baseline-vs-roads output isolation.
> **See also:** `docs/schemas/rq-response-contract.md`, `docs/schemas/weppcloud-browse-parquet-filter-contract.md`, `wepppy/nodb/mods/roads/specification.md`

## Normative Status
- This document is normative and authoritative for `output_scope` behavior.
- Requirement keywords `MUST`, `MUST NOT`, `SHOULD`, and `MAY` are interpreted per RFC 2119.
- If implementation and this contract diverge, either:
  - implementation MUST be corrected, or
  - this contract MUST be updated in the same change set.

## Scope
- Defines canonical `output_scope` values and normalization.
- Defines dataset path mapping and run-output isolation rules.
- Defines route-level `output_scope` support and invalid-input behavior.
- Defines Runs-page link discovery rules for Roads run results.
- Does not replace auth/capability requirements for those routes.

## Canonical Values
- Allowed values: `baseline | roads`.
- Default when query parameter is missing or empty: `baseline`.
- Value matching is case-insensitive (`ROADS` normalizes to `roads`).
- Invalid values MUST fail explicitly; silent fallback is forbidden.

Implementation reference:
- `wepppy/wepp/reports/output_scope.py::normalize_output_scope`

## Path Mapping Contract
- Baseline output root: `wepp/output`
- Roads output root: `wepp/roads/output`
- Interchange root: `<output_root>/interchange`

`scoped_dataset_path(...)` rules:
- For `baseline`, return the input path unchanged.
- For `roads`, rewrite only paths rooted at `wepp/output` to `wepp/roads/output`.
- Paths outside `wepp/output` MUST remain unchanged.

Examples:
- `wepp/output/interchange/H.wat.parquet` + `roads` -> `wepp/roads/output/interchange/H.wat.parquet`
- `watershed/hillslopes.parquet` + `roads` -> unchanged

Watershed-table schema note:
- `output_scope` rewrites do not alter watershed table schemas.
- `watershed/hillslopes.parquet` may include additive Peridot provenance columns such as
  `length_estimate_mode`, `length_area_over_channel`, and `length_edge_median`; scoped
  path behavior remains unchanged. Direct Peridot output behavior is documented in the
  [Peridot watershed output contract](https://github.com/wepp-in-the-woods/peridot/blob/main/docs/contracts/watershed-output-contract.md).

Implementation references:
- `wepppy/wepp/reports/output_scope.py::resolve_output_scope_paths`
- `wepppy/wepp/reports/output_scope.py::scoped_dataset_path`

## Storage Isolation Contract
- Roads-scoped report resource regeneration MUST write only under `wepp/roads/output/interchange/*`.
- Roads flows MUST NOT mutate baseline `wepp/output/*`.
- Required Roads resources MUST be checked after regeneration; missing required resources MUST fail explicitly with `FileNotFoundError`.
- Successful regeneration persists `roads_report_resources.output_scope = "roads"`.

Implementation reference:
- `wepppy/nodb/mods/roads/roads.py::_regenerate_roads_report_resources`

### AgFields routing-suite boundary

AgFields routing results are independently composable experimental trees under
`wepp/ag_fields/watershed/{concept-1,concept-2,hybrid}/`. They are not canonical
`output_scope` values and MUST NOT be selected by passing their identifiers to a
standard WEPP report route. Their runs, outputs, manifests, and interchange files
remain isolated from both `wepp/output` and `wepp/roads/output`; current UI support
is authenticated execution/state plus direct artifact browsing. Making a standard
report scheme-aware requires an explicit additive contract and route tests in a
future change.

## Route Support Matrix
| Route | `output_scope` Query Param | Default | Invalid Value Behavior | Notes |
| --- | --- | --- | --- | --- |
| `/runs/<runid>/<config>/report/wepp/summary` | Yes | `baseline` | `400` + JSON error payload | Scope passed to outlet/hill/channel summary reports. |
| `/runs/<runid>/<config>/report/wepp/yearly_watbal` | Yes | `baseline` | `400` + JSON error payload | Scope passed to `TotalWatbalReport`. |
| `/runs/<runid>/<config>/report/wepp/avg_annual_watbal` | Yes | `baseline` | `400` + JSON error payload | Scope passed to hillslope/channel watbal reports. |
| `/runs/<runid>/<config>/plot/wepp/streamflow` | Yes | `baseline` | `400` + JSON error payload | Uses scope-aware `totalwatsed3.parquet` relpath. |
| `/runs/<runid>/<config>/report/wepp/return_periods` | Yes | `baseline` | `400` + JSON error payload | Scope passed to return-period postprocess service. |
| `/runs/<runid>/<config>/gl-dashboard` | Yes | `baseline` | `400` + JSON error payload | Scope-aware WEPP dataset relpaths injected into template context. |
| `/runs/<runid>/<config>/storm-event-analyzer` | Yes | `baseline` | `400` + JSON error payload | Scope-aware WEPP dataset relpaths injected into template context. |
| `/runs/<runid>/<config>/report/wepp/results` | No | N/A | N/A | Baseline Run Results panel. |
| `/runs/<runid>/<config>/report/roads/results` | No | N/A | N/A | Roads Run Results panel; links are generated as roads-scoped where applicable. |

## Runs-Page Trigger and Discovery Contract

### GL Dashboard scope discovery

Accepted requirement; UI implementation pending the
[Roads dashboard contract](roads-gl-dashboard-contract.md#dashboard-output-scope-switch)
checkpoint: expose a visible **Output scope: Baseline / Roads** control inside
the run dashboard, allowing navigation in both directions through the existing
`output_scope` query parameter. Default remains baseline. Preserve compatible
view state and reload scoped data rather than relabeling cached results.
Current Roads lifecycle/resource eligibility controls availability, with a
visible reason when unavailable and no silent baseline fallback. This selector
is independent of the road-segment overlay, but upstream mode-specific mandatory
resources still control current-result admission. A missing continuous-mode
segment summary makes Roads scope unavailable; valid single-storm output may
admit scope without mean-annual detachment. No new scope values are added.
While Roads scope is active, incompatible map scenario/comparison choices remain
disabled and unsupported active graphs are cleared with an explanation. Existing
graph-specific scope rules remain authoritative. An unavailable Roads entry keeps
the lifecycle status/code and a Baseline navigation link, after authorization;
optional layer failures must not poison baseline queries or trigger reload loops.

### Baseline WEPP Run Results panel
- Served by `/report/wepp/results`.
- Link set is template-driven (`controls/wepp_reports.htm`) with conditional visibility for baseline artifacts:
  - `totalwatsed3.parquet` and `totalwatsed2.parquet` download links appear only when those files exist.
  - interchange README link appears only when `wepp/output/interchange/README.md` exists.

### Roads Run Results panel
- Served by `/report/roads/results` and rendered from `controls/roads_reports.htm`.
- Panel visibility condition:
  - `run_summary_state == "completed"`
  - `roads_report_resources.status == "ready"`
  - `roads_report_resources.missing_relpaths` is empty
- Links are discovered from `roads_report_resources` and emitted by `_roads_run_results_report_links(...)`.

Roads link gating by required resources:
- `Watershed Loss Summary`: requires `loss_pw0.out.parquet`, `loss_pw0.hill.parquet`, `loss_pw0.chn.parquet`.
- `Return Periods`: requires `ebe_pw0.parquet`, `totalwatsed3.parquet`.
- `Yearly Water Balance`: requires `totalwatsed3.parquet`.
- `Daily Streamflow`: requires `totalwatsed3.parquet`.
- `Average Annual Water Balance`: requires `H.wat.parquet`.
- `GL Dashboard` and `Storm Event Analyzer`: included in Roads link set when the panel is ready.
- `Road Segment Loss Summary (Parquet/CSV)`: requires non-empty `roads_segment_loss_summary_relpath`.

Client trigger behavior:
- Roads controller JS fetches `/report/roads/results/` on initialization and after prepare/run completion to refresh the panel in place.

Implementation references:
- `wepppy/weppcloud/routes/nodb_api/wepp_bp.py::report_wepp_results`
- `wepppy/weppcloud/routes/nodb_api/roads_bp.py::_roads_run_results_report_links`
- `wepppy/weppcloud/templates/controls/wepp_reports.htm`
- `wepppy/weppcloud/templates/controls/roads_reports.htm`
- `wepppy/weppcloud/controllers_js/roads.js::renderRoadsResultsPanel`

## Format Contract
- Canonical persisted report resources in scoped output directories SHOULD be Parquet.
- `roads_segment_loss_summary` MUST be persisted only as:
  - `wepp/roads/output/interchange/roads_segment_loss_summary.parquet`
- CSV export MUST be runtime conversion from Parquet via:
  - `/download/{subpath}?as_csv=1`
- No on-disk CSV shadow artifact is allowed for roads segment loss summary.

## Error Contract
- Library-level scope validation (`normalize_output_scope`) raises:
  - `ValueError("Invalid output_scope '<value>'. Expected one of: baseline|roads.")`
- Route-level invalid scope handling MUST return:
  - HTTP `400`
  - JSON payload containing `error.message` with the invalid-scope text.
- Roads resource regeneration missing required artifacts MUST raise `FileNotFoundError` with missing relpaths listed.

## Compliance Checklist
When adding or modifying scope-aware report surfaces:
1. Validate `output_scope` using `normalize_output_scope`.
2. Use `scoped_dataset_path` or `resolve_output_scope_paths` for all scoped dataset paths.
3. Preserve `output_scope` in rendered template links/forms/selectors.
4. Add/maintain route tests for:
   - default scope behavior,
   - `output_scope=roads`,
   - invalid scope (`400`).
5. Keep roads-only writes under `wepp/roads/output/*`; never mutate `wepp/output/*` in roads flows.
6. Update this contract in the same change set when scope behavior changes.

## Yearly water-balance presentation

For both output scopes, `TotalWatbalReport` MUST expose `Surface Runoff (mm)`
after `Rain + Melt (mm)`, sourced from the existing `Runoff` depth column in
`totalwatsed3.parquet`. It MUST use the same water-year sums, mean, population
standard deviation, and precipitation-ratio treatment as the other water-depth
measures. HTML and CSV MUST include the column without renaming existing columns.
This adds a missing presentation of existing model output, not a new runoff
formula or unit conversion. A missing `Runoff` column in a parquet source or a
nonempty injected dataframe MUST fail explicitly, not appear as zero runoff.
Null/NaN cells in an existing column retain the existing zero-fill policy.
Empty injected dataframes may omit columns and retain empty report rows;
empty parquet sources still require the selected schema columns.

The yearly report MUST distinguish an omitted `exclude_yr_indxs` query parameter
(the existing default `[0, 1]`) from an explicitly empty parameter (exclude no
years). `Include all years` and its CSV link MUST encode `exclude_yr_indxs=`
and preserve `output_scope`. Existing integer-list parsing, duplicate handling,
and out-of-range-index behavior remain unchanged. Omitting the parameter is
not a valid way to express an explicit all-years selection.

Rationale: the shared report omitted existing runoff data, and its all-years
option accidentally reapplied the two-year default. Preserve direct-link
defaults and source data while correcting those two user-visible defects.

## Hillslope water-balance summary cache

`HillslopeWatbalReport` retains `hillslope_watbal_summary.parquet` under
`wepp/reports/cache`, with `_roads` for Roads, version `1` sidecars, baseline
legacy-cache reads. Content provenance, historical availability and publication
follow the [report cache freshness contract](report-cache-freshness-contract.md)
(implemented). That amendment replaces mtime-only currentness for
new verified caches while retaining the legacy native-API-unavailable historical
rule, including unmarked MOFE summaries. A callable old writer must instead
fail marker validation under the aggregation contract. Required native
`hillslope_watbal_wepp_ids` discovers distinct IDs in bounded batches;
`hillslope_watbal_to_parquet` produces the compact summary atomically.
WEPPpy retains translator policy and Roads manifest/raw-ID logging. There is
no full-source Python producer or fallback; a missing native API fails explicitly.

The ordered columns remain `TopazID`, `WaterYear`, `Area_m2`,
`Precipitation (mm)`, `Percolation (mm)`, `Surface Runoff (mm)`,
`Lateral Flow (mm)`, and `Transpiration + Evaporation (mm)`. Populated keys
are nullable Int64; metrics are nullable Float64. Empty caches retain nullable
Null columns. Sort by Topaz/year and preserve pandas schema metadata.

ET components and Dp follow the daily local-area weighting and input policy in
the [hillslope water aggregation contract](hillslope-water-aggregation-contract.md).
This is an explicit exception to the earlier historical-sum preservation rule.
P uses daily local-area weighting; surface runoff uses physical terminal WAT Q,
and lateral uses terminal local volume divided by full native hill area. Select
outlets per native ID before mapped-volume combination. QOFE stays diagnostic.
Area_m2 retains first-observed WEPP/OFE areas summed per mapped Topaz.
Average annual iteration retains `max(number_of_years - 1, 1)` as its divisor.
Implementation conformance was validated in WEPPpy `1ecf04735` with paired native release `54d0867`. This does not imply production deployment or historical regeneration.

Canonical H.wat keys are integers. Malformed/nonintegral/out-of-range keys,
unsupported numeric layouts, and infinite metrics fail explicitly. Existing
cache access bits are preserved during staging and publication for service-owned
files; first creation respects the worker umask. Parent paths and UID/GID remain
owned by WEPPpy orchestration. Atomic replacement preserves prior cache bytes
on normal write failure; process termination or unlink failure can leave residue.

## AshPost file-production scope

AshPost memory optimization follows the existing hillslope interchange ->
totalwatsed3 pattern: produce complete files individually using established
writer behavior, then aggregate completed inputs. Preserve filenames, schemas,
scientific results except the explicit physical-WAT/PASS subtraction correction
in the [water aggregation contract](hillslope-water-aggregation-contract.md),
normal error propagation, and regeneration on retry.
No new multi-file transaction, all-five staging barrier, rollback/recovery
system, generation layout, migration, or NFS-specific publication mechanism is
required. The operator confirmed this scope on 2026-09-08 because the established
pattern is sufficient; bounded scheduling and streaming aggregation address the
memory problem without redesigning storage consistency.

## Roads modeled-area accounting amendment

Roads PASS construction and aggregate water reporting follow the
[modeled-area accounting contract](roads-water-accounting-contract.md). Complete MOFE contributor
areas replace the corresponding modeled baseline remainder, with explicit
modeled-area expansion when contributors exceed baseline area. Geographic
intersection is not required. Existing replacement precedence is preserved.
Canonical PASS is reconstructed before routing, selected exactly once in reports,
and paired with the same source-qualified water ledger.

A dedicated derived `H.accounting.wat.parquet` supports Roads average hillslope
water reports with canonical IDs and one equivalent reporting OFE after native
terminal selection. Raw H.wat and raw dashboard/export views retain their existing
semantics. TotalWatSed uses original weighted profiles directly, retaining its
Q/QOFE diagnostics and optional support-area weighting. Baseline behavior and
public report columns/units remain unchanged. Historical results without corrected
accounting provenance are not certified by this amendment.

## Roads segment loss attribution

The [segment summary contract](roads-segment-loss-summary-contract.md) governs
Road Segment Loss Summary values and provenance. This diagnostic uses original
segment/profile exports, not receiving-hillslope results or watershed outlet
values. Existing Parquet path and on-demand CSV/download authorization remain.
Implementation conformance pending the segment-summary repair checkpoint.

## Roads current-result lifecycle amendment

Operator-approved replacement lifecycle, implementation pending: the
[Roads preparation lifecycle contract](roads-preparation-lifecycle-contract.md)
governs current Roads admission, locking, retained historical snapshots and HTTP
unavailability. Preparation/input replacement invalidates current Roads results;
a fresh successful full Roads execution publishes the current receipt last.
File existence, cached catalog entries and old NoDb summaries cannot override it.
Current Roads outputs keep their canonical paths; historical diagnostic snapshots
may live under `wepp/roads/history/` and are not current output-scope fallbacks.
Old beta output files require prepare/run recovery, not compatibility admission.
Baseline reports, ordinary absent Roads projects and existing authorization remain
unchanged. Current-result reads return the contracted 409 when unavailable.

## Hillslope pollutants

[POL-01](wepp-pollutants-contract.md), approved 2026-12-19 UTC. Implementation conformance pending. Serve only authorized complete pollutant generations in the requested project, scenario or contrast. No fallback across scopes. Use baseline output_scope only and retain existing rejection of invalid or Roads scope for these results. Resolve Omni children separately as authorized run targets. Never accept child names as output_scope.
