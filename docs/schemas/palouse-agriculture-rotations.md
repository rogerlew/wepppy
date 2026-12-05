# Palouse Agriculture rotation and fertilizer mappings

**Status — next beta design, December 5, 2026.** The [MVP specification](palouse-agriculture-mvp.md) describes the running beta. This contract replaces its generic cropland default, catalog families and fertilizer assumptions at implementation. Existing project features, geographic scope, entitlement and WEPP-WQ reporting follow the MVP. The [decision record](../adrs/ADR-0169-palouse-rotation-selection.md) records the rationale.

## Assign cropland at Build Landuse

Use the effective NLCD or uploaded landcover raster to identify generic cultivated cropland (82). Compute **one rotation family for the delineated watershed**. All generic cropland hillslopes inherit it. Keep explicit uploaded treatment keys, pasture/hay (81) and other noncrop assignments. Users can review and override assignments through the existing landuse controls.

Count native CAF pixel centers inside the actual watershed polygon (excluding holes) that intersect generic cropland in the source raster. Transform the boundary to the CAF grid and sample categorical landcover with nearest neighbor. A bounding rectangle, outlet sample, individual hillslope plurality, or vote by hillslope area can produce a different class. Aggregate counts across the watershed before selecting the unique most frequent eligible family:

| CAF pixel values (stable, dynamic) | Default family |
| --- | --- |
| 11, 111 | Annual crop |
| 12, 112 | Occasional fallow |
| 13, 113 | Alternate-year grain fallow |

Other values, including unstable classes, irrigated land, orchards and NoData (255), cast no vote. A tie for first place or zero eligible pixels defaults generic cropland to annual cropping. Distinguish an annual winner from the fallback in the Landuse summary. If there are no generic hillslopes, preserve all assignments. Missing/unreadable source data or an unhydrated LFS pointer is a build error, never evidence for annual cropping. [GeoTIFF provenance and class-code source](../../wepppy/nodb/mods/palouse_ag/data/SOURCE.md)

## PalouseAg workflow

Plan a run-scoped `PalouseAg(NoDbBase)` in `wepppy/nodb/mods/palouse_ag/`, enabled by `palouse_ag` in the Palouse Agriculture preset alongside `weppwq`. Use the existing `palouse-agriculture` feature group and its launch/scenario rules. Module activation is run configuration; authorization stays at the existing boundaries. Reuse the Disturbed workflow pattern: register the controller on project creation and dispatch its `on(TriggerEvents.LANDUSE_DOMLC_COMPLETE)` from `NoDbBase.trigger` only for enabled runs. Keep Disturbed itself disabled.

PalouseAg owns classification, raster provenance, counts and the selection reason. Landuse owns original source classes and effective treatment assignments; the existing build regenerates managements after the hook. Precompute and validate the full assignment before publishing it. Associate counts and assignments with the same successful build identity so retries, failures or concurrent edits cannot expose stale results as current. Reclassify on a new delineation or source landcover build. Ordinary edits and Omni overrides must survive reload without reclassification. Preserve the parent’s original cropland footprint for scenario targeting.

Each family resolves to an explicitly qualified default treatment in the Palouse catalog. Record the selected key and its crop sequence, tillage and nutrient program. The CAF raster cannot select between two and three fallow years or supply tillage or N rates. Identify the representative transition schedule and each family’s tillage and nutrient defaults before enabling the new mapping. No backport or migration is planned.

## Choose a rotation by fallow frequency

