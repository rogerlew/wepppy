# Palouse Agriculture interface

**Status** — Draft specification, December 2, 2026. Proposed interface maturity is **Internal Beta**, matching WEPP-WQ.

Build Landuse assigns a default rotation, tillage treatment, and fertilizer program to NLCD cultivated-crop hillslopes. Users can replace that combination across a management class in **Landuse** or on selected hillslopes in **Modify Landuse**. These two tools need only the Palouse management options. In Omni Scenarios, users can compare alternative treatments across the watershed’s original cultivated-crop hillslopes. The catalog supplies the field operations for WEPP and the dated nutrient applications for WEPP-WQ. Two fertilizer levels can share the same physical field operations, so a fertilizer comparison requires hillslope chemistry to distinguish the treatments.

## Project configuration

| Setting | MVP behavior |
| --- | --- |
| Interface | Base the new **Palouse Agriculture** preset on the plain `palouse` configuration. Register it as Internal Beta using `maturity: internal`, `internal_reason: beta`, `min_role: dev`, and `requires_backend: wbt`. Apply the WEPP-WQ beta access policy to project launch, including direct creation requests. |
| Delineation | Set `watershed.delineation_backend = "wbt"`. Use the normal WEPPcloud WhiteboxTools (WBT) workflow to build the watershed and its selectable hillslopes. |
| Modules | Enable `weppwq` at project creation and require it for the life of this preset. Exclude `disturbed` from the effective modules. Creating a run, building landuse and soils, assigning treatments, and running WEPP must work without Disturbed or soil burn severity inputs. |
| Landuse | Enable `landuse.enable_landuse_change` and select a Palouse-specific JSON management map. The NLCD landuse build and both existing management selectors use the same map. |

The plain Palouse preset already declares an empty module list. It currently disables landuse editing and inherits the TOPAZ delineation default. The existing `0-wbt` preset provides a WBT configuration example with an empty module list. [Palouse preset](../../wepppy/nodb/configs/palouse.cfg) · [WBT preset](../../wepppy/nodb/configs/0-wbt.cfg)

The interface card and run header take their maturity label from the configuration registry. WEPP-WQ currently uses the developer-role internal beta policy. [Feature and configuration registry specification](../../wepppy/weppcloud/feature_registry/specification.md)

## Geographic boundary

Use EPA Level IV ecoregion **10h, Palouse Hills**, as the regional boundary for the Internal Beta. It covers the core Palouse hills of eastern Washington and adjacent Idaho. Farms farther into the surrounding dryland wheat region may fall outside this footprint. NLCD and the management catalog still determine the hillslope assignments within an admitted project. [EPA ecoregion description](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=94000JSW.TXT)

The new Palouse Agriculture preset uses these map settings.

```ini
[map]
boundary = "static/mods/palouse/palouse-hills.geojson"
boundary_check = "intersects"
```

The WBT channel workflow checks the requested processing extent, including the bounds of an uploaded DEM. Any overlap or edge contact qualifies, and the workflow processes the entire accepted extent. The DEM for Hangman Creek example `mdobre-undimmed-cellulite` intersects the boundary. About 62% of its delineated watershed lies inside 10h, measured from `dem/wbt/bound.WGS.geojson` in CONUS Albers equal-area coordinates. [Channel delineation map boundary contract](channel-delineation-map-boundary-contract.md)

