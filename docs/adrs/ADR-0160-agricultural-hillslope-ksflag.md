# ADR-0160: Default generated soils to ksflag 1 in projects without Disturbed

Status: Accepted and implemented.
Date: 2026-12-02

## Decision and rationale

At project creation, initialize the WEPPcloud soil setting to `ksflag = 1` when Disturbed is absent and to `0` when it is present. An explicit configuration value takes precedence. Rebuilds use the saved setting, including a saved zero or an explicit false in a retained flattened project config. An explicit build argument takes precedence for that build and is saved as usual. This follows the existing Soils control and applies across regions. The new project setting reaches the existing generators that consume it, including SSURGO and STATSGO. Regional writers with independent parameterizations keep their own rules. Uploaded and predefined native soil files retain their own headers.

In projects without Disturbed, use the project setting when generating the soil for each SSURGO map unit (`mukey`). When cropland and pasture share the same map unit, both hillslopes reference the same soil and receive the same header, including after reassignment in an Omni child. This avoids duplicating soils or making soil generation depend on landuse classification. Disturbed continues its format-specific processing described below. [Canonical soil build](../../wepppy/nodb/core/soils.py)

Standalone SSURGO generation already defaults to `ksflag=True` and soil format 7778. Before this decision WEPPcloud’s gridded build passed the shared project default of false. In a comparison on three fixture map units the standalone writer produced single-OFE headers of `1 1`. Passing false produced `1 0` on all three. [SSURGO writer](../../wepppy/soils/ssurgo/ssurgo.py)

## Decision provenance

During the Palouse Agriculture design session on December 2, 2026 (Pacific time), the interface owner specified the canonical soil build as the mutation point and extended the decision to agricultural hillslopes in every preset. Codex traced the build and native paths, ran the paired comparison below, and recorded the decision. After reviewing the pasture and forest comparison below, the owner selected the project default for new non-Disturbed projects, explicitly including noncropland and preserving saved and explicit settings. This supersedes the earlier per-hillslope variant proposal. [Palouse application](../schemas/palouse-agriculture-mvp.md#agricultural-hillslope-soils)

## Disturbed precedent

For generated single-OFE soils, Disturbed selects a replacement row by soil texture and management class. Its base table specifies 1 for all four `agriculture crops` textures. The 9002 conversion applies the replacement to the soil header. The 7778 conversion discards the lookup’s `ksflag` replacement and retains the source flag. For example, an agricultural lookup row can produce 1 in 9002 while a 7778 soil generated from a source with flag 0 retains 0. [Disturbed lookup](../../wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv) · [Disturbed soil preparation](../../wepppy/nodb/mods/disturbed/disturbed.py) · [Soil format conversions](../../wepppy/wepp/soils/utils/wepp_soil_util.py)

## Evidence

The beta 2 hillslope executable reads the flag from the soil header. Its winter routine calls `frostN` when the effective flag is 1 and the hourly temperature, existing frost depth or soil ice satisfies the frost condition. The reader resets the flag for noncropland native landuse, so the emitted management must identify cropland as well. If `frost.txt` is absent, the executable uses its winter parameter defaults. [Native soil and frost input reader](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/infile.for#L2207-L2211) · [Native winter routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/a7442860875349200528f10d5c422ad5bae4b736/src/winter.for#L336-L364)

A paired native run used the first climate year (2008) of the archived Hangman Creek `p962` deck with the checked-in no-till winter wheat/barley/fallow management substituted for the fixture management. Both runs used `wepp_261201_wqbeta2_hill`, the same slope, climate and 9002 soil, binary hillslope pass output and hourly winter output. Chemistry was inactive and `frost.txt` was absent. The soil header flag was the sole difference between runs. Both completed. Of 4,368 hourly winter records, the flag-0 run had zero positive frost depths. The flag-1 run had 1,083, reaching 47.8 mm. This checks frost execution in a representative deck. The measurements are simulated, and this run does not validate regional accuracy or exercise the future preset. [Source deck](https://github.com/wepp-in-the-woods/wepp-forest/tree/a7442860875349200528f10d5c422ad5bae4b736/tests/fixtures/dumbfounded_patentee_p962/runs) · [Palouse no-till management](../../wepppy/wepp/management/data/Palouse/ww_barley_fallow_Int_Precip_nt_1.man)

## Effect on noncropland

The new default also enables internal conductivity adjustments and frost calculations on some noncropland. The Palouse catalog assigns native cropland management code 1 to pasture/hay and forest through their management files, so the native reader accepts the flag on those hillslopes. In the same 2008 Hangman Creek deck, replacing the crop management with the catalog’s pasture management produced 0 hours of positive frost depth with flag 0 and 1,447 with flag 1 (maximum 60 mm). The old forest management produced 0 and 526 hours, respectively (maximum 31 mm). Each run produced 4,368 hourly winter records. These are simulated results. [Pasture management](../../wepppy/wepp/management/data/GeoWEPP/grass.man) · [Forest management](../../wepppy/wepp/management/data/UnDisturbed/Old_Forest.man)

## Acceptance and rollback

Read the built and prepared soil headers for gridded and single-map-unit SSURGO. Cover the fresh project defaults, explicit values and a saved zero on rebuild. For single-OFE Disturbed builds, use crop and forest on one source map unit and verify the published 7778 and 9002 headers against their respective rules, then verify the prepared run inputs. A Disturbed multi-OFE file has one combined header, with its existing default of 0. On a non-Disturbed project, an operator can restore previous generated-soil behavior by clearing **Enable ksflag**, rebuilding soils and rerunning WEPP. Retain the effective soil header, management, climate and executable for scientific comparisons. [SSURGO build regression tests](../../tests/soils/test_ssurgo_reclaimed_fairpoint.py) · [Disturbed artifact regression tests](../../tests/nodb/mods/disturbed/test_treatment_soil_artifacts.py)
