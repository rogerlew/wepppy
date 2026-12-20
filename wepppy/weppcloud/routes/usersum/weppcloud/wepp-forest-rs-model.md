# WEPP-Forest in Rust

[wepp-forest-rs](https://github.com/wepp-in-the-woods/wepp-forest-rs) is an open-source Rust implementation and scientific modernization of [WEPP-Forest](wepp-forest-usersum-2024.md). It builds on USDA WEPP’s hillslope and watershed hydrology and erosion equations, the groundwater and forest extensions developed for WEPP-UI and WEPP-Forest, and WEPP-WQ’s hillslope chemistry.

The Rust model is designed to support **Open Source Science**. Researchers can inspect the equations, run long simulations in parallel and share the exact model version behind a published result.

The Fortran model (`wepp-forest`) includes [legacy source code with redistribution restrictions](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/software-management.md#reconciling-the-project-plan-with-a-public-release). The complete source cannot be freely redistributed, so the Fortran release does not meet the [Open Source Initiative (OSI) definition](https://opensource.org/osd). The Rust model uses the [OSI-approved AGPL-3.0-only license](https://opensource.org/license/agpl-3.0). Researchers can modify and redistribute it under those terms, cite the [archived version](https://doi.org/10.5281/zenodo.25460665) and reproduce a study independently of WEPPcloud.

## Faster simulations and easier maintenance

Parallel execution shortens the wait between calibration trials. Rust can simulate several hillslopes at once and route independent tributaries in parallel. It also writes Parquet tables directly, eliminating a separate conversion step. In a [21-year benchmark with 560 channels](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/wepp_forest_rs_261215_release-notes-r1.0.pdf), **watershed routing was 6.5 times faster**. Rust 1.0.0 took 129 seconds with eight workers, compared with 834 seconds for Fortran WQbeta6. Peak memory use fell from 9.33 to 0.70 GiB.

The rewrite also makes individual equations easier to review and revise. Many Fortran routines shared data through `COMMON` blocks. Rust gives each soil profile, crop and channel its own record and makes clear which routines can change it. A researcher revising the frost equations can trace how the change affects soil water and [test the water balance](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/CONTRIBUTING.md#submit-a-change) against earlier runs.

## How closely does Rust reproduce Fortran?

The team tested the original translation against [1,672 complete Fortran hillslope histories](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/README.md). In **97.1%** of those histories, daily runoff agreed within 0.1 mm on every slope section throughout the simulation.

Some of the largest improvements came from fixes shared by both implementations. The [Fortran development history](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/release-notes/wepp_forest_rs_261215/planning/ledger.csv) documents more than 140 repairs, including corrections to snowmelt and water released during thaw. Across [seven hillslopes and one soil variant](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_daily_water_closure/package.md), the largest absolute daily water balance error fell from 27.94 mm in Fortran 260430 to 0.00026 mm in corrected Fortran and **0.00023 mm in Rust**.

## What changed scientifically?

After testing the translation, the team extended WEPP-Forest to address questions that require finer time resolution or longer histories.

| Model capability | What it lets you study |
| --- | --- |
| [Coupled hourly hydrology and erosion](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_hourly_event/package.md) | Update runoff and solve sediment continuity each hour, including during [storms that cross midnight](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_midnight_review/package.md). |
| [Peak flow estimates](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/user-guide.md#five-minute-hillslope-peaks) | Compare peak hourly runoff with the P6b kinematic-wave estimate of peak five-minute direct runoff on rainfed, single-element hillslopes. [MC4 routing](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261218_hydrograph_routing/package.md) computes channel discharge at ten-minute intervals. |
| [R3 channel sediment storage](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/usersum/channel-parameterization.md) | Track deposition and remobilization across years. [Optional source tracing](wepp-run-results.md#identify-the-model-and-trace-sediment) estimates each hillslope’s annual contribution to outlet sediment yield. |
| [Pollutants](wepp-pollutants.md) | Extend the phosphorus-only calculation to multiple constituents using concentrations assigned to runoff, lateral flow, baseflow and sediment. |
| [WEPP-WQ](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/user-guide.md#water-quality-on-continuous-hillslopes) | Simulate daily hillslope nutrient cycling and crop nutrient limitation. An [experimental microbial nitrogen model](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261212_coupled_n/package.md#opt-in-equations) links residue decay, microbial uptake, turnover and denitrification. |

## Interpreting results from a new version

When comparing Rust and Fortran peaks, check the averaging interval. Fortran estimated an event crest without a fixed interval. In a [high-severity burn simulation at McKenzie Bridge](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/release/wepp_forest_rs_261218_release_notes.md), Rust reported an hourly peak of 50.9 mm/h and a five-minute peak of 102.6 mm/h for the same storm.

For treatment comparisons, the sensitivity of a peak to small input changes also matters. The [Topanga study](https://github.com/rogerlew/wepppy/blob/e92b915daeee74d04c154b3dc0e3bc155b755e11/docs/work-packages/20261220_topanga_mutations/package.md) examined how consistently peak runoff and sediment delivery declined as soil hydraulic conductivity or ground cover increased. On matched dates, large responses in the opposite direction occurred **92% less often for hourly peaks** and **98% less often for hillslope sediment delivery** in Rust 261220 than in Fortran 261210.

At the watershed scale, similar streamflow scores can mask changes in sediment yield. At [Cedar Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_cedar_calibration/frost/README.md), enabling frost at fixed calibrated settings barely changed Kling–Gupta efficiency (KGE), from 0.81263 to 0.81299, while simulated sediment export rose 2.45%.

A higher score can also mask seasonal bias. At [Blackwood Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_blackwood_cedar_110/package.md), recalibrating the rain–snow threshold and precipitation after introducing midnight carryover raised daily KGE from 0.612 to **0.846** for 1986–1992. Winter volume still ran 80% high. Because different parameter sets can yield similar hydrographs (equifinality), [recheck the calibration](weppcloud-calibration-guidance.md) against seasonal observations.

## Using the model in WEPPcloud

Save your original run for comparison. Under **WEPP Advanced Options → WEPP Exec**, select `wepp_forest_rs_261222`. Under **WEPP UI**, select **Run hourly seepage** for hourly simulations. Choose **Run WEPP** to regenerate hillslopes and watershed together. In [Run Results](wepp-run-results.md#identify-the-model-and-trace-sediment), use **Recorded model** to cite the version you ran.

As of December 20, 2026, WEPPcloud supports version 1.3.3 with continuous, non-breakpoint climates and a 600-second channel step. Single storms, Roads, SWAT recall and gridded soil-loss maps remain unavailable. [Large development runs](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/release/wepp_forest_rs_261221_release_notes.md#what-to-expect-from-routing-time-and-memory) have passed, with routine production testing still ahead. [Stricter numerical checks](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261217_defects_100/package.md) can stop simulations that older versions completed.
