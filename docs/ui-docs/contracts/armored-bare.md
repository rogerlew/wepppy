# Armored Bare in Soils

**Accepted for the opt-in pilot on 15 December 2026. Local pilot implemented. Deployment qualification pending.** The operator requested Armored Bare in every management map. Automatic detection, assignment and the configurable Soils control are limited to Continental United States runs with Disturbed enabled. Disturbed decides application from the selected land use. The classifier and parameter values remain experimental. The 21 December conductivity amendment is accepted with local implementation pending.

## User decision

When Disturbed exposes the control, place **Use Armored Bare on exposed rock** in **Soils → Advanced options**. Keep the existing land-use and soil builder choices. No second checkbox, numeric thresholds or new permissions. Use the standard labeled keyboard-accessible checkbox, with help and status associated with it.

> When you rebuild soils, Disturbed uses Armored Bare where the selected land use is Bare and the soil qualifies as rock outcrop. Your land-use selection stays saved. Turn this off and rebuild to remove automatic assignments.

When the control is hidden, omit its entire field and help text. When visible with an incompatible source or mode, show it disabled with the reason and retain the saved preference. Example wording is “Armored Bare requires gridded SSURGO soils and a supported land-use selection.” Read-only users can inspect the saved preference and last result without changing either. Respect the [controller contract](../controller-contract.md) and [single user-defined inputs](../../schemas/single-user-defined-inputs-contract.md). Enabling the option cannot enable a mod, change a builder or expand source authority.

## Configured visibility

The effective run config supplies `[disturbed] show_armored_bare` to Disturbed. Expose the visibility decision as a read-only boolean property `Disturbed.show_armored_bare`. Default the flag to false when omitted, including legacy configs. Only an explicit true within the supported Continental United States scope exposes the control. A locale match alone never shows it. Validate the flag as a boolean. Use the run's effective configuration on load and config refresh without modifying saved Soils choices.

In the [Soils control fragment](../../../wepppy/weppcloud/templates/controls/_armored_bare.htm) use `disturbed and disturbed.show_armored_bare`. Keep locale and preset logic out of the template and JavaScript. The browser never submits the visibility flag. Reject any client attempt to override visibility. Reject an explicit checkbox change when the control is hidden. Omission preserves the saved preference.

Visibility controls whether a user can edit the choice. Changing visibility alone must not change model inputs. A preset can hide the control while setting a default preference. Report the effective setting and result even when the checkbox is hidden. To disable automatic use in a new preset, set the Soils default to false. Hiding an existing checked preference leaves it active on eligible builds.

## Management maps and locale scope

Every bundled management map must provide one distinct, usable **Armored Bare** entry, including maps with no ordinary Bare class. See the [16-map inventory](../../work-packages/20261215_armored_bare_landuse/artifacts/maps.csv). Preserve existing keys, defaults, input raster interpretations and treatments. Resolve the new entry by its own semantic class in the effective mapping. Use `DisturbedClass` value `armored bare` and bundled key 998. Avoid key collisions and preserve ordinary `bare`. Supply a valid management file and any required soil pairing before release. Respect existing manual selection capabilities in every locale. Turning automation off preserves explicitly selected Armored Bare.

Do not rewrite uploaded or project-specific maps. Respect their existing authority. For an eligible automatic assignment require an unambiguous Armored Bare target in that effective map. Report a missing or ambiguous required target before publishing changes. Never borrow a key from another map.

For visibility and automatic assignment, use `resolve_run_capability_authority` in [project_config_capabilities.py](../../../wepppy/nodb/project_config_capabilities.py) and the active mods for rendering, request admission and rebuild. Require the resolved base profile `continental-us` and Disturbed enabled. The [locale registry](../../../wepppy/nodb/locales/locale_profiles.py) labels this profile **Continental United States** and uses runtime token `us`. Lake Tahoe, Portland and Seattle overlays retain that base. Source compatibility still applies. A map name, SSURGO availability, survey area prefix or configuration filename cannot establish eligibility.

For any other base, an unresolved profile or absent Disturbed, hide the control and skip feature-specific queries, detection and automatic assignment. Preserve existing locale validation errors. A saved true value or enabled preset cannot override this rule. Omitted input must leave ordinary builds alone. Reject an explicit field outside scope before mutation or enqueue. If eligibility changes, clear obsolete automatic results on rebuild while retaining underlying selections and the saved preference.

## Default, saved preference and effective state