**Asset provenance.** Select `US_L4CODE = '10h'` from EPA’s national `us_eco_l4_no_st` shapefile without state boundaries. Export the single polygon to RFC 7946 longitude/latitude in WGS 84 at seven decimal places, preserving all 1,605 ring coordinates. The polygon covers approximately 5,516 km². Source archive SHA-256 is `7d01a1a5802af0da0f7afbb0a8cd04d1e1756ac4d143f1a3efe73ab694051acd`. [Boundary GeoJSON](../../wepppy/weppcloud/static/mods/palouse/palouse-hills.geojson) · [EPA GIS downloads](https://www.epa.gov/eco-research/level-iii-and-iv-ecoregions-continental-united-states) · [Source shapefile archive](https://dmap-prod-oms-edc.s3.us-east-1.amazonaws.com/ORD/Ecoregions/us/us_eco_l4.zip)

## Hillslope assignment

1. **Build Landuse.** After WBT delineation, use the dominant National Land Cover Database (NLCD) class for each hillslope. The Palouse map entry for class 82 (Cultivated Crops) supplies one complete default treatment. Other classes, including class 81 (Pasture/Hay), retain their landcover-specific managements.
2. **Change all cropland together.** In the Landuse summary, choose a replacement treatment on the default cropland row and select **Apply Mapping Edits**. On a fresh build this changes all class 82 hillslopes at once. After individual edits, each row acts on hillslopes with that current management key. To change all cropland again, apply the replacement to each relevant row. [Class mapping contract](mofe-management-artifact-contract.md)
3. **Change an individual hillslope or selection.** In Modify Landuse, select hillslopes on the map or enter their IDs. Choose one entry from **Select landuse** and apply it. Both tools use `landuseoptions` and submit the entry’s key. A description such as **Winter wheat → lentils · no-till · Reduced N (45/0 lb N/ac)** identifies the whole treatment in either selector. [Selected-hillslope landuse modification contract](landuse-modification-contract.md)
4. Rebuild soils after edits, then prepare and run WEPP. Preparation uses the saved assignments from either tool.

## Management catalog

Use the existing JSON landuse map. Each selectable agricultural combination has a stable numeric `Key`, a `Description` visible in both selectors, a `Color`, and a `ManagementFile` resolving to a complete WEPP rotation. The same key identifies its fertilizer program. Two levels can share a physical `.man` file when their field operations are identical. Give them distinct keys so the assignment survives saving, reload, and WEPP-WQ preparation. Where tillage varies by crop, name the practices by phase. Preserve the mappings needed to build ordinary noncropland hillslopes as well.

The following groups are the proposed starting inventory. The precise combinations are open for review. Each offered tillage variant should correspond to a documented difference in operations or residue handling.

| Rotation family | Candidate treatments and source |
| --- | --- |
| Winter wheat → spring barley → summer fallow | Start with the checked-in conventional, mulch-till, and no-till files. Existing Palouse map keys 201–203 reference these three full rotations. |
| Winter wheat → lentils | Use the repeating wheat–lentil sequence as a Hangman Creek example. Document the wheat and pulse treatments separately. |
| Winter wheat → spring cereal → spring pulse | Include regional barley or spring wheat sequences with field pea, lentil, or chickpea where the source supports the label. Winter wheat → barley → pea also has a published WEPP benchmark. |
| Winter wheat → summer fallow | Cover the drier part of the region. Identify how fallow is managed, including tillage and residue retention, in each offered variant. |

Mariana Dobre and Erin Brooks’s **Hangman Creek** managements are a source for the catalog. On wepp1, run `mdobre-undimmed-cellulite` retains the crop lookup, annual field histories, and both 2017.1 and 98.4 management files under `ag_fields/`. The chickpea, lentil, and pea filenames share identical contents within each format, as do barley and spring wheat. Identify shared parameterizations as proxies wherever offered. The project supplies source material without requiring an AgFields upload or a rotation editor in the MVP. [Hangman Creek project](https://wepp.cloud/weppcloud/runs/mdobre-undimmed-cellulite/ag-fields/) · [Regional WEPP rotation study](https://doi.org/10.13031/ja.15623)

**Open catalog decision.** Choose the documented initial assignment for generic cultivated cropland (class 82) before publishing the preset. The existing Palouse map assigns corn/soybean to that class. A landcover class alone cannot establish a field’s crop history or tillage. Retain the source and actual operation sequence for each catalog entry so the initial treatment and any later assignment can be explained. [Existing Palouse management map](../../wepppy/wepp/management/data/palouse_map.json)

## Omni Agriculture scenarios

In **Omni Scenarios**, choose **Agriculture**, then choose one **Rotation / tillage / fertilizer** option. Each scenario applies that combination to every hillslope originally classified as NLCD 82. For example, two scenario rows can compare Reduced N and Reference N on exactly the same cropland, even after individual edits to the parent project.

| Decision | Source and rule |
| --- | --- |
| Which hillslopes receive the alternative? | At the NLCD landuse build, persist the original dominant class by hillslope in Landuse NoDb. Select hillslopes whose recorded class is 82 (Cultivated Crops). Class 81 (Pasture/Hay) is outside this annual-crop MVP. |
| Which treatments appear in the second select? | Reuse the effective Palouse map’s existing `DisturbedClass` field. Mark each complete Palouse crop treatment, including the default, with `"DisturbedClass": "agriculture crops"`. Offer entries with that value and a defined fertilizer program for their management key. A documented zero application is a valid program. |
| What does the scenario save? | Save the `agriculture` type and one stable management key. Display its catalog description. Validate the key against the same eligible options on the server. Include the key in Omni’s scenario identity so fertilizer alternatives sharing a physical management file can coexist. |

The existing map uses the same agriculture class for keys 81, 82, and 205, while the Palouse rotation entries 201–203 omit it. Populate the field in the **new preset’s map** as treatments are completed. The fertilizer-program check keeps a pasture entry or an incomplete rotation out of the scenario picker. Reading this map metadata requires no Disturbed module. [Existing Palouse management map](../../wepppy/wepp/management/data/palouse_map.json)

**Landuse provenance.** Capture the classifier result before assigning managements, under the existing hillslope IDs used by `domlc_d`. Keep a separate copy for the source classes because bulk and individual edits update `domlc_d` in place. Preserve the source classes across edits, reloads, and scenario cloning. A fresh NLCD build replaces them for its raster and delineation. If an older project lacks them, recover them from the corresponding original NLCD and hillslope rasters or require an NLCD build before running Agriculture. A complete classification with zero class-82 hillslopes should report that there is no cultivated cropland to treat.

**Scenario execution.** Use the Palouse parent’s saved management assignments as the baseline. In an Omni child, apply the selected key to the original class-82 hillslopes and inherit the parent’s assignments everywhere else. Prepare the child’s managements, soils, and WEPP-WQ inputs from its resulting assignments. Use the same WQ-capable executable for all hillslopes and select each manifest by effective agricultural management. Write results in the child. When deciding whether to reuse results, account for changes to the source classes, baseline assignments, and selected management or fertilizer inputs.

**Integration boundary.** Offer Agriculture within the Palouse Internal Beta. Omni’s current scenario runner opens Disturbed on the child before dispatching by type. The proposed Agriculture path must handle the Palouse baseline and child without initializing Disturbed or requiring SBS. Ordinary Palouse crop assignments are baseline land management for this comparison. Existing Omni restrictions on applied fire and forestry treatments still apply. [Omni baseline contract](omni-baseline-contract.md)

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

Run continuous WEPP-WQ on every hillslope assigned a Palouse agricultural catalog entry, including the initial cropland assignment. A pulse phase with zero applied N still has soil and residue chemistry and must produce daily chemistry results. Use the same project-selected WQ-capable WEPP executable on every hillslope. Prepare and pass a `p<ID>.wq` manifest only for a current agricultural assignment. Run each noncropland hillslope with its physical management and no `.wq` file. The beta reports hillslope chemistry. Watershed outlet nutrient loads are outside the MVP.

During preparation, resolve the map ID to the WEPP hillslope ID and generate its `p<ID>.wq` manifest and referenced inputs from the selected catalog entry. Expand the rotation into simulation dates and write scheduled fertilizer operations (code 3) in each applicable overland flow element’s chemical management file. Convert nutrient rates to kg of **product** per hectare using the documented analysis and supply the surface placement fraction. The build default, class mapping, and individual override all resolve through the same treatment key. The catalog and preparation step supply the manifest, shared chemistry files, and soil-layer inputs.

Require an executable declaring `wq_supported: true`. If an agricultural assignment lacks its expected manifest or referenced inputs, stop the run and identify the hillslope and missing input. If the executable lacks WQ support, identify the incompatible executable. The shared WEPP-WQ runner uses saved per-hillslope settings to select chemistry, so the preset must check coverage against the assignments before execution. [WEPP-WQ hillslope input contract](wepp-wq-contract.md)

## MVP acceptance

- Create a Palouse Agriculture run with beta access. Verify the Internal Beta label, WBT delineation, selectable hillslopes, required WEPP-WQ module, and absence of Disturbed. Confirm a caller without beta access cannot launch the preset through the UI or a direct creation request.
- Verify channel delineation admits the Hangman Creek example DEM and a processing extent touching the boundary. A disjoint extent near Boise must return `channel_extent_outside_boundary`.
- Build landuse in a watershed with cropland and noncropland. Verify class 82 receives the documented rotation, tillage, and fertilizer key and a pasture or forest hillslope receives its own management. Verify both selectors offer the same treatment keys and descriptions, including distinct fertilizer levels that share a management file.
- Use Apply Mapping Edits to change the default cropland row. Verify every default cropland hillslope gets the replacement key and the noncropland row retains its key. Use Modify Landuse to give one of those cropland hillslopes a different tillage treatment. After reload, verify that override, the remaining bulk assignments, and their summary areas. Repeat the last edit to confirm it is stable.
- Prepare and run WEPP. Trace the selected hillslope IDs to their generated `wepp/runs/p*.man` inputs. Check the crop sequence across a rotation boundary and the operations that distinguish the two tillage treatments. Confirm normal WEPP outputs exist for the run. This verifies delivery of the chosen treatments. Evaluating their erosion accuracy requires field observations.
- On the same wheat–lentil rotation and tillage, switch one of two hillslopes from Reference N to Reduced N. Reload and verify both keys. Prepare the Palouse run and follow both manifests to their chemistry schedules. Reconstruct applied N from product mass and composition. Verify 90 versus 45 lb N/ac in the winter wheat phase, the autumn application date across the year boundary, zero fertilizer events in the modeled lentil phase, and matching physical crop and tillage operations. Verify a fresh `p<ID>.wq.dailyChemicals.txt` for each agricultural hillslope, including daily records in the lentil phase.
- Exercise an unsupported executable and a missing required agricultural chemistry input separately. Check that each prevents a successful run and reports the cause. In the mixed watershed, check the hillslope invocations use the same executable and that only agricultural hillslopes receive a `.wq` file. Reassign one of those hillslopes to noncropland and prepare again. Verify its former manifest is absent and the same executable produces its ordinary erosion output.

- Build a parent with class 82 cropland and class 81 pasture. Use Modify Landuse to give one original cropland hillslope grass management and one pasture hillslope a crop treatment. After reload, run two Agriculture children with different fertilizer keys. Both must treat the original cropland, including the grass override, and inherit the pasture override. Verify parent and sibling assignments and files after both runs.
- Check that the Agriculture selector and direct scenario submission enforce the same tagged, program-backed choices. Trace both child keys to their generated managements, dated fertilizer inputs, and daily chemistry files. Check a nonagricultural assignment uses the same executable without a manifest. Repeat a scenario after changing a relevant input to verify fresh results.
