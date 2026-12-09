# Reproduce the Palouse fallow tillage study

Run inside a private WEPPcloud validation stack with its own run root and Redis. Use the matching WEPPpy checkout, installed wepppyo3 Python wrapper and native library, and the recorded matched beta 5 pair for the selected revision. Preserve the delineated donor and the release-bound regional SSURGO cache used by the original study. The [original study setup](../../20261205_palouse_tillage_validation/artifacts/reproduce.md) describes the fixture and isolation. The additional cases reuse that geometry, three station climates, four soil profiles and climate seed 26109.

## Submit

The example uses Bash. Set `DONOR` to the donor project directory, `SOIL_CACHE` to the regional SQLite fixture, and `REVISION` to the checked-out production source revision. The study submitted each combination into a fresh project. Control worker concurrency to fit available memory. Keep the native outputs for inspection.

```bash
inputs=(--donor "$DONOR" --soil-cache "$SOIL_CACHE" --revision "$REVISION")
python -m tools.palouse_tillage_validation "${inputs[@]}" --runid ft --fallow-tillage-matrix

# The detailed Pullman report also includes the annual Reference and Reduced controls.
for key in 222 221; do
  python -m tools.palouse_tillage_validation "${inputs[@]}" \
    --runid "ft-456789-68563-$key" --station 456789 --map-unit 68563 --treatment "$key"
done

# Prepare a second independent run of the Pullman mulch-till Reference treatment.
python -m tools.palouse_tillage_validation "${inputs[@]}" \
  --runid ft-witness --station 456789 --map-unit 68563 --treatment 241
```

Preserve each run's selection receipt, parent job ID, dependency statuses and inputs consumed by both executables. Wait for the dependent hillslope, watershed and interchange stages before collecting results. Inspect failed stages and their native output. A successful parent submission alone cannot establish completion.

## Report

Set `BUDGET_CHECKER` to the native release's `check_wepp_wq_budget.py`. The clean-run commands below expect every production case to complete. Each collector uses the prepared projects and their outputs. The independent diagnostic replay enables the nutrient ledgers.

```bash
cd /workdir/wepppy
root=/wc1/runs/ft
regional=("$root"/ft-{454338,456789,106152}-{68497,68563,68483,2487278}-{231,232,233,234,235,236,241,242,243,244,245,246,247,248,249,250,251,252})
pullman=("$root"/ft-456789-68563-{221,222,231,232,233,234,235,236,241,242,243,244,245,246,247,248,249,250,251,252})
python -m tools.palouse_tillage_report --fallow-tillage --projects "${regional[@]}" \
  --witness "$root/ft-witness" --budget-checker "$BUDGET_CHECKER" --output /study/reports/regional
python -m tools.palouse_frequency_report --projects "${pullman[@]}" \
  --budget-checker "$BUDGET_CHECKER" --output /study/reports/pullman
python -m tools.palouse_establishment_report --projects "${regional[@]}" \
  --output /study/reports/autumn-establishment.csv
```

The modeled hillslope is WEPP 2 (TOPAZ 22). The first ten years establish the starting conditions for two scored ten-year cycles. Inspect the harvest chronology, staged N events, applied surface operations and soil conductivity alongside average runoff, sediment and nutrient losses. Investigate unexpected results in the dated native files.

To reproduce the revision 4 partial report, pass only completed projects to the collector and supply the recorded failures using `--failed-cases PATH`. The collector reconciles the complete case inventory, publishes the available comparisons with their denominators, and returns a failure status for incomplete qualification. Revision 5 checks every N and P ledger record for zero external tillage inputs. Use a separate pair, run root and receipts for each revision.

For the revision 5 qualification, the Forest repository archives the exact matched Linux pair and sidecars under `release/wepp_261204_wqbeta5_validation/revision5/` at `3d4640de2`. Forest source `e231e26d5` uses WEPP-WQ writer `3a0b1752d`. The Forest incident package `docs/ablation/20261206_palouse_tillage_residue/` contains the original prepared 30-year hillslope inputs, replay script, plant output excerpt, and separate display-only, accounting-only and combined results.

## Revision 6 compatibility replay

The integration check used the 18 final Pullman projects for map unit 68563. The [per-treatment results](revision6-pullman.csv) give the management digest, executed harvest count, number of fallow autumns with sampled live biomass, and signed nutrient residuals over the full hillslope. Use the qualified project inputs and an empty sibling output directory for each replay.

