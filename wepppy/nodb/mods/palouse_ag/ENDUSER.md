# Compare crop rotations, tillage, and nitrogen rates in Palouse Agriculture

**Palouse Agriculture** is a WEPPcloud interface for modeling dryland farming in a watershed. It uses the water-quality version of the Water Erosion Prediction Project (WEPP-WQ) to estimate runoff, sediment delivery, and nitrogen and phosphorus losses from hillslopes. To choose a starting rotation, the interface uses the USDA Agricultural Research Service’s agroecological classes, mapped by the Cook Agronomy Farm Long-Term Agroecosystem Research (LTAR) site. You can compare that rotation with another, or keep it and change tillage or fertilizer.

**What does WEPP-WQ track?** As crop residues and soil organic matter decompose, they release nutrients that crops can take up. The model tracks nitrogen and phosphorus supplied by fertilizer, nitrogen fixed by legumes, and nitrogen returned to the atmosphere through denitrification. Alongside grain yield (bu/ac), runoff depth and sediment delivery, you can compare how much nitrogen and phosphorus leaves each hillslope dissolved in runoff, attached to sediment, or in water moving below the soil profile. The annual nutrient maps report each pathway in kg of nutrient per hectare per year. [WEPP-WQ results and map guide](../../../weppcloud/routes/usersum/weppcloud/wepp-wq.md)

**Using an (Un)Disturbed interface without WEPP-WQ?** The US Disturbed management map offers its own winter wheat–spring barley–field pea rotation under conventional tillage, mulch tillage and no-till. Its standard-WEPP study reports grain yield, runoff, on-site erosion and sediment delivery for those three managements. [Annual crop results for the (Un)Disturbed interfaces](../../../weppcloud/routes/usersum/vendor/wepppy-palouse/docs/work-packages/20261211_disturbed_palouse_annual/artifacts/report.md)

This guide compares two nitrogen (N) rates for winter wheat grown in rotation with spring legumes. How much would cutting the wheat rate save per acre, and how would modeled nutrient losses change on the same land? Bring field records to check the starting management, and a local fertilizer quote and wheat price to interpret the costs.

## Start a project and delineate your watershed

1. Ask an administrator for access to **Palouse Agriculture** and acknowledge Internal access on your **Profile**. The interface is an internal beta.
2. On **Interfaces**, find **WEPP-Forest-WQ for Palouse Agriculture** under **Site Specific Resources**. Choose **Start Palouse Agriculture run** for one OFE per hillslope or **Start Palouse Agriculture Multiple OFE run** to model a toe buffer. The project map opens with the Palouse Agriculture boundary visible.
3. Choose a processing extent that touches or overlaps the boundary. Delineate the channels, select your outlet, and build the subcatchments. Check that the resulting watershed drains to your intended outlet. The regional outline includes land between crop areas. You will identify the cropland in the next step. [Channel and watershed delineation guide](../../../weppcloud/routes/usersum/weppcloud/wbt-channel-delineation.md)

## Check the cropland and its starting rotation

**Which hillslopes are dryland cropland?** With the National Land Cover Database (NLCD), Palouse Agriculture treats a hillslope as dryland cropland when **Build Landuse** assigns it **class 82 (Cultivated Crops)** as its dominant (most common) landcover class. With NLCD, Omni Agriculture applies scenario changes only to hillslopes where class 82 was dominant at that build. A hillslope dominated by class 81 (Pasture/Hay), for example, keeps its project management in every scenario.

1. In **Landuse**, choose **Determine per hillslope** to use NLCD. If you have a corrected landcover raster, choose **Upload landcover map** and select **palouse-agriculture** under **Select management mapping**. An upload supplies landcover for the entire watershed. It can use class 82 or an explicit Palouse crop treatment code. Hillslopes dominated by an explicit crop code keep that starting treatment and also take part in Agriculture scenarios.
2. Select **Build Landuse**. Check the assigned treatments and the percentage of the watershed each covers in the landuse summary.
3. On the run map, open **Layers → Overlays → Agroecological classes (2017)** to compare the historical cropping pattern with your field records. Turning on the overlay changes the display only. [Read the agroecological map legend](../../../weppcloud/routes/usersum/weppcloud/palouse-agroecological-classes.md)

