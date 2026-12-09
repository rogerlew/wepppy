# Model hillslope water quality with WEPP-WQ

WEPP-WQ is the water-quality version of the Water Erosion Prediction Project. It estimates how much nitrogen and phosphorus leaves a hillslope in runoff, travels with eroded sediment, or moves below the soil profile. Use it to compare how a change in management affects those losses over several years. The results describe the modeled hillslope. Estimating concentrations at a stream monitoring station also requires flow, routing, and observations.

## Palouse Agriculture

In a **Palouse Agriculture** project, the crop treatment you select in **Landuse** supplies the fertilizer schedule. Run the project, then use **Omni Scenarios → Agriculture** to compare treatments. The project prepares the water-quality inputs for you. The Palouse guide walks you through a wheat–lentil comparison and shows how to read the cost and nutrient results. [Compare rotations, tillage, and nitrogen rates in Palouse Agriculture](../../../../nodb/mods/palouse_ag/ENDUSER.md)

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
3. Place the referenced files where the model can read them. When preparing the run, WEPPcloud writes the control file to `wepp/runs/p<ID>.wq` in the selected project or scenario. Relative paths start in that file’s directory. Put `cropReferenceNumbers.dat` there as well so the model can match crop names to the crop database.
4. Choose **Save hillslope input**. Its ID appears under **Saved hillslope inputs**, where you can select it to make changes. **Remove saved input** removes the selection for that hillslope. Turning off the module keeps the saved settings.
5. In **WEPP Advanced Options → WEPP Exec**, select the water-quality executable **wepp_261204_wqbeta5** and choose **Run WEPP**. The model checks the listed files and soil layers when the run starts. Hillslopes without a saved input still produce ordinary WEPP results.

## What goes in a hillslope input?

Supply the crop, pesticide, and fertilizer databases, plus a file for nutrients deposited from the atmosphere. For each hillslope segment, called an **overland flow element (OFE)**, supply the chemical management file with its application schedule and the soil chemistry file with its starting nutrient amounts and transport settings.

After each segment’s soil chemistry filename, enter the share of buried crop residue assigned to each active soil layer, starting at the surface. Use one fraction per layer. The fractions must add to one. For example, `0.25 0.75` places 25% of the buried residue in the first layer and 75% in the second. If a third layer receives none, enter `0.25 0.75 0`.

## Example control text

This example describes one hillslope segment with two active soil layers. Replace the example filenames with your own. Keep the header lines and their order because the model reads each entry by its position. For additional segments, update the OFE count and repeat the final six lines for each segment in hillslope order.

```text
WEPP-WQ
Continuous hillslope
Chemical input files
Crop, pesticide and fertilizer databases
One filename per line
Database filenames follow
crop.dat
pest.dat
fert.dat
Atmospheric deposition
One filename
Atmospheric filename follows
atmosphere.dat
Hillslope configuration
Number of OFEs
OFE count follows
1
OFE 1
Management, soil chemistry and residue fractions
OFE inputs follow
management-1.dat
soil-chemistry-1.dat
0.25 0.75
```

## Results and supported inputs

For daily values, open `wepp/runs/p<ID>.wq.dailyChemicals.txt` in the run browser. Replace `<ID>` with the WEPP hillslope number. Each record identifies the hillslope segment and active soil layer.

For analysis across hillslopes, open `wepp/output/interchange/H.wq.daily.parquet` after the run has converted its daily outputs. When comparing scenarios, match `wepp_id`, `date`, `ofe_id`, and `soil_layer` so that both values describe the same place and day. Read units from the column metadata. Quantities reported only at the surface have empty cells on deeper rows.

This beta supports scheduled fertilizer and pesticide applications in continuous hillslope runs. Use the same number of active soil layers in every segment throughout the run. Automatic fertilizer applications, single-storm chemistry, and channel water-quality routing are outside the supported workflow. Check modeled nutrient losses against local observations before using them for a field decision. [Detailed input-file requirements](https://github.com/rogerlew/wepppy/blob/master/docs/schemas/wepp-wq-contract.md)

## Model studies

The beta 5 study describes Palouse management assumptions and compares modeled losses with measurements at an Indiana site before and after calibration. [WEPP-WQ beta 5 release report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/wepp_261204_wqbeta5_release-notes-r1.0.pdf) · [Beta 5 report files and checksums](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/publication-manifest-r1.0.json)

The beta 2 study traces nitrogen through a 39-year simulation and compares simulated nutrient losses with field measurements. [WEPP-WQ scientific release report, revision 2.6 (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.6.pdf) · [Beta 2 report files and checksums](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/publication-manifest-r2.6.json)
