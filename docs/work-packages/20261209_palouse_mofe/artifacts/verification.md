# Palouse filter strip verification

## Native comparison

The harness uses one complete winter wheat, spring barley and field pea rotation at station 106152 on SSURGO map unit 2487278. Conventional tillage and weather are common. Reference and Reduced N each run with 10 m and 20 m buffers on a 135.9 m profile. These cases verify treatment assignment and accounting. They do not establish a field-scale removal efficiency.

| Toe length | Cropped length | N treatment | Crop N applied over three years (kg/ha cropped) | Toe N applied (kg/ha grass) |
| ---: | ---: | --- | ---: | ---: |
| 10 m | 125.9 m | Reference | 168.128 | 0 |
| 10 m | 125.9 m | Reduced | 84.064 | 0 |
| 20 m | 115.9 m | Reference | 168.128 | 0 |
| 20 m | 115.9 m | Reduced | 84.064 | 0 |

Each simulation completed 1,095 days, harvested all three crops on the field and produced no grass harvest. The paired Forest budget checker accepted both nutrients in all four cases. The report reader recovered the applied N and cropped fraction from the prepared inputs. [Native receipts](native-results.json)

To reproduce, run from the repository with the Palouse Gregorian wepppyo3 release on the Python path. Supply the regional study output from `tools.palouse_annual_trial`, a fresh output directory and the paired Forest source checkout. The harness retains each native deck, log, daily chemistry, nutrient ledger and summary.

    python -m tools.palouse_buffer_trial REGIONAL_OUTPUT NEW_OUTPUT --budget-checker FOREST_SOURCE/tools/check_wepp_wq_budget.py

## Parent and Omni project replay

A private copy of the delineated fractious-injustice watershed was initialized using the normal Palouse preset with the multi-OFE creation option. Subcatchments generated 145 physical slopes comprising 520 elements, with a 10 m terminal segment on buffered side hillslopes. Build Landuse selected 144 agricultural hillslopes. The Agriculture clone with Reduced N referenced the same 145 slopes, retained every grass toe and changed only eligible cropland. Parent management files were byte-identical before and after the child edit.

Normal project hillslope preparation generated 144 chemistry manifests in each project. The same five-element hillslope ran through the native executable in each for 39 years (14,245 days). Its four cropped elements received 2,185.66 kg N/ha each under Reference N and 1,092.83 under Reduced N over the period. The fifth element was 10 m and received zero applied N in both runs. The paired Forest checker also accepted both 39-year N and P budgets. Executed surface soil conductivity was 1.915 mm/h on the four conventionally tilled elements and retained the SSURGO value of 32.4 mm/h on the grass. [Prepared-project results](project-verification.json)