In the discussion with Mariana Dobre and Erin Brooks, Brooks identified years in fallow as a useful way to distinguish Palouse cropping systems and suggested winter wheat, spring barley and pea. The design uses fallow frequency to describe how often a field produces a crop along the regional moisture gradient. Morrow, Huggins and Reganold (2017) studied four long-term sites spanning that gradient: Kambitsch Farm and the Palouse Conservation Field Station represented annual cropping, Pendleton represented the crop–fallow transition, and Moro represented grain–fallow. The **0, 2–3 and 5** fallow years per decade are representative scenarios chosen for this interface. [Regional study, Table 1](https://doi.org/10.3389/fevo.2017.00010) · [Decision provenance](../adrs/ADR-0169-palouse-rotation-selection.md#decision-and-provenance)

Young and colleagues’ nine-year Palouse field study tested winter wheat → spring barley → spring pea under conservation and conventional tillage. It provides a local basis for the annual sequence and for comparing management across a winter cereal, a spring cereal and a harvested pulse. [USDA field study](https://www.ars.usda.gov/research/publications/publication/?seqNo115=67530)

Count fallow by **harvest year** on the same field over ten years. Winter wheat seeded in autumn belongs to the following harvest. Keep the ordered crop sequence and its repeat period alongside the count. The groups below are representative modeling choices. Other counts or incomplete histories do not automatically map to the nearest group.

| Fallow years per decade | Candidate rotation | Evidence needed for release |
| --- | --- | --- |
| 0, annual cropping | Winter wheat → spring barley → harvested spring pea, repeating over three years | Use the Pullman trial for crop order and phase-specific operations. Preserve the three-year cycle across decade boundaries. [USDA Palouse trial](https://www.ars.usda.gov/research/publications/publication/?seqNo115=67530) · [WSU pea operations](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/conservation-tillage-spring-pea-production/) |
| 2–3, occasional fallow | Separate ten-year schedules with two and three fallow years | Obtain one local history of each. Record field or trial location, harvest years, crop order and fallow management. A repeated crop–crop–fallow cycle can give three **or four** fallow years in a ten-year window. The Ritzville wheat–spring wheat–tilled fallow trial is a regional comparison. [USDA Ritzville trial](https://www.ars.usda.gov/research/project/?accnNo=438839) |
| 5, alternate-year fallow | Winter wheat → summer fallow, repeating over two years | Document the applicable dryland setting and operations. Preserve fallow before each wheat crop and account for the preceding autumn planting. [Regional long-term experiments](https://doi.org/10.3389/fevo.2017.00010) |

Use field records to confirm spring versus winter planting and managed fallow. USDA Cropland Data Layers for 2008–2017 can help find candidates in Whitman and Latah counties. Barley and peas lack planting season in those classes, and “fallow/idle cropland” includes idle acres. USDA Crop Sequence Boundaries use eight-year windows. Keep the ten annual observations and their confidence when reconstructing a field history. [CDL definitions](https://www.nass.usda.gov/Research_and_Science/Cropland/metadata/metadata_wa17.htm) · [USDA field boundaries](https://www.nass.usda.gov/Research_and_Science/Crop-Sequence-Boundaries/)

## Choose tillage and residue management

| Tillage choice | Operations to represent |
| --- | --- |
| Conventional till | Document the actual primary and secondary passes, dates, depths, residue burial and seedbed preparation. In fallow years include cultivation for weed control. |
| Mulch till | Use the documented reduced-tillage passes that retain surface residue for each crop. In wheat–fallow systems a stubble-mulch treatment can use an undercutter sweep and subsequent weed-control passes. |
| No-till | Represent direct seeding into residue. For fallow include the documented chemical weed-control schedule. Check seed-zone moisture and wheat establishment before representing no-till fallow as typical of a dry site. |

Qualify variants individually. The Pullman record supports an annual three-crop comparison. A tilled occasional-fallow history establishes only that treatment until equivalent operations are sourced for alternatives. Record crop-specific exceptions, such as a direct-seeded winter phase in a reduced-tillage sequence. This matters to WEPP because the timing of disturbance and retained barley stubble changes soil cover before the pea crop. [WSU tillage comparisons](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/tillage-system-comparisons/) · [WSU fallow trials](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/minimum-and-delayed-conservation-tillage-for-wheat-fallow-farming/)

## Choose a nutrient program

Pair a **local reference** program with a **reduced cereal-N** comparison wherever both can be supported. Hold weather, soils, physical management, product placement, timing, and all non-N nutrient additions constant within the pair. Account for co-applied nutrients if a product supplies both N and P. Establish rates and reductions from a documented local reference and explicit comparison basis. The running beta's fixed wheat doses and percentage reductions carry no presumption of validity here.

| Receiving phase | Program evidence |
| --- | --- |
| Winter wheat after pea | Document rainfall setting, yield goal, profile soil nitrate and preceding-legume credit. Identify measured versus assumed values and avoid double-counting credits. [Idaho winter wheat guide](https://www.uidaho.edu/extension/publications/cis-0453) |
| Winter wheat after fallow | Use a separate yield and available-N budget after fallow. Date any application made during fallow for the next wheat crop and charge it to that crop once. [OSU wheat–summer fallow guide](https://extension.oregonstate.edu/catalog/fg-82-fertilizer-guide-winter-wheat-summer-fallow-systems) |
| Spring barley | Establish cereal predecessor, target yield and whether the crop is feed or malting barley before setting N. [Idaho spring barley guide](https://www.uidaho.edu/extension/publications/cis-0920) |
| Harvested spring pea | Evaluate zero routine mineral N for an effectively nodulated crop. Record inoculation separately and check soil-test P and S needs. Distinguish a documented zero application from missing records. [Idaho spring pea guide](https://www.uidaho.edu/extension/publications/cis-1084) |

For any additional phase in a verified history, supply its own crop and predecessor basis. Record product analysis, dose and units, elemental P or P₂O₅ basis, placement, date and receiving harvest. Report changes to P placement as a separate future comparison. Every released treatment must resolve to an executable WEPP physical calendar and an explicit WEPP-WQ program. Use the existing assignment, preparation and reporting interfaces; trace treatment identity through fertilizer costs and nutrient results.

## Tillage and surface conductivity

On a single-OFE hillslope with generated SSURGO soil, no-till uses the surveyed surface conductivity. Conventional till uses the WEPP cropland estimate and mulch till uses the arithmetic midpoint. The midpoint and 200 mm treatment depth are provisional. Each hillslope uses its selected management, including in Agriculture scenarios. Mixed-tillage rotations keep their source profile pending guidance. [Calculation, sources and verification](../adrs/ADR-0170-palouse-tillage-conductivity.md)

Validate the catalog's physical tillage treatments using their assigned conductivities on matched regional climates and SSURGO soils. Inspect the generated soil inputs and compare long-term and annual runoff and sediment delivery for the complete management packages. [Validation contract](palouse-tillage-validation.md)
