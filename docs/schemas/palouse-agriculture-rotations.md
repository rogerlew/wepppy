# Palouse Agriculture rotation and fertilizer mappings

**Status — next beta design, December 5, 2026.** The [MVP specification](palouse-agriculture-mvp.md) describes the running beta. This contract replaces its generic cropland default, catalog families and fertilizer assumptions at implementation. Existing project features, geographic scope, entitlement and WEPP-WQ reporting follow the MVP. The [decision record](../adrs/ADR-0169-palouse-rotation-selection.md) records the rationale.

## Assign cropland at Build Landuse

Use NLCD or a corrected upload to establish the original cropland footprint. When generic cultivated cropland (82) needs an assignment, have the project owner select a representative rotation, tillage and fertilizer program. Present only complete combinations. Explain that the selection applies to generic cropland and can be refined by hillslope. Preserve explicit treatment codes from an uploaded raster, pasture/hay (81), and other noncrop classes. A project with no generic cropland can build without making that selection. If 82 is present and the selection is missing or invalid, identify it and leave any previous successful build intact. Apply the same rules to direct requests and rebuilds.

Keep source class and assigned treatment separate. Persist the choice and effective assignments for reload, class-wide edits, individual hillslope edits, and Omni Agriculture comparisons on the original source-defined cropland. The CAF 2017 overlay helps the owner interpret regional patterns. Displaying it does not select a rotation. The beta catalog may replace old keys and programs. Migration and reproduction of earlier beta projects are outside this redesign.

## Choose a rotation by fallow frequency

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
