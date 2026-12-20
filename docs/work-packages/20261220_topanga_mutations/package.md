# Topanga hillslope mutations with WEPP-Forest 261220

[Nine-page report](topanga-261220.pdf) · [HTML](report.html) · [Runoff](figures/runoff.png) · [Peak flow](figures/peakflow.png) · [Erosion](figures/erosion.png) · [Erosion effect sizes](figures/erosion-effects.png) · [Magnitude comparison](figures/magnitude-weighted.png) · [Persistent events](tables/persistent-events.csv)

All 1,368 histories gave byte-identical daily output across 261220 and the three 261219 builds. On dates eligible in both 261210 and 261220, the original peak flag rate rose from 25.64% to 33.26%. Ties increased by 15,893 while same-direction movements fell by 1,019. Larger unexpected peak responses fell from 1,292 to 98 on these same dates.

## Unrounded pairs and baseline

Use positive sediment delivery in both the control and mutation at native model precision. The earlier 0.1 kg/m screen excluded 10,762 positive pairs and counted 126,341 printed ties. Removing rounding before selection and classification recovers low deliveries and separates an unchanged printed value from an unchanged model response. The original screen remains in the precision audit for comparison. In 261220 there were 132 additional trial dates with positive delivery only in the control and 170 only in the mutation. They are excluded from the ratios.

Pages 4–6 use **261210** as the baseline for runoff, peak flow and erosion. The plots compare each 261220 mutation with its 261220 control. The tables show counts for 261220 and compare rates on the same eligible trial dates across releases. On 132,342 shared erosion pairs, incongruence fell from 35.28% to 5.69%. The number of flagged responses meeting both size thresholds fell from 790 to 17.

## Interpreting noise and effect size

Retain the original directional screen, which counts both ties and changes in the same direction as the input. For follow-up use a separate inclusive 5% threshold plus 0.1 mm runoff, 0.1 mm/h peak or 0.2 kg/m delivery. Requiring both limits large percentages on tiny controls and small fractional movements on large controls. The same cutoffs are retained across precision revisions to isolate changes in eligibility and direction. These are analytical choices for this report. There is no measured error envelope or calibrated field significance threshold.

| 261220 response | Eligible | Direction flags | Ties | Review candidates | Daily and three-day checks passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Runoff | 252,838 | 63,203 | 50 | 58 | 21 |
| Peak flow | 236,636 | 80,069 | 19,091 | 147 | 71 |
| Sediment delivery | 195,366 | 10,052 | 0 | 31 | 11 |

The last column uses daily release values. Apply both tests to the day and the centered three-day window, summing runoff and delivery and taking the maximum peak. Results span 86 distinct trial–date pairs. Of 71 peak responses, 48 involve burned Ksat trials. All 11 delivery responses involve burned Ksat trials on four dates. See pages 2–3 for the sensitivity analysis, event examples and interpretation limits. This study covers hourly hillslope peaks and sediment leaving the hillslope per unit width. It excludes the five-minute direct peak, gross detachment and watershed routing.

## Magnitude-weighted incongruence

Pages 4–6 compare flag rates and weighted shares by input and burn condition. Page 8 compares the amounts for the same eligible pairs. Weight each pair by the absolute difference between its mutation and control. Divide the sum in the unexpected direction by the sum in both directions. This gives ties zero weight, prevents opposing changes from cancelling and keeps small controls from dominating through ratios. The mean unexpected change divides the numerator by the full shared pair count. It retains the response units when the denominator of the weighted share changes.

| Shared response | Pairs | Weighted share 261210 → 261220 | Mean unexpected change per pair 261210 → 261220 |
| --- | ---: | ---: | ---: |
| Runoff | 216,762 | 25.50% → 12.29% | 0.007790 → 0.002075 mm |
| Peak flow | 195,180 | 23.93% → 28.63% | 0.039015 → 0.005317 mm/h |
| Unrounded sediment delivery | 132,342 | 20.99% → 1.53% | 0.022748 → 0.001269 kg/m |

Total peak movement fell 88.6%, faster than the 86.4% decline in unexpected movement. Of the unexpected peak movement in 261220, 56.77% came from 3,501 pairs reaching 0.1 mm/h but falling below 5%. The 98 pairs reaching both thresholds contributed 2.09%. Changes below both thresholds contributed 40.94% for peak, 84.07% for runoff and 75.28% for delivery. Small changes matter in aggregate even when individual cases have low priority for review. Repeated storms and controls preclude treating these sums as watershed totals or independent observations.

