# ADR-0161: Palouse Agriculture class-82 rotation

Status: Accepted for the operating beta. [ADR-0169](ADR-0169-palouse-rotation-selection.md) supersedes this default at the next catalog cutover.

Date: 2026-12-02

## Context and decision

For a new Palouse Agriculture build, map cultivated cropland (code 82) to winter wheat → spring barley → summer fallow. This applies to NLCD and corrected uploads. A tester can replace the initial treatment using the existing landuse controls. Class 82 supplies no field-specific crop history.

## Decision provenance

The Palouse interface owner approved the rotation in the implementation conversation with Codex on December 2, 2026 (Pacific time). Codex recorded the decision and inspected the checked-in management calendars.

## Rationale and alternatives

Native simulations of the intermediate-precipitation conventional, mulch-till and no-till rotations each produced both cereal harvests. Both stacking orders tested for the Hangman wheat–lentil candidate produced zero wheat yield. That family remains a candidate after calendar correction. The legacy map assigns corn/soybean to code 82 and cannot supply the Palouse Agriculture default. [Native trial results](../work-packages/20261202_palouse_agriculture/artifacts/20261202_catalog_preflight.md)

## Implementation, risk and rollback

In the three-year management files the barley seeding date is model day 115. Autumn wheat seeding occurs on day 274 at the end of fallow for the following wheat harvest. The first modeled wheat harvest can therefore depend on the initial condition. Check the emitted chemistry schedule across this rotation boundary before enabling the preset. If the receiving crop, application date or dose fails validation, withhold the affected catalog treatment and preserve saved project assignments. [Management catalog](../schemas/palouse-agriculture-mvp.md#management-catalog)

## Working tillage and fertilizer treatments

Following the owner's instruction to proceed, Codex selected the intermediate-precipitation mulch-till management and Reference N for key 82. Conventional and no-till programs use the same crop-specific rates. These are experimental assignments.

| Receiving crop | Reference (lb N/ac) | Reduced (lb N/ac) | Timing |
| --- | ---: | ---: | --- |
| Winter wheat | 65 | 32.5 | Model day 274 in the preceding fallow year |
| Spring feed barley | 60 | 30 | Model day 115 in the barley year |
| Summer fallow | 0 | 0 | No application to fallow |

The wheat rate is the worked soft white wheat example for the 12–18 inch zone, with a 60 bu/ac yield goal and an 80 lb N/ac soil credit. The barley rate is a scenario calculation using a 2,500 lb/ac feed-barley yield and a net available-N credit of 40 lb/ac after wheat. Neither assumption is a measurement from Hangman Creek. At 0.040 lb N per pound of barley, the resulting application is 60 lb N/ac. Reduced N halves the reference dose to isolate N amount. [OSU FG 82, example 1](https://extension.oregonstate.edu/catalog/fg-82-fertilizer-guide-winter-wheat-summer-fallow-systems) · [Idaho CIS 920, table 1](https://www.uidaho.edu/extension/publications/cis-0920)

For the comparison, model surface-broadcast urea at seeding, with surface fraction 1 and SWAT fertilizer product 4 (mineral N mass fraction 0.46000001). These are common scenario settings across the paired treatments. The physical drill operation supplies timing. Apply zero fertilizer P in both. Multiply lb N/ac by 0.45359237 kg/lb, divide by 0.40468564224 hectares/acre and divide by the product mineral N fraction to obtain kg product/ha. The chemistry initialization below supplies the common starting conditions. [Product reference record](../work-packages/20261202_palouse_agriculture/artifacts/20261202_catalog_preflight.md#chemistry-reference-records)

The packaged beta 2 chemistry tables preserve the SWAT2012 native record order, including rows preceding the selected IDs. The wheat and barley names emitted by Forest map to crop rows 28 and 31. Urea is row 4 in the fertilizer file. [Crop and fertilizer tables](../../wepppy/wepp/management/data/Palouse/wq/)

## Chemistry initialization and background inputs

Use beta 2's native soil initialization for each active Forest layer. The five negative pool inputs select depth-dependent nitrate, zero initial ammonium, organic N from soil carbon, organic P from organic N and the native labile-P default. The implementation assigns 25 mg/kg for labile P despite a 5 mg/kg source comment. Set the active organic N fraction to 0.02 and the organic fertilizer fraction to 0.5. Use native defaults for the remaining nine transport and reaction coefficients. These model initial conditions describe an experimental baseline. Keep them fixed across N treatments. Forest's canonical 200 mm profile discretization and the split upper layer determine active layer count. The checked rotations put their 50 mm operations within the top 100 mm, so assign any buried residue to the first layer. [WEPP-WQ soil initializer](https://github.com/rogerlew/WEPP-WQ/blob/d9f50977140e1f66618529a193024da3014ca085/SRC/initializeSoilChemistry.f90)

Use constant precipitation concentrations from the 2000–2005 volume-weighted means at Palouse NTN site WA24. Nitrate at 7.8 and ammonium at 9.6 microequivalents/L give 0.10925 and 0.13446 mg N/L, respectively. The reference dry fluxes are 0.00139015 kg nitrate-N/ha/day and 0.00021438 kg ammonium-N/ha/day. Average the annual EPA TDep total-nitrate and particulate-ammonium grids over cells centered inside EPA ecoregion 10h for 2008–2013, then divide the six-year mean by 365.25. These species omit gaseous ammonia. This spatial and temporal averaging supplies a common experimental background for all hillslopes. [USGS table 2](https://pubs.usgs.gov/sir/2008/5152/pdf/SIR08-5152_508.pdf) · [EPA grid definitions](https://gaftp.epa.gov/castnet/tdep/Total_Deposition_Documentation_current.pdf) · [Grid means and hashes](../work-packages/20261202_palouse_agriculture/artifacts/20261202_dry_deposition.csv)

No pesticide is applied or initialized. The beta 2 database reader requires one loadable indexed record even in that case. Supply unselected SWAT2012 pesticide row 1. Each scenario writes its own inputs and removes obsolete chemistry files when hillslope assignments change.
