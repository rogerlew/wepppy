# Palouse Agriculture rotation and fertilizer mappings

**Status — beta implementation, December 5, 2026.** The [MVP specification](palouse-agriculture-mvp.md) describes the running beta. This contract replaces its generic cropland default, catalog families and fertilizer assumptions at implementation. Existing project features, geographic scope, entitlement and WEPP-WQ reporting follow the MVP. The [decision record](../adrs/ADR-0169-palouse-rotation-selection.md) records the rationale.

## Assign cropland at Build Landuse

Use the effective NLCD or uploaded landcover raster to identify generic cultivated cropland (82). Compute **one rotation family for the delineated watershed**. All generic cropland hillslopes inherit it. Keep explicit uploaded treatment keys, pasture/hay (81) and other noncrop assignments. Users can review and override assignments through the existing landuse controls.

Count native CAF pixel centers inside the actual watershed polygon (excluding holes) that intersect generic cropland in the source raster. Transform the boundary to the CAF grid and sample categorical landcover with nearest neighbor. A bounding rectangle, outlet sample, individual hillslope plurality, or vote by hillslope area can produce a different class. Aggregate counts across the watershed before selecting the unique most frequent eligible family:

| CAF pixel values (stable, dynamic) | Default family |
| --- | --- |
| 11, 111 | Annual crop |
| 12, 112 | Occasional fallow |
| 13, 113 | Alternate-year grain fallow |

Other values, including unstable classes, irrigated land, orchards and NoData (255), cast no vote. A tie for first place or zero eligible pixels defaults generic cropland to annual cropping. Distinguish an annual winner from the fallback in the saved classification. If there are no generic hillslopes, preserve all assignments. Missing/unreadable source data or an unhydrated LFS pointer is a build error, never evidence for annual cropping. [GeoTIFF provenance and class-code source](../../wepppy/nodb/mods/palouse_ag/data/SOURCE.md)

## PalouseAg workflow

New Palouse Agriculture projects initialize `PalouseAg` through the existing NoDb module registry and feature group. Build Landuse calls the classifier while holding the lock that publishes source classes and dominant assignments. It stores one vote with the exact source-build snapshot before management rendering. This satisfies the Disturbed-style workflow injection without a second write or a preliminary render of generic cropland. A map edit changes the current management independently of the original footprint and vote. The source-build snapshot retains the starting treatment, eligible counts and fallback reason. The existing management selectors expose the catalog entries.

## Representative rotations and nitrogen programs

The interface owner prioritized fallow frequency and Reference/Reduced fertilizer pairs. Choose annual cropping, two or three fallows in ten, or alternate-year fallow. The reference treatment is selected automatically; either N level can be selected in Landuse or Agriculture scenarios. The transition-class default is three fallows. Source code 82 identifies generic cropland on build. Existing explicit uploaded crop treatments and noncrop classes retain their keys.

| Fallow harvests per ten years | Physical calendar | Reference N / Reduced N |
|---|---|---|
| 0 | Winter wheat / spring barley / field pea, repeated | Conventional 223 / 224 (default 223), mulch 225 / 226, no-till 227 / 228 |
| 0 | Spring lentil / winter wheat, repeated | 222 / 221 |
| 2 | Winter wheat, spring barley, spring lentil, spring barley, fallow; repeat twice | 231 / 232 |
| 3 | Winter wheat, barley, fallow; winter wheat, barley, fallow; winter wheat, barley, barley, fallow | 233 / 234 |
| 5 | Winter wheat / fallow, alternating | 235 / 236 |

Each fallow rotation offers no-till, mulch till and conventional till with Reference and Reduced N. The keys above identify the existing default pairs. The [tillage treatment matrix](../adrs/ADR-0174-palouse-fallow-tillage.md) specifies the additional keys and operations. All three tillage variants use the same crop geometry, dates and fertilizer schedule at a given N level. No-till treatments reuse regional no-till WEPP phases. The two-fallow calendar puts a harvested lentil between its spring barley crops. Barley following lentil receives a 6 lb N/ac predecessor credit in the Reference program. Barley is spring barley. The same management file serves both N levels, including autumn winter-wheat planting after fallow. Annual votes and annual fallback assignments start with conventional wheat/barley/pea at Reference N. The mixed-tillage lentil–wheat pair remains available by its existing keys. PCW sowing dates vary with tillage. The reduced program halves cereal N while retaining the same dates, products and placement. Numerical doses, assumptions and limits are documented in the [parameterization decision](../adrs/ADR-0171-palouse-fallow-frequency-defaults.md).

## Why fallow frequency

