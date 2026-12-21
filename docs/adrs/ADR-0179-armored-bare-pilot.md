# ADR-0179: Armored Bare experimental management

Status: Accepted and implemented for an opt-in pilot

Date: 2026-12-15

## Context and decision provenance

On 15 December 2026 at 21:36 UTC in the workspace conversation the project operator selected the full opt-in pilot and chose 90% initial cover, a 90% reduction in rill erodibility (Kr) and unchanged Bare conductivity. Participants were the operator (decision owner) and Codex (implementer). Codex selected the conservative footprint test, release binding and unused catalog key below for this pilot.

## Decision and change summary

Add distinct management 998, Armored Bare, to the 16 bundled maps. Derive the template from GIS/Poor grass.man with a distinct plant name for PMET. Set initial interrill and rill cover from 0.4 to 0.9. Keep the existing Bare initial canopy parameter 0.6 to isolate the cover response. Limit plant transpiration by reducing maximum leaf area index (xmxlai) from 9 to 0.1 in the pilot management and all four texture rows. Retain standard Bare basal crop coefficient 0.95. Compared with the four standard Disturbed Bare rows, change only class, maximum leaf area and Kr. For clay loam, loam, sand loam and silt loam use 0.000005, 0.000006, 0.000010 and 0.000008 s/m respectively. Retain the original conductivity inputs 6, 10, 10 and 6 mm/h, interrill erodibility, critical shear and soil profile rock content. No permanent surface rock compartment is implied.

The shared default for automatic use is off. See the six preset exceptions below. For automatic detection use the October 2026 SSURGO release with matching evidence. Require complete component shares totaling 100, a consociation with one major component, that component an exact Rock outcrop miscellaneous area over 50% with surface R, representative BR or lithic restriction at 0 cm, and the validated extraction-name exclusions. Ignore survey vegetation. Require the generated component to match. On a mapped hillslope or segment, more than half its cells must jointly support the original map unit and selected natural Bare class. An explicit whole-unit Bare selection supplies the land-use part of the test over that unit. Missing spatial support cannot qualify. See the [application contract](../ui-docs/contracts/armored-bare.md).

## Rationale and alternatives

[Survey comparison](../work-packages/20261215_armored_bare_landuse/package.md) found both inclusion soils and alternative map names. Prefix matching alone and restriction kind without depth would give unreliable decisions. [Blackwood H547](../work-packages/20261215_armored_bare_implementation/package.md#blackwood-pilot-decision-evidence) showed that combining both changes reduced simulated delivery from 954 to 35 tonnes. Kr alone reduced it to 104 tonnes. Raising conductivity as well substantially reduced local runoff. Keep the hydraulic setting unchanged while evaluating the combined response.

## Consequences, risk and rollback

This is a sensitivity scenario. The two erosion interventions may double count protection. Generic initial cover can change during simulation. Neither survey share nor cover is a measured rock fraction at a specific point. Check modeled sediment and runoff independently before wider use. Disable automatic assignment and rebuild soils and dependent inputs to revert it. Restore any manually selected class explicitly. Preserve all preexisting map keys and user lookups.

## Limited plant transpiration

At 21:37 UTC the operator required limited transpiration and very little erosion. Codex selected the experimental maximum leaf area index of 0.1 after [testing H547](../work-packages/20261215_armored_bare_implementation/artifacts/plant_response.csv). Keeping the Bare canopy input and standard PMET coefficients gave 14.05 mm/year modeled transpiration and 32.4 tonnes over 13 years. Reducing initial canopy to 1% with that leaf area index gave 0.11 mm/year but increased delivery to 171 tonnes. This template is an effective low-transpiration scenario. Initial canopy is inherited from the generic Bare template and is not a field estimate of vegetation on rock. Neither zero detachment nor a model-level floor is imposed. Confirm plant water use and sediment response with actual generated management before scientific adoption.

## Prepared input check

The [paired H547 replay](../work-packages/20261215_armored_bare_implementation/package.md#prepared-inputs-and-reversal) used freshly generated inputs for both classes. Armored Bare reduced plant transpiration from 242.45 to 14.54 mm/year. Sediment delivery fell from 1,104.64 to 33.60 tonnes over 13 years. Surface runoff volume fell by 7.1% with unchanged surface conductivity. Applying the standard Bare routing coefficients also preserves the existing hydraulic assumptions in extended tables. No separate routing calibration was performed. Respect explicit edits and buffer selections. Do not replace the pilot canopy with a generic vegetation minimum.

## Preset activation

On 15 December 2026 at 22:12 UTC in the workspace conversation, the project operator approved the [paired Blackwood results](../work-packages/20261215_armored_bare_implementation/package.md#prepared-inputs-and-reversal) and requested activation. The operator and Codex participated. Codex implemented the change.

Set `[disturbed] show_armored_bare` and `[soils] armored_bare_enabled` from inherited false to explicit true in `disturbed`, `disturbed9002`, `disturbed9002-10-mofe`, `disturbed9002-mofe`, `disturbed9002-wbt-mofe` and `disturbed9002_wbt`. This exposes the checkbox and starts new eligible projects checked. A visibility-only change would still require manual activation. Keep the shared defaults off to limit the change to the requested presets.

The H547 runoff change warrants checking local water balance. Remove the six pairs of overrides to restore the shared defaults for new projects. Existing projects retain their saved choices. To revert an existing automatic assignment, uncheck the option and rebuild soils and WEPP inputs.

## Proposed spatial amendment

[ADR-0180](ADR-0180-armored-bare-soil-majority.md) proposes replacing only the joint-majority test for local verification. The original pilot decision and evidence above describe the historical rule.

## Surface conductivity amendment, 21 December 2026

**Accepted.** This amendment supersedes the original conductivity choice only. At 22:30 UTC on 2026-12-21 in the workspace conversation, the project operator (decision owner) directed Codex (implementer) to set Armored Bare surface Ks to 1 mm/h through the Disturbed lookup. Both participated.

Set the bundled Armored Bare `avke` input to **1 mm/h** for all textures. The previous inputs were 6 for clay loam and silt loam and 10 for loam and sand loam. Keep ordinary Bare, 90% initial rill and interrill cover, reduced Kr, maximum leaf area index 0.1, Kcb 0.95, conductivity adjustments and deeper soil inputs unchanged. Preserve saved lookup values and rebuild soils and WEPP inputs after any project edit.

The [38-site sensitivity study](../work-packages/20261221_outcrop_evaporation/package.md) tested 10, 1 and 0.1 mm/h on generated sand loam outcrops. At 1 mm/h, runoff increased at every site. Mean delivery rose from 0.116 to 0.159 t/ha/year and remained 89% below ordinary Bare. The operator judged the increase from 0.0116 to 0.0147 t/ha/year at the sampled Tahoe contact inconsequential for this application. Reducing evaporation alone gave inconsistent runoff changes. The 0.1 mm/h case nearly eliminated lateral flow.

The chosen order of magnitude is an adjustable modeling assumption. Applying it to the other three textures extrapolates beyond the sample. Fractured rock can admit more water and the default may overpredict runoff or sediment. Compare both outputs with local evidence. To revert, restore the texture values above in the relevant lookup and rebuild. Do not overwrite other project edits.
