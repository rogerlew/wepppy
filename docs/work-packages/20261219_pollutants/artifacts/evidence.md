# Control and solver exercise

**19 December 2026 UTC** · [Design](20261219_contract_decision.md) · [Offline preview](control.html) · [Light](control.png) · [OneDark](control-dark.png) · [Mobile](control-mobile.png) · [Exercise](check_preview.py)

## Repeat the exercise

Use WEPPpy at `654815500b4d21a5c30a3289eb40cc30b7bbcbd6` with this package, the vendored Linux pair and a clean [1.3.0 source export](https://github.com/wepp-in-the-woods/wepp-forest-rs/archive/e4f806c7d790bd99fc71e43e85ade665824242ae.tar.gz) for the public Grand Lake deck. Run from the WEPPpy root with Python, WEPPpy dependencies, Jinja2, toml, PyArrow, Playwright, Chromium and Git. Use a checkout with the standard Pure CSS vendor assets installed under `wepppy/weppcloud/static/vendor/purecss` as for `base_pure.htm`. The script creates temporary inputs, outputs and a disposable bare Git repository. It never connects to a project.

```sh
python -B docs/work-packages/20261219_pollutants/artifacts/check_preview.py \
    "$FOREST_SOURCE" --chromium "$CHROMIUM" --screenshot /tmp/pollutants-preview.png
```

Omit the Chromium argument when the matching Playwright browser is installed. The screenshot argument writes light, mobile and dark captures. Open the generated HTML in this checkout to try other choices. It loads the adjacent script and existing WEPPcloud stylesheets by relative path.

## What passed

The [template](control.j2) imports WEPPcloud’s actual `ui.collapsible_card`, `ui.checkbox_field`, `ui.numeric_field` and `ui.text_field`. It follows the row and action markup in `omni.js` and `omni_scenarios_pure.htm`. The only local styles keep the checkbox beside its label and adjust widths and spacing for the list. The checkbox and title both started 13 pixels from the left at a 910 pixel viewport. Chromium exercised all 13 named themes in `all-themes.css` and checked horizontal fit at 360, 640, 641, 768, 769 and 910 pixels.

The check starts empty and off. It exercises enable without rows, editing while off, retaining edits on reselection, zero and negative concentrations, duplicate IDs, a custom name with quotes and angle brackets, removing individual constituents while enabled and disabled. No executable selector, hourly control or file preview appears in this fragment. The test harness reads the fields and writes temporary solver inputs. The first two rows reproduce the released example exactly after parsing. The release identity and four pollutant declarations matched both verified roles.

| Grand Lake, one hill and one reach | HBP | Pass bytes | Annual hill rows | Annual channel rows | Daily outlet rows |
| --- | --- | ---: | ---: | ---: | ---: |
| Ordinary hourly | 2.2 | 34,820 | 0 | 0 | 0 |
| TP and NO3_N | 2.3 | 34,923 | 2 | 2 | 730 |
| All 19 examples | 2.3 | 35,778 | 19 | 19 | 6,935 |

The unconfigured run produced no pollutant files. On this deck the two examples added 103 bytes per pass and the panel of 19 added 958 bytes. The check compares each hillslope pathway with the corresponding reference TP flux scaled by its concentration ratio. It checks dry days, the daily sums against channel exports and the repetition of the same discharge and bed quantities across constituents. The daily outlet table grows with days times constituents. Filter by ID before returning a time series.

### Example table for the proposed report

For a separate two-year exercise, the script uses the [released New Year storm setup](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/docs/work-packages/20261219_pollutants/replay.py). This synthetic storm starts at 23:30 on 31 December 2000 and lasts an hour. All 19 constituents have 366 daily records in 2000 and 365 in 2001, including dry days. The 13,889 outlet rows reconcile with 38 annual terminal reach rows. Two examples follow.

**Hillslope-derived delivery at the outlet · 2000–2001 · demonstration concentrations**

| Constituent | In water kg/yr | On sediment kg/yr | Total kg/yr | In water kg | On sediment kg | Total kg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total phosphorus as P | 0.00929 | 1.89138 | 1.90067 | 0.01858 | 3.78276 | 3.80134 |
| Nitrate as N | 2.16881 | 0 | 2.16881 | 4.33762 | 0 | 4.33762 |

Compute sums before rounding. Divide the sum of the two annual loads by two for the average, including any zero-load year. The script checked every calendar day and compared all three unrounded daily sums per constituent and year to the corresponding terminal channel values. The one-year exercise also verified null concentrations on dry days.

### Bootstrap boundary

A local push through the actual WEPPpy pre-receive module accepted a changed concentration in `wepp/runs/p1.pollutants.toml`. A subsequent push changing `p1.run.toml` was refused. The fixture isolates Git path handling. The hook's current file parsers cover CLI, SOL, SLP and MAN. Acceptance of an ordinary text file does not establish its validity as a panel. The test does not exercise the HTTP service, real project ownership, a live spatial project or the WEPPpy run path.

## Production gaps confirmed by inspection

- The selection API returned only `mofe_supported` and `single_user_defined_inputs_supported`. The current WQ picker is conditional on a separate module and role.
- `forest.require_compatible` falls back to saved legacy coefficients. Hiding four fields alone can still block a valid Rust run. The parser also recognizes prefixed aliases.
- `forest_controls.inspect_controls` rejects the new hillslope key. `wepp_rs_runner._published` expects pass minor 2 for hourly runs. The annual hill table falls outside the existing file glob. The fixed routed inventory cannot track the channel and outlet products or safely retire them.
- Results contain constituent IDs only. Snapshot names, reporting basis and the exact coefficient source with each generation. A later rename must not relabel a previous run.
- The [model](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/e4f806c7d790bd99fc71e43e85ade665824242ae/docs/requirements/pollutants.md#channel-routing) can exclude unadmitted groundwater and retain or lose dissolved mass. Particulate mass can remain in suspension or on the bed. Hillslope total minus outlet total cannot be labeled channel deposition. The daily mixing assumption also limits interpretation of short concentration peaks.

## Request shape

Reproduced at WEPPpy `654815500b4d21a5c30a3289eb40cc30b7bbcbd6`. Run from the repository root.

```python
from wepppy.request_payload import normalize_payload

for count in range(3):
    rows = [{"id": str(i)} for i in range(count)]
    value = normalize_payload({"pollutants": {"enabled": True, "constituents": rows}})
    print(count, type(value["pollutants"]["constituents"]).__name__)
```

The observed types were `list`, `dict` and `list`. This isolates the shared scalar normalizer. It does not imply a deployed pollutant endpoint. The future WEPP adapter must preserve all three lists without changing other inputs.

## Two-hill replay

The [exercise](check_preview.py) duplicates the example hill, routes one hill to the head and the other to the side of reach 3, and uses the coefficient edit from the disposable local Git push for the second hill. The only coefficient change is TP surface concentration from 0.003 to 0.006 mg/L. The third run changes the TP name on both hills. Inputs and products live under a temporary directory.

| Case | Hill 1 surface kg P | Hill 2 surface kg P | Outlet dissolved kg P |
| --- | ---: | ---: | ---: |
| Identical initial values | 0.010195883056641 | 0.010195883056641 | 0.061484560181904166 |
| Hill 2 surface coefficient doubled | 0.010195883056641 | 0.020391766113282 | 0.07167690854901956 |
| Display name changed | 0.010195883056641 | 0.020391766113282 | 0.07167690854901956 |

The second hill's pass changed after each edit. The three `H.reporting.json` files were byte-identical. That receipt covers five ordinary sources. WEPPpy needs the published pollutant inputs, labels and results in its own generation identity. This replay exercises the released executables directly. The Git test and the two-hill run do not establish an end-to-end Bootstrap worker run.

The expanded exercise also checks the TP and phosphate guidance, soil proxy guidance, positive-flow concentration conversion, zero mass and null concentration on dry days, annual discharge against daily volume and annual bed change against consecutive ending stocks from a clean start. These checks establish arithmetic consistency on the tested decks. Dedicated tile and groundwater cases remain open.

## Mixed-source contrast replay

The [offline exercise](check_preview.py) uses the released pair, the two-hill setup above and the same unedited TP and nitrate panel on both hills. A synthetic scenario changes the final slope gradient from 0.0742 to 0.2000 on both hills solely to distinguish the passes. An independent reference run changes only hill 2. The contrast selects the baseline H1 and scenario H2 and runs watershed routing once. Each selected HBP matches its counterpart from the fresh reference byte for byte and differs from the unselected pass.

| Product | Observed against the independent reference |
| --- | --- |
| Daily outlet | All 730 rows matched exactly |
| Annual channel | Both rows matched exactly |
| Annual hillslope | All four rows matched exactly after selecting each hill from its source by WEPP ID |

Watershed-only routing produced the channel and outlet products. Its output contained no annual hill table. The contrast can supply the hill map using the same source selection as routing. The test exercises native routing and source selection in scratch directories. Live Omni scheduling, project access, receipts, Bootstrap inheritance, catalog registration and rendering remain to be tested in WEPPpy.

## Independent tracers

The [exercise](check_preview.py) compared the TP and NO3_N results in the one-year reference run with the same two tracers in the 19-constituent run. Adding the other 17 examples, including PO4_P, left all values in the two annual hillslope rows, two annual channel rows and 730 daily outlet rows unchanged. This checks independence on the example deck. It establishes no common phosphorus budget or field calibration.