Erin Brooks identified fallow occurrence as a useful regional discriminator in discussion with Mariana Dobre and the project owner. Long-term regional trials cover annual, transition and grain–fallow settings along the moisture gradient. Young and colleagues also tested a Palouse annual wheat–barley–pea system. WSU Wilke Farm provides real examples of two and three fallows on individual fields over ten harvest years. The operating model calendars represent these frequency groups. Detailed historical sequences and their field-specific nutrient budgets remain available for comparison. [Regional long-term studies](https://doi.org/10.3389/fevo.2017.00010) · [USDA annual cropping study](https://www.ars.usda.gov/research/publications/publication/?seqNo115=67530) · [Wilke field-year evidence](../work-packages/20261205_palouse_rotation_redesign/artifacts/field-year-sequences.md)

## Tillage and surface conductivity

On a single-OFE hillslope with generated SSURGO soil, no-till uses the surveyed surface conductivity. Conventional till uses the WEPP cropland estimate and mulch till uses the arithmetic midpoint. The midpoint and 200 mm treatment depth are provisional. Each hillslope uses its selected management, including in Agriculture scenarios. Mixed-tillage rotations keep their source profile pending guidance. [Calculation, sources and verification](../adrs/ADR-0170-palouse-tillage-conductivity.md)

Validate the catalog's physical tillage treatments using their assigned conductivities on matched regional climates and SSURGO soils. Inspect the generated soil inputs and compare long-term and annual runoff and sediment delivery for the complete management packages. [Validation contract](palouse-tillage-validation.md)

## Interpreting fertilizer comparisons

Reference and Reduced N are paired management assumptions for comparing modeled responses. In the historical Forest watershed audit, Reference wheat after fallow yielded 22–24 bu/ac against the fertilizer budget’s assumed 60 bu/ac. A native flux audit on hillslope 48 attributed most of the difference in gaseous N loss to denitrification. Field calibration of crop yield, soil moisture and nitrogen losses is needed to use either result for fertilizer recommendations or emissions estimates. [Agronomic review](../work-packages/20261205_palouse_rotation_redesign/artifacts/forest-fractious-injustice/scientific-review/agronomic-interpretation.md) · [Paired nitrogen pathways](../work-packages/20261205_palouse_rotation_redesign/artifacts/forest-fractious-injustice/scientific-review/revision-3-gas-pathways.md)

The historical audit used a Forest WEPP-WQ release that could credit incorporated straw with additional N and P. That mechanism confounds earlier estimates of fertilizer response and denitrification. Rerun affected tillage scenarios on the corrected pair before interpreting absolute losses. The [residue accounting decision](../adrs/ADR-0173-forest-wq-tillage-residue-accounting.md) documents the diagnostic mass balance. The independent [agronomy review](../work-packages/20261206_palouse_fallow_tillage/artifacts/agronomy-review.md) records the fixed barley harvest date and simulated straw-to-grain ratio as field-calibration limits.

## Parent and Omni toe buffers

Use the single-OFE hillslope classification for the parent. On hillslopes with a buffer, apply the selected buffer management to the terminal OFE and exclude it from agricultural rotations and their fertilizer schedules. Each Omni Agriculture scenario inherits the parent’s buffer management and geometry, including the OFE count and every segment length. This keeps the treated area comparable when testing rotation, tillage, or fertilizer. A strip-width comparison requires separate parent projects.

The Multiple OFE creation action uses the dedicated `palouse-agriculture-mofe.cfg` preset and the same access group as the single-OFE action. Landuse selects catalog key 200 (established perennial grass). Subcatchments controls buffer placement and length. Use the requested length on the terminal OFE, or the whole profile when it is shorter. Only eligible side hillslopes receive buffers. The preset limits segmentation to five OFEs per hillslope. [ADR-0024](../adrs/ADR-0024-mofe-configuration-max-ofes.md)

## Annual rotations in the US Disturbed map

Interfaces using `disturbed.json` offer the PCW winter wheat → spring barley → field pea rotation under conventional tillage (223), mulch tillage (225) and no-till (227). The entries reuse Erin Brooks’s wheat-first, single-OFE crop calendars with the ordinary agriculture crops soil lookup. They run with standard WEPP and do not select a Palouse fertilizer program. The Disturbed variants use a biomass energy ratio of 22 for wheat and barley, fitted to the productive-field wheat and local spring barley ranges on Palouse silt loam at Pullman. Use the crop-specific comparisons when interpreting yields. [Disturbed regional study](../work-packages/20261211_disturbed_palouse_annual/artifacts/report.md)
