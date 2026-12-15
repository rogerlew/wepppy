# Armored Bare for Disturbed

Completed locally on 15 December 2026 at 17:42 UTC. See the [review tracker](tracker.md).

**Recommendation — pilot a separate, opt-in Armored Bare class for verified exposed rock. Preserve forest, shrub and other land uses. Keep high conductivity out of the automatic rule.** The strongest Blackwood evidence favors testing reduced rill detachment while holding water parameters fixed. A bare label plus an outcrop map unit can identify candidates. Neither establishes how much erodible material is connected to the stream.

This feasibility study is for Disturbed developers and watershed modelers. It changes no model, project, parameter default or production workflow. Security impact is none. No security review is required. The complexity budget is read-only analysis and temporary simulations using existing tools. The exit criteria are a reproducible soil screen, an overlap audit, a replay against the Blackwood control and an assessment of the remaining physical and implementation risks.

## What the soil survey says

In the [national screen](artifacts/screen.txt), Blackwood MUKEY **1652136**, Rock outcrop, volcanic, is a consociation with one major component. Rock outcrop occupies a representative 90%. Rubble land and four soil series each account for 2%. The rock component has an R horizon starting at 0 cm, representative texture BR, indurated lithic bedrock at 0 cm, no representative saturated conductivity and no surface-fragment rows. It has hydrologic group **D** and runoff class **Very high**. [NRCS hydrologic groups](https://www.nrcs.usda.gov/sites/default/files/2022-12/COMPLETE%20ND%20Hydrology%20Manual.pdf#page=37) associate D with high runoff potential when wet. This is qualitative evidence against a blanket high-infiltration rule. It cannot yield a numeric WEPP conductivity.

The archived p535.sol used default 55.5% profile rock, estimated moisture properties and a sandy loam approximation for bedrock. Its Disturbed first layer uses 10 mm/h. The estimated mineral profile and its storage deserve separate scrutiny. The 90% survey component share, 55.5% profile mass fraction and any surface cover fraction have different denominators.

[NRCS defines rock outcrop](https://www.nrcs.usda.gov/sites/default/files/2022-09/SSM-ch4.pdf#page=21) as exposed bedrock and [distinguishes it from fragments in soil](https://www.nrcs.usda.gov/sites/default/files/2022-09/SSM-ch3.pdf#page=54). [SSURGO maps](https://www.nrcs.usda.gov/resources/data-and-reports/soil-survey-geographic-database-ssurgo) represent map units containing multiple components. They do not locate each component within each delineation. [NLCD class 31](https://www.mrlc.gov/data/type/land-cover) also includes talus, sand, slides and extraction sites.

## Candidate rule for evaluation

Use the original spatial MUKEY and the matching survey release. Join mapunit to **all** component rows by mukey, retaining component IDs (cokey). Aggregate before joining one-to-many horizon, restriction or fragment records. Consult the [NRCS column definitions](https://www.nrcs.usda.gov/sites/default/files/2022-08/SSURGO-Metadata-Table-Column-Descriptions-Report.pdf#page=35). The [screening code](artifacts/screen.py) compares the following filters on the 1 October 2026 national GeoPackage, with 331,762 map units and 1,204,944 component records. Counts describe survey records, not land area or classification accuracy.

| Screen | Map units |
| --- | ---: |
| Map name contains outcrop | 14,784 |
| Positive share of exactly Rock outcrop, component kind Miscellaneous area | 37,163 |
| Rock outcrop of that kind flagged major | 15,303 |
| More than 50% of that kind with complete percentage accounting | 976 |
| Also consociation, all major flags present and only one major, Rock outcrop | 345 |
| Also map name equals Rock outcrop or starts with Rock outcrop followed by a comma | 301 |
| Also surface R, representative BR at the surface or lithic bedrock at zero depth on the major component | 172 |

1. For review, sum comppct_r for exact trimmed, case-insensitive Rock outcrop components of kind Miscellaneous area. Require unique component keys, valid percentages and a total of 100 for this conservative screen. Flag missing, contradictory or incomplete evidence for review without rescaling. A legitimate unit can fail this screen. Record other names such as Bedrock outcrop or Rock outcrops separately until vetted. Keep mixed rubble, talus, lava, badlands, quarries and soil over shallow bedrock separate.
2. For a high-specificity pilot use the final row above, excluding conflicting land uses and extraction sites. The one-major consociation filter alone admitted three quarry-named units. An anchored name helps exclude these but misses other valid names. Missing corroboration is unknown. These filters are proposed engineering choices for a pilot, with no field-derived accuracy guarantee or NRCS requirement for this threshold. Only five of the 345 units had any surface-fragment records on the major component. A blank cannot establish zero rock.
3. Preserve mixed units. Melody–Rock outcrop (1652105–7) is 55% Melody and 25% rock. Ellispeak–Rock outcrop (1652062–4) is 40% rock. Both list rock as major. The Tahoe-specific selector in wepppy/nodb/mods/locations/lt/selectors would target those names and miss 1652136. Nationally 11,561 name matches with complete percentages have at most 50% qualifying rock.
4. Intersect eligible units with the **same cells** classified as natural bare land. Preserve vegetation, user edits, burn and treatment assignments, roads, channels, water and developed classes. Exclude borrowed profiles, substituted keys and sources without a verified spatial SSURGO identity. Require explicit review for ambiguous footprints. Keep the original class, survey version, keys, component shares, footprint counts and reason alongside any proposed assignment.

## What overlaps in Blackwood

The archive uses a 2019 ever-forest NLCD product and a 2025 soil grid per their metadata. This check joins the latter to 2026 tabular data. All hillslope grid keys matched. The archived major component for 1652136 was 25676899 at 90%. The later key is 28362193 at 90%. A component ID hard-coded across vintages would fail. These maps also postdate the 1980–92 simulation.

Across 29,621 aligned 30 m hillslope cells, 595 were bare and 609 mapped to 1652136. Their intersection was 296 cells (26.64 ha), 49.7% of bare land and 48.6% of this unit. The remaining 245 forest and 68 shrub cells make a soil-only override inappropriate. The other 7 of 12 hillslopes assigned this soil were evergreen forest and should keep it.

| WEPP hill | TOPAZ | Cells | Bare | 1652136 | Both | Joint share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 334 | 1751 | 56 | 29 | 34 | 28 | 50.0% |
| 535 | 2812 | 157 | 88 | 74 | 70 | 44.6% |
| 547 | 2871 | 62 | 53 | 48 | 46 | 74.2% |
| 550 | 2883 | 25 | 13 | 12 | 11 | 44.0% |
| 556 | 2911 | 62 | 25 | 44 | 25 | 40.3% |

The five bare hills contain 180 joint cells in 362 cells. Independent dominant labels apply one management across 32.58 ha, although only 16.20 ha there meet both map conditions. Another 116 joint cells lie elsewhere. **Only H547 exceeds half the hill on joint evidence.** H334 and H535 account for most of the simulated five-hill delivery. Flag all five for inspection. Use H547 first for a majority-overlap test and keep the other four as explicit sensitivity cases. Do not choose a cutoff to reproduce the five IDs. For multiple overland flow elements (OFEs), use each segment's own spatial support where available.

## Science review

Surface protection and water intake can move independently. [Rainfall flume experiments](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2011WR011255) support protection by surface fragments under the tested conditions. [Embedded fragments](https://www.sciencedirect.com/science/article/pii/S002216941830475X) can focus flow and increase erosion in exposed soil. [Field simulations in fractured limestone](https://research.dial.uclouvain.be/entities/publication/ecb68191-fce3-48d9-b3c4-263ec0d230dc) found runoff from outcrops and infiltration through fractures. These studies illustrate mechanisms. They supply no transferable volcanic-rock coefficient.

The [Tahoe sediment budget](https://www.sciencedirect.com/science/article/pii/S0341816208001707) reports substantial erosion from Blackwood volcanic terrain and temporary channel storage. [USGS surveys during 1984–87](https://pubs.usgs.gov/wri/1991/4054/report.pdf#page=41) also identify bank erosion. Bare volcanic slopes can include eroding breccia and gullies. Inspect dated imagery and field transects for intact pavement, weathered fines, connected rills, gullies, fractures and run-on to soil pockets. Confirm source connectivity before suppressing erosion. An outlet timing mismatch alone cannot identify an armored hillslope.

## What changed in the Blackwood replay

I used the Rust study in /workdir/wepp-forest-rs/docs/work-packages, specifically 20261214_blackwood_hydrology, 20261215_blackwood_calibration, 20261215_blackwood_sources and its local forest/README.md, and 20261215_blackwood_transport. The forest and transport notes were local working files at review time. The forest substitution was a useful bundled control. Across 1980–92 the five hills delivered 10,791 t originally, 177 t with forest management alone and 39 t with forest management and soil. The last treatment changed surface runoff from 3.57 to 2.27 million m³. The transport study still found 1,392 t of export against 182 t measured outside observed windows on 1,614 days with no new surface input. Hillslope treatment cannot by itself resolve that channel question.

The archive assigned GeoWEPP/grass.man (bromegrass) to class 31. This checkout resolves it to GIS/Poor grass.man. I replayed the archived control and substituted the current template and bare sand loam management overrides on just the five hills, matching the plant name in pmetpara.txt. All further tests start from that substitution. This isolates management within the historical soil and climate setup. It is not a fresh WEPPcloud project build.

[Five-hill results](artifacts/replay.csv) use full 1980–92 delivery to channels and surface volume. [Outlet results](artifacts/outlet.csv) use 1 January 1986 through 29 September 1992. A hit falls within 50–150% of the observed window load. Unmatched simulated windows use the study's 95th percentile of observed daily sediment over 1982 through 29 September 1992, padding one day either side, merging adjoining windows and counting those with no observed overlap. Floods are 13–22 February and 6–11 March 1986 combined. Masses are metric tonnes.

| Trial | Five hills (t) | Five hills (million m³) | Unmatched | Hits / 17 | Outlet all days (t) | Observed windows only (t) | Floods (t) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| USGS 10336660 | — | — | — | — | 7,486 | 6,655 | 5,228 |
| Archive | 10,791 | 3.569 | 35 | 7 | 9,474 | 2,254 | 603 |
| Prior forest substitution | 39 | 2.27 | 8 | 8 | 6,621 | 1,371 | 444 |
| Current bare template | 10,289 | 3.713 | 44 | 8 | 10,601 | 2,194 | 549 |
| Initial rill and interrill cover 90% | 3,471 | 3.594 | 29 | 10 | 7,899 | 1,623 | 506 |
| Interrill erodibility Ki × 0.1 | 10,276 | 3.713 | 44 | 8 | 10,597 | 2,194 | 549 |
| Rill erodibility Kr × 0.1 | 1,112 | 3.713 | 11 | 9 | 7,080 | 1,466 | 453 |
| Both erodibilities × 0.1 | 1,098 | 3.713 | 10 | 9 | 7,075 | 1,466 | 453 |
| First horizon 60 mm/h | 7,303 | 2.807 | 29 | 8 | 9,489 | 2,184 | 539 |
| Both × 0.1 and 60 mm/h | 773 | 2.807 | 10 | 9 | 6,949 | 1,466 | 452 |

The one-decade perturbations isolate sensitivity. They are not calibrated coefficients. Starting Ki was 400,000 kg s/m⁴, Kr 0.0001 s/m, input critical shear 2 Pa, first-layer conductivity 10 mm/h and saturation adjustment on. Sixty mm/h tests the forest value without changing the adjustment. The 90% test raises initial generic ground cover from 40% and leaves canopy unchanged. It does not simulate persistent rock. None of the trials is a complete Armored Bare management.

**Rill supply is the most useful first experiment.** Reducing Kr cut modeled delivery by 89% and preserved total runoff and daily discharge Kling–Gupta efficiency (0.570). Reducing Ki alone barely mattered. Raising first-layer conductivity reduced local surface volume by 24.4%, while later combined outlet volume moved only from 116.877 to 116.831 million m³ against 153.408 million m³ observed. Basin discharge alone poorly constrains the local mechanism. The earlier archive study found effective conductivity around 0.056 mm/h on 25 October 1991 despite 10 mm/h input. On that day H334 and H535 already had about 100% and 92% modeled rill cover. Inspect daily effective conductivity, saturation adjustment, shear and residue dynamics before interpreting a higher input or initial cover.

**No trial resolves the flood deficit.** The Kr reduction improved unmatched counts but reduced simulated load across observed windows by one third. The later five-hill forest reference and these trials use the same previously inspected dates. USGS records suspended load whereas WEPP reports total export. These comparisons cannot validate a new default. Separate snow accumulation, precipitation phase, peak timing, bank erosion, sediment storage and suspended fraction from upland detachment.

## Disturbed implementation feasibility

- **Identification is feasible.** In wepppy/soils/ssurgo/ssurgo.py, _fetch_components and the SQLite component cache already include compname, comppct_r, muname and keys. Exact majority plus anchored name alone finds 317 units, including 16 outside the stricter 345. This is enough for a preview. Full qualification needs compkind, majcompflag, mapunit.mukind and consistent representative texture or restriction depth evidence. Extend the query, local mirror contract and cache together. The current restriction query returns kind only. Keep missing metadata explicit. Do not infer the spatial key from a processed soil filename or the component that happened to yield a usable soil.
- **A separate management is feasible.** Add a distinct key in wepppy/wepp/management/data/disturbed.json and a sparse, low-biomass template with its own PMET identity. Provide explicit texture rows in wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv and rebuild extended lookups. Preserve bare 31 and existing custom lookups. Verify native class names and lengths, including soil versions 9002 and 9003. Do not borrow forest roots, transpiration or litter to imitate rock.
- **Resolve both inputs together.** In wepppy/nodb/mods/disturbed/disturbed.py, Disturbed.on handles LANDUSE_DOMLC_COMPLETE before soil modification in the usual workflow. remap_landuse exits when burn severity is absent. Evaluate after both original sources are available and before modify_soils or modify_mofe_soils. Recompute from preserved source classifications on either rebuild. Reconcile management summaries, area, soil keys, PMET, reports and generated files, including wepppy/nodb/core/wepp_prep_service.py. A segment currently inherits the hill's source soil in the multiple-OFE path. Leave it unchanged without segment-specific evidence.
- **Persistent armor needs additional model work.** The active cropland-style management uses dynamic residue cover. Forest's explicit rock cover fields belong to the rangeland path (src/infile.for and src/patrib.for). The Rust cropland erosion path uses surface.rill_cover and surface.interrill_cover in src/continuous/erosion.rs. Follow the [rock representation contract](../../schemas/rock-fragment-representation-contract.md#surface-support-and-overlap). Preserve profile RFG and vegetation class. A permanent nondecaying rock fraction needs its own evidence, overlap logic with residue, and process checks for splash, shear partition and transport. Avoid counting the same protection through both cover and reduced erodibility. An effective Kr experiment can proceed separately.

## Decision before adoption

Start with a reviewable candidate list and an explicit scenario. Verify actual exposure and connected fines on H334 and H535 especially. Compare the single joint-majority hill with all five as separate scenarios. Use independent imagery or field cover and runoff measurements to justify local hydraulic alternatives. Recheck the generated management, soil, climate linkage and PMET files, daily cover, water and sediment balances in both Forest and Rust. Require unchanged controls on vegetation, mixed units, manual edits and missing data, plus independent rocky and erodible volcanic basins. Document any proposed defaults with a parameterization ADR and the applicable UI and data contracts before implementation.

## Reproduce

The analysis uses WEPPpy e5da0e331, wepp-forest-rs fa2d8a371 and its release binary checked by SHA-256, the mounted throbbing-sylvan archive and the national database named in screen.py. The Rust hydrology staging script checks the archive manifest. The soil screen is read-only. Simulations create and remove a temporary directory under /workdir. From the study worktree root, use the existing environment.

```bash
set -euo pipefail
p=docs/work-packages/20261215_armored_bare/artifacts
py=/workdir/wepppy/.venv/bin/python
out=$(mktemp -d /workdir/armored-audit.XXXXXXXX)
"$py" -B "$p/screen.py" > "$out/screen.txt"
PYTHONPATH="$PWD" "$py" -B "$p/replay.py" "$out/outlet.csv" > "$out/replay.csv"
for f in screen.txt replay.csv outlet.csv; do diff -u "$p/$f" "$out/$f"; done
```

The [replay](artifacts/replay.py) checks 4,749 daily records per hill and the five archived controls. The [routing comparison](artifacts/route.py) shares 581 unchanged hourly passes, checks outlet element 892 across all dates and verifies archived sediment, discharge, efficiency and unmatched count. All eight routes use corrected Bieger widths, channel erodibility 10⁻⁶, 19 Pa, 0 °C phase threshold, basal crop coefficient 0.65, quarter bedrock conductivity and 0.04/day recession. The earlier forest row is from the companion study. Only the eight CSV cases were rerun here.
