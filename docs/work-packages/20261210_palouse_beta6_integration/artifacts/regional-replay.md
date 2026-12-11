# Reproduce the Palouse beta 6 regional runs

The regional archive contains three independently executed 384-case grids. Each directory represents one hillslope and 30 uninterrupted years. The historical forcing and geometry are the original December 8 revision 6 inputs. The study driver generates the crop management, chemistry, fertilizer schedule and PMET records using WEPPpy. The paired Forest Linux executable and the py312 reporting reader are identified in the [runtime receipt](native-runtime-receipt.json). The [prior edition](../../20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md) identifies the historical projects and forcing.

## Commands and locations

The following commands run from the WEPPpy checkout in its development runtime. Set ARCHIVE to the original revision 6 runs, STAGE to an empty durable directory, and FOREST to release source commit `3ac8e81ff53378a364ec7f3ea62eea3f53829688`. Workers select separate native working directories. The demonstration commands use eight workers.

```bash
A=docs/work-packages/20261210_palouse_beta6_integration/artifacts
python -m tools.palouse_beta6_study --archive "$ARCHIVE" --staging "$STAGE/transfer" --lookup "$A/transfer-parameters.json" --workers 8
python -m tools.palouse_beta6_study --archive "$ARCHIVE" --staging "$STAGE/stock-default" --lookup "$A/native-parameters.json" --models stock --workers 8
python -m tools.palouse_beta6_results --staging "$STAGE/transfer" --output "$A/regional" --checker "$FOREST/tools/check_wepp_wq_budget.py" --expected 768 --workers 8
python -m tools.palouse_beta6_results --staging "$STAGE/stock-default" --output "$A/regional/native-stock" --checker "$FOREST/tools/check_wepp_wq_budget.py" --expected 384 --workers 8
python -m tools.palouse_buffer_trial "$STAGE/transfer" "$STAGE/beta6-buffer" --budget-checker "$FOREST/tools/check_wepp_wq_budget.py"
python -m tools.palouse_beta6_report
```

The reference execution retains all native files under `/home/workdir/palouse-beta6-execution-20261210/{transfer,stock-default,beta6-buffer}`. Its historical input root was `/workdir/palouse-revision6-report-20261208/runs`. Each regional case has an input and output directory, a project calibration snapshot, native budget CSV, daily chemistry, HBP and full model log. The compact annual tables and receipts are distributed with the report. Separate crop trials and the three-hillslope routing checks are documented in the [field calibration](field-calibration.md) and [runtime qualification](native-runtime.md).

## Reading the data files

In the transfer table, stock uses 0.0055 and SoilN uses 0.0096. In the separate native-stock table, stock uses 0.8. All cases use the same native crop coefficients and starting-pool rules. The report distinguishes the comparison windows from the full archived period. All 384 default cases were matched to both candidate cases by station, soil and treatment. Every input hash in the native receipts matched except the gas-model manifest. Each annual row identifies one simulation year, station, SSURGO map unit, management key, gas equation and harvest-year crop. A blank grain value records a fallow year. Harvest records were checked independently against both the physical crop IDs and the model's year-by-year harvest messages.

Machine-readable flux columns beginning with N_ and P_ retain native kg of element per hectare, summed over the calendar year. They include harvested grain removal and external transfers. Internal transformations such as mineralization do not enter the balance as imports. The gas column reports modeled gaseous loss, with no independent field measurement of those emissions. Soil nitrate samples are stocks in kg N/ha on March 1 and August 31. Each layer's contribution is weighted by overlap with the target depth. The annual uptake column sums daily root uptake over modeled soil layers in kg N/ha. Native layer output is rounded to 0.001 kg/ha. Mass balance is checked against the higher-precision native ledger.

Runoff and sediment use the outlet HBP and divide runoff volume and sediment mass by the actual area. The separate event summary columns preserve the legacy PCW study's output precision and endpoint. Four three-year buffer runs checked collection, fertilizer attribution and closed nutrient budgets on 10 m and 20 m grass toes at both fertilizer levels. [Buffer receipts](buffer-receipts.json)
