# Palouse Agriculture interface

**Status** — Draft specification, December 2, 2026. Proposed interface maturity is **Internal Beta**, matching WEPP-WQ.

A user can delineate a Palouse watershed and assign a crop rotation, tillage treatment, and fertilizer program to one or more hillslopes in one **Modify Landuse** action. The catalog supplies the field operations for WEPP and the dated nutrient applications for WEPP-WQ. Two fertilizer levels can share the same physical field operations, so a fertilizer comparison requires hillslope chemistry to distinguish the treatments.

## Project configuration

| Setting | MVP behavior |
| --- | --- |
| Interface | Base the new **Palouse Agriculture** preset on the plain `palouse` configuration. Register it as Internal Beta using `maturity: internal`, `internal_reason: beta`, `min_role: dev`, and `requires_backend: wbt`. Apply the WEPP-WQ beta access policy to project launch, including direct creation requests. |
| Delineation | Set `watershed.delineation_backend = "wbt"`. Use the normal WEPPcloud WhiteboxTools (WBT) workflow to build the watershed and its selectable hillslopes. |
| Modules | Enable `weppwq` at project creation and require it for the life of this preset. Exclude `disturbed` from the effective modules. Creating a run, building landuse and soils, assigning treatments, and running WEPP must work without Disturbed or soil burn severity inputs. |
| Landuse | Enable `landuse.enable_landuse_change` and select a Palouse-specific JSON management map. The landuse build and Modify Landuse must resolve entries from the same map. |

The plain Palouse preset already declares an empty module list. It currently disables landuse editing and inherits the TOPAZ delineation default. The existing `0-wbt` preset provides a WBT configuration example with an empty module list. [Palouse preset](../../wepppy/nodb/configs/palouse.cfg) · [WBT preset](../../wepppy/nodb/configs/0-wbt.cfg)

The interface card and run header take their maturity label from the configuration registry. WEPP-WQ currently uses the developer-role internal beta policy. [Feature and configuration registry specification](../../wepppy/weppcloud/feature_registry/specification.md)

## Hillslope assignment

1. Delineate the watershed with WBT and build landuse. The map shows the initial hillslope assignments.
2. Open **Modify Landuse**. Select one or more hillslopes on the map or enter their existing hillslope IDs. Choose a catalog entry showing the rotation in crop order, the tillage treatment, and the fertilizer level. For example, **Winter wheat → lentils · no-till · Reduced N (45/0 lb N/ac)** lists the applied nitrogen for each crop in order.
3. Apply the entry to the selection. The assignment persists on reload and the landuse summary reflects the affected area. Other hillslopes retain their assignments. The tool’s existing `topaz_id` identifier also identifies hillslopes built with WBT.
4. Rebuild soils after landuse edits, then prepare and run WEPP through the normal project workflow. A treatment edit alone does not refresh simulation results. [Selected-hillslope landuse modification contract](landuse-modification-contract.md)

## Management catalog

Use the existing JSON landuse map. Each selectable agricultural combination has a stable numeric `Key`, a `Description` visible in the selector, a `Color`, and a `ManagementFile` resolving to a complete WEPP rotation. The same key identifies its fertilizer program. Two levels can share a physical `.man` file when their field operations are identical. Give them distinct keys so the assignment survives saving, reload, and WEPP-WQ preparation. Where tillage varies by crop, name the practices by phase. Preserve the mappings needed to build ordinary noncropland hillslopes as well.

The following groups are the proposed starting inventory. The precise combinations are open for review. Each offered tillage variant should correspond to a documented difference in operations or residue handling.

| Rotation family | Candidate treatments and source |
| --- | --- |
| Winter wheat → spring barley → summer fallow | Start with the checked-in conventional, mulch-till, and no-till files. Existing Palouse map keys 201–203 reference these three full rotations. |
| Winter wheat → lentils | Use the repeating wheat–lentil sequence as a Hangman Creek example. Document the wheat and pulse treatments separately. |
| Winter wheat → spring cereal → spring pulse | Include regional barley or spring wheat sequences with field pea, lentil, or chickpea where the source supports the label. Winter wheat → barley → pea also has a published WEPP benchmark. |
| Winter wheat → summer fallow | Cover the drier part of the region. Identify how fallow is managed, including tillage and residue retention, in each offered variant. |

