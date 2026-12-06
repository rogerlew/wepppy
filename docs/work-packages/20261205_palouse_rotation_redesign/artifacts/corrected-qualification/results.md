# Corrected Palouse treatment qualification on beta 5 revision 2

The archived results below describe artifact revision 2. The same 45 production runs completed on revision 3 after the native phosphorus repair. [Revision 3 qualification and remaining regional nitrogen limits](beta5-revision3/results.md)

The eight Pullman cases completed the production queue from preparation through watershed execution. The dated fertilizer applications, harvested crops and N-only pair identities verified for all eight. Seven cases passed the full native N and P mass budget. The Reduced N alternate-year fallow case (236) passed its N budget and daily P checks. Its 30-year P residual was **0.836324 kg/ha**, above the released checker's 0.306087 kg/ha period tolerance. This failure restricted interpretation of cumulative phosphorus for 236 on revision 2. The repeatable verifier writes the case-level evidence and exits with failure for this condition. [Per-case checks and hashes](frequency-results.json) · [Dated applications, fixation and harvested N/P](frequency-annual.csv)

| Fallow years per ten | Reference / Reduced key | Harvests in 30 years under each program | Applied N, kg/ha in 30 years (Reference / Reduced) |
| --- | --- | ---: | ---: |
| 0 | 222 / 221 | 30 | 1513.15 / 756.57 |
| 2 | 231 / 232 | 24 | 1203.79 / 601.90 |
| 3 | 233 / 234 | 21 | 1462.71 / 731.36 |
| 5 | 235 / 236 | 15 | 1092.83 / 546.41 |

The targeted hillslope had the same 30-year climate, slope and soil at every frequency. For each pair the prepared physical inputs matched, and Reduced N halved every cereal N application at the same date, product and placement. An instrumented native replay independently matched the queued run's daily chemistry, water and element outputs byte for byte. Both two-fallow cases harvested the modeled lentil phase on day 237 in years 3, 8, 13, 18, 23 and 28. Each occurrence fixed N during the growing season and exported N and P at harvest. The successor barley received the recrop program in the revised catalog.

Across both two-fallow cases the first physical output sample after lentil harvest recorded 96.64–98.93% interrill cover, the January 1 sample 90.51–95.47%, and the final sample before barley sowing 86.18–92.66%. Dead biomass in those pre-sowing samples was 0.285–0.374 kg/m². The WEPP-WQ surface residue pool fell to 5.86–7.96 kg/ha the day before barley planting. These are different model quantities. The observations retain their sampling dates and units. [Residue, cover and continuity observations](frequency-state.csv)

During fallow years, all six cereal/fallow cases had zero daily plant transpiration and zero profile N uptake from day 116 through day 273, before autumn wheat sowing. Recorded element samples in that interval had zero live biomass and canopy cover. Before and through the modeled day-115 spring burndown, individual fallow years recorded 0.20–3.59 mm transpiration and 1.71–8.10 kg N/ha profile uptake. This early vegetation is a feature of the modeled calendar. The evidence supports managed fallow, including the early vegetation and subsequent weed-free summer interval. [Seasonal fluxes by treatment and year](frequency-annual.csv)

## Regional tillage and row geometry

The corrected regional grid included 36 production runs and an independently queued repeat. The prepared native decks used the documented wheat and barley drill widths and stand densities in every case. Across all 12 station/soil pairs, both 27-year mean delivered runoff and sediment increased from no-till to mulch till to conventional till. Individual years included 11 runoff and 26 sediment reversals among 324 triplets. For each original/corrected comparison, the climate, slope, soil horizons, applied conductivity, area and fertilizer schedule matched. Maximum absolute changes in the case means were 0.0723 mm/year runoff, 0.000897 t/ha/year delivered sediment, 0.0041 kg/ha daily surface residue, and 0.00159 percentage points interrill cover (values rounded up). The corrected stand reduced the agronomic mismatch while retaining the long-term ordering on these fixtures. [Regional report](regional/report.md) · [Paired changes across all 36 cases](regional/geometry-changes.csv) · [Independent repeat](regional/witness.json)

## Reproduction and archive

The local Forest evidence store at `/workdir/palouse-tillage-qualification/` holds the following SHA-256-named compressed archives. The corrected native project archive retains the production artifacts of all 45 cases, including the eight frequency runs and repeated regional case. Native budget ledgers were produced by isolated replays of those inputs using the packaged beta 5 executable. Both corrected archives passed Zstandard integrity checks.

| Contents | SHA-256 basename (append `.tar.zst`) |
| --- | --- |
| Corrected sharded projects (`runs/pr`, `runs/pf/pf-corrected-*`) and native checker | `bdf315623843216c33f159909e10c64a00aa9414899c8229061ec10b838e23a8` |
| All eight untouched native N/P ledgers and native checker | `53f24a8847edaef2e1f4eb344309dd1cb2e2e4edc570645c7ea1551554bec44b` |
| Original baseline projects, fixture, soil cache and paired kernel | `31456edff71bf9af5680a5ad96454d0923e0dff7ae5a6889651624fa627932e7` |

The production binary was `wepp_261204_wqbeta5` artifact revision 2. Its hillslope executable SHA-256 was `6aa8711fe2fc2f68b822e3327e5d5d4c527221d6824e1b4b1ac8fc7c9183f5e3`. The study used the private worker and paired native extension described in the baseline qualification. The corrected catalog inputs are recorded in Git commit `1b6023d33`. Each run's submission receipt also records the source deck SHA-256 prefix. No field calibration is implied by these comparisons. [Reproduction instructions](reproduce.md) · [Baseline software and archive identities](../../../20261205_palouse_tillage_validation/artifacts/qualification/regional-20261206/qualification.json)
