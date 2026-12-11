# Field evidence for crop yield and residual nitrogen

## What the Washington replay establishes

The released Pullman stock, Pullman SoilN and Wilke decks passed the Forest native checker for grain yield, layer-integrated nitrate and daily/full-period N and P budgets. The hillslope executable SHA256 was `cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda`. The parameters below describe the original field comparisons. Applying them unchanged to every catalog crop would conflate crop species, climate, management and nitrogen supply. [Replay receipt](calibration/washington-replay.txt) · [Approved Forest report](../../../../wepppy/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf)

| Washington comparison | Fitted or initialized | Check after fitting |
|---|---|---|
| Pullman, stock gas rate 0.0055 | Four early winter/spring wheat pairs. Winter/spring BEINP 22.1007/23.5437. Winter grain N fraction 0.023. Fertilizer 145/115 lb N/acre. | Five later pairs averaged 99.9/78.1 bu/acre. Median nitrate to 1.5 m at winter harvest, in March and at spring harvest was 59.6, 93.5 and 56.5 lb N/acre. |
| Pullman, SoilN gas rate 0.0096 | Same early fit, winter/spring BEINP 22.1569/23.5538 and 145/100 lb N/acre. | Later pairs averaged 100.2/78.2 bu/acre. The three median nitrate inventories were 61.1, 93.8 and 52.3 lb N/acre. |
| Wilke Farm, field 7, stock gas rate 0.0075 | Spring wheat BEINP 12.017; spring 2023 soil samples constrained initialization, and spring grain yield and protein informed the crop fit. | The April 2024 soil test was withheld. Total nitrate to four feet was 45.5 lb N/acre modeled and 46.0 measured. Upper/lower two feet were 30.6/14.9 modeled and 23.0/23.0 measured. |

Pullman's later seasons share an artificial weather sequence and were compared with grower ranges and nearby nitrate reference fields. At Wilke the soil-test-initialized forecast reproduced total carryover but concentrated it near the surface. In the continuous reconstruction the model reached spring 2023 with too little nitrate below two feet (about 1.5–1.6 lb N/acre against 16.0 measured). These comparisons constrain different claims. Successful wheat transfer gives no independent spring barley or pulse calibration.

## Barley yield, maturity and crop nitrogen

We ran 32 matched 30-year cases at Pullman (station 456789), SSURGO map unit 68497. Keys 223/224 cover conventional wheat/barley/pea and 243/244 cover the conventional two-fallow rotation, at Reference and Reduced N. Each gas equation used its Washington transfer coefficient. Within each combination we changed one barley parameter at a time. We used all ten barley harvests in the three-year rotation and eight harvests in years 11–30 of the fallow rotation. All 32 daily and cumulative nutrient budgets passed. Enabling the optional daily plant file preserved native yield bytes in every catalog control. [Individual harvests](calibration/barley-harvests.csv) · [All treatment means](calibration/barley-means.csv)

| Key 243, stock, eight harvests | Grain (bu/acre) | Live biomass before harvest (dry short ton/acre) | Grain / biomass | Grain N removed (lb/acre) | Nitrate to 1.5 m at harvest (lb N/acre) |
|---|---:|---:|---:|---:|---:|
| Catalog barley | 63.0 | 3.76 | 0.345 | 41.1 | 0.21 |
| Raise BEINP from 35 to 42 | 64.6 | 3.85 | 0.344 | 41.5 | 0.21 |
| Lower thermal time to maturity from 1,700 to 1,450 degree-days | 75.2 | 3.76 | 0.410 | 41.4 | 0.19 |
| Raise potential dry grain N fraction from 0.020 to 0.024 | 63.0 | 3.76 | 0.345 | 41.1 | 0.21 |

Grain uses a 48-lb bushel and the study's 14.5% moisture basis. The grain fraction uses dry native yield divided by physical live biomass on the day before harvest. Across both mechanisms and both N levels, the maturity change raised this fraction from about 0.33–0.35 to about 0.40–0.41. More biomass per unit of energy raised biomass but barely changed its allocation to grain. The higher potential grain N concentration had little effect: the model could export only what the crop had acquired. None of these single-parameter changes resolved the very small profile nitrate inventories. [Barley diagnostic inputs and calculations](calibration/barley_discrimination.py)