Mariana Dobre and Erin Brooks’s **Hangman Creek** managements are a source for the catalog. On wepp1, run `mdobre-undimmed-cellulite` retains the crop lookup, annual field histories, and both 2017.1 and 98.4 management files under `ag_fields/`. The chickpea, lentil, and pea filenames share identical contents within each format, as do barley and spring wheat. Identify shared parameterizations as proxies wherever offered. The project supplies source material without requiring an AgFields upload or a rotation editor in the MVP. [Hangman Creek project](https://wepp.cloud/weppcloud/runs/mdobre-undimmed-cellulite/ag-fields/) · [Regional WEPP rotation study](https://doi.org/10.13031/ja.15623)

**Open catalog decision.** Choose the documented initial assignment for generic cultivated cropland (class 82) before publishing the preset. The existing Palouse map assigns corn/soybean to that class. A landcover class alone cannot establish a field’s crop history or tillage. Retain the source and actual operation sequence for each catalog entry so the initial treatment and any later assignment can be explained. [Existing Palouse management map](../../wepppy/wepp/management/data/palouse_map.json)

## Fertilizer programs

Start with two choices, **Reduced N** and **Reference N**. Each gives a seasonal total of applied fertilizer nitrogen for each crop phase. For a given rotation and tillage, keep dates, placement, crop operations, and any specified phosphorus applications the same across the pair. This lets a user compare the effect of changing N with a single hillslope edit. The rates below are experimental scenarios for wetter, annually cropped Palouse fields.

| Crop phase | Reduced N (lb N/ac) | Reference N (lb N/ac) | Basis |
| --- | ---: | ---: | --- |
| Winter wheat | 45 | 90 | Two rates applied at wheat seeding in the Pullman trial. For a winter crop, the event falls in the autumn preceding harvest. |
| Spring wheat | 35 | 70 | Two spring wheat treatments in the same trial, applied at seeding. |
| Harvested field pea, lentil, or chickpea | 0 | 0 | The northern Idaho annual-cropping budgets assume no fertilizer purchase in these pulse phases. Retain the documented zero in both scenarios. |

The Palouse Conservation Field Station experiment crossed wheat N rates with tillage. Its pea phases were green manure. Applying the wheat contrast to harvested pulse rotations is a proposed modeling scenario. The University of Idaho budgets independently support the harvested-pulse assumption and budget 90 lb N/ac for soft white winter wheat. Actual rates depend on residual soil N and expected yield. [Pullman field trial, methods, p. 95 of PDF](https://open-library.cirad.fr/files/4/736__The_role_of_legumes_en_conservation_tillage_systems.pdf#page=95) · [Northern Idaho annual-cropping budgets, tables 3, 11, 13 and 15](https://www.uidaho.edu/-/media/uidaho-responsive/files/cals/programs/idaho-agbiz/crop-budgets/northern/dryland-grain-ni-2021-pdf.pdf)

For barley and the intermediate- and low-rainfall fallow rotations, select rates for the matching crop, preceding crop, and rainfall setting before publishing the corresponding fertilizer choices. For example, the northern Idaho annual-cropping budget uses 80 lb N/ac for spring barley. That supplies one wetter-zone reference. A summer-fallow program must date any fertilizer applied during fallow for the following wheat crop. [Northern Idaho spring barley guide](https://www.uidaho.edu/extension/publications/cis-0920) · [Intermediate-rainfall wheat–fallow guidance](https://extension.oregonstate.edu/catalog/fg-82-fertilizer-guide-winter-wheat-summer-fallow-systems)

**WEPP-WQ inputs.** Record the source, crop phase, application date relative to seeding, product analysis, nutrient rate and units, and placement for each scheduled event. Document the P basis (elemental P or P₂O₅) when P is applied. A Hangman Creek implement date can anchor timing, but its `FERT_A` label supplies neither product analysis nor dose. An unknown application remains unresolved. A documented zero produces no fertilizer event for that phase.

## Required WEPP-WQ execution

Run continuous WEPP-WQ on every hillslope assigned a Palouse agricultural catalog entry, including the initial cropland assignment. A pulse phase with zero applied N still has soil and residue chemistry and must produce daily chemistry results. Noncropland hillslopes can use standard WEPP. The beta reports hillslope chemistry. Watershed outlet nutrient loads are outside the MVP.

During preparation, resolve the map ID to the WEPP hillslope ID and generate its `p<ID>.wq` manifest and referenced inputs from the selected catalog entry. Expand the rotation into simulation dates and write scheduled fertilizer operations (code 3) in each applicable overland flow element’s chemical management file. Convert nutrient rates to kg of **product** per hectare using the documented analysis and supply the surface placement fraction. Users assign a treatment once in Modify Landuse. The catalog and preparation step supply the manifest, shared chemistry files, and soil-layer inputs.

Require an executable declaring `wq_supported: true`. If an agricultural assignment lacks its expected manifest or referenced inputs, stop the run and identify the hillslope and missing input. If the executable lacks WQ support, identify the incompatible executable. The shared WEPP-WQ runner uses saved per-hillslope settings to select chemistry, so the preset must check coverage against the assignments before execution. [WEPP-WQ hillslope input contract](wepp-wq-contract.md)

## MVP acceptance

- Create a Palouse Agriculture run with beta access. Verify the Internal Beta label, WBT delineation, selectable hillslopes, required WEPP-WQ module, and absence of Disturbed. Confirm a caller without beta access cannot launch the preset through the UI or a direct creation request.
- Build landuse in a watershed with cropland and noncropland. Verify class 82 receives the documented initial assignment and each offered treatment resolves to a readable management file.
- Apply one treatment to two hillslopes, then change one to a different tillage treatment. After reload, verify both assignments, their areas, and an untouched hillslope. Repeat the last edit to confirm it is stable.
- Prepare and run WEPP. Trace the selected hillslope IDs to their generated `wepp/runs/p*.man` inputs. Check the crop sequence across a rotation boundary and the operations that distinguish the two tillage treatments. Confirm normal WEPP outputs exist for the run. This verifies delivery of the chosen treatments. Evaluating their erosion accuracy requires field observations.
- On the same wheat–lentil rotation and tillage, switch one of two hillslopes from Reference N to Reduced N. Reload and verify both keys. Prepare the Palouse run and follow both manifests to their chemistry schedules. Reconstruct applied N from product mass and composition. Verify 90 versus 45 lb N/ac in the winter wheat phase, the autumn application date across the year boundary, zero fertilizer events in the modeled lentil phase, and matching physical crop and tillage operations. Verify a fresh `p<ID>.wq.dailyChemicals.txt` for each agricultural hillslope, including daily records in the lentil phase.
- Exercise an unsupported executable and a missing required agricultural chemistry input separately. Check that each prevents a successful run and reports the cause. In the mixed cropland/noncropland case, verify the noncropland hillslope still produces its ordinary erosion output.
