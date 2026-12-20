# Topanga hillslope mutations with WEPP-Forest 261220

[Seven-page report](topanga-261220.pdf) · [HTML](report.html) · [Runoff](figures/runoff.png) · [Peak flow](figures/peakflow.png) · [Erosion](figures/erosion.png) · [Persistent events](tables/persistent-events.csv)

All 1,368 histories gave byte-identical daily output across 261220 and the three 261219 builds. On dates eligible in both 261210 and 261220, the original peak flag rate rose from 25.64% to 33.26%. Ties increased by 15,893 while same-direction movements fell by 1,019. Larger unexpected peak responses fell from 1,292 to 98 on these same dates.

## Interpreting noise and effect size

Retain the original directional screen, which counts both ties and changes in the same direction as the input. For follow-up use a separate inclusive 5% threshold plus 0.1 mm runoff, 0.1 mm/h peak or 0.2 kg/m delivery. Requiring both limits large percentages on tiny controls and small fractional movements on large controls. Two printed increments reduce rounding sensitivity for sediment. These are analytical choices for this report. There is no measured error envelope or calibrated field significance threshold.

| 261220 response | Eligible | Direction flags | Ties | Review candidates | Daily and three-day checks passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Runoff | 252,838 | 63,203 | 50 | 58 | 21 |
| Peak flow | 236,636 | 80,069 | 19,091 | 147 | 71 |
| Sediment delivery | 184,604 | 128,006 | 126,341 | 58 | 11 |

The last column uses release values before rounding to the event report grid. Apply both tests to the day and the centered three-day window, summing runoff and delivery and taking the maximum peak. Results span 86 distinct trial–date pairs. Of 71 peak responses, 48 involve burned Ksat trials. All 11 delivery responses involve burned Ksat trials on four dates. See pages 2–3 for the sensitivity analysis, event examples and interpretation limits. This study covers hourly hillslope peaks and sediment leaving the hillslope per unit width. It excludes the five-minute direct peak, gross detachment and watershed routing.

## Data guide

- [Counts and transitions](tables/comparisons.csv) report each version's own eligible set and its pairwise intersection with 261220. Prior and current rates use the same trial, year, Julian day and element on that intersection. [Independent recount](tables/transitions.csv) separates ties, inverse and same-direction movements. [Largest differences](tables/largest.csv) use mutation minus control in plot units, with the new response minus the old.
- [Strata](tables/strata.csv) give alternative breakdowns of the same population. [Figure counts](tables/figure-counts.csv) include off-scale pairs. [Precision](tables/precision.csv) holds the sediment cohort fixed while removing tenths rounding.
- [Size thresholds](tables/magnitude.csv) give loose, review and strict alternatives. Cohort `all` uses each version's own eligible pairs. Other cohorts name the comparator paired with 261220. [Flag breakdown](tables/flag-breakdown.csv) partitions the direction flags. [Daily candidates](tables/review-events.csv) and [window checks](tables/windows.csv) join by trial, date and metric.
- `Rust` and `Forest` are the December 14 study at c1cb58f and 23918d27f. `Pre-port` denotes b96bfced2. `260430` uses dac3c950. The August archive supplies water metrics only. The October 261010 archive supplies all three metrics. Fresh runs covered 261210 revision 2, 261219 versions 1.2.1, 1.2.2 and 1.3.0, and 261220 version 1.3.1. The identical 261219 daily series are represented by 261220. Full-precision internal records were extracted for 261220 and 261210.

## Reproduction and checks

Run `bash run.sh` in this directory on the study host. The script creates fresh scratch space, uses the existing WEPPpy Python environment, Chrome, Cargo, GNU Fortran and the local Forest repositories, and refreshes the tables, figures and report. It requires the external files in [inputs.sha256](inputs.sha256) and the frozen plan under `/workdir/hand-to-mouth-fixed-census-20261006-v2`. The pinned Rust archive includes the original replay helpers and recorder patches. [Template](template.toml) is the Hill 106 control translated to TOML, with hill IDs replaced per deck. Snow values were checked against every staged deck.

The completed scratch run is at `/workdir/topanga-261220`. The verified staging digest is `8297c589cb254d7e11fd7751ad2e8d387070716aab52e0a4590fbf1a95b7ff2f`. The recorder matched every daily stream on 261220 and all 9,576 standard files on 261210. The scratch files `current-pairs.parquet` and `legacy-pairs.parquet` use meters for runoff and return, m/s for peaks and kg/m for sediment. Both use the original helper's rust column prefix for single-model selection. All published measurements use the units in their metric names.

The report text describes this frozen run. If inputs or model revisions change, review the narrative and threshold tables before reusing the report template.
