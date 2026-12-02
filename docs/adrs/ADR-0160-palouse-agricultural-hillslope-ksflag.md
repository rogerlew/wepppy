# ADR-0160: Enable frost calculations on Palouse agricultural hillslopes

Status: Accepted for the MVP specification. Runtime integration pending.
Date: 2026-12-02

## Decision and rationale

The Palouse `Soils.build()` workflow assigns a soil with `ksflag = 1` to each hillslope whose current management is an agricultural rotation. Resolve this after source soil selection and substitution, while building the effective hillslope assignments. If crop and pasture share a source soil with flag 0, retain that source for pasture and point crop at a reusable variant with flag 1. This keeps Build Soils, its summaries and downstream WEPP preparation consistent. A global flag would affect pasture too. A mutation during final WEPP preparation would leave the soil produced by Build Soils with the wrong flag. [MVP specification](../schemas/palouse-agriculture-mvp.md#agricultural-hillslope-soils) · [Soils build](../../wepppy/nodb/core/soils.py)

Standalone SSURGO generation defaults to `ksflag=True` and soil format 7778. WEPPcloud’s gridded build explicitly passes `soils.ksflag`, which the plain Palouse preset inherits as false. On three fixture map units the standalone writer produced single-OFE headers of `1 1`. Passing the project default produced `1 0` on all three. [SSURGO writer](../../wepppy/soils/ssurgo/ssurgo.py) · [Project defaults](../../wepppy/nodb/configs/_defaults.cfg)

## Decision provenance

The interface owner requested this setting in the Palouse Agriculture design session on December 2, 2026 (Pacific time). The owner specified the canonical soil build as the mutation point on the same date, superseding the initial final-preparation proposal. Codex traced the existing paths, tested the native flag, and recorded the decision. Preset implementation is pending.

## Disturbed precedent

For generated single-OFE soils, Disturbed selects a replacement row by soil texture and management class. Its base table specifies 1 for all four `agriculture crops` textures. The 9002 conversion applies the replacement to the soil header. The 7778 conversion discards the lookup’s `ksflag` replacement and retains the source flag. The plain Palouse soil build applies its scoped rule directly. [Disturbed lookup](../../wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv) · [Disturbed soil preparation](../../wepppy/nodb/mods/disturbed/disturbed.py) · [Soil format conversions](../../wepppy/wepp/soils/utils/wepp_soil_util.py)

## Evidence

The beta 2 hillslope executable reads the flag from the soil header. Its winter routine calls `frostN` when the effective flag is 1 and the hourly temperature, existing frost depth or soil ice satisfies the frost condition. The reader resets the flag for noncropland native landuse, so the emitted management must identify cropland as well. If `frost.txt` is absent, the executable uses its winter parameter defaults. [Native soil and frost input reader](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/infile.for#L2207-L2211) · [Native winter routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/winter.for#L336-L364)

A paired native run used the first climate year (2008) of the archived Hangman Creek `p962` deck with the checked-in no-till winter wheat/barley/fallow management substituted for the fixture management. Both runs used `wepp_261201_wqbeta2_hill`, the same slope, climate and 9002 soil, binary hillslope pass output and hourly winter output. Chemistry was inactive and `frost.txt` was absent. The soil header flag was the sole difference between runs. Both completed. Of 4,368 hourly winter records, the flag-0 run had zero positive frost depths. The flag-1 run had 1,083, reaching 47.8 mm. This checks frost execution in a representative deck. The measurements are simulated, and this run does not validate regional accuracy or exercise the future preset. [Source deck](https://github.com/wepp-in-the-woods/wepp-forest/tree/a7442860875349200528f10d5c422ad5bae4b736/tests/fixtures/dumbfounded_patentee_p962/runs) · [Palouse no-till management](../../wepppy/wepp/management/data/Palouse/ww_barley_fallow_Int_Precip_nt_1.man)

## Consequences and rollback

Internal conductivity adjustments can also alter runoff and erosion. When comparing treatments, retain the executable, management, climate and prepared soil header with the results. If the soil build assigns the flag to the wrong hillslopes, correct the assignment rule, rebuild soils from the original sources, and regenerate affected WEPP inputs, passes and results.