Use the Soils configuration and a run-scoped Soils boolean named `armored_bare_enabled`. A config may set either value. This example shows the checkbox initially unchecked in a new Continental United States project with Disturbed enabled.

```ini
[disturbed]
show_armored_bare = true

[soils]
armored_bare_enabled = false
```

For a new eligible run with compatible inputs, the two settings combine as follows. The automation column describes the request before checking individual soils and land uses.

| Disturbed visibility flag | Soils default | Checkbox | Automation requested |
| --- | --- | --- | --- |
| false | false | Hidden | No |
| false | true | Hidden | Yes |
| true | false | Unchecked | No |
| true | true | Checked | Yes |

For subsequent builds the saved Soils preference takes precedence.

| State | Requested behavior |
| --- | --- |
| New in-scope project, key omitted | Initialize off to preserve current behavior |
| New in-scope project, key set | Initialize once from the explicit boolean, including false |
| Existing project with saved value | Use that value even if the preset later changes or the config is refreshed |
| Existing project missing the field | Treat as off, even under a newly enabled preset. No mutation on read |
| New project outside scope | Hidden and inactive. A config value cannot activate the feature |
| Existing saved preference temporarily unsupported | Retain it but do not apply it. Restore it when compatible |
| Invalid config or corrupt persisted value | Give a specific configuration or state diagnostic before applying changes. Never coerce arbitrary text to true |

A config default seeds new projects. An explicit run choice survives reloads, rebuilds, forks of saved state and preset edits. Distinguish the saved preference from eligibility and from the last successful build. An unchecked box must override an enabled default. A checkbox edit alone does not change an artifact.

## Submission and rebuild

Use the existing authenticated POST to `/rq-engine/api/runs/{runid}/{config}/build-soils`. The controller submits one explicit `armored_bare_enabled=true` or `armored_bare_enabled=false` when editable. Omit disabled and hidden controls. Preserve current encodings, session and CSRF handling, run authorization, upload semantics and the [RQ response contract](../../schemas/rq-response-contract.md). Preserve batch input-only behavior.

An omitted field preserves the initialized or saved preference for old clients. Use the shared scalar boolean parser for the normal form and JSON encodings. Reject blank, null, unknown tokens, objects, arrays and conflicting repeated fields with the canonical 400 validation response before mutation or enqueue. Reject a supplied field for an ineligible run or mode before mutation. Evaluate the effective requested mode under server authority. An omitted preference on an incompatible build is inactive and cannot block that build.

Persist accepted input under the [NoDb concurrency contract](../../schemas/nodb-persistence-concurrency-contract.md). Bind work to the admitted preference and source state. Reject pre-admission failure without changing preferences or freshness. A failed enqueue restores the prior preference and freshness for this change. A worker failure after admission leaves the requested preference distinguishable from the last successful result. A late job must never publish stale assignments over a newer edit. On lost responses reconcile from saved state and job status before claiming success.

## Assignment boundary

### Supported inputs

Require the gridded Soils builder with an SSURGO raster (the `ssurgo/` family), supported JSON identity below and no prebuilt soils map. Gridded land use and ordinary Single selection are supported, subject to existing mode restrictions. User uploads, SingleUserDefined, RRED, SpatialAPI, non-SSURGO sources and missing or unbuilt land use are unavailable. Disable the control with a reason in scope. Preserve ordinary builds for omitted values and their existing prerequisite failures. Never infer a selection from an absent inventory. Recheck compatibility at build time. Reject an obsolete admitted choice if mode, supplier, selection or preference changed while queued.

Ordinary legacy base lookups may acquire missing Armored Bare rows from the bundled defaults in memory. Preserve custom values. Do not fill a missing target from another map or silently substitute rows for a configured custom or extended lookup. Fail when a selected Armored Bare class lacks its required texture pairing. Direct Landuse edits and global mapping jobs must clear superseded origin markers, including same-key edits. Restore markers with assignments during rollback. On rebuild clear old automatic changes even if Disturbed has since been removed.

### Soils detects outcrop

When enabled and eligible, use the original spatial SSURGO map unit (MUKEY) and release-consistent component (COKEY) and surface evidence under the [soil source contract](../../schemas/soil-data-source-provenance-contract.md). Record the soil finding independently of the selected land use and of whether a usable base soil was built. Distinguish supported outcrop, excluded units and insufficient soil evidence. Never transfer evidence from a borrowed soil, substituted profile, STATSGO, another release or a different component.

