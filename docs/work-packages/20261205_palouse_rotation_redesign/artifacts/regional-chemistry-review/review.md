# Independent regional nutrient-budget review

The WEPP-WQ beta 5 revision 3 hillslope executable closed the 30-year phosphorus budget in all 36 Palouse tillage cases. Four had failed on revision 2. **Twenty regional nitrogen budgets failed on both revisions**, with exactly the same residual for every case. Both binaries passed every daily check for both nutrients. Use the regional study for its paired runoff and sediment comparison. The full-period regional nitrogen results do not qualify as mass-conserving across the matrix. [Case-level budgets](regional-budgets.csv) · [Regional physical results](../corrected-qualification/regional/report.md) · [Separate fallow-frequency study](../corrected-qualification/results.md)

| Full-period check | Revision 2 passes | Revision 3 passes | Largest absolute residual, revision 2 (kg/ha) | Largest absolute residual, revision 3 (kg/ha) |
| --- | ---: | ---: | ---: | ---: |
| Nitrogen | 16/36 | 16/36 | 1.251298 | 1.251298 |
| Phosphorus | 32/36 | 36/36 | 0.821900 | 0.096576 |

All four phosphorus failures occurred at station 454338. The affected pairs of soil map unit and management key were 2487278/201, 2487278/82, 68483/82 and 68563/201. Printed harvest yields and the full-period sums of daily runoff and plant transpiration matched between revisions for every case.

## Fertilized controls outside the Palouse

| Control | Period and soil | Applied P (kg) | Revision 2 P residual (kg) | Revision 3 P residual (kg) |
| --- | --- | ---: | ---: | ---: |
| Grand Lake, Colorado | Three years, one overland flow element (OFE), three soil layers | 9.269036 | −0.007009 | −0.000058 |
| McKenzie Bridge, Oregon | Six years, 15 connected OFEs, ten soil layers per OFE | 1.514961 | +0.002712 | +0.000241 |

Both revisions passed daily and period checks for nitrogen, phosphorus and pesticide on both controls. In Oregon, the checker reconciled transfers at each OFE boundary, including 12.3323 kg of internal phosphorus inflow summed over the six years. Nitrogen and pesticide period residuals matched between revisions. The seven physical output files for each control matched byte for byte. The retained JSON includes staged input and physical output hashes, changes in daily chemistry file hashes, OFE areas and all external budget terms in kg. [Fertilized control results](fertilized-controls.json) · [Wider shared-solver regression](../shared-solver-regression.md)

## Inputs and verification

The hillslope SHA-256 was `6aa8711fe2fc2f68b822e3327e5d5d4c527221d6824e1b4b1ac8fc7c9183f5e3` for revision 2 and `5aaf5c34f9f96448a62e13b5072e1d380455108e1ef5257c54d426546e2108ad` for revision 3. Both used the Forest verifier at `288f15e2b`, SHA-256 `8c745176bae51f0e0d5c7ae2632684bbe5cfd83f99f94afc1f76a1c3e476e07e`. Its relative tolerances are `2e-6` daily and `1e-5` over the period. A positive residual is closing inventory plus exports minus opening inventory and imports. [Forest budget verifier](https://github.com/wepp-in-the-woods/wepp-forest/blob/288f15e2bea261950ef022d452faf5dfa23f96bc/tools/check_wepp_wq_budget.py)

To reproduce the regional comparison, make two copies of each corrected project's prepared WEPP 2 hillslope inputs with a sibling `output/` directory. Use a fresh budget filename for each binary. Run the hillslope with `p2.run` on stdin from the staging directory, set `WEPP_WQ_CONFIG` to the absolute `p2.wq` path and set `WEPP_WQ_BUDGET_FILE` to the new ledger path. Split ledger rows by constituent, preserving the header, row order and all columns. Invoke the verifier on each file with `--start 0001-01-01 --end 0030-12-31 --ofes 1` and `--species 1` for N or `--species 2` for P. The CSV uses the reported per-OFE residual on failures. On success it divides the hillslope residual in kg by the common ledger area of 12.149459838867188 ha. [Matrix reproduction and staging procedure](../corrected-qualification/reproduce.md)

For Colorado, stage `delicate_game_pw0/runs` using `stage_hillslope(..., "p1")` and overlay the input files in `tests/fixtures/wepp_wq_hillslope/`. The supplied management applies fertilizer twice on February 12 of year 3, then pesticide the next day. Run with `p1.run` and `p1.wq`. Check years 1–3 and all three species. [Colorado staging helper](https://github.com/wepp-in-the-woods/wepp-forest/blob/288f15e2bea261950ef022d452faf5dfa23f96bc/tools/smoke_wepp_wq_release.py) · [Chemistry fixture](https://github.com/wepp-in-the-woods/wepp-forest/tree/288f15e2bea261950ef022d452faf5dfa23f96bc/tests/fixtures/wepp_wq_hillslope)

For Oregon, use `stage_mofe_inputs` at Forest commit `58f267edf`. Set the operation count in the staged `manage` file to one and append the record `2021 3 1 0 3 0.5 0 10 20 5 0 0 0 50 0` to apply fertilizer across the slope on March 1, 2021. Run with `p274.run` and `p274.wq`. Check 2020–2025 and all three species together for all 15 OFEs. Both controls use the same binary and ledger environment settings as the regional cases. [Oregon staging helper and fixture revision](https://github.com/wepp-in-the-woods/wepp-forest/blob/58f267edf4fea54f80fd89d7f3b5c094a0bbe235/docs/work-packages/20261201_wepp_wq_integration/artifacts/native_mofe_smoke.py)