1. Load each key with `get_management_summary(key, "palouse-agriculture").get_management()`, set the initial tilled bulk density from that project's prepared management, expand to 30 years with `build_multiple_year_man(30)`, and run `pmetpara_prep` on the rendered management using Kcb 0.95 and RAWP 0.8. Compare the resulting `p2.man` with the digest in the CSV. Regenerate `p2.chmmgt` with `chemical_management` using the catalog program, first model year 1, 30 years, and the urea fraction from the project's fertilizer table. Both files matched the archived production inputs in every case.
2. Copy the native inputs into separate working directories for each case. Run the vendored `wepp_261204_wqbeta5_hill` with `p1.run`, `p2.run` and `p3.run` on standard input. Set `WEPP_WQ_CONFIG` to the absolute path of `p2.wq` and `WEPP_WQ_BUDGET_FILE` to a fresh ledger path only for hillslope 2. Run `wepp_261204_wqbeta5 < pw0.run` on the three newly generated hillslope passes and require the completion markers for all four simulations.
3. Verify the harvest dates and positive yields with `check_harvests` in `tools/palouse_native_budget.py`. For every fallow year, check for positive LivBio in the treated hillslope's element file after model day 274. Apply `check_closure` with release revision 6 and the budget checker from Forest commit `cb4984d8a`. The checker evaluates every day and the complete 30-year period for each nutrient. The integration check covered 54 hillslope runs, 18 watershed runs, 360 harvests, and 180 fallow autumns.

The original [regional study](study-report.md) used revision 5. This Pullman check preceded the full revision 6 regional replay below. The revision 6 binary hashes are recorded in the [release log](../../../binary-lifecycle.md#vendored-wepp-release-log).

## Regenerate the regional release report

The release replay uses the completed regional projects' native inputs, landuse assignments and source soil profiles. Each replay uses a fresh directory, regenerates and compares the treated management and fertilizer files, runs all three hillslopes and the watershed, converts the new outputs to Parquet and collects the same measurements as the queued study. The manifest's job ID identifies the archived input job. Its executable hashes identify the release used for the new outputs. A separate replay of the original witness checks repeatability.

Run the following from the WEPPpy checkout with the matching wepppyo3 Python package and extension on the Python path. Set `REPORT_ROOT` to a writable directory and use new paths for `runs` and `report`. The watershed executable can require several GiB of memory per worker.

```bash
git -C /workdir/wepp-forest show cb4984d8a:tools/check_wepp_wq_budget.py > "$REPORT_ROOT/check_wepp_wq_budget.py"
python docker/wepppyo3-interchange-preflight.py
python -m tools.palouse_release_replay \
    --projects /workdir/palouse-fallow-qualification-final-20261206/runs/ft \
    --staging "$REPORT_ROOT/runs" --output "$REPORT_ROOT/report" \
    --binary wepp_261204_wqbeta5 --budget-checker "$REPORT_ROOT/check_wepp_wq_budget.py" --workers 4
```

The [revision 6 report](revision6/regional/report.md) includes matched annual comparisons, long-term means, harvested grain and pulse yields, and nutrient export pathways. Its case and annual CSVs are sufficient to regenerate the tables and figure.

```bash
python -m tools.palouse_tillage_report --output "$REPORT_ROOT/report" --fallow-tillage
```

## Annual winter wheat, spring barley and field pea

The revision 6 release replay includes the six PCW annual treatments at each of the twelve regional station–soil combinations. To run just that rotation set, supply the existing regional projects, a fresh staging directory, and the report directory containing the revision 6 regional CSVs.

```bash
python -m tools.palouse_annual_trial --projects "$REPORT_ROOT/runs" \
    --staging "$REPORT_ROOT/pcw-runs" --output "$REPORT_ROOT/report" \
    --budget-checker "$REPORT_ROOT/check_wepp_wq_budget.py"
python -m tools.palouse_tillage_report --output "$REPORT_ROOT/report" --fallow-tillage
```

The source archive `WEPP_ag_management_files_PCW.zip` has SHA-256 `218ed0f4ae5d42f7e227eb04199fd7a802e87589f9e8641a5ed2cc4ecb131153`. Use the wheat-first single-OFE files in `conv_till`, `mulch_till` and `no_till`. The study reads the catalog decks, expands 30 years and prepares crop aliases and dated N operations. The regional donors supply the climate, matching soil conductivity, slope and initial tilled bulk density. Daily N/P ledgers verify native fertilizer doses and harvested nutrients. The yield output identifies the harvested crop. The element output verifies autumn establishment after pea. Event runoff and delivered sediment retain the precision of the printed event file.

The annual cases replay the treated hillslope at all twelve climate–soil combinations. The fallow cases also include watershed routing. The report gives both regional annual-cropping means and the Pullman 68563 subset. The report identifies the different averaging windows. The PCW management files and the regional fallow treatments also use different drill geometry.
