# Model hillslope water quality with WEPP-WQ

WEPP-WQ is the water-quality version of the Water Erosion Prediction Project. It estimates how much nitrogen and phosphorus leaves a hillslope in runoff, travels with eroded sediment, or moves below the soil profile. Use it to compare how a change in management affects those losses over several years. The results describe the modeled hillslope. Estimating concentrations at a stream monitoring station also requires flow, routing, and observations.

For hillslope delivery to the watershed outlet under fixed concentration assumptions, see [Pollutants](wepp-pollutants.md). Pollutants and WEPP-WQ calculate nitrogen and phosphorus independently. Adding their results can double-count a load.

## Palouse Agriculture

In a **Palouse Agriculture** project, the crop treatment you select in **Landuse** supplies the fertilizer schedule. Run the project, then use **Omni Scenarios → Agriculture** to compare treatments. Both Palouse Agriculture presets use **wepp_forest_rs_261222** and prepare schema 1 TOML inputs. For an existing project with 261221, 261220, 261219 or a retired beta selected, choose **wepp_forest_rs_261222** under **WEPP Advanced Options → WEPP Exec**. Rerun the hillslopes and watershed together before comparing scenarios. The Palouse guide walks you through a wheat–legume comparison and shows how to read the cost and nutrient results. [Compare rotations, tillage, and nitrogen rates in Palouse Agriculture](../../../../nodb/mods/palouse_ag/ENDUSER.md)

## View results on the map

1. After the run finishes, open **More → GL Dashboard**. Under **Layers → WEPP-WQ**, select **Annual nutrient flux**. A flux here is the mass of nutrient leaving by one pathway per year.
2. Under **Measure**, choose a nutrient pathway. For example, **Nitrate-N in surface runoff** shows where runoff carries nitrogen in the form of nitrate. Values are kilograms of the selected nutrient per hectare of modeled hillslope per year.
3. Choose **All Years** for the default mean over complete years, or select a calendar year. On the map, point to a hillslope to read its annual value. A displayed zero is a modeled zero. A hillslope with no chemistry result has no value for that measure. You can also look up daily results by hillslope ID in the [run output files](#results-and-supported-inputs).
4. To compare a treatment with the project run, select the scenario and choose **Compare to Base Scenario**. For a single year or the annual mean, a positive difference means the treatment lost less through that pathway. Under **Graphs → Omni Scenarios → WEPP-WQ**, you can compare the distribution across hillslopes. The count gives the number of hillslopes shared by the selected scenarios.

For year-to-year variation, the map also offers the 90th percentile (P90), sample standard deviation, and coefficient of variation (CV, expressed as a percentage of the mean). For standard deviation or CV, a positive difference means the treatment varied less from year to year. Anyone with read access to the project can view the results.

## Prepare your own hillslope inputs

Use the manual **WEPP-WQ** editor when you have chemical management and soil chemistry files for specific hillslopes in a continuous WEPP run. You need access to the **WEPP-WQ** group and the current Internal acknowledgment on your **Profile**.

1. Open **Mods → WEPP-WQ**, then find **WEPP-WQ** in the **WEPP** panel. Check the project or Omni scenario shown there.
2. Choose **New hillslope input**. Enter the **WEPP hillslope ID** and paste the control text that lists the files for that hillslope. WEPP and TOPAZ use different hillslope numbers. [Find the WEPP hillslope ID](wepp-model.md#topaz-ids-and-wepp-ids)
3. Place the referenced files where the model can read them. When preparing the run, WEPPcloud writes the control file to `wepp/runs/p<ID>.wq` in the selected project or scenario. Relative paths start in that file’s directory. Put `cropReferenceNumbers.dat` there as well so the model can match crop names to the crop database. Use regular files within `wepp/runs`. Avoid links, parent directory paths and filenames reserved for WEPP controls or outputs. With WEPP-WQ enabled, a full Rust run keeps the files listed in your saved inputs and the crop reference file. Keep your own copy of the source files before disabling WEPP-WQ or removing a saved input.
4. Choose **Save hillslope input**. Its ID appears under **Saved hillslope inputs**, where you can select it to make changes. **Remove saved input** removes the selection for that hillslope. Turning off the module keeps the saved settings.
5. In **WEPP Advanced Options → WEPP Exec**, select the water-quality executable **wepp_forest_rs_261222** and choose **Run WEPP**. The model checks the listed files and soil layers when the run starts. Hillslopes without a saved input still produce ordinary WEPP results.

## What goes in a hillslope input?

Supply the crop, pesticide, and fertilizer databases, plus a file for nutrients deposited from the atmosphere. For each hillslope segment, called an **overland flow element (OFE)**, supply the chemical management file with its application schedule and the soil chemistry file with its starting nutrient amounts and transport settings.

The hillslope control (.wq) and soil chemistry (.chm) require schema 1 TOML. Replace saved positional controls and chemistry files before rerunning. The .chmmgt schedule keeps its existing format.

## Example control text

This .wq puts all buried residue in the first of three layers. Supply one numbered [[ofe]] table per segment.

```toml
schema_version = 1

[files]
crop_database = "crop"
pesticide_database = "pest"
fertilizer_database = "fert"
atmospheric_deposition = "air"

[denitrification]
model = "stock"
stock_rate = 0.8
soiln_rate = 0.0006

[[ofe]]
id = 1
management = "manage"
soil_chemistry = "p1.chm"
buried_residue_fractions = [1, 0, 0]
```

The corresponding p1.chm can use native initialization throughout:

```toml
schema_version = 1
[parameters]
rtn = 0.02
rtof = 0.5
```

## Results and supported inputs

For daily results, open `wepp/output/interchange/H.wq.daily.parquet` in the run browser. Forest writes this file directly. Use hillslope rows for whole-hillslope totals. Keep OFE and layer records separate when a custom input requests them. Read units from the column metadata and treat missing measurements as unavailable.

WEPPcloud requests daily nitrogen and phosphorus in runoff, sediment and vertical transport. Forest also writes a diagnostic CSV next to the staged hillslope input. The model supports continuous hillslope chemistry. Single-storm chemistry and channel water-quality routing are outside this workflow.

## Model studies

The beta 6 report explains soil temperature, crop uptake, denitrification and the multi-site calibration. [WEPP-WQ beta 6 release report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf)

The beta 5 study describes Palouse management assumptions and compares modeled losses with measurements at an Indiana site before and after calibration. [WEPP-WQ beta 5 release report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/wepp_261204_wqbeta5_release-notes-r1.0.pdf) · [Beta 5 report files and checksums](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/publication-manifest-r1.0.json)

The beta 2 study traces nitrogen through a 39-year simulation and compares simulated nutrient losses with field measurements. [WEPP-WQ scientific release report, revision 2.6 (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.6.pdf) · [Beta 2 report files and checksums](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/publication-manifest-r2.6.json)
