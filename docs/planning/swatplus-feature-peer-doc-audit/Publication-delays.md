# SWAT+ feature implementation and journal publication delays

**Evidence cutoff 22 December 2026** · [Feature-level data](data/publication-delays.csv) · [Release and literature audit](Release-history.md) · [Audit index](README.md)

Of the **115 scientific feature families** first recorded after the oldest SWAT+ archive, 24 had their first identified substantive journal description after the feature appeared in the record. For those 24 families, the **median delay was 2.94 years**. Eight descriptions preceded the recorded milestone, and the search found no substantive description for the other 83 families. The median applies only to the 24 observed delays.

A separate comparison gives every feature at least five years of observation. Of the 46 eligible families that lacked a prior description, **5 (10.9%) gained one within five years**. Another nine gained one later.

## What the dates measure

The [inventory](data/features.csv) covers the upstream SWAT+ simulation engine. This analysis includes the 173 families classified as science or model behavior and excludes 35 input, control and reporting families. The [oldest archived revision](https://bitbucket.org/blacklandgrasslandmodels/modular_swatplus/commits/8c69a8a6ac97ae7bc588cd5123d70ff48895e7bc), revision 10, already contained 58 of the 173 on 21 March 2016. Their earlier development history is unknown. The other 115 form the post-baseline group.

The start date is the [first recorded revision milestone](data/releases.csv) assigned to each family. It can mark an archived source change, a prototype, a data definition or a published release. Private development and research branches can predate that milestone.

The end date is the earliest journal publication found that explains a mechanism, equation, operational rule or reproducible setup for at least part of the family. A mention, use without a verified explanation, proposal or related method falls below that threshold. The [evidence table](data/evidence.csv) records the basis for each judgment.

**Delay in days = publication date − recorded milestone date.** A negative value means the journal description came first. Journal publication serves as a proxy for peer review. The elapsed time includes any intervening development, application, writing and publication. These records cannot isolate time spent in editorial review or establish that reviewers tested the software.

## Publication outcomes

| Earliest substantive description or best available evidence | Post-baseline | Revision 10 baseline | All scientific families |
| --- | ---: | ---: | ---: |
| Description before the milestone | 8 | 0 | 8 |
| Description after the milestone | 24 | 28 | 52 |
| Named only | 3 | 12 | 15 |
| Used or evaluated, depth of explanation unresolved | 9 | 3 | 12 |
| Related work only | 48 | 4 | 52 |
| No matching article located | 23 | 11 | 34 |
| **Total** | **115** | **58** | **173** |

The 60 families with descriptions draw their first descriptions from 22 distinct papers. Fourteen papers account for the 24 positive post-baseline delays. A paper can explain several features, so these counts describe the experience of feature families. They cannot be treated as independent observations of journal turnaround.

## Distribution of first descriptions

Each family appears in one row. The intervals include their lower bound and exclude their upper bound. For example, the 1–2 year row covers at least one year and less than two.

| Time relative to first record | Post-baseline | Revision 10 baseline | All scientific families |
| --- | ---: | ---: | ---: |
| Before the record | 8 | 0 | 8 |
| 0–6 months | 2 | 0 | 2 |
| 6–12 months | 2 | 11 | 13 |
| 1–2 years | 6 | 1 | 7 |
| 2–3 years | 2 | 2 | 4 |
| 3–4 years | 2 | 0 | 2 |
| 4–5 years | 1 | 1 | 2 |
| 5–6 years | 3 | 0 | 3 |
| 6–7 years | 3 | 1 | 4 |
| 7–8 years | 2 | 3 | 5 |
| 8–9 years | 0 | 1 | 1 |
| 9–10 years | 0 | 1 | 1 |
| 10 years or more | 1 | 7 | 8 |
| No substantive description located | 83 | 30 | 113 |
| **Total** | **115** | **58** | **173** |

The 11 baseline families in the 6–12 month interval all draw on the [Bieger et al. architecture paper](https://doi.org/10.1111/1752-1688.12482), published 252 days after the first archive. Pooling them with later additions would give one paper considerable weight in the first year.

### How long did the 24 observed post-baseline delays last?

| Statistic | Elapsed time |
| --- | ---: |
| Minimum | 41 days |
| 10th percentile | 0.77 years |
| 25th percentile | 1.65 years |
| Median | 2.94 years |
| Mean | 3.63–3.64 years |
| 75th percentile | 5.35–5.41 years |
| 90th percentile | 6.95 years |
| Maximum | 10.29 years |

Four of 24 first descriptions appeared within a year, 10 within two years and 12 within three. Nine took at least five years. Shorter delays are easier to observe among recent additions because the search ends in 2026. The ranges reflect the precision of the publication dates.

## Age of families without an identified description

For these families the observation ends at the audit cutoff. The table shows how long each family had been in the record by then. These ages are separate from publication delays. An earlier article may have escaped the search.

| Age on 22 December 2026 | Post-baseline | Revision 10 baseline | All scientific families |
| --- | ---: | ---: | ---: |
| Under 1 year | 18 | 0 | 18 |
| 1–2 years | 4 | 0 | 4 |
| 2–3 years | 17 | 0 | 17 |
| 3–4 years | 7 | 0 | 7 |
| 4–5 years | 5 | 0 | 5 |
| 5–6 years | 5 | 0 | 5 |
| 6–7 years | 6 | 0 | 6 |
| 7–8 years | 6 | 0 | 6 |
| 8–9 years | 8 | 0 | 8 |
| 9–10 years | 2 | 0 | 2 |
| 10 years or more | 5 | 30 | 35 |
| **Total** | **83** | **30** | **113** |

Median time since first record was 3.77 years for the 83 post-baseline families and 6.05 years for all 113 families without an identified description.

## Coverage with equal time to publish

Each row includes only post-baseline families old enough to reach that anniversary by the cutoff. The fourth column includes descriptions already available at the milestone. The last column asks how often families still awaiting a description at the milestone gained one by the anniversary. The eligible group changes in every row, so the percentages can decrease as the window lengthens.

| Years observed | Eligible families | Described before milestone | Described by anniversary, including prior papers | First described within window, excluding prior papers |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 94 | 7 | 9/94 (9.6%) | 2/87 (2.3%) |
| 2 | 90 | 7 | 15/90 (16.7%) | 8/83 (9.6%) |
| 3 | 70 | 7 | 14/70 (20.0%) | 7/63 (11.1%) |
| 4 | 61 | 7 | 14/61 (23.0%) | 7/54 (13.0%) |
| **5** | **52** | **6** | **11/52 (21.2%)** | **5/46 (10.9%)** |
| 6 | 45 | 6 | 12/45 (26.7%) | 6/39 (15.4%) |
| 7 | 33 | 3 | 9/33 (27.3%) | 6/30 (20.0%) |
| 8 | 26 | 3 | 10/26 (38.5%) | 7/23 (30.4%) |
| 9 | 15 | 3 | 7/15 (46.7%) | 4/12 (33.3%) |
| 10 | 9 | 0 | 3/9 (33.3%) | 3/9 (33.3%) |

Of the 52 eligible families recorded by 22 December 2021, six already had a description at their first milestone. Five received their first description within five years of that milestone (F060, F099, F116, F118 and F119). Nine more received one after their fifth anniversary. The search found none for the remaining 32 by the cutoff. The [feature-level table](data/publication-delays.csv) assigns each family to one of these groups or identifies why it was excluded.

## All 32 post-baseline families with descriptions

The rows run from the earliest paper relative to its milestone to the longest observed wait. The eight negative entries come from just three papers. For example, [Bailey et al.](https://www.mdpi.com/2306-5338/7/4/75) described a research version of the groundwater module before it appeared in the archived distribution.

| ID | Feature family | Recorded | First description | Published | Days |
| --- | --- | --- | --- | --- | ---: |
| F135 | Groundwater pumping for irrigation and external uses | 2022-04-13 | [P10 Bailey 2020](https://doi.org/10.3390/hydrology7040075) | 2020-10-09 | −551 |
| F194 | Configurable stream heat exchange and riparian shade | 2026-06-18 | [P43 Peters 2025](https://doi.org/10.1002/hyp.70059) | 2025-04 | −443 to −414 |
| F073 | Routing units and landscape unit aggregation | 2017-04-18 | [P02 Bieger 2016](https://doi.org/10.1111/1752-1688.12482) | 2016-11-28 | −141 |
| F074 | Rule-based planting and harvest | 2017-04-18 | [P02 Bieger 2016](https://doi.org/10.1111/1752-1688.12482) | 2016-11-28 | −141 |
| F076 | Rule-driven tillage, grazing and burning | 2017-04-18 | [P02 Bieger 2016](https://doi.org/10.1111/1752-1688.12482) | 2016-11-28 | −141 |
| F114 | Gridded groundwater storage, head and lateral flow | 2020-12-03 | [P10 Bailey 2020](https://doi.org/10.3390/hydrology7040075) | 2020-10-09 | −55 |
| F115 | Stream–aquifer exchange | 2020-12-03 | [P10 Bailey 2020](https://doi.org/10.3390/hydrology7040075) | 2020-10-09 | −55 |
| F117 | Groundwater ET and saturation excess | 2020-12-03 | [P10 Bailey 2020](https://doi.org/10.3390/hydrology7040075) | 2020-10-09 | −55 |
| F195 | Natural lake outflow by the Döll scheme | 2026-06-18 | [P55 Teran 2026](https://doi.org/10.5194/gmd-19-6879-2026) | 2026-07-29 | 41 |
| F196 | Hanasaki regulation for irrigation and other reservoirs | 2026-06-18 | [P55 Teran 2026](https://doi.org/10.5194/gmd-19-6879-2026) | 2026-07-29 | 41 |
| F060 | Water-rights object definition | 2016-03-22 | [P02 Bieger 2016](https://doi.org/10.1111/1752-1688.12482) | 2016-11-28 | 251 |
| F170 | Diversion by prescribed discharge | 2024-02-15 | [P39 Sánchez-Gómez 2025](https://doi.org/10.1007/s11269-024-04071-9) | 2025-01-27 | 347 |
| F119 | Pesticide daughter-product formation | 2020-12-03 | [P16 Rathjens 2022](https://doi.org/10.3390/w14091332) | 2022-04-20 | 503 |
| F134 | Water-table transfer to soil profiles | 2022-04-13 | [P26 Yimer 2023](https://doi.org/10.3390/w15183249) | 2023-09-12 | 517 |
| F137 | Reservoir and lake seepage exchange with groundwater | 2022-04-13 | [P28 Abbas 2024](https://doi.org/10.5194/hess-28-21-2024) | 2024-01-02 | 629 |
| F166 | Plant uptake of pesticides | 2024-02-15 | [P48 Rathjens 2025](https://doi.org/10.5194/hess-29-6703-2025) | 2025-11-25 | 649 |
| F174 | Simultaneous pesticide-specific uptake parameters | 2024-02-15 | [P48 Rathjens 2025](https://doi.org/10.5194/hess-29-6703-2025) | 2025-11-25 | 649 |
| F147 | Inter-object water transfers | 2023-03-17 | [P39 Sánchez-Gómez 2025](https://doi.org/10.1007/s11269-024-04071-9) | 2025-01-27 | 682 |
| F144 | Paddy impoundment, irrigation and evaporation | 2023-03-17 | [P46 Jeong 2025](https://doi.org/10.1016/j.jhydrol.2025.133288) | 2025-10 | 929 to 959 |
| F140 | Transfer of flow above a specified minimum | 2022-04-13 | [P39 Sánchez-Gómez 2025](https://doi.org/10.1007/s11269-024-04071-9) | 2025-01-27 | 1020 |
| F116 | Groundwater discharge through tile drains | 2020-12-03 | [P28 Abbas 2024](https://doi.org/10.5194/hess-28-21-2024) | 2024-01-02 | 1125 |
| F099 | Conditional pesticide applications | 2018-12-18 | [P16 Rathjens 2022](https://doi.org/10.3390/w14091332) | 2022-04-20 | 1219 |
| F118 | Source, demand and allocation objects | 2020-12-03 | [P39 Sánchez-Gómez 2025](https://doi.org/10.1007/s11269-024-04071-9) | 2025-01-27 | 1516 |
| F128 | Elevation correction of precipitation | 2021-09-10 | [P61 Tabacaru 2026](https://doi.org/10.3390/w18192391) | 2026-09-25 | 1841 |
| F129 | Temperature lapse-rate adjustment | 2021-09-10 | [P61 Tabacaru 2026](https://doi.org/10.3390/w18192391) | 2026-09-25 | 1841 |
| F092 | Moisture-triggered phenology and leaf drop | 2018-06-25 | [P24 Abitew 2023](https://doi.org/10.1016/j.hydroa.2023.100156) | 2023-08 | 1863 to 1893 |
| F098 | Flow-condition tables and minimum-flow rules | 2018-12-18 | [P39 Sánchez-Gómez 2025](https://doi.org/10.1007/s11269-024-04071-9) | 2025-01-27 | 2232 |
| F106 | Separate tuber and biomass harvest calculations | 2019-05-07 | [P47 Piniewski 2025](https://doi.org/10.1016/j.envsoft.2025.106794) | 2025-11-19 | 2388 |
| F069 | Native soft calibration for plants | 2016-09-01 | [P22 Čerkasova 2023](https://doi.org/10.1016/j.agsy.2023.103695) | 2023-06-15 | 2478 |
| F064 | Regional soft water-balance calibration | 2016-06-08 | [P22 Čerkasova 2023](https://doi.org/10.1016/j.agsy.2023.103695) | 2023-06-15 | 2563 |
| F078 | Explicit wetland hydraulics and storage | 2017-06-12 | [P38 Barresi Armoa 2024](https://doi.org/10.3389/frwa.2024.1451648) | 2024-11-29 | 2727 |
| F066 | Land-use changes during a run | 2016-06-08 | [P60 Alcamo 2026](https://doi.org/10.1111/1752-1688.70155) | 2026-09-23 | 3759 |

## How the choice of evidence affects the result

**Source dates.** The main tables use the milestones in the release audit so that every row can be reconstructed with the same rule. Five features illustrate how moving from a revision date to a specific commit date affects the result.

| Families | Change in the source | Audit milestone | Alternate commit | Days to first description using milestone | Days using commit |
| --- | --- | --- | --- | ---: | ---: |
| F166, F174 | [Plant uptake of pesticides](https://bitbucket.org/blacklandgrasslandmodels/modular_swatplus/commits/67d7b99de2c91899fd618a2238a5eae9613d539f) | 2024-02-15 | 2024-02-26 | 649 | 638 |
| F194 | [Configurable shade in stream temperature](https://github.com/swat-model/swatplus/commit/b9df6cf58a33e422051c4bad6da2a93101cb9f37) | 2026-06-18 | 2026-04-01 | −443 to −414 | −365 to −336 |
| F195, F196 | [Natural lake and reservoir release routines](https://github.com/swat-model/swatplus/commit/d3c291b1948b6645988f5844c589c2594a9beaff) | 2026-06-18 | 2026-01-31 | 41 | 179 |

For the two reservoir features, the journal [received the paper by Teran et al.](https://gmd.copernicus.org/articles/19/6879/2026/) on 13 February 2026, before the June release, and published it on 29 July. The apparent 41-day delay measures only the last part of that sequence. Substituting the commit dates for these five features leaves the 24 positive delays in the same bins and their median at 2.94 years.

For F194, the tables preserve the month recorded in the audit. The [publisher’s record for Peters et al.](https://onlinelibrary.wiley.com/doi/10.1002/hyp.70059) gives 1 April 2025, placing the paper 443 days before the release and 365 days before the alternate commit.

**Article depth.** Counting any direct mention or use raises post-baseline coverage from 32 to 44 families. For example, [Arnold et al.](https://doi.org/10.3390/w10060713) listed land-use change in 2018. The first explanation found for changing land use during a run came from [Alcamo et al.](https://doi.org/10.1111/1752-1688.70155) in 2026. Both refer to F066, whose [first archived action](https://bitbucket.org/blacklandgrasslandmodels/modular_swatplus/commits/a608376d00b8172fac78512ef146b1fdb25f6ec7) dates to 2016. The later paper addresses a more developed form of the feature.

A stricter reading of the available material also changes the result. Four first descriptions rely on abstracts or shorter excerpts (F066, F092, F144 and F194). Excluding these leaves 28 post-baseline descriptions, seven earlier and 21 later. The median of those 21 positive delays is 2.79 years.

## Reproducing the counts

1. Filter [features.csv](data/features.csv) to `Scope = Science`. Join `Revision` as text to [releases.csv](data/releases.csv) and use its `Date`. Keep revision 10 separate.
2. For each `Feature ID`, use the row in [evidence.csv](data/evidence.csv) with `First description = First`. Check its `Paper` against `ID` in [papers.csv](data/papers.csv). Keep features without a match and leave their delay cells blank. The separate `First direct` flag includes mentions and uses.
3. Subtract the milestone date from the publication date. The audit has month precision for P24, P43 and P46. Use the first and last day of the month to bound those delays. Neither bound changes a bin or anniversary count. Issue dates may follow online publication. The bounds describe the recorded month only.
4. For the delay and age tables, divide days by 365.2425 and use half a year for the six-month boundary. For the percentile table, take the 24 positive post-baseline delays, sort each set of bounds, and interpolate linearly at zero-based position `(n − 1) × p` for percentile fraction `p`. Calculate the mean separately at each bound.
5. For each anniversary, include families whose anniversary falls on or before the cutoff. Count papers dated on or before that anniversary. To calculate the final column, subtract families with earlier papers from both the numerator and denominator.

The [literature search and interpretation](Release-history.md#literature-search-and-interpretation) describe which materials were screened. Earlier or inaccessible papers, different feature groupings and research versions outside the archives can change the delays. A substantive description of one part of a family leaves the accuracy of the implementation and its performance in other settings open to separate assessment.