SSURGO earth cover (`earthcovkind1`, `earthcovkind2`) is optional descriptive information only. Shrub, forest, barren, other or missing survey cover cannot qualify or disqualify an outcrop or trigger a review hold. Neither decision requires these fields. The [soil study](../../work-packages/20261215_armored_bare_landuse/package.md) supersedes the previous cover requirement. Its scientific thresholds remain under evaluation.

### Disturbed reconciles the selected land use

Resolve the current selection for each hillslope or overland flow element (OFE) through the active management mapping, including an ordinary user selection. Use the pre-Armored selection after applicable land-use edits, fire and treatment decisions. Keep this selection separate from the effective assignment. Never infer it from a previous automatic result, the original raster label or a numeric class ID alone. Respect the [Disturbed mapping](../../schemas/disturbed-mofe-mapping-contract.md), [treatment lookup](../../schemas/disturbed-treatment-soil-lookup-contract.md) and [OFE identity](../../schemas/mofe-input-identity-contract.md) rules. Burn severity is optional.

Only a selected natural Bare class can receive an automatic Armored Bare assignment. Preserve shrub, forest and every other non-bare selection, even with a survey label of Barren land / Rock. Protect explicit custom management and soil inputs, roads, channels, fire and treatment assignments. Selecting the ordinary Bare class makes it eligible while keeping that choice saved. A missing or unresolved selection never implies Bare.

| Outcrop detected | Current selection | Enabled and all other prerequisites met | Effective result |
| --- | --- | --- | --- |
| Yes | Bare | Yes | Armored Bare |
| Yes | Shrub or forest | Yes | Selected shrub or forest |
| Yes | Any other non-bare class | Yes | Selected class |
| No or uncertain | Any | Yes | Normal assignment with soil reason |
| Any | Any | No | Normal assignment for off or ineligible cases |

On rebuild, reconcile after both inputs are known and before generating modified soils and managements. Changing Bare to Shrub removes automatic armor. Changing back to Bare restores it if still eligible. Neither edit changes the outcrop finding. Turning the option off uses the current underlying selection. Reevaluate on edits to either input and mark dependent results stale until consistent outputs have been rebuilt.

### Build and spatial prerequisites

Require the generated base soil’s selected COKEY to match the qualifying original component. Verify the file and provenance. A small inclusion can supply a valid file for the same MUKEY. An unmatched or absent component, including default water or urban soil, cannot support automatic assignment. Keep the soil finding separate from these build outcomes. Preserve existing failures for invalid soils, malformed responses, wrong releases, failed required lookups and missing required management or soil pairings.

Verify support for the qualifying soil on the same footprint as the selected land-use assignment. For spatially mapped selections, measure overlap on aligned cells for audit. A valid selection for an entire hillslope or OFE applies to that footprint even if the old raster differs. Never project a hillslope choice onto a segment with independent selections or unknown support. An unsupported projection, unverified soil identity or uncertain footprint leaves the assignment unchanged with an explicit reason. Apply [ADR-0179](../../adrs/ADR-0179-armored-bare-pilot.md) with the local spatial amendment below. Preserve the [rock representation contract](../../schemas/rock-fragment-representation-contract.md).

### Pilot evidence and state

Use a versioned packaged extract of the [survey screen](../../work-packages/20261215_armored_bare_landuse/artifacts/outcrops.csv), independent of prior build outcomes. Bind to `wepppy-json-v1`, release `forest-us-ssurgo-20261001-statsgo2-20161013-v1` and the SSURGO digest in its [manifest](../../work-packages/20261215_armored_bare_validation/artifacts/metadata.json). Verify the actual supplier from the generated file sidecar. Unsupported transport or fallback supplies no automatic matches. Corrupt, inconsistent or missing required provenance on the supported path is an error. Updating the extract requires a new release comparison.

The [proposed local correction](../../adrs/ADR-0180-armored-bare-soil-majority.md) replaces the pilot joint majority for this branch. Scientific adoption remains pending. Rebuild gridded soils with automation enabled and regenerate WEPP inputs to apply the rule to existing projects. Require selected natural Bare and a strict majority of the original verified MUKEY on the full hillslope or individual OFE. The selected management covers the modeled unit, so mapped plurality, explicit reselection and Single use the same soil test. Ties and empty footprints fail. Keep missing soil pixels in the denominator. Gridded inputs still require readable aligned rasters. Missing land-cover pixels contribute no mapped matches. Even zero joint matches can qualify with a valid existing selection and soil majority. Never infer a selection from missing data.