**Which rotation does class 82 start with?** The USDA-ARS Cook Agronomy Farm LTAR agroecological classes describe how often land in the region was cropped or left fallow from 2007 through 2017. WEPPcloud counts eligible agroecological classes on class 82 land inside your watershed. The most frequent class sets **one starting rotation for all hillslopes dominated by class 82**, with Reference N. A fallow year has no harvested crop.

| Most frequent historical class | Starting crop rotation |
| --- | --- |
| Annual Crop | Winter wheat, spring barley, then field pea. Starts with conventional tillage and Reference N. |
| Annual Crop Fallow Transition | Winter wheat and spring barley, with three fallow years in ten. Starts with no-till. |
| Grain Fallow | Winter wheat alternating with fallow, or five fallow years in ten. Starts with no-till. |

A tie or no eligible pixels on generic cropland gives the same annual wheat–barley–pea treatment. Both stable and dynamic classes count. The map describes historical cropping frequency. Field records are the better source for an individual field’s tillage. For modeled runoff, sediment delivery, grain yields, and nutrient losses across annual and fallow rotations, tillage systems, and fertilizer rates, see the [Palouse Agriculture regional study report](../../../weppcloud/routes/usersum/vendor/wepppy-palouse/docs/work-packages/20261210_palouse_beta6_integration/artifacts/regional/report.md).

## Set the starting management and run WEPP

For annual wheat–barley–pea, choose conventional tillage, mulch till, or no-till. Reference N applies 90 lb N/acre to wheat after pea and 60 to barley after wheat. Reduced N applies 45 and 30, respectively. Pea receives no direct fertilizer N. The mixed-tillage wheat–legume pair used in the example below is also available.

Each crop treatment bundles the crop sequence, field operations, and dated fertilizer applications. For two fallows in ten, the five-year sequence is winter wheat, spring barley, spring legume, spring barley, then fallow. Each two-, three-, or five-fallow rotation offers no-till, mulch till, and conventional till at both N levels. The separate **Wheat/barley/fallow** treatment repeats every three years and also offers all three tillage choices at either N level. To compare tillage, keep the rotation and N level the same. Tillage changes residue handling and, on supported soils, how readily water enters the surface.

1. In the **Landuse** summary, choose a treatment on a row and select **Apply Mapping Edits** to change every hillslope currently assigned to that row.
2. For an individual change, open **Modify Landuse**. Select hillslopes on the map using **Enable selection mode**, or enter their IDs in **TOPAZ IDs**. Choose the treatment in **Select landuse** and select **Modify Landuse**. Check the updated assignments before building soils.
3. Choose **Build Soils** after the landuse edits. In **Climate**, choose the weather source and simulation period for the comparison, then select **Build Climate**.
4. Select **Run WEPP**. Wait for the project run results before starting the scenarios. The selected crop treatments supply the fertilizer schedule for each agricultural hillslope.

## Run the Reference N and Reduced N scenarios

1. In the parent project, open **Omni Scenarios** and choose **Add scenario**. Select **Agriculture**.
2. Under **Rotation / tillage / fertilizer**, treatments are listed alphabetically by description. Choose the spring legume (no-till) and winter wheat (mulch till) treatment with **Reference N**.
3. Add a second **Agriculture** scenario and choose the same rotation with **Reduced N**. Winter wheat receives 90 or 45 lb of actual N per acre, respectively. Legumes receive zero fertilizer N in both. Application dates, placement and field operations match.
4. Choose **Run Omni**. After the scenarios finish, open **Agriculture scenario comparison** in the parent’s **Omni Scenario Results**.

Omni uses the original cropland selection from **Build Landuse** for both scenarios. For example, if you change an NLCD pasture hillslope to wheat in **Modify Landuse**, it keeps that wheat treatment in both scenarios. To change which hillslopes receive the alternative, correct the source landcover and rebuild.

### Comparing treatments with a toe buffer

