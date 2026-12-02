# ADR-0160: Enable frost calculations on Palouse agricultural hillslopes

Status: Accepted for the MVP specification. Runtime integration pending.
Date: 2026-12-02

## Decision and rationale

Set the WEPP soil-header `ksflag` to 1 on each prepared Palouse hillslope assigned an agricultural rotation, including its fallow and zero-fertilizer phases. Use the effective assignment after defaults, landuse edits or Omni scenario changes. The plain preset inherits a project soil default of false. A watershed-wide override would also affect noncrop hillslopes. Applying the override while writing each final hillslope soil supports mixed landuse even when two hillslopes share one source soil. [MVP specification](../schemas/palouse-agriculture-mvp.md#agricultural-hillslope-soils) · [WEPP soil preparation](../../wepppy/nodb/core/wepp_prep_service.py)

## Decision provenance

The interface owner requested this setting in the Palouse Agriculture design session on December 2, 2026 (Pacific time). The owner and Codex participated. Codex traced the existing paths, tested the native flag, and recorded the decision. Preset implementation is pending.

## Disturbed precedent

For generated single-OFE soils, Disturbed selects a replacement row by soil texture and management class. Its base table specifies 1 for all four `agriculture crops` textures. The 9002 conversion applies the replacement to the soil header. The 7778 conversion discards the lookup’s `ksflag` replacement and retains the source flag. Palouse can set the flag when it prepares the final hillslope file independently of either conversion. [Disturbed lookup](../../wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv) · [Disturbed soil preparation](../../wepppy/nodb/mods/disturbed/disturbed.py) · [Soil format conversions](../../wepppy/wepp/soils/utils/wepp_soil_util.py)

## Evidence

The beta 2 hillslope executable reads the flag from the soil header. Its winter routine calls `frostN` when the effective flag is 1 and the hourly temperature, existing frost depth or soil ice satisfies the frost condition. The reader resets the flag for noncropland native landuse, so the emitted management must identify cropland as well. If `frost.txt` is absent, the executable uses its winter parameter defaults. [Native soil and frost input reader](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/infile.for#L2207-L2211) · [Native winter routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/winter.for#L336-L364)

A paired native run used the first climate year (2008) of the archived Hangman Creek `p962` deck with the checked-in no-till winter wheat/barley/fallow management substituted for the fixture management. Both runs used `wepp_261201_wqbeta2_hill`, the same slope, climate and 9002 soil, binary hillslope pass output and hourly winter output. Chemistry was inactive and `frost.txt` was absent. The soil header flag was the sole difference between runs. Both completed. Of 4,368 hourly winter records, the flag-0 run had zero positive frost depths. The flag-1 run had 1,083, reaching 47.8 mm. This checks frost execution in a representative deck. The measurements are simulated, and this run does not validate regional accuracy or exercise the future preset. [Source deck](https://github.com/wepp-in-the-woods/wepp-forest/tree/a7442860875349200528f10d5c422ad5bae4b736/tests/fixtures/dumbfounded_patentee_p962/runs) · [Palouse no-till management](../../wepppy/wepp/management/data/Palouse/ww_barley_fallow_Int_Precip_nt_1.man)

## Consequences and rollback

Internal conductivity adjustments can also alter runoff and erosion. When comparing treatments, retain the executable, management, climate and prepared soil header with the results. If preparation assigns the flag to the wrong hillslopes, correct the scoped override and regenerate affected inputs, passes and results from the original soils.
