# ADR-0181: Use Tall Grass for bundled GIS Bare defaults

Status: Accepted

Date: 2026-12-17

## Context

Several land-cover maps used a low-cover Bare template as a generic default. The project operator considers that assumption too conservative for erosion estimates. The template filename and the natural Bare class serve different purposes.

## Decision

Replace every exact `ManagementFile` value of `GIS/Bare.man` in the bundled maps with [UnDisturbed/Tall_Grass.man](../../wepppy/wepp/management/data/UnDisturbed/Tall_Grass.man). Preserve keys, colors, descriptions, soil references and disturbance classes. Keep the [original template](../../wepppy/wepp/management/data/GIS/Bare.man) available to custom mappings.

## Decision provenance

In the Codex workspace conversation on 2026-12-17 at 22:46 PST, the project operator and Codex discussed the scope. The operator chose Tall Grass for the GIS Bare defaults, including No Data and perennial ice or snow, and directed that natural Bare and Armored Bare remain intact. Codex implemented the catalog change.

## Change summary

The [bundled maps](../../wepppy/wepp/management/data) contain 13 affected rows across 11 catalogs.

| Source label | Runtime map and key |
| --- | --- |
| No Data or No information | default, rred, esdac and eu-esdac-disturbed at 0 |
| Perennial Ice/Snow | default, disturbed, palouse, palouse-agriculture and revegetation at 12 |
| Perennial Ice/Snow | c3s-disturbed and c3s-disturbed-nigeria at 220 |
| Glaciers and perpetual snow | eu-disturbed at 34 |
| Bare rocks | eu-disturbed at 31 |

CORINE Bare rocks uses the generic template with an empty disturbance class. The Disturbed map's key 31 uses `GIS/Poor grass.man` and the natural `bare` class. It retains its [Armored Bare eligibility](../ui-docs/contracts/armored-bare.md#pilot-evidence-and-state).

## Rationale and alternatives

Use the existing Tall Grass template consistently wherever the operator had used the GIS Bare default. Matching labels or numeric keys would also change unrelated regional classes. Editing Bare in place would change explicit references in project-owned maps. Assigning a new disturbance class could change soil and fire behavior.

## Evidence and consequences

The management parser reads these starting values from the two templates. The change selects the complete Tall Grass scenario, including its plant and operations.

| Parameter | GIS Bare | Tall Grass |
| --- | ---: | ---: |
| Initial canopy cover | 0.05 | 0.40 |
| Initial interrill cover | 0.20 | 0.60 |
| Initial rill cover | 0.20 | 0.60 |
| Maximum leaf area index | 2.0 | 6.0 |

Tall Grass is a modeling assumption. Missing data, ice and exposed rock do not establish grass cover. Greater cover can reduce simulated erosion and change water balance. Review these units where they occupy substantial area. The Blackwood Armored Bare replay used different templates and provides no calibration for this decision.

## Implementation and rollback

Keep the default and Disturbed cover exports synchronized. Existing prepared files and project-owned mappings remain unchanged. To adopt the new defaults, rebuild land use from the bundled map, rebuild dependent soils and prepare WEPP inputs. Inspect the resulting managements before comparing simulations. To roll back, restore the previous map references and exports and repeat the rebuild.
