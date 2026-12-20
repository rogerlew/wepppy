# Track pollutants from hillslopes to the outlet

Use **Pollutants** to estimate how much of a constituent leaves hillslopes and reaches the watershed outlet. You can also map which hillslopes supply the most mass and where their sediment accumulates in channels.

For example, if runoff carries 0.5 mg/L of nitrate as nitrogen, how much nitrogen would a storm deliver? At 100 m³ of runoff a hill supplies 0.05 kg of nitrogen. Channel storage and losses can change how much arrives at the outlet and when.

## Set up a run

1. Open [WEPP Advanced Options](wepp-advanced-options.md). Under **WEPP Exec**, select a version that offers Pollutants, such as `wepp_forest_rs_261222`. Use a continuous watershed project. Under **WEPP UI**, select **Run hourly seepage**. Changing the water balance can change runoff and sediment too. Keep it consistent across comparisons.
2. Expand **Pollutants**. **Run pollutants** starts unchecked. You can build or revise the list while it is off.
3. Choose **Add constituent**. Pick one of 19 examples or **Custom**. For Custom, supply a unique, case-sensitive ID and a descriptive name including the reporting basis, such as `NO3_N_local` and “Nitrate as nitrogen”.
4. Enter all four concentrations. Use zero to exclude a pathway. A blank is an unfinished value. When **Run pollutants** is checked, every constituent in the list runs. Use **Remove** beside a constituent to drop it.
5. Check **Run pollutants** and run WEPP, including the hillslopes. An accepted full run or **Prep Only** saves your list, even an unfinished list when the checkbox is off. Editing the form alone does not save it. Prep Only creates inputs without producing new results.

Older executables may offer **Phosphorus** instead. WEPPcloud keeps the two sets of inputs separate. Returning to a supported executable after switching away requires checking **Run pollutants** again. A watershed-only run reuses the hillslope passes. Regenerate the hillslopes to apply new concentrations.

## Choose concentrations

| Input | What to enter | Contribution from a hillslope |
| --- | --- | --- |
| Surface runoff | Dissolved concentration in mg/L | Surface runoff in m³ × concentration ÷ 1,000 |
| Subsurface lateral flow | Dissolved concentration in mg/L, including tile flow | Lateral plus tile flow in m³ × concentration ÷ 1,000 |
| Baseflow | Dissolved concentration in mg/L | Baseflow in m³ × concentration ÷ 1,000 |
| Sediment | Mass per kg of dry sediment in mg/kg | Exported sediment in kg × concentration ÷ 1,000,000 |

Each contribution is in kilograms. For example, 200 kg of exported sediment at 1,000 mg/kg carries 0.2 kg of the constituent. When you specify sediment-bound mass, use a dissolved measurement for the water fields. Using an unfiltered whole-water measurement there can count some mass twice.

**Calibrate the examples with local measurements.** The [example sources and assumptions](../../../../../docs/adrs/ADR-0184-pollutant-examples.md) include solver examples, measurements from a Swedish field and burned soil used as a proxy for sediment. Some examples set entire pathways to zero because data were unavailable. A zero in an example is a modeling choice.

Each row is an independent tracer. The phosphate and total phosphorus examples come from different sources. The example phosphate concentration in runoff exceeds the example total phosphorus value. Do not add those results or infer a phosphorus balance from them. Use measurements with a common sampling period, filtration method and mass basis to compare fractions of a nutrient.

## Choose between Pollutants and WEPP-WQ

Pollutants holds concentrations fixed for each hill. A treatment can change the water or sediment export without changing those concentrations. The model does not simulate chemical reactions, nutrient depletion, plant uptake or exchange between dissolved and sediment-bound forms.

Use **WEPP-WQ** to study how management, fertilizer, soil pools and plant uptake affect nitrogen and phosphorus losses from hillslopes. Both models can run together. A pollutant row named TP or NO3_N uses your four concentrations independently of WEPP-WQ. Do not add the two estimates together. Match the hillslope boundary, period, area and reporting basis before comparing them.

## Read the Pollutant Report

Open **WEPP Run Reports → Pollutant Report** and choose a constituent. Drag across the small overview below the graph or set **From** and **Through**. Choose **Reset dates** to see the full run again.

