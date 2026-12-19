# Omni Scenario Orchestration Module

> Compare post-fire treatment strategies and evaluate erosion mitigation effectiveness across multiple "what-if" scenarios—without manually rebuilding your entire WEPPcloud project for each analysis.

> **See also:** [ENDUSER.md](./ENDUSER.md) for the user-facing workflow guide. [AGENTS.md](../../../../AGENTS.md) for developer patterns and coding conventions.

## Overview

`Omni.reset_for_fork()` is the controller-owned reset used by checked fork
jobs. It preserves destination identity and configuration while restoring all
persisted Omni-owned fields to fresh-controller state in one canonical
lock/dump transaction. Fork orchestration separately recreates empty child and
aggregate directories; the operation never mutates the source controller and
does not rebuild Omni outputs.

Omni helps land managers and hydrologists answer critical post-fire planning questions:

- **"What if we apply mulch at 1 ton/acre to high-severity burned areas?"**
- **"How does thinning to 65% canopy cover compare to prescribed fire?"**
- **"Which hillslopes contribute the most runoff, and what happens if we treat them?"**

Instead of manually creating separate WEPPcloud projects for each treatment scenario, Omni automates the process: it clones your base project, applies different burn severities or treatments, runs WEPP simulations, and compiles results into side-by-side comparisons.

## WEPP-Forest operation

