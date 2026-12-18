# Blackwood rebuild and sensitivity

## Reproduction

On 2026-12-18 UTC the archived `straightforward-periodical/disturbed9002_wbt` project from WEPPpy b6a9610 had 625 decision records, ten survey matches, four forest selections and two automatic origins. A parent rebuild at checkpoint 12c9a8e4a reproduced the archived results. The synthetic 381 regression failed with 31 instead of 998 on that code (wctl receipt db1e16add11343c5ac0b3aa7ce2784dc).

Independently read aligned subwta, ssurgo and nlcd grids. Count each TOPAZ footprint, MUKEY 1652136, class 31 and their intersection. One of 381's 29 Bare cells mapped to 1652106. The survey component share of 90% describes COKEY 28362193.

| WEPP | TOPAZ | Cells | Soil | Mapped Bare | Joint | Old → proposed |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 381 | 2011 | 57 | 33 | 29 | 28 | 31 → 998 |
| 383 | 2013 | 28 | 12 | 11 | 11 | 31 → 31 |
| 532 | 2773 | 17 | 7 | 9 | 7 | 31 → 31 |
| 553 | 2891 | 76 | 55 | 59 | 53 | 998 → 998 |
| 569 | 2971 | 55 | 40 | 44 | 39 | 998 → 998 |
| 591 | 3081 | 60 | 42 | 23 | 23 | 31 → 998 |

## Manual procedure

Work outside CI. Use the task checkout with PYTHONPATH set to its root, the WEPPpy virtual environment, WEPPPY_PROJECT_CONFIG_READER_ENABLED=true and a disposable loopback Redis port. Copy the archive under /home/workdir/wepp-forest-rs-blackwood-120/target/blackwood/fresh/input into fresh private directories. Dereference files, omit copied query refresh coordination and rebind the original project root in NoDb and catalog JSON. Assert project paths, authenticated preset scope and original profile evidence. An initial copy retained a managed catalog identity and failed safely. A trial without the config reader had no locale authority and was excluded.

Use the [pilot rebuild pattern](../../20261215_armored_bare_implementation/artifacts/rebuild.py) with the archived survey profiles. Preserve raw assignments and supplier records. Reset domsoil_d from ssurgo_domsoil_d and keep only base soil summaries under lock before each SOILS_BUILD_COMPLETE event. Reload Landuse and Soils detached. Prepare all managements and soils through Wepp._prep_managements and Wepp._prep_soils and run Disturbed.pmetpara_prep. Compare parent enabled then off against candidate enabled, off, re-enabled and repeated enabled. No fresh survey download or live job.

## Generated inputs

All original selections persisted. Forest 567, 598, 601 and 617 remained 42. The proposed result has 615 outside_screen, four selected_land_use, two insufficient_overlap and four applied. Changed area increases by 10.53 ha, from 11.79 to 22.32 ha. Landuse and soils Parquet keys and filenames changed only for 381 and 591. Class area and percentage aggregates also update on rows sharing those classes. The soil directory and build dates vary by copy and build.

Compared 625 prepared management and soil pairs, ignoring only soil build date and source path comments. Only 381 and 591 changed from the parent. Both went from Bnc_5010 to ArmBare1, initial rill and interrill cover 0.40 to 0.90, maximum leaf area index 9 to 0.1, sand-loam Kr 0.000100 to 0.000010 s/m and surface conductivity 10 to 10 mm/h. Both enabled PMET files were identical because 553 and 569 already used ArmBare1 with 0.95 and 0.8. Disabled builds matched for all pairs and PMET, including removal of the automatic class.

Re-enabling and repeating produced identical decision records, all 625 management and soil pairs (same comment exclusions) and PMET. On re-enabling, the four Armored Bare rows in landuse.parquet resolved the management directory from the candidate checkout instead of the archived path. Both ArmoredBare.man files had SHA-256 `7a2d0a4fce6c59c5498030b4a00e5067855a395ce88bcea72ca90993e4019ac9`. The management filename and prepared contents were stable.

To isolate prior state, start two further copies with selections restored from saved origins. Clear the automatic origins, previous result and attempt in scratch, then rebuild managements before using the same soil completion path. Separate first builds with automation off and on matched their corresponding candidate assignments, all prepared pairs and PMET. Only directory paths and soil build dates varied in the summaries.

## Model sensitivity

Use the Blackwood v120 executable (SHA-256 `3f1220d6b30f5e886d5a307820e7912e653eb748ab169dd52fb565bd1df4b57c`) and private copies of the seven-year run files, climate, slope and groundwater inputs from wepp-forest-rs-remobilization/target/study/current/runs. Use each hill's own freshly generated management, soil and PMET for each variant. Run `v120 write-pass p381.run.toml 381 > H381.hbp` and the equivalent for 591. Both parent passes matched the archived controls byte for byte.

For each variant replace only these two passes in private copies of the 625 study passes. Use wepp-forest-rs-remobilization-r3-candidate at 9f2b9f7 with LAW=r3 and SUBSTEPS=2, its target/accumulation/default/runs inputs and `target/accumulation/model pass-boundary` on the copied pw0.run.toml. Sum surface_m3 and sediment_kg divided by 1,000 per hill, 2,557 daily records each for 1980–86. Both full daily CSVs matched the prior hills.csv and outcrop/pair.csv byte for byte.

| Hill | Bare runoff (m³) | Armored runoff (m³) | Bare delivery (t) | Armored delivery (t) | Delivery decrease |
| --- | ---: | ---: | ---: | ---: | ---: |
| 381 | 499,784.46 | 471,245.15 | 2,064.76 | 66.88 | 96.8% |
| 591 | 504,103.52 | 479,096.93 | 298.67 | 12.97 | 95.7% |

These are hillslope model sensitivities. No field validation, calibration or channel inference.