The maturity candidate was motivated by the prior thermal-time audit and the roughly 0.40–0.60 range of harvest indices from three local barley experiments, including a mean of 0.46 in the unclipped treatment of the third experiment. Those fields included well-watered grain filling. Cultivar, management, measured start and growing-season weather have not been matched to these synthetic soils. Retain 1,450 degree-days as a candidate for a cultivar-specific test with observed heading and maturity; these results do not warrant a catalog-wide change to BEINP, CNYLD or thermal time. [Prior calendar audit](../../20261206_palouse_fallow_tillage/artifacts/agronomy-review.md) · [Kemanian et al., 2007](https://doi.org/10.1016/j.fcr.2007.06.007)

## Field checks for barley and pulses

The observation ledger retains measurements in their reported units and identifies their role. WSU measured the three spring crops in the same site-seasons at Moscow and Pullman from 2008 to 2012. Barley ranged from 3,520 to 5,485 lb/acre, dry pea from 245 to 2,565 and spring lentil from 480 to 1,850. Pea and lentil received zero fertilizer; the report gives no spring cereal dose or grain moisture basis. The poor 2009 pulse stands followed seeding difficulties. A 2022 Pullman barley trial included a four-foot spring soil N test (190 lb N/acre) and average yield of 5,270 lb/acre; the source does not identify that test as nitrate or report a harvest soil profile. Use these observations for external crop context. Preserve each site-year as one group in future fitting. [Observation ledger](calibration/field-observations.csv) · [WSU rotation trial, Tables 1–2](https://s3.wp.wsu.edu/uploads/sites/3105/2022/08/2012-Biofuel-Cropping-Systems-Research-Progress-Report-final.pdf#page=12) · [2022 Pullman barley results](https://wpcdn.web.wsu.edu/cahnrs/uploads/sites/16/164.-BLY-Pullman.pdf)

At the Moscow STEEP field, conventional and no-till pea yields averaged 1,438 and 1,454 lb/acre respectively over four years and two rotations. Their difference of 16 lb/acre was below the published least significant difference of 206 lb/acre. For the wheat/barley/pea sequence alone, the mean across tillages was 1,515 lb/acre. In our 30-year Moscow simulations of that sequence, the original no-till treatments produced 121–122% more dry pea grain than conventional under both gas equations and fertilizer programs. The comparison uses a ratio because the field source does not give harvest moisture. The experiment grouped rotations; the simulations use a common hillslope and different weather. The large predicted no-till advantage is unsuitable as an independent estimate of a field tillage effect. [Moscow comparison](calibration/moscow-pea.csv) · [STEEP Tables 2–3](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/conservation-tillage-spring-pea-production/)

The executed no-till file uses the same physical pea plant definition but sows peas on model day 100 and harvests on day 227. Conventional and mulch sow on day 125 and harvest on day 222. We reran every Moscow no-till combination (four soils, two fertilizer programs and two mechanisms) with only the pea planting date moved to day 125. All 16 N/P checks passed. The mean yield advantage over the original conventional controls fell from 121–122% to 64% (63.6–64.3%). Earlier planting explains roughly half the relative gap; harvest timing, soil water and other management differences persist. Preserve the calendar difference when describing these as whole-system comparisons. [Pea calendar experiment](calibration/pea-planting.csv)

The 2012 WSU winter wheat study found 94 bu/acre after dry pea and 95 after spring lentil averaged over N rates. Across preceding crops the 32 and 160 lb N/acre treatments gave 68 and 89 bu/acre. The investigators reported damaging volunteer cereal removal in the cereal-predecessor plots. The published marginal means cannot be assigned to a specific catalog N-by-rotation combination or used to infer a measured pulse N credit. [WSU rotation trial, Table 2](https://s3.wp.wsu.edu/uploads/sites/3105/2022/08/2012-Biofuel-Cropping-Systems-Research-Progress-Report-final.pdf#page=13)

## Acceptance for management defaults

The regional study tests every crop key in both equations. The observational claims remain crop- and site-specific. The Reference and Reduced N pairs for wheat/barley/fallow (82, 201, 203, 211–213), spring legume/winter wheat (221–222), wheat/barley/pea (223–228), and two-, three- and five-fallow treatments (231–236, 241–252) lack matched field records of yield and seasonal profile N across their different fertilizer schedules, tillages and climates. The regional curves may be published as simulations. Treat all four families as provisional for joint field calibration. A stronger test needs measured planting/harvest dates, applied N and dated depth-specific nitrate on the same fields as the yield, preferably following the pulse and the next cereal. Preserve measured-start and continuous estimates separately.

## Reproduction

Use the regional transfer directory created by tools/palouse_beta6_study.py, the December 10 Forest release tree, and the verified beta 6 hillslope executable. Extract the approved Washington archive and run its included verify.py with the Forest repository and a new destination. Run the study scripts with absolute paths under a fresh scratch directory. Their inputs are the same published inputs and generated regional controls used in the study.

    python barley_discrimination.py --transfer TRANSFER --stage BARLEY_STAGE --binary BINARY --budget-checker FOREST/tools/check_wepp_wq_budget.py --output barley-harvests.csv
    python barley_means.py barley-harvests.csv barley-means.csv
    python moscow_pea.py TRANSFER moscow-pea.csv
    python pea_calendar.py TRANSFER PEA_STAGE BINARY FOREST/tools/check_wepp_wq_budget.py pea-planting.csv

## Which catalog crops have field support?

The regional matrix covers all 32 managements at Pullman, Moscow and La Crosse. The fit table gives every planted crop and fallow phase separately for each soil, climate and gas mechanism. It includes the scoring-window season count, simulated yield range and mean, and mean March and August nitrate in the upper 600 mm (about two feet). All 2,256 rows have provisional field-fit status. Each simulated climate uses a generated sequence. None has a field record that jointly matches soil, management, weather year, crop yield and seasonal nitrate. Fallow rows have no harvest. [Treatment and crop fit table](calibration/treatment-crop-fit.csv.gz) · [Reproduce both tables](calibration/transfer_fit.py)

For Pullman winter wheat, 140 of 1,968 simulated harvests fell within Erin’s 90–110 bu/acre productive-field band and 304 fell within the 40–50 bu/acre clay-ridge band. These counts include both gas mechanisms and all four soils and repeatedly sample the same weather across treatments. The catalog has no field-position match for assigning either yield target. For Pullman and Moscow barley, field pea and spring legume, the table retains the WSU rotation-trial range in lb/acre at the trial’s unspecified harvest moisture. A separate sensitivity calculation shows where the model sits **if** trial moisture equaled the reporting convention (14.5% barley, 16% field pea, 14% spring legume). Moscow has just one WSU trial season in this series. No local trial range has been assigned at La Crosse. [Field observations and original units](calibration/field-observations.csv)

## What carries forward after a pulse?

The lag table follows 2,592 simulated pulse harvests into the next cereal season. It reports prior fixation and August nitrate, followed by March and August nitrate, cereal uptake and yield. For keys 231, 232 and 241–244, barley occurs twice in each five-year winter wheat, barley, spring legume, barley, fallow sequence. The programmed difference is 60 versus 54 lb N/acre for reference N, and 30 versus 27 for reduced N. The other rotations have no corresponding within-sequence barley comparison. Empty difference fields indicate an unavailable comparison. [Legume-to-cereal season pairs](calibration/legume-next-cereal.csv.gz)

The table below gives the median difference between barley after a spring legume and barley after winter wheat, paired within each soil, management, gas mechanism and five-year sequence. There are 96 pairs per row. Positive March nitrate differences indicate more early-season nitrate in the upper two feet after the legume.

| Climate | Programmed fertilizer reduction (lb N/acre) | March nitrate difference (lb N/acre) | Barley N uptake difference (lb N/acre) | Barley yield difference (bu/acre) |
|---|---:|---:|---:|---:|
| Pullman | 6 | −0.9 | −5.4 | −8.9 |
| Pullman | 3 | +1.5 | −0.5 | −1.7 |
| Moscow | 6 | −2.0 | −14.0 | −17.8 |
| Moscow | 3 | −0.9 | −7.1 | −10.0 |
| La Crosse | 6 | −0.8 | −12.7 | −15.9 |
| La Crosse | 3 | +2.1 | −2.9 | −2.6 |

The reference program consistently gave a lower median barley yield in the post-legume phase. Weather differs between the two barley years and management assigns different fertilizer amounts by design. This contrast cannot establish how many pounds of fertilizer a preceding legume replaces. Quantifying that credit requires matched weather and fertilizer rate across predecessors, or a field trial measuring cereal response to several rates after each predecessor.

### What the nitrogen ledger can resolve

March and August nitrate snapshots show when the modeled soil contains more or less nitrate. Annual fixation, fertilizer, plant uptake, harvest removal, gas and water losses help interpret those changes. Fixation puts N into the legume. Grain harvest removes part of that N, and the timing of residue decomposition influences when a later crop can access the remainder. The annual ledger tracks boundary flows and has no gross mineralization or immobilization flux. The daily layer file lists nitrate, ammonium and fresh, active and stable organic N pools, but it also lacks those two process fluxes. An organic-pool difference alone mixes residue additions, internal transfers and losses. Neither a measured seasonal mineralization rate nor separate modeled mineralization and immobilization rates can be obtained from these summaries.
