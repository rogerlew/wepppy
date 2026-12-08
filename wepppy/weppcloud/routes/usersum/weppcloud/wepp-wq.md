# Prepare WEPP-WQ hillslope inputs

Members of the WEPP-WQ group who have acknowledged Internal access on their Profile can prepare water-quality inputs for continuous hillslope runs. Open **Mods → WEPP-WQ**, then open **WEPP** and find the **WEPP-WQ** section above **Run WEPP**.

1. Check the run or Omni scenario shown in the section.
2. Choose **New hillslope input**, enter the WEPP hillslope ID, and paste the prepared WQ control-file text. Use the WEPP ID assigned to the hillslope. A TOPAZ ID identifies a different numbering system.
3. Place `cropReferenceNumbers.dat` in the manifest directory; it maps the crop names read by Forest to crop database IDs. Stage the referenced crop, pesticide, fertilizer, atmospheric, chemical management and soil chemistry files for the run. Each OFE's management and soil chemistry entries are followed by one line of buried-residue fractions, in surface-to-depth order. For example, `0.25 0.75` allocates 25% and 75% to two active layers. Supply one fraction per active layer summing to one.
4. Choose **Save hillslope input**. To edit an existing entry, select its ID under **Saved hillslope inputs**. **Remove saved input** clears that hillslope's selection.
5. Check the executable in **WEPP Advanced Options → WEPP Exec** before starting a simulation. Saving works before a compatible binary is installed. For beta 5, select **wepp_261204_wqbeta5**. The runner picks the companion hillslope executable. Other users can select that same binary for ordinary WEPP runs.

The worker writes the saved input as `p<ID>.wq` in the scenario's runs directory. Hillslopes without entries run normally. Disabling WEPP-WQ preserves saved settings and turns off manifest selection. A contrast replays the source hillslope passes. Channel water-quality routing and single-storm chemistry are outside this beta.

