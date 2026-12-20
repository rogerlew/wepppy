# Validation evidence

## Result

**59.2% less pytest time locally** on 20 December 2026. The saving was 2,356.39 seconds per run. This is a single before-and-after comparison, with no claim of identical machine load.

| Same host and runtime | Elapsed | Passed | Skipped | Deselected |
| --- | ---: | ---: | ---: | ---: |
| Previous broad run | 3,977.78s | 15,707 | 565 | 99 |
| Final broad run | 1,621.39s | 14,671 | 565 | 1,154 |

Final receipt `647270e4643e45219cd8b980e610304f` reported zero pytest and wrapper exit codes. The source and runtime change lists were empty. The six modified Python files matched the focused and collection receipts byte for byte. Pytest reported 5,787 warnings. The 565 skips include one collection-time skip outside the 15,235 selected items.

## Comparison

The local [PR 867](https://github.com/rogerlew/wepppy/pull/867) baseline at `1effc9bc0` used the same executable sources and tests as master `67faef0e7`. Only Markdown changed between them. The command was `wctl run-pytest -- tests --maxfail=1` with the broad profile, the existing `wepppy-forest132-test:local` validation image, matching read-only browser assets and a mounted WhiteboxTools executable. Count pytest elapsed time including collection. Exclude wrapper preflight, setup outside pytest and queue time.

The earlier run passed 15,707 tests with 565 skips and 99 native deselections in 3,977.78 seconds, receipt `208162dde06843eaa8ada090068a1553`. The local limits are 1,988.89 seconds for 50% and 1,790.00 seconds for 55%.

The [CI reference job](https://github.com/rogerlew/wepppy/actions/runs/50669538576/job/156352104993) took 2,803.82 seconds. Its corresponding thresholds are 1,401.91 and 1,261.72 seconds. The [file inventory](selection.csv) uses timestamp differences between module progress lines from this job. Wrapped progress lines count toward the preceding file. These approximate costs include fixture work. They describe the original suite. No new remote timing is claimed.

## Validation of the selection

The original three Disturbed and three Roads examples passed together locally in 33.75 seconds. During a pilot broad run all 68 native M3 runtime cases passed in approximately 297 seconds between module progress lines. The pilot was interrupted deliberately after that observation and excluded from acceptance. Earlier remote jobs [50654419364](https://github.com/rogerlew/wepppy/actions/runs/50654419364/job/156305879623), [50661170804](https://github.com/rogerlew/wepppy/actions/runs/50661170804/job/156325972922) and the reference job all skipped those cases.

The following checks used identical Python changes in an isolated checkout. Each command starts with `wctl run-pytest`. The focused profile needs the installed rendering tools for the Quarto test.

| Arguments | Result | Receipt |
| --- | --- | --- |
| `--profile python -- tests/tools/test_pytest_selection.py tests/tools/test_run_pytest_sharded.py tests/tools/test_check_test_isolation.py tests/nodb/mods/path_ce/test_report_render_integration.py -q --durations=10` | 62 passed, including the actual Quarto render | `51359aba1a494f1d9d09de032ce6d942` |
| `-- tests --full-suite --collect-only -q` | 16,290 selected, 99 deselected | `ca29921fed294cf99d8e9c2af18515dc` |
| `-- tests --collect-only -q` | 15,235 selected, 1,154 deselected | `6fd93ca3dc144fcfa4611734d10822f3` |
| All eleven file paths in selection.csv plus `tests/disturbed/test_disturbed_matrix.py --run-disturbed-matrix --collect-only -q` | All 1,120 domain cases and all 99 native cases | `a4a065d804ba4d768ea27718a254a091` |

The full collection matches all 894 original module counts after adding 19 new regression cases in two tooling files. The ordinary collection is a subset. Exactly 1,055 IDs were deferred across the eleven files. Every other ID matches. Targeted discovery restored the exact IDs in those files. Both publication checks and all [available first-failure IDs](first-failures.csv) remain selected. These checks establish selection. They do not claim that every opt-in case ran.

To reproduce the targeted collection from the repository root, run the following with the same runtime prerequisites.

```bash
mapfile -t domains < <(tail -n +2 docs/work-packages/20261220_broad_validation_budget/artifacts/selection.csv | cut -d, -f1)
wctl run-pytest -- "${domains[@]}" tests/disturbed/test_disturbed_matrix.py --run-disturbed-matrix --collect-only -q
```
