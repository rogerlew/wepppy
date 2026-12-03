# Palouse catalog source and native checks

Read-only verification on wepp1 located Dobre and Brooks’s files under `/geodata/wc1/runs/md/mdobre-undimmed-cellulite/ag_fields`. The lookup SHA-256 is `acdc78d157b29fd86e6bc0fab64c6a4c0169c8807e11113fec481ad7524e5d09`; the field history SHA-256 is `0736ac5064d25f61d1b6c5f874fb798b88adaf7f4d1db43604d8100f0a6315a5`. The table has 2,177 fields with annual crop labels for 2008–2024. Field 8 alternates winter wheat and lentils in 2009–2012. The 98.4 lentil, pea and chickpea files are byte-identical, as are barley and spring wheat.

## Two-year rotation check

Ran both orders of the original 98.4 winter-wheat mulch-till and lentil no-till files through the same `ManagementRotationSynth(stack, mode="stack-and-merge")` used by AgFields. Used the 2008-start Hangman p962 slope, climate and 9002 soil deck, single OFE, ksflag 1, binary hillslope pass, continuous beta 2 hillslope binary and no WQ manifest. In the wheat-first file the autumn wheat fertilizer implement disappears. In the lentil-first file the writer reports day 258 and 283 operations after day 288. The wheat source lists planting and harvest on day 288 in different years. Inspect the resolved year indices when converting this source to a repeating rotation.

| Order | First modeled harvest (kg/m²) | Second modeled harvest (kg/m²) |
| --- | --- | --- |
| Wheat, lentil | Day 288, 0.000 | Day 258, 0.145 |
| Lentil, wheat | Day 258, 0.107 | Day 288, 0.000 |

Both native runs completed. Neither demonstrates a functioning winter wheat phase. Keep the candidate unpublished until a corrected calendar can be traced and tested over the rotation boundary. The source describes a chisel implement on day 283 and drilling on day 288. It does not supply fertilizer analysis, dose or a measured surface placement fraction.

## Three-year rotation check

The three checked-in `ww_barley_fallow_Int_Precip_*_1.man` rotations completed with the same deck over three climate years. Each reported two positive annual harvests on day 227. The conventional, mulch-till and no-till second harvests were 0.612, 0.616 and 0.716 kg/m² respectively. These are physical-management checks only. Their intermediate-rainfall fertilizer rates and chemistry initial conditions still need a documented basis. The upstream native hillslope smoke fixture labels its input databases synthetic and is unsuitable as a regional parameter source.

The interface owner selects the class-82 default. The two-year evidence supports revisiting the unmodified Hangman wheat phase before adopting either wheat–lentil dose as the default.

## Chemistry reference records

The SWAT project's ArcSWAT database distribution contains `QSWATRef2012.mdb`. The downloaded archive SHA-256 is `8efbbb7edd02b354d143c536e031682fa809c4d6e0ada55bf448ff0d4a8a8170`. Exporting its `crop` table with `mdb-export` gives ICNUM 28 for winter wheat, 31 for spring barley, 60 for lentils and 62 for field peas. Select the reference for each emitted WEPP plant name and record the proxy where the physical source reuses another crop. Verify the selection with the native reader. [Official database distribution](https://swat.tamu.edu/software/swat/arcswat/) · [SWAT2012 file definitions](https://swat.tamu.edu/docs/)

In the `fert` table, IFNUM 4 (urea) and IFNUM 5 (46-00-00) both have FMINN near 0.46. Their FNH3N values are 1 and 0 respectively. IFNUM 6 (33-00-00) has FMINN near 0.33 and FNH3N 0. A grade alone cannot identify the modeled nitrogen form in the Pullman ammonium nitrate trial. The initial soil pools, atmospheric deposition and placement fraction are separate inputs.

## Approved rotation over two cycles

Repeated the Hangman p962 test with six climate years, the single-OFE beta 2 hillslope executable and yield output enabled. All three managements produced the following harvests on model day 227. Yields are kg/m². The second wheat harvest exercises the autumn seeding at the end of the preceding fallow year.

| Tillage | First wheat | First barley | Second wheat | Second barley |
| --- | ---: | ---: | ---: | ---: |
| Conventional | 0.729 | 0.612 | 0.501 | 0.474 |
| Mulch | 0.729 | 0.616 | 0.656 | 0.499 |
| No-till | 0.729 | 0.716 | 0.706 | 0.588 |

The native yield file reports wheat as `Whe_2706` and barley as `Bar_9949`. The physical management spells the wheat name `Whe_27068`. Verify the eight-character name against the chemistry lookup when mapping to SWAT IDs 28 and 31.

For region-specific N programs, Oregon State FG 82 covers wheat after fallow at 12–18 inches of precipitation and calculates fertilizer N from yield goal and soil-test N. Idaho CIS 920 table 1 estimates total feed-barley N demand at 0.040 times expected grain mass (both lb/ac) for 21 inches or less, then credits available N. Both require assumptions about field conditions to derive a fixed scenario dose. [Winter wheat after fallow](https://extension.oregonstate.edu/catalog/fg-82-fertilizer-guide-winter-wheat-summer-fallow-systems) · [Spring barley](https://www.uidaho.edu/extension/publications/cis-0920)