1. On **Interfaces**, choose **Start Palouse Agriculture Multiple OFE run**. This option divides a hillslope into sections called overland flow elements (OFEs), so you can manage the crop and the toe buffer separately.
2. In the parent project’s **Subcatchments** control, select **Apply buffers**. Set **Target buffer length (m)** to the distance runoff travels through the strip, then build the subcatchments. The buffer occupies the foot of each eligible side hillslope. If the hillslope is shorter than the requested length, the buffer covers the entire hillslope.
3. In **Landuse → Select landuse for buffer**, choose the strip’s cover. The default, **Established perennial grass filter strip**, represents existing bromegrass with no mowing, grazing, tillage, or fertilizer applications.
4. Finish setting up the parent project and select **Run WEPP**. In **Omni Scenarios**, add an **Agriculture** scenario for each crop treatment you want to compare, then select **Run Omni**. Each scenario inherits the parent’s buffer cover, OFE count, and OFE lengths. The crop rotation, tillage, and fertilizer apply only to cropland upslope of the buffer.
5. Open **Agriculture scenario comparison** to compare treatments at that buffer length. Fertilizer costs use cropped acres. Runoff, sediment, and water-quality results use the full matched hillslope area, including the buffer.
6. To compare buffer lengths, repeat the setup in a separate parent project for each length, for example 10 m and 20 m. Keep the watershed, buffer cover, climate, soils, and crop treatment the same across projects.

See how the 10 m and 20 m grass strips affected modeled runoff, soil loss, and sediment leaving the hillslope in the [Palouse toe buffer validation study](../../../weppcloud/routes/usersum/vendor/wepppy-palouse/docs/investigations/2026-12-09-palouse-filter-strips/report.md).

## Read costs and losses on the same area

The comparison report is in beta. Feedback is welcome, especially if a treatment label is unclear or a result differs from what you see in the field. Include the treatments you compared, the reporting years, and the value and units in question. [Contact details for the WEPPcloud team](../../../weppcloud/routes/usersum/weppcloud/user-guide.md#help-and-feedback)

Open **Scenarios to compare**. Leave the two wheat–legume scenarios checked, clear the project run and any other alternatives, and choose **Apply selection**. Set **Reference scenario** to the Reference N treatment. Check the matched agricultural area and common complete years before reading differences. Positive savings or reductions mean the alternative costs less or loses less than the selected reference. Tables give the values plotted in the figures. [Agriculture comparison report help](../omni/ENDUSER.md#compare-agriculture-scenarios)

### Fertilizer cost

Use the price per pound or kilogram of actual N. At an illustrative $1.19/lb N, cutting 45 lb N/acre saves **$53.55 per treated wheat acre**. With a zero-N legume year, that averages **$26.78 per acre per year** over a complete two-year rotation. An editor can preview a local **Nitrogen fertilizer price** and choose **Save price** to share it with the project. In **Wheat price (optional)**, entering $7.00/bushel shows that the higher rate would need about **7.65 additional bushels per treated wheat acre** to cover the extra fertilizer. This is a material-cost threshold. Compare it with local yield records when judging whether the extra N would pay.

### Runoff and sediment

Runoff is the average annual depth of water leaving the matched hillslopes, for example in mm/year. Sediment yield is the mass of sediment delivered from the hillslope per unit area per year. Soil can erode and settle again before reaching the bottom. Open **GL Dashboard** to explore differences by hillslope.

### Water quality

Read nitrogen and phosphorus separately for surface runoff, material carried with sediment, and losses below the soil profile. These are modeled annual masses per agricultural area, for example kg/ha/year. A lower N rate can reduce crop cover and increase sediment-associated losses. Stream concentrations require additional information on routing, flow and measured water quality.

## Check unexpected results and limits

- **The starting rotation differs from field records.** Check the watershed boundary, source landcover, and historical class. Use a management edit to change the rotation, or a corrected landcover raster if the cropland itself is in the wrong place.
- **Omni asks for a fresh cropland footprint.** Run **Build Landuse** with the intended source and check assignments again. Rebuild soils and rerun the project before running the Agriculture scenarios.
- **A comparison value is unavailable.** Check that both scenarios finished and have results for the same agricultural hillslopes and complete years. An unavailable value means the report lacks comparable data. A displayed zero is a modeled value.
- **The modeled yield or nutrient loss looks surprising.** The regional study compares three nitrogen gas-loss settings across all 32 crop treatments, with grain in bu/acre, soil nitrate in lb N/acre and sediment in US short ton/acre. Use local yield records, soil tests and observations of runoff and erosion before applying a modeled difference to a field decision. [Regional study and yield interpretation](../../../weppcloud/routes/usersum/vendor/wepppy-palouse/docs/work-packages/20261210_palouse_beta6_integration/artifacts/regional/report.md)
