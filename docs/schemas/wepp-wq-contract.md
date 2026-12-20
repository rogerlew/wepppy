# WEPP-WQ hillslope inputs

**Conformance pending.** The [Forest native contract](forest-native-contract.md#reporting) takes precedence for its scope. Apply the native schema, generation and coverage rules to Rust. Historical layouts remain specific to their original producers.


WEPP-WQ is a selectable internal beta using the standalone WEPP-WQ group and current Internal acknowledgment. WQ-capable binaries remain available through the ordinary executable selector. A release declares its executable support with the boolean feature `wq_supported`. Missing declarations mean false.

## Continuous hillslope time limit

Fortran projects with the WEPP-WQ module enabled allow 1,800 seconds per continuous hillslope attempt for both single- and multi-OFE simulations. The run-scoped module selects the limit, including for management-driven projects. Selecting a WQ-capable executable alone uses the ordinary 120-second single-OFE or 300-second multi-OFE limit. See [ADR-0168](../adrs/ADR-0168-wepp-wq-hillslope-timeout.md).

## Existing manual beta projects

The run-scoped WeppWq NoDb controller owns a mapping of positive WEPP hillslope IDs to WQ control-file text. In the WEPP controller a dedicated WEPP-WQ section lets a beta operator enter the WEPP hillslope ID and prepared WQ control text and save or remove the input. Identify the current run or scenario, show saved IDs, provide feedback, and explain that referenced chemistry inputs must already be staged. Saving settings does not launch a simulation. Link to end-user instructions and describe current binary availability.

Preparing a selected continuous hillslope atomically materializes its saved text as p<ID>.wq under that scenario's runs directory. Only enabled mod state and a saved entry select a manifest. Disabling the mod preserves settings for reuse and ignores leftover files. Legacy runs have no settings. A watershed contrast consumes its selected hillslope passes without generating or selecting chemistry inputs. Single-storm chemistry remains unsupported. Standard WEPP execution and the public binary selector retain their existing access policies.

For a full Forest preparation with the manual editor enabled, retain the declared chemistry files and cropReferenceNumbers.dat in wepp/runs across cleanup. Bind the submitted controls and file contents to the queued run. Validate the current hillslope IDs and relative paths before cleanup. Reject missing files, links, escapes and collisions with generated WEPP inputs or products. Keep no-prep reads, management preparation and other executables on their existing paths.

Verification covers mod visibility, save/remove and persisted state, generated file contents and invocation selection, disabling, scenario-local materialization, and a rendered controller with human-factors review.

## Management-driven Palouse projects

Proposed config for the Palouse Agriculture Internal Beta. The project’s effective `.cfg` declares who supplies the hillslope inputs.

```ini
[weppwq]
input_source = "management"
```

Supported values are `manual` and `management`. An absent setting defaults to `manual` for existing projects. An unrecognized value is a configuration error. The Palouse preset also includes `weppwq` in `[nodb] mods`. Its Omni children inherit the same input source. Resolve this setting consistently for the initial page render, dynamic section loading, Mods menu, manual mutation endpoints and run preparation.

With `input_source = "management"`, resolve each hillslope’s current management key. A valid `FertilizerProgram` on that entry selects the hillslope for chemistry and supplies its scheduled applications. A crop phase with an explicit empty application list still runs chemistry. A noncrop entry without a program runs the same executable without a manifest. A declared crop treatment with a missing or invalid program fails preparation with the hillslope ID and management key. In `manual` mode, only manually saved hillslope controls select manifests. Preparation combines that program with the project calendar, crop lookup, modeled soil layers and documented chemistry inputs to generate the native files. Soil chemistry and deposition still need independent parameter sources.

Omit the dedicated WEPP-WQ editor, navigation entry and Mods toggle for this preset. Keep WEPP-WQ enabled. Direct manual save, remove and disable requests must leave generated settings intact and explain that Palouse inputs come from landuse management. Use the existing WEPP status for a missing program or input and the run browser for generated artifacts. Keep the same executable for every hillslope and supply a manifest only for effective agricultural management, including rotations with a zero-application phase.

The existing manual beta workflow above remains available for projects that supply custom chemistry. Its saved control text can describe arbitrary file references and has no reliable mapping back to a catalog treatment. [Palouse execution and acceptance criteria](palouse-agriculture-mvp.md#required-wepp-wq-execution)

## Native input format

WEPPpy supports schema 1 TOML for both .wq and .chm. Both Palouse Agriculture presets select `wepp_forest_rs_261222` and publish native WQ daily v2. The dated wepp_261210 alias runs hydrology with chemistry disabled. The Fortran runner requires sidecar support for both schema versions before enabling WQ. For Rust require both verified roles to declare wq_supported=true and wq_daily_schema=wepp-forest-wq-daily-v2. Forest validates schema 1 .wq and .chm inputs selected by the run file. Do not scan for inputs or apply per-hill timeouts. Regenerate archived positional inputs or replace them before running chemistry.

The manifest declares [files], [denitrification] and one [[ofe]] table per segment with its ID, management file, soil chemistry file and buried_residue_fractions. Each fraction array runs from the surface downward and sums to one within 0.000001. Paths are relative to the manifest. Each .chm declares [parameters] with rtn and rtof, optional cmn and optional [initial] pools. Omitted pools use native initialization. The native reader validates the complete input pair at execution. [Examples and migration](../../wepppy/weppcloud/routes/usersum/weppcloud/wepp-wq.md#example-control-text)

## Review and implementation evidence

The independent usability and human-factors reviewer approved the design and rendered implementation on December 1, 2026. Review covered placement above Run WEPP, run and hillslope identification, saved-record selection, confirmation before removal, visible labels, live status, and preservation of edits on failed saves. The WEPP controller delegates editor actions so the same controls work after dynamic Mods-menu mounting.

The beta native writer opens two run-scoped siblings of the materialized manifest, `p<ID>.wq.dailyChemicals.txt` and `p<ID>.wq.chemgraph.txt`. Scenario preparation detaches inherited symbolic links at those two output names. The model can then replace its own files without changing source-scenario results.

Beta 5 revision 6 restores the nitrification moisture ramp from wilting point to one quarter of available storage at field capacity. The paired host uses step-limited tile capacity and supports free drainage from a wet band intersecting the pipe. Revision 5's handling of buried residue is included, with crop nutrients returned at harvest. Rerun the hillslopes and routing together when comparing releases. [Changes and rollback](../../wepppy/weppcloud/routes/usersum/vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-6)

Beta 5 revision 4 preserves both nitrate and gas pathways where their separate single-precision partition weights round to zero just above 5 °C. Double-precision stable organic nitrogen inventory preserves small changes over long runs. Existing nutrient feedback can change crop nitrogen stress, yield, runoff and organic phosphorus cycling. Compare simulations using the executable hashes recorded in their release sidecars. [Release history and checksums](../binary-lifecycle.md#vendored-wepp-release-log)

Beta 5 revision 5 treats burial of existing crop residue as a transfer within the field. The Forest host returns non-grain nutrients at harvest and assigns zero external nitrogen and phosphorus to subsequent incorporation. The daily writer preserves numeric buried-residue stocks above 9,999.999 kg/ha. [Accounting decision](../adrs/ADR-0173-forest-wq-tillage-residue-accounting.md)

Beta 5 revision 3 keeps active and stable mineral phosphorus pools in double precision, limits outgoing transfers to available phosphorus, and handles residue decomposition with zero available phosphorus. Identify this revision by the release sidecars when comparing long-term chemistry. [Release log and checksums](../binary-lifecycle.md#vendored-wepp-release-log)

Full-period chemistry ledgers are offline validation diagnostics. The native executable accepts a fresh output pathname through `WEPP_WQ_BUDGET_FILE`. Runner child processes clear any inherited budget pathname so retries and concurrent scenario jobs cannot select a shared diagnostic output.

## Daily chemistry output

Normal parent and Omni hillslope finalization publish daily chemistry for the completed native selection in each run's own interchange directory. A run in progress marks its selection pending. A successful all-disabled run withdraws the previous dataset. The run browser retains the native daily file for selected hillslopes. [Schema, units and treatment comparison](wepp-wq-daily-chemistry.md)

Standard Run WEPP on an existing project retains its ordinary run authorization, including simulations using configured hillslope chemistry. A Palouse grant governs preset creation and Agriculture scenario management, execution and cancellation. The standalone WEPP-WQ grant governs enabling the editor and editing its inputs. Revocation takes effect on the next protected action. Retained results follow existing project read permissions.

### Result discovery and visualization

Project read access includes discovery of retained chemistry, GL Dashboard and its scenario results for team members and public project visitors, independent of Internal Beta participation. Input editing and scenario execution keep their existing authorization. The approved dashboard measures and comparison behavior are specified in the [GL Dashboard WEPP-WQ contract](../ui-docs/contracts/gl-dashboard-wepp-wq.md).

## Agriculture report price

The parent WEPP-WQ controller also owns the shared nitrogen material price for the [Agriculture scenario comparison report](agriculture-scenario-report.md#price-units-and-persistence). This project-level report assumption is independent of the per-hillslope simulation controls.
