# Compare crop rotations, tillage, and nitrogen rates in Palouse Agriculture

What would cutting the nitrogen rate on winter wheat save, and how would it change runoff and nutrient losses on the same land? Use **WEPP-WQ for Palouse Agriculture**, the water-quality version of the Water Erosion Prediction Project model, to compare management choices on dryland cropland. You can change the number of fallow years, the tillage system, or the nitrogen (N) program. The project run represents your starting management. An Agriculture scenario applies an alternative to the same mapped cropland, so you can compare outcomes on the same hillslopes under the same weather.

This guide uses a spring lentil and winter wheat rotation to compare **Reference N** with **Reduced N**. Have your field history handy to check the model’s starting rotation. A local fertilizer quote and wheat price are useful when you interpret the costs.

## Start a project and delineate your watershed

1. Ask an administrator for access to **Palouse Agriculture** and acknowledge Internal access on your **Profile**. The interface is an internal beta.
2. On **Interfaces**, find **WEPP-WQ for Palouse Agriculture** under **Site Specific Resources**. Choose **Start Palouse Agriculture run**. The project map opens with the Palouse Agriculture boundary visible.
3. Choose a processing extent that touches or overlaps the boundary. Delineate the channels, select your outlet, and build the subcatchments. Check that the resulting watershed drains to your intended outlet. The regional outline includes land between crop areas. You will identify the cropland in the next step. [Channel and watershed delineation guide](../../../weppcloud/routes/usersum/weppcloud/wbt-channel-delineation.md)

## Check the cropland and its starting rotation

1. In **Landuse**, choose **Determine per hillslope** to use the National Land Cover Database. If you have a corrected landcover raster, choose **Upload landcover map** and choose **palouse-agriculture** under **Select management mapping**. The upload supplies landcover for the whole watershed. Code 82 marks generic cultivated crops, 81 marks pasture/hay, and an explicit crop treatment code preserves that assignment.
2. Choose **Build Landuse**. Check the landuse summary for the assigned treatments and the share of the watershed each covers. The dominant landcover on each modeled hillslope determines its source class.
3. To check the starting rotation, open **Layers → Overlays → Agroecological classes (2017)** on the run map. The map summarizes cropping from 2007 through 2017. Switching the overlay on or off changes the display. Compare what it shows with the field’s planting and fallow history. [Read the agroecological map legend](../../../weppcloud/routes/usersum/weppcloud/palouse-agroecological-classes.md)

The model counts eligible map pixels on generic cropland inside the watershed. The most frequent class sets **one starting rotation for all generic cropland hillslopes**, with Reference N. Fallow means a year without a harvested crop.

| Most frequent historical class | Starting crop rotation |
| --- | --- |
| Annual Crop | Spring lentil and winter wheat in alternating years. Lentil uses no-till and wheat uses mulch till. |
| Annual Crop Fallow Transition | Winter wheat and spring barley, with three fallow years in ten. Starts with no-till. |
| Grain Fallow | Winter wheat alternating with fallow, or five fallow years in ten. Starts with no-till. |

A tie or no eligible pixels on generic cropland gives the annual lentil–wheat rotation. Both stable and dynamic classes count. The map describes historical cropping frequency. Field records are the better source for an individual field’s tillage.

## Set the starting management and run WEPP

Each crop treatment bundles the crop sequence, field operations, and dated fertilizer applications. For two fallows in ten, the five-year sequence is winter wheat, spring barley, spring lentil, spring barley, then fallow. Each two-, three-, or five-fallow rotation offers no-till, mulch till, and conventional till at both N levels. The separate **Wheat/barley/fallow** treatment repeats every three years and also offers all three tillage choices at either N level. To compare tillage, keep the rotation and N level the same. Tillage changes residue handling and, on supported soils, how readily water enters the surface.

1. In the **Landuse** summary, choose a treatment on a row and select **Apply Mapping Edits** to change every hillslope currently assigned to that row.
2. For an individual change, open **Modify Landuse**. Select hillslopes on the map using **Enable selection mode**, or enter their IDs in **TOPAZ IDs**. Choose the treatment in **Select landuse** and select **Modify Landuse**. Check the updated assignments before building soils.
3. Choose **Build Soils** after the landuse edits. In **Climate**, choose the weather source and simulation period for the comparison, then select **Build Climate**.
4. Select **Run WEPP**. Wait for the project run results before starting the scenarios. The selected crop treatments supply the fertilizer schedule for each agricultural hillslope.

