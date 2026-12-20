# WEPP-Forest in Rust

Which burned hillslopes supplied the most sediment to the outlet this year? How much sediment remains in the channel beds? **WEPP-Forest in Rust can follow sediment from individual hillslopes through years of channel storage to the watershed outlet.**

[wepp-forest-rs](https://github.com/wepp-in-the-woods/wepp-forest-rs) is an open-source (AGPL-3.0-only) Rust implementation of [WEPP-Forest](wepp-forest-usersum-2024.md). It builds on USDA WEPP’s hydrology and erosion equations, groundwater and forest extensions from WEPP-UI and WEPP-Forest, and WEPP-WQ hillslope chemistry.

Before revising the hourly calculations, the developers [compared Rust and Fortran over 1,672 hillslope histories](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/README.md). In 97.1% of histories, daily runoff agreed within 0.1 mm on every slope section throughout the simulation. The [Fortran development history](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/planning/ledger.csv) documents more than 140 repairs.

## Follow a storm across midnight

**Hourly hydrology and erosion work together.** As runoff and shear stress change, WEPP solves [sediment continuity](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_hourly_event/package.md) for each hour. It uses fourth-order Runge–Kutta integration for detachment and an analytical solution for deposition. [Unfinished storms continue into the next day](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_midnight_review/package.md), carrying water and sediment across midnight.

**Daily water balance improved sharply.** Across [seven hillslopes and one soil variant](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_daily_water_closure/package.md), the largest absolute daily imbalance fell from 27.94 mm in Fortran 260430 to 0.00026 mm in corrected Fortran and **0.00023 mm in Rust**. All three estimates include canopy storage.

**Snow and frost affect when water reaches the stream.** At [Cedar Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_cedar_calibration/frost/README.md), turning on frost at the same calibrated settings slightly improved the fit to observed daily discharge. Kling–Gupta efficiency (KGE) rose from 0.81263 to 0.81299. Simulated sediment export rose 2.45%.

At [Blackwood Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_blackwood_cedar_110/package.md), recalibrating the rain–snow threshold and precipitation after adding midnight carryover raised daily discharge KGE from 0.612 to **0.846** for 1986–1992. Winter volume still ran 80% high.

## Compare peak flows at the right scale

Fortran estimated an event crest without a fixed averaging interval. Rust gives you three ways to examine the storm.

| Question | Measure |
| --- | --- |
| What was the peak hourly runoff rate? | The highest hourly mean rate includes water returning from the soil. |
| How intense was the short burst? | The [P6b kinematic-wave solver](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/user-guide.md#five-minute-hillslope-peaks) estimates the highest rolling five-minute mean of direct surface runoff on rainfed, single-element hillslopes in hourly mode. |
| When did the flood reach the outlet? | [Muskingum–Cunge routing (MC4)](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261218_hydrograph_routing/package.md) moves water through the channel network at ten-minute intervals using estimated within-hour runoff timing. |

In a [high-severity burn simulation at McKenzie Bridge](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/release/wepp_forest_rs_261218_release_notes.md), the peak hour averaged **50.9 mm/h**. The most intense five minutes averaged **102.6 mm/h**.

## Separate erosion from sediment delivery

**Small changes in soil or cover produced fewer large reversals.** The [Topanga study](https://github.com/rogerlew/wepppy/blob/e92b915daeee74d04c154b3dc0e3bc155b755e11/docs/work-packages/20261220_topanga_mutations/package.md) tested the expectation that greater hydraulic conductivity or ground cover reduces runoff and erosion. From Fortran 261210 to Rust 261220, large changes in the opposite direction fell by **92% for hourly peaks** and **98% for hillslope sediment delivery** on matched dates.

**Channel beds store sediment between storms.** In hourly runs, [R3](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/usersum/channel-parameterization.md) tracks settling and remobilization for five particle classes. Rising flows can lift old deposits, reducing how much fresh bed material they erode. Simulate the years leading up to a flood so deposits have time to accumulate.

[Optional hillslope tracing](wepp-run-results.md#identify-the-model-and-trace-sediment) credits each source in the year its sediment reaches the outlet. Delivery can exceed that year’s hillslope export when a flood flushes older deposits.

## Track nutrients and pollutants

- **[Pollutants](wepp-pollutants.md)** routes multiple constituents to the outlet using concentrations you supply for runoff, lateral flow, baseflow and sediment. It replaces the phosphorus-only workflow in `phosphorus.txt`.
- **[WEPP-WQ](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/user-guide.md#water-quality-on-continuous-hillslopes)** simulates daily hillslope chemistry and crop nutrient limitation. Its [experimental microbial nitrogen model](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261212_coupled_n/package.md#opt-in-equations) links residue decay, ammonium and nitrate uptake, microbial turnover and denitrification.

These calculations are independent. Adding their loads can double-count nutrients.

## Run longer histories faster

Rust writes Parquet directly and runs independent hillslopes and tributaries in parallel. In a [21-year benchmark with 560 channels](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf), routing took **129 seconds** in Rust 1.0.0 with eight workers and **834 seconds** in Fortran WQbeta6.

## Try it in WEPPcloud

Save a copy of your original run. In **WEPP Advanced Options → WEPP Exec**, select `wepp_forest_rs_261222`. Under **WEPP UI**, select **Run hourly seepage**. Choose **Run WEPP** to regenerate hillslopes and watershed together. Find the model citation under **Recorded model** in [Run Results](wepp-run-results.md#identify-the-model-and-trace-sediment).

- **[Recheck calibration](weppcloud-calibration-guidance.md).** Different parameter combinations can fit the same hydrograph (equifinality). Check flood timing, seasonal volumes and sediment loads separately.
- **Check compatibility.** In WEPPcloud, [version 1.3.3](https://doi.org/10.5281/zenodo.25460665) requires continuous, non-breakpoint climate and a 600-second channel step. Single storms, Roads, SWAT recall and gridded soil-loss maps remain unavailable.
- **Start with a representative run.** As of December 20, 2026, [large development runs](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/release/wepp_forest_rs_261221_release_notes.md#what-to-expect-from-routing-time-and-memory) have passed, with routine production testing still ahead. [Stricter water and sediment checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261217_defects_100/package.md) can stop a simulation that older versions completed.
