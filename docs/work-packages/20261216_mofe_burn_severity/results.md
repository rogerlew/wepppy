# Does dividing WEPP hillslopes into multiple OFEs preserve mapped burn severity?

Multiple OFEs represented the four mapped burn classes more closely in **six of seven Western Cascades watershed pairs**. On common, source-classified hillslope cells, mean distribution error fell from **7.18 to 4.42 percentage points**. The median paired decrease was **1.67 points**. Restricting the comparison to the *relative mix of low, moderate and high severity within burned area* gave a smaller mean decrease, **3.51 to 3.20 points**, with improvement in **five of seven** watersheds.

## Paired results

The first two score columns use exactly the same classified ground for both projects. The whole-project column compares each generated model's area shares with its own full hillslope SBS distribution, counting unmapped background as baseline. Positive gains mean smaller error with MOFE. Each watershed receives equal weight in the mean. Scores and gains are rounded independently.

| Watershed | Shared source error, single (pp) | Shared source error, MOFE (pp) | Shared gain (pp) | Whole-project gain (pp) | Burned-only shared gain (pp) |
|---|---:|---:|---:|---:|---:|
| Gate Creek | 12.02 | 3.45 | +8.58 | +8.59 | −1.67 |
| Fish Creek | 3.05 | 2.10 | +0.95 | +0.93 | +1.30 |
| Quartz Creek | 11.86 | 4.62 | +7.24 | +3.63 | +1.41 |
| North Fork Quartz Creek | 3.70 | 2.47 | +1.23 | +1.62 | +0.20 |
| Lookout Creek | 6.41 | 4.74 | +1.67 | +1.30 | +0.52 |
| Bull Creek | 7.28 | 3.45 | +3.83 | +3.82 | +2.00 |
| South Fork Bull Run River | 5.94 | 10.10 | −4.16 | −0.12 | −1.63 |
| **Mean** | **7.18** | **4.42** | **+2.76** | **+2.82** | **+0.30** |

![Paired distribution error for each watershed, with single-OFE and multiple-OFE scores on the same percentage-point scale](artifacts/paired_errors.png)

At **Gate Creek**, the mapped unburned share on the common source footprint was 1.18%. Single OFE assigned 13.21% to baseline and MOFE assigned 1.98%. This explains why the four-class result improved markedly even though the low/moderate/high mix within burned area became less accurate. Across watersheds, mean absolute error in the high-severity share fell from **1.90 to 1.28 points**. Both Bull Creek projects represented **zero** high-severity area, compared with **0.34%** in the retained map. The manuscript draft lists 9% high severity for Bull Creek in Table 1. The archive-to-manuscript discrepancy remains open.

At **South Fork Bull Run**, mapped low severity was 53.22% on the strict common footprint. Single OFE represented 51.32% and MOFE represented 46.59%. MOFE placed 14.60% in baseline against a mapped 6.39%. The two projects also use different delineations (30 m and 10 m). Source codes 1–4 cover 453.06 ha, or 12.7% of their shared 3,562.14 ha of hillslopes. Including the full project/background reduces the difference, but MOFE still has greater distribution error. All four-class comparisons in the [paired errors](artifacts/paired_errors.csv) identify the same six improvements.

Cell-level class agreement rose in all seven pairs, from **73.53% to 80.00%** on average over the shared source-classified cells. At South Fork Bull Run, agreement rose from 67.21% to 67.71% even as class-area bias increased. Agreement tracks where the classes occur. Distribution error tracks their relative areas. [Cell agreement](artifacts/agreement.csv) · [All class proportions](artifacts/class_shares.csv) · [Confusion matrices](artifacts/confusion.csv)

## How many MOFE hillslopes actually represented multiple classes?

Count each modeled hillslope once, using the distinct assigned classes across its OFEs. The percentages in the table use **all hillslopes in that MOFE project** as the denominator. “Two or more burned severities” requires at least two of low, moderate and high. A hillslope with unburned and high alone counts only under “two or more classes.”