## Run the Reference N and Reduced N scenarios

1. In the parent project, open **Omni Scenarios** and choose **Add scenario**. Select **Agriculture**.
2. Under **Rotation / tillage / fertilizer**, choose the spring lentil (no-till) and winter wheat (mulch till) treatment with **Reference N**.
3. Add a second **Agriculture** scenario and choose the same rotation with **Reduced N**. Winter wheat receives 90 or 45 lb of actual N per acre, respectively. Lentils receive zero fertilizer N in both. Application dates, placement and field operations match.
4. Choose **Run Omni**. After the scenarios finish, open **Agriculture scenario comparison** in the parent’s **Omni Scenario Results**.

Each scenario treats the hillslopes identified as cropland at **Build Landuse**, including explicit crop treatments in a landcover upload. Later edits to a hillslope’s management change the project baseline. For example, a hillslope originally mapped as pasture that you changed to wheat keeps that baseline assignment in both scenarios. To correct which hillslopes receive the alternative, correct the landcover source and rebuild.

## Read costs and losses on the same area

Open **Scenarios to compare**. Leave the two wheat–lentil scenarios checked, clear the project run and any other alternatives, and choose **Apply selection**. Set **Reference scenario** to the Reference N treatment. Check the matched agricultural area and common complete years before reading differences. Positive savings or reductions mean the alternative costs less or loses less than the selected reference. Tables give the values plotted in the figures. [Agriculture comparison report help](../omni/ENDUSER.md#compare-agriculture-scenarios)

### Fertilizer cost

Use the price per pound or kilogram of actual N. At an illustrative $1.19/lb N, cutting 45 lb N/acre saves **$53.55 per treated wheat acre**. With a zero-N lentil year, that averages **$26.78 per acre per year** over a complete two-year rotation. An editor can preview a local **Nitrogen fertilizer price** and choose **Save price** to share it with the project. In **Wheat price (optional)**, entering $7.00/bushel shows that the higher rate would need about **7.65 additional bushels per treated wheat acre** to cover the extra fertilizer. This is a material-cost threshold. Compare it with local yield records when judging whether the extra N would pay.

### Runoff and sediment

Runoff is the average annual depth of water leaving the matched hillslopes, for example in mm/year. Sediment yield is the mass of sediment delivered from the hillslope per unit area per year. Soil can erode and settle again before reaching the bottom. Open **GL Dashboard** to explore differences by hillslope.

### Water quality

Read nitrogen and phosphorus separately for surface runoff, material carried with sediment, and losses below the soil profile. These are modeled annual masses per agricultural area, for example kg/ha/year. A lower N rate can reduce crop cover and increase sediment-associated losses. Stream concentrations require additional information on routing, flow and measured water quality.

## Check unexpected results and limits

- **The starting rotation differs from field records.** Check the watershed boundary, source landcover, and historical class. Use a management edit to change the rotation, or a corrected landcover raster if the cropland itself is in the wrong place.
- **Omni asks for a fresh cropland footprint.** Run **Build Landuse** with the intended source and check assignments again. Rebuild soils and rerun the project before running the Agriculture scenarios.
- **A comparison value is unavailable.** Check that both scenarios finished and have results for the same agricultural hillslopes and complete years. An unavailable value means the report lacks comparable data. A displayed zero is a modeled value.
- **The modeled yield or nutrient loss looks surprising.** In 216 model runs covering 18 fallow treatments across 12 climate and soil combinations, long-term mean runoff and delivered sediment increased from no-till through mulch till to conventional till in all 72 matched comparisons. Individual years sometimes reversed that order, and modeled cereal yields were low even at Reference N. Use local yield records, soil tests and observations of runoff and erosion before applying a modeled difference to a field decision. [Regional study and yield interpretation](https://github.com/rogerlew/wepppy/blob/master/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/interpretation.md)
- **You are reopening an older run.** Earlier releases could count nutrients in buried straw twice. Rebuild the parent and scenarios on the corrected release before interpreting fertilizer response. [Palouse water-quality guidance for older runs](../../../weppcloud/routes/usersum/weppcloud/wepp-wq.md#palouse-agriculture)
