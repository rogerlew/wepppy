# ADR-0160: Enable frost calculations on agricultural hillslopes

Status: Accepted. General runtime integration pending.
Date: 2026-12-02

## Decision and rationale

The canonical WEPPcloud soil build (`Soils.build()`) must assign a soil with `ksflag = 1` to every hillslope whose effective WEPP management represents agricultural cropland, across all regions and presets. The rule applies throughout the rotation, including fallow and zero-fertilizer phases, with or without WEPP-WQ or Disturbed. Other hillslopes retain the flag their ordinary soil build produces.

Apply the rule after soil selection, substitution and format-specific transformations, before publishing the effective hillslope assignments and summaries. A single SSURGO map unit (`mukey`) may underlie both cropland and noncropland. Resolve the effective soil per hillslope. When both use the same base soil with flag 0, keep that file for pasture and assign cropland a reusable copy with flag 1. Both hillslopes keep the same source `mukey` in their provenance. When the base soil already has flag 1, both can use it. Rebuild from current management after reassignment, including in scenario children. This preserves the source map unit and lets downstream WEPP preparation consume the soil selected by Build Soils. A project-wide override would also change pasture. Deferring the mutation to final WEPP preparation would leave the published soil inconsistent with the run input. [Canonical soil build](../../wepppy/nodb/core/soils.py)

Standalone SSURGO generation defaults to `ksflag=True` and soil format 7778. WEPPcloud’s gridded build explicitly passes `soils.ksflag`, which defaults to false in the shared project configuration. On three fixture map units the standalone writer produced single-OFE headers of `1 1`. Passing the project default produced `1 0` on all three. [SSURGO writer](../../wepppy/soils/ssurgo/ssurgo.py) · [Project defaults](../../wepppy/nodb/configs/_defaults.cfg)

## Decision provenance

During the Palouse Agriculture design session on December 2, 2026 (Pacific time), the interface owner specified the canonical soil build as the mutation point and extended the decision to agricultural hillslopes in every preset. Codex traced the build and native paths, ran the paired comparison below, and recorded the decision. The Palouse specification defines how its management catalog identifies qualifying hillslopes. [Palouse application](../schemas/palouse-agriculture-mvp.md#agricultural-hillslope-soils)

## Disturbed precedent

For generated single-OFE soils, Disturbed selects a replacement row by soil texture and management class. Its base table specifies 1 for all four `agriculture crops` textures. The 9002 conversion applies the replacement to the soil header. The 7778 conversion discards the lookup’s `ksflag` replacement and retains the source flag. An agricultural soil passing through either conversion must have flag 1 in the published file. [Disturbed lookup](../../wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv) · [Disturbed soil preparation](../../wepppy/nodb/mods/disturbed/disturbed.py) · [Soil format conversions](../../wepppy/wepp/soils/utils/wepp_soil_util.py)

## Evidence

The beta 2 hillslope executable reads the flag from the soil header. Its winter routine calls `frostN` when the effective flag is 1 and the hourly temperature, existing frost depth or soil ice satisfies the frost condition. The reader resets the flag for noncropland native landuse, so the emitted management must identify cropland as well. If `frost.txt` is absent, the executable uses its winter parameter defaults. [Native soil and frost input reader](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/infile.for#L2207-L2211) · [Native winter routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/winter.for#L336-L364)

A paired native run used the first climate year (2008) of the archived Hangman Creek `p962` deck with the checked-in no-till winter wheat/barley/fallow management substituted for the fixture management. Both runs used `wepp_261201_wqbeta2_hill`, the same slope, climate and 9002 soil, binary hillslope pass output and hourly winter output. Chemistry was inactive and `frost.txt` was absent. The soil header flag was the sole difference between runs. Both completed. Of 4,368 hourly winter records, the flag-0 run had zero positive frost depths. The flag-1 run had 1,083, reaching 47.8 mm. This checks frost execution in a representative deck. The measurements are simulated, and this run does not validate regional accuracy or exercise the future preset. [Source deck](https://github.com/wepp-in-the-woods/wepp-forest/tree/a7442860875349200528f10d5c422ad5bae4b736/tests/fixtures/dumbfounded_patentee_p962/runs) · [Palouse no-till management](../../wepppy/wepp/management/data/Palouse/ww_barley_fallow_Int_Precip_nt_1.man)

## Alternative considered for builds without Disturbed

Defaulting generated soils to `ksflag = 1` in new projects without Disturbed would let crop and pasture share one soil file per `mukey`. This would also enable internal conductivity adjustments and frost calculations on some noncropland. The Palouse catalog assigns native cropland management code 1 to pasture/hay and forest through their management files, so the native reader accepts the flag on those hillslopes. In the same 2008 Hangman Creek deck, replacing the crop management with the catalog’s pasture management produced 0 hours of positive frost depth with flag 0 and 1,447 with flag 1 (maximum 60 mm). The old forest management produced 0 and 526 hours, respectively (maximum 31 mm). Each run produced 4,368 hourly winter records. These are simulated results. [Pasture management](../../wepppy/wepp/management/data/GeoWEPP/grass.man) · [Forest management](../../wepppy/wepp/management/data/UnDisturbed/Old_Forest.man)

Adopting this alternative would require accepting the change in noncropland behavior. It would be a default for new non-Disturbed projects, with the existing project setting still available. The shared project default also feeds Disturbed’s 7778 path, so changing it globally would exceed that scope. The accepted agricultural rule above remains the basis of this specification.

## Consequences and rollback

For implementation acceptance, exercise a non-Palouse cropland assignment alongside a noncropland hillslope sharing the same source soil. Read both the published soil files and the corresponding WEPP run inputs to confirm the assignments survive preparation.

Internal conductivity adjustments can also alter runoff and erosion. When comparing treatments, retain the executable, management, climate and prepared soil header with the results. If the soil build assigns the flag to the wrong hillslopes, correct the assignment rule, rebuild soils from the original sources, and regenerate affected WEPP inputs, passes and results.