Run the continuous baseline first. The [native execution contract](../../../../docs/schemas/forest-native-contract.md#omni-scenarios-and-contrasts) describes eligibility. Each changed scenario has its own prepared deck and full native outputs. The scenario receipt in wepp/forest-scenario.json ties the child to its dependency and baseline. Agriculture keeps its usual rerun policy.

For a contrast, inspect the selected TOPAZ IDs in omni/contrasts/contrast_NNNNN.tsv and the translated pass paths in _pups/omni/contrasts/ID/wepp/runs/pw0.run.toml. The worker runs watershed routing alone. A missing local HBP, TotalWatSed3 or hillslope reporting receipt is expected in this directory. Check forest-contrast.json, the matching dependency entry, status and routed loss. After a source changes, rerun affected scenarios, rebuild the selection and rerun the comparison. A baseline restored under new file identities can require a rerun. Create a project ZIP before scenario execution. The archive service rejects the shared input links in completed scenario directories. A missing or failed source requires attention before retry. Preserve the original run and inspect the failed leaf in the job tree.

## Developer Routing Notes

The contrast-build facade/router now keeps responsibilities split by concern:

- `wepppy/nodb/mods/omni/omni_build_router.py`: facade routing for build and dry-run entry points, lock-scoped persistence, and facade contract seams.
- `wepppy/nodb/mods/omni/omni_contrast_status_report_service.py`: contrast status payload assembly and selection-mode-specific report shaping.

### Key Capabilities

| Capability | Description |
|------------|-------------|
| **Scenario modeling** | Create multiple scenarios from a single project: uniform burn severities (low/moderate/high), custom burn severity maps, undisturbed baseline, thinning, mulching, and prescribed fire |
| **Automatic rebuilding** | Omni detects when inputs change and only reruns affected scenarios, saving computation time |
| **Contrast analysis** | Identify your highest-risk hillslopes (by runoff or soil loss) and evaluate targeted treatments |
| **Comparative reports** | Export scenario results to spreadsheet-friendly formats for downstream analysis |

### Who Uses Omni?

- **BAER Teams**: Rapidly evaluate mulching, seeding, or thinning effectiveness after wildfires
- **Forest Service Planners**: Compare pre-fire prescribed burns versus post-fire treatment options
- **Hydrologists**: Analyze how erosion and runoff vary across different burn severity distributions
- **Researchers**: Run sensitivity analyses for treatment timing, coverage, and spatial configuration

## Getting Started (Web Interface)

Omni requires an undisturbed or burned baseline with no applied treatments.
Define treatment alternatives within Omni. See
[Before You Begin](ENDUSER.md#before-you-begin) for user guidance and the
[baseline eligibility contract](../../../../docs/schemas/omni-baseline-contract.md)
for the supported scope and rationale.

### Enabling the Omni Module

Omni is an optional module that must be added to your project before use:

1. Open your WEPPcloud project
2. Click the **Mods** dropdown menu in the control panel
3. Select **Omni Scenarios** from the list
4. The Omni Scenarios panel will appear in your project controls

### Creating Scenarios

1. Navigate to the **Omni Scenarios** panel
2. Select scenario types to add:
   - **Uniform Low/Moderate/High**: Apply the same burn severity to all hillslopes
   - **Undisturbed**: Baseline with no fire effects
   - **Thinning**: Pre-fire forest treatment (specify canopy cover and harvest method)
   - **Mulch**: Post-fire ground cover treatment (specify application rate and base scenario)
   - **Prescribed Fire**: Low-intensity burn for mature forests
3. For `mulch`, `thinning`, and `prescribed_fire` rows, expand **Filters** (collapsed by default) to set optional treatment masks:
   - minimum slope (%), integer
   - maximum slope (%), integer
   - burn severities (0–3, comma-separated)
4. Click **Run Scenarios** to execute all scenarios

### Understanding Scenario Results

After scenarios complete, view results in the **Scenarios Report** (accessible via the report link in the Omni panel or at `/report/omni_scenarios/`).

**Key metrics reported:**

| Metric | Description | Units |
|--------|-------------|-------|
| Soil Loss | Material detached from hillslope surface | kg/ha/year |
| Sediment Yield | Net sediment export after deposition | kg/ha/year |
| Runoff | Surface water depth | mm/year |
| Runoff Volume | Total water volume | m³/year |

Compare scenarios side-by-side to see how treatments affect erosion and runoff at both hillslope and watershed scales.

**Where to find output files:**

Omni stores aggregate data and its generated documentation under `omni/`. Complete scenario and contrast child runs live separately under `_pups/omni/`:

```
your_project/
├── omni/
│   ├── scenarios.out.parquet                  # Watershed scenario metrics
│   ├── scenarios.hillslope_summaries.parquet # Per-hillslope scenario data
│   ├── scenarios.channel_summaries.parquet   # Per-channel scenario data
│   ├── contrasts.out.parquet                  # Watershed contrast metrics
│   ├── contrast_id_definitions.psv            # Contrast-to-hillslope mapping
│   ├── README.scenarios.md                    # Generated scenario data guide
│   └── README.contrasts.md                    # Generated contrast data guide
└── _pups/
    └── omni/
        ├── scenarios/
        │   ├── uniform_low/          # Each scenario is a complete WEPPcloud project
        │   │   ├── wepp/output/      # WEPP simulation outputs
        │   │   ├── landuse/          # Modified landuse files
        │   │   └── soils/            # Modified soil files
        │   ├── uniform_high/
        │   ├── mulch/
        │   └── ...
        ├── contrasts/
        │   ├── 1/                    # Each contrast run directory
        │   ├── 2/
        │   └── ...
```

**Aggregated output files:**

| File | Contents |
|------|----------|
| `scenarios.out.parquet` | Watershed-level metrics for all scenarios (outlet discharge, total soil loss) |
| `scenarios.hillslope_summaries.parquet` | Per-hillslope metrics for all scenarios |
| `scenarios.channel_summaries.parquet` | Per-channel metrics for all scenarios |
| `contrasts.out.parquet` | Control vs. treatment comparisons with computed differences |
| `contrast_id_definitions.psv` | Canonical `contrast_id -> selected topaz_id list` mappings (`<contrast_id>|<topaz_id_1>,<topaz_id_2>,...`; empty selections are encoded as `<contrast_id>|`) |
| `README.scenarios.md` | Generated schemas, column descriptions, metric-key definitions, and sample rows for the scenario Parquet files currently present |
| `README.contrasts.md` | Generated schema, column descriptions, metric-key definitions, sign convention, and sample rows for `contrasts.out.parquet` |

These Parquet files can be opened in Python (pandas), R, or tools like DuckDB for custom analysis. CSV exports are also available through the web reports. Omni regenerates the two documentation files whenever it rebuilds the corresponding aggregate artifacts, so optional files and columns are documented from the schemas actually written.

### Running Contrast Analyses

Contrast analysis helps you evaluate targeted treatments on your highest-impact hillslopes:

1. Navigate to the **Omni Contrasts** panel
2. Select a **control scenario** (e.g., uniform high severity—your "worst case")
3. Select a **contrast scenario** (e.g., mulch treatment—your "with treatment" case)
4. Choose how to select hillslopes:
   - **Cumulative contribution**: Automatically select hillslopes that contribute the most runoff or soil loss (up to a threshold you specify)
   - **User-defined areas**: Upload a polygon file (GeoJSON) defining treatment zones
   - **User-defined hillslope groups**: Manually specify hillslope IDs
   - **Stream-order grouping**: Group hillslopes by drainage network structure (WhiteboxTools watersheds only)
5. Click **Run Contrasts** to simulate treating only the selected hillslopes

The contrast report shows how watershed-level erosion and runoff change when you treat specific areas versus leaving them untreated.

## Scenario Types

### Uniform Burn Severity Scenarios

Apply the same soil burn severity (SBS) class to all hillslopes:

| Scenario | Description |
|----------|-------------|
| `uniform_low` | All hillslopes at low severity (litter/duff mostly intact) |
| `uniform_moderate` | All hillslopes at moderate severity (litter consumed, possible water repellency) |
| `uniform_high` | All hillslopes at high severity (organic matter consumed, strong water repellency) |
| `undisturbed` | No fire effects—baseline vegetation and soils |

### Custom Burn Severity Map

Upload your own soil burn severity raster (GeoTIFF or IMG format) to capture spatial variability from BAER field mapping.

Each saved SBS row shows **Current SBS map**. Leave the file chooser empty to
keep that map; select a file only to replace it. Reloading and resubmitting use
the associated map in `omni/_limbo`, or restore it from the corresponding scenario
project before a rerun resets that project. Existing projects use the same rule.

If neither location contains the map, or validation fails, upload a replacement.
For an ambiguous saved association, use a distinct filename. An enqueue error or
timeout can occur after settings were saved; reload to check the accepted filename
before retrying. Operators should inspect the exact saved `sbs_file_path` and
associated child, never choose another row's file or copy an arbitrary same-name
map. No bulk staging cleanup or legacy migration is required.

Re-uploading changed bytes under the same filename reruns that SBS scenario.
The accepted private dependency signature records the uploaded main-file SHA256;
scenario names and public definitions stay unchanged. After the upload is consumed,
reuse checks the accepted receipt against the expected child copy. Historical
consumed uploads without receipts retain their previous skip behavior without
historical byte proof. Run admission can validate and restage the associated
scenario map without requiring an old receipt; normal execution establishes any
new receipt needed.

Observed upload or child changes during execution fail before success admission.
Failed child work remains available through normal browse/archive; replacing a
child is not an atomic rollback of its previous outputs. The receipt covers the
main file copied by the existing SBS workflow, not inherited child sidecars.
See [SBS freshness contract](../../../../docs/schemas/omni-sbs-freshness-contract.md)
for concurrency limits and direct/RQ compatibility, and the
[Omni SBS control contract](../../../../docs/ui-docs/contracts/omni-sbs-control-contract.md)
for saved-map resolution under the shared staging lifecycle.


### Treatment Scenarios

#### Thinning

For MOFE projects, treatment eligibility is evaluated from each segment's
management class. An ineligible dominant hillslope class cannot exclude eligible
segments. Thinning keeps its forest/deciduous forest/mixed forest eligibility;
prescribed fire uses forest/shrub/grass segment mappings, and mulch uses the
existing severity-fire classes. Ineligible neighboring segments are preserved.
Slope and burn-severity filters still mask whole hillslopes. Single-OFE behavior
is unchanged. Candidate selection lives in `omni_mode_build_services.py`;
`Treatments.build_treatments()` applies segment changes and rebuilds MOFE inputs.

Existing scenario outputs are not repaired by upgrading code. Rebuild affected
scenario children and rerun WEPP through the supported workflow; verify combined
and prepared managements before accepting refreshed results. Omni can reuse
unchanged scenario definitions, so an ordinary submission may skip old children.

Pre-fire mechanical treatment that reduces canopy density and fuel loads. Configure:

- **Target canopy cover**: 30%, 40% (default), 50%, 60%, 65%, or 70%
- **Ground cover retention**: Depends on harvest equipment
  - 93% = Cable yarding (minimal ground disturbance)
  - 90% = Forwarder
  - 85% = Skidder
  - 75% = Ground-based (maximum disturbance)

*Example*: `thinning_65_90` means reducing canopy to 65% cover using a forwarder, retaining 90% ground cover.

#### Mulch

Post-fire straw or wood chip application to increase ground cover and reduce erosion. Options:

| Treatment | Application Rate | Ground Cover Effect |
|-----------|------------------|---------------------|
| mulch_15 | 0.5 tons/acre | Light—modest cover increase |
| mulch_30 | 1.0 tons/acre | Standard BAER recommendation |
| mulch_60 | 2.0 tons/acre | Heavy—maximum cover increase |

Mulch scenarios require a **base scenario** (typically a burn severity scenario) because mulch is applied *after* fire. Omni rebuilds the disturbed base landuse and soils in the mulch child before changing ground cover, so lookup-derived management and soil parameters match the burned counterpart.

#### Prescribed Fire

Low-intensity burns that reduce fuels without triggering high-severity soil heating.
Single-OFE Omni selection targets mature forests. MOFE selection follows each
segment's existing forest, shrub, or grass prescribed-fire mapping.

Prescribed fire scenarios require an **undisturbed** clone context (no SBS map). In Omni, this is enforced by running prescribed fire from the `undisturbed` scenario when needed.

#### Scenario Dependency Behavior

- Mulch scenarios depend on a selected base scenario (`uniform_low`, `uniform_moderate`, `uniform_high`, or `sbs_map`) and run in a later pass after base scenarios are processed.
- During mulch builds, lookup specialization is applied in burned-base order first; the mulch pass then changes only the treatment-derived management and cover values.
- Thinning and `prescribed_fire` run in an undisturbed context. If the project base is `sbs_map`, include/run an `undisturbed` Omni scenario so those treatments can clone from it.
- The `undisturbed` scenario clears active SBS metadata only; source SBS rasters remain on disk so burned sibling scenarios and mulch dependencies can rebuild from copied
  maps.
- Scenario list order does not control execution order; Omni resolves dependencies internally.
- Per-scenario Filters are treatment-application masks for `mulch`, `thinning`, and `prescribed_fire` only.
  Slope masks always apply when configured.
  For `thinning`/`prescribed_fire`, burn-severity masks use project/base SBS burn classes when available; otherwise burn masks are ignored without failing the run.

#### Scenario Name Disambiguation for Filters

- Unfiltered scenario names remain unchanged (byte-for-byte) from legacy behavior.
- Filtered scenarios append a deterministic suffix so otherwise identical treatments can coexist and appear as distinct contrast options.
- Suffix format: `__filters_...` with ordered parts:
  - `smin<percent>` for minimum slope
  - `smax<percent>` for maximum slope
  - `burn<sorted-severities>` (for example `burn1-3`)
  - example: `mulch_60_uniform_low__filters_smin10_smax25_burn1-3`

## Contrast Analysis Modes

Omni contrast child runs inherit the parent project's persisted WEPP executable
selection from `wepp.nodb`. Internal callers may provide an explicit executable
override for a specialized replay; otherwise the parent selection remains the
provenance source for every contrast.

### Cumulative Contribution

Automatically selects hillslopes that contribute the most to your chosen metric (runoff or soil loss):

1. Hillslopes are ranked by their contribution to watershed totals
2. Selection continues until you reach your specified threshold (e.g., "hillslopes contributing 75% of total runoff")
3. Each selected hillslope becomes a separate contrast run

This mode answers: *"What happens if I treat the hillslopes responsible for most of my erosion problem?"*

Global cumulative filters (slope and burn severities) retain existing behavior and are applied at contrast-candidate selection time. Slope filter values are integer percentages.

### User-Defined Areas (GeoJSON)

Upload a polygon file defining treatment zones:

- Each polygon becomes a treatment area
- Hillslopes are included if at least 50% of their area falls within a polygon
- You can define multiple polygons with different names (via a feature property)
- Overlapping polygons are allowed
- Features that share the same area label are merged into one contrast ID for that control/contrast pair

This mode answers: *"What happens if I treat these specific areas I've identified?"*

### User-Defined Hillslope Groups

Manually specify hillslope IDs in a text box:

- Enter one group per line
- Separate IDs with commas or spaces
- Each line becomes a contrast run

This mode answers: *"What happens if I treat these exact hillslopes?"*

### Stream-Order Grouping (WhiteboxTools only)

Groups hillslopes based on drainage network structure:

- Specify how many stream orders to prune (simplify the network)
- Hillslopes draining to the same channel segment become a group
- Useful for targeting treatments by subcatchment

This mode answers: *"What happens if I treat entire subcatchments?"*

## Understanding Results

### Scenario Reports

The scenarios report (`/report/omni_scenarios/`) shows WEPP outputs for each scenario:

- **Watershed totals**: Sediment yield and runoff at the outlet
- **Hillslope summaries**: Per-hillslope soil loss, runoff, and contributing area
- **Downloadable data**: Export to CSV or Parquet for analysis in Excel, R, or Python

### Contrast Reports

The contrasts report (`/report/omni_contrasts/`) compares control versus treated outcomes:

| Column | Description |
|--------|-------------|
| Contrast ID | Identifier for the contrast run |
| Control metrics | Erosion/runoff without treatment |
| Treated metrics | Erosion/runoff with treatment applied |
| Difference | Change from control (negative = reduction) |

### Interpreting Treatment Effectiveness

When comparing scenarios:

- **Soil loss reduction**: Lower values after treatment indicate effective erosion control
- **Runoff reduction**: Lower values suggest improved infiltration or water retention
- **Cost-benefit**: Compare treatment costs (from BAER catalogs) against predicted erosion reduction

*Example interpretation*: If uniform high severity predicts 15,000 kg/ha/year soil loss and mulch treatment reduces it to 8,000 kg/ha/year, you've achieved a 47% reduction in hillslope erosion.

## Background: Wildfire Erosion Science

### Why Post-Fire Erosion Matters

Wildfires dramatically increase erosion risk by:
- Consuming protective ground cover (litter, duff, vegetation)
- Creating water-repellent soil layers that prevent infiltration
- Altering soil structure and reducing aggregate stability

First-year post-fire erosion rates can be 10–100× higher than pre-fire conditions, threatening water quality, infrastructure, and aquatic habitat.

### Soil Burn Severity (SBS) Classification

BAER teams classify burn severity using field indicators:

| Class | Field Indicators | Erosion Risk |
|-------|------------------|--------------|
| **Unburned/Low** | Litter and duff mostly intact, minimal water repellency | Low |
| **Moderate** | Litter consumed, some charred duff, water-repellent layer possible | Moderate |
| **High** | All organic matter consumed, altered soil structure, strong water repellency | High |

### Treatment Effectiveness

Post-fire treatments reduce erosion by restoring ground cover:

- **Mulching**: Straw or wood chips protect soil from raindrop impact and slow overland flow. ERMiT guidelines recommend 1 ton/acre (60% cover) as standard.
- **Seeding**: Establishes vegetation for long-term cover (slower than mulch but self-sustaining)
- **Contour-felled logs**: Intercept runoff and trap sediment on steep slopes

Pre-fire treatments reduce fire severity:
- **Thinning**: Removes ladder fuels, reduces crown fire risk
- **Prescribed fire**: Consumes surface fuels under controlled conditions

## Troubleshooting

### Scenarios Won't Run

**Check**: Does your base project have valid climate, watershed, and soils data? Omni clones your project, so missing inputs will cause failures.

**Check**: Look at the scenario status panel for error messages. Common issues include missing soil files or invalid management assignments.

### Contrast Results Missing Hillslopes

**Check**: Your cumulative threshold may be too low. Try increasing the threshold percentage or hillslope limit.

**Check**: For user-defined areas, ensure your polygons overlap with hillslopes in your watershed.

### Results Don't Change Between Scenarios

**Check**: Treatments only apply to appropriate vegetation types. Mulch only affects fire-disturbed areas; thinning only affects forests.

**Check**: Your scenarios may have identical inputs. Review scenario parameters to ensure they differ.

---

## Developer Notes

*This section contains technical implementation details for developers extending or maintaining the Omni module.*

### Architecture

Omni follows the NoDb singleton pattern. The controller persists state in `omni.nodb` and uses Redis DB 13 for 72-hour caching. Contrast mappings are stored as ASCII sidecar TSVs under `omni/contrasts/` to avoid bloating the NoDb payload. All scenario workspaces live under `<parent_wd>/_pups/omni/scenarios/<scenario_name>` and are themselves valid WEPPcloud projects (symlinked climate/watershed directories; copied disturbed/landuse/soils).

### Components

```
wepppy/nodb/mods/omni/
├── omni.py              # Core Omni orchestration facade
├── omni_state_contrast_mixin.py  # Extracted state/contrast facade methods
├── omni.pyi             # Type stubs for IDE/mypy support
├── __init__.py          # Public exports (Omni, OmniScenario, OmniNoDbLockedException)
└── README.md            # This document

wepppy/rq/
└── omni_rq.py           # RQ task orchestration (run_omni_scenarios_rq, run_omni_scenario_rq)

wepppy/weppcloud/routes/nodb_api/
└── omni_bp.py           # Flask routes for scenario CRUD and reporting

wepppy/weppcloud/controllers_js/
├── omni.js              # Frontend controller (scenario builder + contrast runner UI)
└── __tests__/omni.test.js  # Jest unit tests

wepppy/weppcloud/templates/controls/
├── omni_scenarios_pure.htm   # Scenario builder UI (Pure CSS)
└── omni_contrasts_pure.htm   # Contrast configuration UI
```

### Scenario Execution Flow

1. **Definition**: User selects scenarios via UI or programmatically (`omni.parse_scenarios([...])`)
2. **Job dispatch**: `run_omni_scenarios_rq()` enqueues one `run_omni_scenario_rq(runid, scenario_def)` job per active scenario (dependency-aware ordering for mulch/base pairs)
3. **Per-scenario clone**: `_omni_clone()` creates `_pups/omni/scenarios/<scenario_name>`; if the scenario declares a non-base dependency, `_omni_clone_sibling()` replaces mutable NoDb state (`disturbed/landuse/soils`) from that sibling
4. **Scenario-mode build**: `OmniModeBuildServices.apply_scenario_mode()` applies disturbance/treatment logic and rebuilds `landuse` and `soils` for the scenario workspace
5. **Management rebuild**: `landuse.build_managements()` recalculates per-key area/coverage and refreshes management summaries for the scenario's `domlc_d`
6. **WEPP execution**: Scenario workspace calls `Wepp.prep_hillslopes()`, `Wepp.run_hillslopes()`, interchange generation, `Wepp.prep_watershed()`, and `Wepp.run_watershed()`
7. **Reporting**: `Omni.scenarios_report()` concatenates per-scenario output files into a unified DataFrame
8. **Dependency updates**: SHA1 hashes of dependency outputs are stored; subsequent runs skip unchanged scenarios

Scenario execution may temporarily use the scenario working directory for
legacy relative-path operations, but `OmniRunOrchestrationService` restores the
caller process's current working directory before returning or re-raising. Tests
and callers should still resolve repository-owned artifacts from explicit root
paths rather than relying on process CWD.

### Treatment Build + WEPP Prep Workflow (Per Scenario)

1. `run_omni_scenario_rq()` loads `Omni` and calls `omni.run_omni_scenario(scenario_def)`.
2. `OmniRunOrchestrationService.run_omni_scenario()` clones the scenario workspace and resolves sibling copy behavior for dependent scenarios.
3. `OmniModeBuildServices.apply_scenario_mode()` executes one branch:
   - `uniform_*` and `sbs_map`: build/validate SBS, then rebuild landuse and soils.
   - `mulch`: rebuild the disturbed base landuse/soils in the child, derive `treatments_domlc_d` from fire-classified hillslopes, call `Treatments.build_treatments()`, then rebuild soils.
   - `thinning` and `prescribed_fire`: apply treatment mapping by disturbed class, then rebuild landuse/soils in undisturbed clone context.
4. `Treatments.build_treatments()` mutates scenario `landuse.domlc_d`, writes scenario-local `.man` files under `landuse/`, and applies matching soil adjustments. Fire-derived mulch classes such as `forest moderate sev fire-mulch_30` resolve lookup-derived management and soil parameters from the burned base class; the mulch suffix controls the ground-cover adjustment.
5. `landuse.build_managements()` finalizes management summaries from the scenario state immediately before WEPP input preparation.
6. WEPP preparation/execution order is fixed:
   - `Wepp.prep_hillslopes()`
   - `Wepp.run_hillslopes()`
   - `run_wepp_hillslope_interchange(...)`
   - `Wepp.prep_watershed()`
   - `Wepp.run_watershed()`

This sequence is the canonical path for diagnosing scenario treatment failures, management-key mismatches, or WEPP prep regressions.

### Contrast Execution Flow

1. **Definition**: User selects control/contrast scenarios, objective parameter, and selection mode
2. **Hillslope Selection**: `build_contrasts()` reads control scenario outputs, sorts hillslopes by objective parameter, selects based on mode
3. **Selection Sidecar**: Each contrast mapping is written to `omni/contrasts/contrast_<id>.tsv`
4. **Canonical ID Mapping**: `omni/contrast_id_definitions.psv` is refreshed with `<contrast_id>|<topaz_id_1>,<topaz_id_2>,...` rows for downstream consumers
5. **Clone Assembly**: Creates contrast workspace, merges hillslope outputs from control + contrast scenarios
6. **WEPP Execution**: Runs watershed simulation with mixed hillslope inputs.
   Contrast clones preserve inherited base `wepp/runs` sidecars such as
   `chan.inp` and `tc.txt`; contrast output switches may create missing
   diagnostic sidecars, but disabled switches do not remove inherited sidecars.
   `chan.inp` is required when either channel diagnostics or watershed
   event-by-event output is enabled because WEPP uses its channel selection for
   both products. Contrast preparation fails before execution if that required
   sidecar cannot be prepared.
7. **Reporting**: `contrasts_report()` computes deltas between control and contrast metrics

For cumulative mode, `contrast_id` is the sequential run/sidecar ID (1..N), while the selected hillslope ID is represented in the PSV value list.

### Contrast Selection Mode Details

#### Cumulative Objective Parameter

- Sort control-scenario hillslopes by objective parameter
- Select until cumulative fraction threshold reached
- Maximum 100 hillslopes (backend enforced)

#### User-Defined Areas (GeoJSON)

- Users upload GeoJSON polygons with feature property for naming
- Hillslopes included if polygon covers ≥50% of area
- Requires `contrast_pairs` list for N pairs × M polygons expansion
- Contrast IDs stable by signature `control|contrast|area_label`

#### User-Defined Hillslope Groups

- Users paste Topaz IDs in textbox (one group per line)
- Parsing tolerates commas, whitespace, semicolons
- IDs validated against watershed translator
- Requires `contrast_pairs` for N pairs × M groups expansion

#### Stream-Order Pruning (WhiteboxTools Only)

- Uses `_prune_stream_order()` to simplify channel network
- Runs `hillslopes_topaz` on pruned network for subcatchment grouping
- Group IDs scaled (`* 10`) after intersection
- Intermediate files cached in `dem/wbt/`

### Dependency Tracking

Omni uses dependency metadata to detect when scenarios need rebuilding:

- **Scenario signature**: `json.dumps(scenario_def, sort_keys=True)` (stable serialized scenario definition)
- **Dependency target**: `mulch` depends on its declared `base_scenario`; all other scenarios depend on the Omni base scenario
- **Dependency path**: `wepp/output/interchange/loss_pw0.out.parquet` for the dependency target
- **Dependency hash**: SHA1 of that dependency path
- **Match logic**:
  - RQ concurrency path: skip when signature and dependency hash match prior `scenario_dependency_tree`
  - In-process path: same hash/signature check plus year-set parity (`loss_pw0.all_years.class_data.parquet`) with the base scenario

### Python API Usage

```python
from wepppy.nodb.mods.omni import Omni, OmniScenario

# Initialize Omni controller
wd = "/geodata/weppcloud_runs/user/project_name/disturbed9002"
omni = Omni.getInstance(wd)

# Define scenarios
omni.parse_scenarios([
    (OmniScenario.UniformHigh, {"type": "uniform_high"}),
    (OmniScenario.Mulch, {
        "type": "mulch",
        "ground_cover_increase": "30%",
        "base_scenario": "uniform_high"
    })
])

# Run scenarios
omni.run_omni_scenarios()

# Generate report
df_scenarios = omni.scenarios_report()
```

### Contrast API Usage

```python
# Define contrast analysis
omni.build_contrasts(
    control_scenario_def={"type": "uniform_high"},
    contrast_scenario_def={"type": "mulch", "ground_cover_increase": "30%", "base_scenario": "uniform_high"},
    obj_param="Runoff_mm",
    contrast_cumulative_obj_param_threshold_fraction=0.75,
    contrast_hillslope_limit=10
)

# Execute contrasts
omni.run_omni_contrasts()

# Generate report
df_contrasts = omni.contrasts_report()
```

### NoDb Persistence (`omni.nodb`)

| Attribute | Type | Description |
|-----------|------|-------------|
| `_scenarios` | `List[Dict]` | Scenario definitions (type, parameters) |
| `_contrast_names` | `List[Optional[str]]` | Contrast identifiers |
| `_control_scenario` | `OmniScenario` | Control scenario for contrast analysis |
| `_contrast_scenario` | `OmniScenario` | Treatment scenario for contrast analysis |
| `_contrast_object_param` | `str` | Objective parameter (e.g., `Runoff_mm`) |
| `_scenario_dependency_tree` | `Dict[str, Dict]` | SHA1 hashes for change detection |
| `_scenario_run_state` | `List[Dict]` | Execution audit log |

### RQ Task Orchestration

- `run_omni_scenarios_rq(runid)`: Dispatches scenario jobs, compiles summaries
- `run_omni_scenario_rq(runid, scenario)`: Executes single scenario
- Runtime-path maintenance locks protect mutable `landuse`/`soils` roots with path-scoped identity (`effective_root_path_compat`) and a 300-second wait window
- Dependency/contrast tree persistence retries NoDb lock acquisition (5 attempts, 1-second backoff)
- Process pool fallback for CPU-heavy operations

### Testing

```bash
# Unit tests
wctl run-pytest tests/nodb/mods/test_omni.py

# Integration tests
wctl run-pytest tests/weppcloud/routes/test_rq_api_omni.py

# Frontend tests
wctl run-npm test -- omni.test.js
```

### Extending Scenario Types

To add a new scenario type (e.g., seeding):

1. Add enum value to `OmniScenario` in `omni.py`
2. Update `OmniScenario.parse()` and `__str__()`
3. Add case to `run_omni_scenario()` with treatment logic
4. Update `SCENARIO_CATALOG` in `omni.js`
5. Add entry to `_scenario_name_from_scenario_definition()`
6. Update this README

### Disk and Memory Considerations

- Each scenario duplicates ~10–50 MB of mutable state
- WEPP outputs add ~5–200 MB per scenario
- 8 scenarios on a 1000-hillslope watershed: 2–5 GB total
- Redis caches NoDb payloads with 72-hour TTL

### Logging

- Per-scenario: `<scenario_wd>/_logs/wepp.log`, `landuse.log`
- Parent: `<parent_wd>/_logs/omni.log`
- Set `WEPPPY_LOG_LEVEL=DEBUG` for detailed diagnostics

---

## Further Reading

### Related Modules

- [Treatments Module](../treatments/README.md) — Mulching, thinning, prescribed fire implementation
- [Disturbed Module](../disturbed/README.md) — Burn severity mapping
- [NoDb README](../../README.md) — Core controller architecture

### External References

- [BAER Treatment Catalog](https://burnedareas.forestry.oregonstate.edu/treatments) — Field guides for treatment implementation
- [ERMiT User Manual (RMRS-GTR-188)](https://www.fs.usda.gov/rm/pubs_series/rmrs/gtr/rmrs_gtr188.pdf) — Treatment effectiveness research
- [WEPP Model Documentation](https://www.ars.usda.gov/pacific-west-area/moscow-id/forest-and-range-ecosystem-science/docs/wepp/) — Erosion model theory

---

## Credits

**Primary Contributors**: Roger Lew (University of Idaho), William Elliot (USDA Forest Service), Pete Robichaud (USDA Forest Service)

**Funding**: USDA Forest Service Rocky Mountain Research Station, National Fire Plan

**License**: BSD-3 Clause (see `license.txt` in repository root)

---

**Last Updated**: 2026-01-30
**Maintainer**: AI Coding Agents (per AGENTS.md authorship policy)