- **Delivery** shows daily mass reaching the outlet in kg/day or lb/day. Total delivery is the sum carried in water and on sediment.
- **Concentration** shows the dissolved and total daily concentrations in mg/L or ppm. Total includes the sediment-bound mass. WEPP divides the daily mass in kg by all outlet discharge in m³ and multiplies by 1,000. A gap on a dry day means concentration is undefined. A daily value cannot resolve a short storm peak.

Use **Change Units** to update the graph, its hover values and the table. Daily delivery and period totals share the mass preference. Annual averages have their own mass per year preference. Model inputs and downloaded Parquet files keep their original units.

The table below the graph includes every constituent. **Period total** sums delivery over the full run. **Annual average** divides that total by the number of modeled calendar years. Changing the graph dates leaves the table unchanged.

Channel runoff contributes water and can dilute the tracer. Fresh channel erosion supplies sediment with no new pollutant mass. A reach can store and later release material from hillslopes. Some hillslope baseflow may never enter the channel network. These results estimate the hillslope contribution. A sample collected at the outlet may include other sources.

## Map annual results

Open **More → GL Dashboard → Layers → Pollutants**. Select a constituent, a hillslope or channel layer, a measure and a year. Point to a feature for its value.

| Question | Measure to use |
| --- | --- |
| Which hills supply the most mass? | Hillslope **Total export** in kg. Use **Total yield** in kg/ha to compare differently sized hills. Water and sediment components show how the mass traveled. |
| How much passes through a reach? | Channel **Total export**, **Dissolved export** or **Particulate export** in kg. Summing connected reaches counts upstream mass repeatedly. Use the outlet report for watershed delivery. |
| Where did sediment accumulate? | Channel **Change in hillslope sediment in bed** in kg. Positive values indicate net accumulation. Negative values indicate net removal. A change of zero can include both deposition and pickup. |
| How much remains in the bed? | **Year-end hillslope sediment in bed** shows the mass of hillslope sediment remaining at year end. It does not measure retained pollutant or gross deposition. |

Discharge in m³ and the two sediment measures describe the reach and stay the same when you switch constituents.

For **All Years**, use **Statistic** to show the mean, discrete 90th percentile, sample standard deviation or coefficient of variation (CV). The last two require at least two years. CV expresses standard deviation as a percentage of the mean and is unavailable for a zero mean or signed sediment change. An absent value differs from a modeled zero.

## Use different concentrations on individual hills

1. Enable pollutants and choose **Prep Only**. Follow the [Bootstrap guide](bootstrap.md) to obtain the prepared inputs.
2. Find the file by WEPP hillslope ID. For hill 2, open `wepp/runs/p2.pollutants.toml`. Find the constituent by ID. For example, change `surface_mg_l = 0.5` to `surface_mg_l = 1.0` to double that hill’s contribution from surface runoff. Other pathways keep their concentrations.
3. Change only the four concentration values as needed. Keep the same IDs and names across all hills. Leave the protected `.run.toml` files alone.
4. Commit and push the edits, select that commit in WEPPcloud and choose **Run without prep**. The run reads the selected files. Unsaved form values do not override them.

A full run or Prep Only regenerates the files from your project list. Commit or restore uncommitted edits first. **Cancel the replacement prompt to keep using spatial inputs**, including when turning pollutants off. Confirm only when you intend to replace them.

Set up **Omni** in the parent project. Scenarios inherit the parent run’s concentrations for each hill. Contrasts use the hills selected from those runs. After changing the list or spatial values, rerun the baseline and dependent scenarios before rebuilding contrasts.

## Find the output files

In the completed run, open `wepp/output/interchange/`. The same file names apply inside completed scenarios and contrasts.

| File | One row per constituent and… |
| --- | --- |
| `pollutant.outlet.parquet` | Day at the watershed outlet |
| `pollutant.hill.parquet` | Hillslope and calendar year |
| `pollutant.channel.parquet` | Channel and calendar year |

If the link is missing, check that you selected the correct run, enabled pollutants, regenerated the hillslopes and completed watershed routing. If you edited files in Bootstrap, check the selected commit before running again. [WEPP Run Results](wepp-run-results.md) describes the other reports.