Keep candidate `cells` and `joint` semantics. For mapped selections joint counts both original MUKEY and selected key. For explicit whole-unit and Single choices the selection covers the unit, so joint equals matching soil. Add `soil_cells` for the decision and, on gridded inputs, `mapped_cells` and `mapped_joint` for actual class and intersection counts even after explicit edits. Keep `insufficient_overlap` for inadequate support. Older results lack the new counts and describe the previous rule until rebuilt.

Use the active mapping and preserve existing management overrides. A borrowed profile, mismatched component, channel, incompatible mode or unsupported source cannot qualify. Apply 90% initial interrill and rill cover and 10% of standard Bare Kr with a bundled Armored Bare surface conductivity input (`avke`) of 1 mm/h for each texture under the [ADR-0179 conductivity amendment](../../adrs/ADR-0179-armored-bare-pilot.md#surface-conductivity-amendment-21-december-2026). The outcrop sensitivity study supports this adjustable starting value. Preserve saved project values. Limit maximum leaf area index to 0.1 for low transpiration per ADR-0179. Do not migrate custom files. A missing required pairing must fail explicitly.

Persist only additive preference, assignment origin and outcome data. Projects predating the pilot have no automatic assignments. Recompute from selections at soil rebuild. A new land-use build supersedes previous selections. Explicit edits take precedence even if the new key equals the prior automatic target. On failure restore affected land-use assignments and keep dependent builds stale. Server admission and worker execution must compare the accepted state under the normal build locks. Preserve existing upload, batch and error behavior.

### Project records and recovery

Follow the existing Soils and Landuse module layouts. Keep selections and automatic origins in landuse.nodb, the preference and attempt status with decision reasons in soils.nodb. Keep soil and land-cover rasters, base .sol and .sol.provenance.json files and modified soils under soils/ and landuse/ as applicable. Retain landuse/landuse.parquet, soils/soils.parquet, combined landuse/hill_*.mofe.man and the prepared wepp/runs/ management, soil and pmetpara.txt files. Keep failure diagnostics in the existing project logs and job status. Record failed reconciliation separately from the previous successful result, restore the land-use selection and mark dependent artifacts stale. Partial or older files alone never imply success.

Use existing authenticated project Browse and Download access and normal project archives at these relative paths, without new exclusions. Check failure visibility, actual browser and download responses, archive membership and byte-preserving restoration with the canonical archive implementation before deployment.

## Results and acceptance

On rebuild distinguish requested, pending, failed, inactive and applied states. Report changed count and area, unchanged counts by reason and the evidence release. Report detected outcrops separately from applied assignments. Retain selected and effective keys, source MUKEY, qualifying and built COKEYs, shares, evidence, footprint counts, assignment origin and decision reason for audit. A successful job or a checked box alone cannot demonstrate application.

Load every built-in map by its runtime name and verify exactly one usable target, a readable management, unchanged existing keys and a successful manual selection where supported. Check Continental United States with and without Disturbed, Lake Tahoe with compatible soils, Portland with incompatible soils, Alaska, Hawaii, US Virgin Islands and a non-US profile. Check all four visibility and default combinations plus missing flags, malformed values, config refresh and legacy state. Verify the actual Disturbed property, rendered form, submitted fields and saved preference. Hiding a previously checked control must omit its input and preserve the same eligible build output. Reject stale explicit submissions while hidden. Outside the supported locale or without Disturbed, expect no control and zero automatic lookups or remaps even with both flags true.

For MUKEY 80854 with a matching base soil, test sibling OFEs with Bare and Shrub selected. Only Bare may receive armor. Change the survey cover to absent, Barren land / Rock and Shrub cover in turn. Expect identical soil findings and effective results. Repeat with a Bare → Shrub → Bare edit, a forest selection and a custom mapping. For 1406248 retain the outcrop finding even when base generation fails.

Before implementation acceptance, exercise omitted, false and true defaults, both override directions, old projects and clients, absent and disabled mods, incompatible modes, read-only state, edits, repeated builds, concurrent changes and failure recovery. Exercise valid zero matches, partial source data, malformed values and a source mismatch. Verify browser reload, saved state, RQ admission and worker behavior. Read back management and soil summaries, area accounting, generated management, soil and PMET inputs including prepared wepp/runs files. Check the corresponding model outputs and unchanged controls. Compare on → off with a clean off build from the same current sources. Verify mixed segments and manual edits survive. Preserve unrelated defaults and project data.

The [validation package](../../work-packages/20261215_armored_bare_validation/package.md) records survey counterexamples. Release and deployment remain separate from pilot qualification.