| Watershed | All hillslopes | Hillslopes with 2+ OFEs | 2+ classes including unburned | 2+ burned severities |
|---|---:|---:|---:|---:|
| Gate Creek | 4,892 | 2,409 | 943 (19.3%) | 857 (17.5%) |
| Fish Creek | 3,345 | 2,302 | 1,085 (32.4%) | 881 (26.3%) |
| Quartz Creek | 4,001 | 2,119 | 325 (8.1%) | 241 (6.0%) |
| North Fork Quartz Creek | 370 | 237 | 70 (18.9%) | 30 (8.1%) |
| Lookout Creek | 2,404 | 1,150 | 244 (10.1%) | 117 (4.9%) |
| Bull Creek | 78 | 44 | 25 (32.1%) | 12 (15.4%) |
| South Fork Bull Run River | 1,377 | 674 | 51 (3.7%) | 29 (2.1%) |
| **All seven, pooled** | **16,467** | **8,935** | **2,743 (16.7%)** | **2,167 (13.2%)** |

Among the **8,935 hillslopes actually subdivided**, 30.7% represented at least two classes and 24.3% represented at least two burned severities. Exactly 2,544 hillslopes represented two classes, 193 represented three and six represented all four. Another way to account for the 2,743 mixed hillslopes is 2,167 containing multiple burned severities plus 576 containing baseline and exactly one burned severity. Pooled counts are counts of modeled hillslope records across the seven projects, including the separately modeled nested basin. [Counts and denominators](artifacts/mixed_hillslopes.csv) · [Class combinations by watershed](artifacts/class_combinations.csv)

## Projects and interpretation

| Watershed | USGS gauge | Single-OFE post-fire default | MOFE post-fire default |
|---|---|---|---|
| Gate Creek | 14163000 | [ebon-singlet](https://wepp.cloud/weppcloud/runs/ebon-singlet/disturbed9002-10m/) | [suppressive-dove](https://wepp.cloud/weppcloud/runs/suppressive-dove/disturbed9002-10-mofe/) |
| Fish Creek | 14209700 | [neat-collodion](https://wepp.cloud/weppcloud/runs/neat-collodion/disturbed9002-10m/) | [tweedy-coordinate](https://wepp.cloud/weppcloud/runs/tweedy-coordinate/disturbed9002-10-mofe/) |
| Quartz Creek | 14162450 | [proof-carbonation](https://wepp.cloud/weppcloud/runs/proof-carbonation/disturbed9002-10m/) | [patrician-ambivalence](https://wepp.cloud/weppcloud/runs/patrician-ambivalence/disturbed9002-10-mofe/) |
| North Fork Quartz Creek | 14162050 | [poetic-crosier](https://wepp.cloud/weppcloud/runs/poetic-crosier/disturbed9002-10m/) | [carved-letter](https://wepp.cloud/weppcloud/runs/carved-letter/disturbed9002-10-mofe/) |
| Lookout Creek | 14161500 | [uneasy-antinomian](https://wepp.cloud/weppcloud/runs/uneasy-antinomian/disturbed9002-10m/) | [tough-woodshed](https://wepp.cloud/weppcloud/runs/tough-woodshed/disturbed9002-10-mofe/) |
| Bull Creek | 14198400 | [elegant-footrace](https://wepp.cloud/weppcloud/runs/elegant-footrace/disturbed9002-10m/) | [horned-reference](https://wepp.cloud/weppcloud/runs/horned-reference/disturbed9002-10-mofe/) |
| South Fork Bull Run River | 14139800 | [slashing-adenopathy](https://wepp.cloud/weppcloud/runs/slashing-adenopathy/portland-disturbed/) | [secretarial-paraphilia](https://wepp.cloud/weppcloud/runs/secretarial-paraphilia/portland-10-mofe/) |

The default post-fire run pairs use byte-identical source SBS uploads within each watershed. Each modeled outlet is within 400 m of its corresponding USGS gauge. The Portland-labeled projects match South Fork Bull Run by outlet and Camp Creek Fire map. Conductivity scenarios would repeat the spatial treatment, so they contribute no additional watershed pairs. [Pair evidence](artifacts/pairing.csv) · [Gauge locations](artifacts/gages.csv)

These results support better representation of the source map in most of the identified projects. The paired comparison includes differences in delineation and land-cover assignment. Field accuracy, streamflow and sediment prediction require separate evidence. The study establishes the identity of the inspected archives and inputs. Linking them to the exact manuscript figure-generation workflow requires the authors' analysis manifest.