[Weighted results](tables/weighted.csv) use cohort `261210` for the comparison above and `all` for each release’s own eligible pairs. Other named cohorts compare each previous executable with 261220. Select group `all` for totals. Families and scenario groups are overlapping breakdowns. The four threshold contributions partition unexpected change. The ten largest pairs can overlap any threshold group. [Largest unexpected changes](tables/largest-incongruent.csv) rank those pairs by absolute change, with signed mutation minus control in `delta` and their individual shares of the unexpected total in `contribution_pct`.

## Data guide

- [Counts and transitions](tables/comparisons.csv) report each version's own eligible set and its pairwise intersection with 261220. Prior and current rates use the same trial, year, Julian day and element on that intersection. [Independent recount](tables/transitions.csv) separates ties, inverse and same-direction movements. [Largest differences](tables/largest.csv) use mutation minus control in plot units, with the new response minus the old.
- [Strata](tables/strata.csv) give alternative breakdowns of the same population. [Figure counts](tables/figure-counts.csv) include off-scale pairs. [Precision](tables/precision.csv) separates the old printed cohort, the same cohort at full precision, the additional positive pairs and the full unrounded population. All 194 fivefold changes were among the additional pairs. The 17 in the unexpected direction changed by less than 0.043 kg/m each.
- [Size thresholds](tables/magnitude.csv) give loose, review and strict alternatives. Cohort `all` uses each version's own eligible pairs. Other cohorts name the comparator paired with 261220. [Flag breakdown](tables/flag-breakdown.csv) partitions the direction flags. [Daily candidates](tables/review-events.csv) and [window checks](tables/windows.csv) join by trial, date and metric.
- `Rust` and `Forest` are the December 14 study at c1cb58f and 23918d27f. `Pre-port` denotes b96bfced2. `260430` uses dac3c950. The August archive supplies water metrics only. The October 261010 archive supplies runoff and peaks plus a cross-check for the new sediment recorder. Fresh runs covered 261210 revision 2, 261219 versions 1.2.1, 1.2.2 and 1.3.0, and 261220 version 1.3.1. The identical 261219 daily series are represented by 261220. Rust sediment comes from full-precision recorder values. Fortran replays capture the value of `avsole` passed to SEDOUT for each event before decimal formatting.

## Reproduction and checks

Run `bash run.sh` in this directory on the study host. The script creates fresh scratch space, uses the existing WEPPpy Python environment, Chrome, Cargo, GNU Fortran and the local Forest repositories, and refreshes the tables, figures and report. It requires the external files in [inputs.sha256](inputs.sha256) and the frozen plan under `/workdir/hand-to-mouth-fixed-census-20261006-v2`. The Fortran comparison also needs the corresponding archived standard reports at the paths in [native_sediment.py](native_sediment.py). The pinned Rust archive includes the original replay helpers and recorder patches. [Template](template.toml) is the Hill 106 control translated to TOML, with hill IDs replaced per deck. Snow values were checked against every staged deck.

The completed scratch run is at `/workdir/topanga-261220`. The verified staging digest is `8297c589cb254d7e11fd7751ad2e8d387070716aab52e0a4590fbf1a95b7ff2f`. The recorder matched every daily stream on 261220 and all 9,576 standard files on 261210. The five additional Fortran sediment replays checked all seven standard files across 6,840 histories. Each unrounded series reproduces the historical event file when formatted to tenths.

Use `erosion-pairs.parquet` or `erosion-pairs.csv.gz` in the study archive for the 195,366 unrounded positive pairs. The columns `control_kg_m` and `mutated_kg_m` are native values. The flag `added_by_full_precision` indicates pairs lost at tenths precision. Both export formats reproduce the unrounded recorder values exactly. For a direct comparison, `erosion-261210-vs-261220.csv.gz` and its Parquet counterpart contain both values and labels for each of the 132,342 shared pairs. The scratch inputs `current-pairs.parquet` and `legacy-pairs.parquet` retain the original audit fields. [Delivery selection](delivery.py) reads Rust raw values or joins the Fortran delivery records on trial, year, Julian day and element before selection. The audit fields are used only for precision checks.

The report text describes this frozen run. If inputs or model revisions change, review the narrative and threshold tables before reusing the report template.
