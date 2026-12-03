# Mixed Hangman Creek watershed replay

The local run `palouse-harvest-local-20261202` uses three WBT-delineated hillslopes, SSURGO map unit 1389854 and Hangman forcing from January 2008 through December 2013. The uploaded aligned raster classified TOPAZ 21 as NLCD 82 and 22 and 23 as pasture (81). After a bulk edit and individual edits, the parent assignments in that order were 81, 222, 81. The resulting parent had chemistry on WEPP hillslope 2. All three physical soils retained the header `1 1`.

Eight real RQ leaf jobs ran on a dedicated local queue in the development Compose image. In each child, the selected rotation replaced management on TOPAZ 21 alone. TOPAZ 22 retained treatment 222, and its daily chemistry file matched the parent byte for byte in all eight children. TOPAZ 23 generated physical hillslope outputs without a chemistry manifest or daily chemistry file. All eight children routed the three hillslopes and generated a readable watershed loss parquet.

Each chemistry output held 21,920 finite layer records over 2,192 days. Replaying the prepared hillslope decks with the budget ledger enabled in the same runtime reproduced the daily files byte for byte. The native budget checker verified per-day and full-period N and P balances. Harvest export was positive for both species on four dates in each wheat–barley–fallow treatment and six dates in each wheat–lentil treatment. The lower and higher wheat–lentil programs applied 435.79 and 871.57 kg N on the target hillslope. Grain removed 566.11 and 616.74 kg N respectively. Initial stocks, deposition and fixation also contribute to the nutrient balance. [Decoded results, residuals and daily file hashes](20261202_mixed_watershed.csv)

## Repairs found by the mixed run

- Forest extends the bottom input horizon by 200 mm before imposing its 1800 mm cap. The sampled 1600 mm soil therefore requires ten active chemistry layers.
- PMET preparation emits eight-character plant aliases. Chemistry resolves the alias recorded in each prepared agricultural management to the catalog crop ID, including winter wheat row 28.
- Omni child controllers resolve sealed configuration through their parent. Copying a sealed config into the child violated the project configuration reader's ownership check.

## Reproduction

In a Palouse project with continuous climate, build the uploaded landcover and assign the parent treatments above. Use the same Forest pair for all three hillslopes. Run the parent, then submit one Agriculture scenario per catalog treatment. Inspect `_pups/omni/scenarios/agriculture_<key>/wepp/runs` for the per-hillslope manifests, chemistry files and executable identity in the error logs. Read the routed output at `wepp/output/interchange/loss_pw0.out.parquet`. To reproduce a ledger, run the same prepared hillslope deck in an isolated output directory with the manifest selected by `WEPP_WQ_CONFIG` and a ledger path in `WEPP_WQ_BUDGET_FILE`. Run the Forest budget checker for N and P, one OFE and the full six-year period. The application runner clears ambient ledger settings for ordinary projects.

## Watershed routing defect and correction

Before the routing repair, the explicit Omni rerun regenerated the deleted child daily file, then failed in the hillslope summary while dividing by a reported zero area. The binary pass headers and the final raw watershed loss table isolate the defect upstream of Pandas and Parquet.

| WEPP hillslope | Pass header area (m²) | Expected report (ha, one decimal) | Beta 2 and harvest-only candidate (ha) | Corrected beta 3 (ha) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 28,800.00 | 2.9 | 12.1 | 2.9 |
| 2 | 121,494.59 | 12.1 | 16.6 | 12.1 |
| 3 | 165,634.92 | 16.6 | 0.0 | 16.6 |

The harvest-only candidate and the released beta 2 both consumed the same three HBP files. In Forest, `hbp_mode2_seed_metadata` passes the whole zero-based `hlarea` array to `hbp_reader_get_metadata`, whose dummy begins at 1. In those builds, the first area lands in the unused slot zero. The bridge then copies positions 1 through the hillslope count to the watershed routing state. The daily flux arrays already pass explicit one-based slices. Fixing the report division alone would leave incorrect contributing areas in the model. The owner approved repair and qualification of the shared reader. Forest commit `24a069700` explicitly passes the hillslope slots beginning at one. The corrected outlet contributing area is 31.66 ha, including the channel. The original pair produced 28.78 ha.