The [WEPP-WQ beta 5 release report (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/wepp_261204_wqbeta5_release-notes-r1.0.pdf) covers revisions 1–6, including the Palouse management assumptions and the Indiana results before and after calibration. [Publication manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261204_wqbeta5/publication-manifest-r1.0.json).

[WEPP-WQ scientific release report, revision 2.6 (PDF)](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.6.pdf) explains how the team traced the nitrogen imbalance, corrected it and checked the result over 39 years. It also covers the native Windows and Forest nitrate comparisons and field measurements. [Publication manifest](/weppcloud/static/reports/wepp/release-notes/wepp_261201_wqbeta2/publication-manifest-r2.6.json).

## Palouse Agriculture

Ask someone with the Admin role for the **Palouse Agriculture** feature group and acknowledge Internal access on your Profile. Then open **Interfaces** and scroll to the end of **Site Specific Resources**. Under **WEPP-WQ for Palouse Agriculture**, choose **Start Palouse Agriculture run**.

The run map outlines the **Palouse Agriculture boundary**, which encloses the annual cropping, crop–fallow transition, and grain–fallow areas mapped in Agroecological classes (2017). Choose a processing extent that touches or overlaps the outline. The region includes land between the mapped crop areas.

In **Landuse**, choose two, three or five fallow years in ten. Each of these rotations offers no-till, mulch till and conventional till at both Reference N and Reduced N. To compare tillage in **Omni → Agriculture**, select the same rotation and N level for each scenario. Reduced N halves the cereal rate at each application. A project that asks you to refresh its cropland footprint needs a new **Build Landuse** before you run the scenarios. New Palouse Agriculture projects use **wepp_261204_wqbeta5**. Revision 3 improves phosphorus accounting during transfers between soil pools, which matters when comparing small annual changes over a long rotation. Each agricultural hillslope gets its assigned fertilizer schedule. Pasture and other noncropland use the same executable without chemistry. Compare the same hillslope across Agriculture scenarios to see treatment differences.

To update an older comparison, select **wepp_261204_wqbeta5** in **WEPP Advanced Options → WEPP Exec** after the updated matched pair is installed. Revisions 2 and 3 have the same menu name. Rerun the parent from the hillslope step, regenerate its Agriculture scenarios and rerun the comparisons. Beta 3 could route runoff on the wrong date after a non-leap year. The older daily PASS table can also include a month 13 row with duplicated groundwater flow. Rebuilding only the reports leaves the routed results stale. [Beta 5 release notes](../vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md) · [Forest changelog](../vendor/wepp-forest/change-log.md)

In the tillage conductivity beta, a hillslope with generated SSURGO soil keeps its surveyed surface conductivity under no-till. Conventional till uses WEPP’s estimate for the upper 200 mm. Mulch till uses the average of those two values. The mixed spring lentil/winter wheat rotation keeps the surveyed profile. To inspect a treatment, open its hillslope soil file under `wepp/runs/` and look for the Palouse tillage comment with the applied value in mm/h.

**Check the revision for tilled fields.** Through beta 5 revision 4, a drill or chisel could give the soil an extra nitrogen and phosphorus credit for straw the model had already accounted for at harvest. This can also affect no-till where the opener buries straw. With revision 5 or later, rerun the baseline and its scenarios before comparing fertilizer response, yield or nutrient losses. Fertilizer rates and application dates are preserved.

When interpreting nitrogen results, check the time scale and the soil and climate used for comparison. In the 36 regional tillage cases, all 30-year phosphorus budgets closed within tolerance. Twenty nitrogen budgets exceeded tolerance in both revisions 2 and 3. [Beta 5 revision 3 results](../vendor/wepp-forest/release/wepp_261204_wqbeta5_release_notes.md#revision-3)

## Results and supported inputs

The beta2 release prints large sediment yields and supports constant, interpolated, and explicitly listed annual wet deposition. Its uncalibrated plot reconstructions overpredicted several nutrient losses. Treat beta results as experimental.

After a successful run, open `wepp/runs/p<ID>.wq.dailyChemicals.txt` in the run browser for the daily records by OFE and active layer. The companion `.chemgraph.txt` is an empty legacy interface file. Scheduled fertilizer and pesticide inputs are supported. Automatic fertilizer operation 11, changing layer layouts, and different active layer counts between OFEs require further model work. Surface and sediment-bound exports are reported per OFE; watershed outlet chemistry is outside this beta.

## What goes in a hillslope input?

Think of the saved input as a list of files for one hillslope. The crop, pesticide and fertilizer databases describe available materials. The atmospheric file supplies nutrients from wet and dry deposition. For each slope segment (overland flow element, or OFE), its chemical management file specifies applications and its soil chemistry file supplies starting pools and transport parameters. Forest gets rainfall, land management and physical soil from the ordinary WEPP inputs. Stage the chemistry files alongside the saved manifest, or enter paths relative to that directory.

For each OFE, assign the buried residue to the active soil layers in order from the surface down. For example, if tillage incorporates 100 kg/ha of residue into two layers and you enter `0.25 0.75`, they receive 25 and 75 kg/ha respectively. A three-layer OFE with the same burial pattern needs `0.25 0.75 0`. Use your modeled mixing depth to choose these numbers. The declared OFE count and the number of fractions must agree with the hillslope. The run validates those values and opens the referenced files after you select **Run WEPP**. [Developer input contract](https://github.com/rogerlew/wepppy/blob/master/docs/schemas/wepp-wq-contract.md)

## Example control text

This example has one overland flow element (OFE) with two active soil layers. Replace the example filenames with your staged inputs. The reader uses line position, so keep the header lines and their order. For additional OFEs, increase the OFE count and repeat the final six-line block in hillslope order.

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

After daily chemistry interchange, open `wepp/output/interchange/H.wq.daily.parquet` in the parent or scenario run browser. Filter on `wepp_id`, `date`, `ofe_id` and `soil_layer`. Read units from the column metadata. Surface-only quantities are empty on deeper rows. For treatment comparisons join both scenario tables on all four keys and compare the same physical date. The original daily text remains in `wepp/runs`.

## View results on the map

Open **More → GL Dashboard** and expand **Layers → WEPP-WQ** just below **WEPP Event**. Select **Annual nutrient flux**. Choose a measure. **All Years** starts with the mean annual flux. Choose P90, sample standard deviation or percent CV to see how annual flux varies, or pick a single calendar year. Hover over a hillslope to see its value. Gray identifies hillslopes without chemistry. A displayed zero means the model reported zero for that measure. The six choices cover runoff, sediment transport and movement below the soil profile for nitrogen and phosphorus. Values are annual kilograms of the selected nutrient per modeled hillslope hectare.

Use the dashboard's scenario selector to view a treatment. **Compare to Base Scenario** shows base minus treatment. A positive value means less of the selected nutrient flux under that treatment.

Under **Graphs → Omni Scenarios**, choose **WEPP-WQ** to compare scenario distributions. Select the scenarios to include. The count shows how many hillslopes the selected scenarios share. **All Years** compares the same complete years for every scenario. Only the shared hillslopes contribute to the boxes. Anyone with project read access can view these results.