## Harvest-only candidate

The held pair used Forest `eb6f3db88dbdb36fa57d99e1f9f842eb97b550f5` and WEPP-WQ `d9f50977140e1f66618529a193024da3014ca085`, built with the dated release script, GNU Fortran, HBP and WQ enabled. SHA-256 was `5824d62c64913866e155329e79bea44828a580e6c698f9f30597f32ba6924e0c` for the hillslope executable and `7c7ed6c7bc6294411330843843a2f314e009388da70b8d4cfa7f545921f3229c` for the watershed executable. Both ELF loader and host smoke checks passed. The permanent hillslope watchlist passed 19/19, native pytest passed 223 with two skipped, and the chemistry on/off smoke and ablation artifact policy passed. The regenerated treatment 221 daily file and the unaffected parent and sibling matched their original hashes despite the coordinator failure during summary compilation.

## Corrected pair

The corrected pair completed the parent, all eight RQ jobs and a coordinator rerun after removal of the treatment 221 daily file. The regenerated file matched its original digest, and parent and sibling digests were unchanged. The three routing areas matched the HBP pass geometry in every child. All nine decoded budget rows (including the parent control) reproduced the original daily digests. Independent Disturbed fixtures with two and three unequal hillslopes verified both per-ID areas and their aggregate at the outlet.

The combined Omni tables contain 27 hillslope rows, nine channel rows and 99 outlet report rows across the base and eight children. Compare `scenarios.hillslope_summaries.parquet`, `scenarios.channel_summaries.parquet` and `scenarios.out.parquet` under the project’s Omni directory.

The release watershed SHA-256 is `0f796512715c657cee630676272abb56cac9cfc89e46a441142fa1da88ffd3b4`. The hillslope SHA-256 is `04a2489869b8eec1a9f9d127dfaeb77d94fc0d3636874c32f7d4718fcc2355c2`. Each mixed-run native invocation recorded the expected digest in its error log. The explicit release build used the following command in Forest at `24a06970064f49bb48e10e98455660cfd8912321`.

```sh
WQ_SUPPORTED=true HBP_SUPPORTED=true WEPP_WQ_SOURCE=/home/workdir/WEPP-WQ \
  TARGET_TAG=261202_wqbeta3 tools/build_wepp_dated_release.sh
```

The corrected bridge passed Fortitude and the standalone PS-05 direct-reader suite. Aggregate `fpm test` stops compiling the WBK08 storage-reconciliation test because its geometry argument has the previous signature. The same error was reproduced at the harvest-only parent revision. The two- and three-hillslope native pytest cases exercise the compiled production bridge. The attempted single-hillslope synthetic channel also reaches an existing WB36 routing guard in both releases.

## Release gates

Forest packaged the matched executables at `58f267edf`. Both native host smokes, both ELF checks, the 19-case watchlist, the ablation artifact gate and the native suite (225 passed, two skipped) passed. After vendoring, the WEPPpy provenance script and both host smokes passed. Final WEPPpy focused tests passed 51/51 (`.wctl-test-runs/60faeea9e4d4459c92092b90eff9ded5/receipt.json`). The broad application suite stopped at the previously reproduced PRISM historic dewpoint test after 341 passes and 27 skips (`.wctl-test-runs/3247b7ccadb74e2d9cbf40b95204ae27/receipt.json`).

A final replay used the default pooled RQ coordinator and a dedicated local Redis instance. All eight scenario jobs, the compilation job and the finalization job finished. Independent decoding of the resulting files reproduced all nine rows in the linked CSV exactly. The binaries are available on the WEPPpy task branch. Deployment and browser launch acceptance are separate milestones.
