# WEPP-WQ beta 2 for Forest hillslopes

## Executive summary

WEPP-WQ estimates daily nitrogen, phosphorus and pesticide movement on continuous Linux hillslopes. It couples McGehee’s daily WEPP-WQ chemistry to Forest’s weather, crop growth, runoff, sediment yield and soil-layer water fluxes. A user can follow nitrate leaving in runoff, phosphorus moving with sediment, and pesticide remaining in soil after an application. This internal beta is suitable for exploring those pathways and comparing scenarios with documented inputs. Field tests found large errors in absolute nutrient loads.

The Water Erosion Prediction Project (WEPP) estimates how rain and snowmelt become runoff and how that water detaches and carries sediment. WEPP-WQ adds a second question: how much nitrogen, phosphorus or pesticide leaves with that water or sediment, and how much remains in the soil and crop for the next storm?

Savabi and colleagues described the original coupling in 2011, bringing chemical processes from the Soil and Water Assessment Tool (SWAT) into the WEPP hillslope model. Wang and colleagues evaluated an early version on uniform hillslopes. Ryan McGehee’s Purdue work extended it to hillslopes made up of several overland flow elements (OFEs). An OFE represents a stretch of slope with its own soil and management. A fertilized crop strip and a downslope vegetated strip can therefore hold different chemical stocks. McGehee, Flanagan and Engel documented this development in 2023; a subsequent study with Gilley evaluated field agreement. [Original WEPP-WQ model](https://doi.org/10.13031/2013.39201) · [Development and sensitivity](https://doi.org/10.1016/j.iswcr.2023.02.002) · [McGehee dissertation](https://doi.org/10.25394/pgs.21498348.v1)

## Highlights

**How Forest incorporates WEPP-WQ.** The Linux build links McGehee’s published Fortran chemistry routines into the Forest executable. Forest supplies the hydrology and erosion calculations. An adapter gives chemistry the active layer depths, soil bulk density and water storage, surface runoff, vertical and lateral water fluxes, sediment delivery, weather and crop state. For example, the adapter converts water depths from meters to millimeters and supplies total saturation storage for the nitrate dilution calculation. Soil concentrations become masses per unit area using each layer’s thickness and bulk density. Those quantities determine how much chemical is available for transport even when two runs have the same runoff.

**A day on a fertilized hillslope.** Forest first computes water movement and sediment delivery. For each OFE, the chemistry driver updates crop and soil temperature effects and nutrient uptake, handles dated applications, transforms soil nutrient pools, and adds atmospheric deposition. It then computes pesticide wash-off and decay, sediment-bound losses and dissolved losses. Nitrate in runoff comes from the mobile fraction of the surface-layer nitrate pool. Water percolating to a deeper layer carries some nitrate into that layer; water draining through the bottom carries nitrate out of the modeled profile. The remaining stocks carry forward to the next day. Forest receives the OFE’s nutrient-stress factors for subsequent crop calculations. This daily coupling explains why storm runoff and initial soil chemistry both matter to the predicted load.

### Why the host needs a layer and area contract

Forest records buried residue by age class. Chemistry needs its depth to assign decomposition and nutrient release to particular soil layers. The manifest therefore supplies one residue fraction per active layer for every OFE. Forest distributes the existing stock and each new burial once. For dissolved material moving laterally between unequal-area elements, the adapter preserves kilograms: an export of 1 kg/ha from a 2 ha OFE transfers 2 kg, which adds 4 kg/ha to a 0.5 ha receiving OFE. This conversion keeps an internal handoff from appearing as a source or loss in the hillslope budget.

### Following nitrogen through crop uptake and harvest

A decrease in soil nitrate during uptake should have a matching increase in plant nitrogen. The earlier beta could remove nitrate from soil without crediting the full amount to the plant. In beta 2, uptake is bounded by available nitrate in each layer, summed and credited once. Legume fixation can then add nitrogen for the demand left unmet by soil uptake. At harvest, the crop’s harvest index determines the partition: nutrients removed in yield leave the hillslope, and the remaining plant nutrients return to residue on that OFE. This distinction matters over a rotation because residue can supply a later crop.

### Time-varying inputs and high-load storms

Atmospheric nitrate and ammonium enter the surface pool. Wet deposition couples rainfall depth to its specified concentration; for example, 10 mm of rain containing 1 mg N/L supplies 0.10 kg N/ha. A constant concentration, an interpolated first-to-last-year concentration or an explicit annual series can be supplied. Beta 2 applies the specified endpoints to the first and last simulation years; a one-year interpolation uses the starting value. The sediment writer also handles export masses that exceed the former fixed-point field. The 70 mm example produces a machine-readable 10,852.823 kg, allowing the user to interpret the accompanying particulate nutrient losses.

## Scientific basis

The USLE hydrology replays use the archived USDA soil and management inputs. The Indiana and Nebraska nutrient decks combine measured and assumed inputs. The uncalibrated reconstructions use observations from two experiments examined by McGehee and colleagues. The Indiana subset includes four initially dry fallow plots receiving 64 mm in one hour after fertilization. The Nebraska subset includes fifteen plots without hedges or external inflow, receiving 35 mm in 30 minutes. Its inputs use measured plot slopes and soluble soil nutrients. Event loads are expressed as 30-minute mean rates for comparison with the stage measurements. The original study used single-storm simulations for Nebraska; Forest uses continuous soil drainage. [McGehee et al., validation study](https://doi.org/10.1016/j.iswcr.2023.11.005) · [Published experimental observations](https://github.com/ryanpmcg/WEPP-WQ/tree/d9f50977140e1f66618529a193024da3014ca085/DATA)

## Validation

![A controlled hillslope storm with the same soil, management and fertilizer inputs. Larger rain depths produced more runoff, sediment and dissolved nitrate. Rainfall nitrate concentration was fixed at 15 mg N/L, so increasing rainfall also increased wet nitrogen deposition.](wepp_261201_wqbeta2_validation/storm-response.png)

**Figure 1.** A controlled hillslope storm with the same soil, management and fertilizer inputs. Larger rain depths produced more runoff, sediment and dissolved nitrate. Rainfall nitrate concentration was fixed at 15 mg N/L, so increasing rainfall also increased wet nitrogen deposition.

**Conservation.** An optional offline ledger accounts for daily opening and closing stocks, additions and exports for each constituent. In a three-year legume example, the hillslope began with 181.125 kg N, gained 1,922.829 kg, exported or lost 1,050.178 kg and ended with 1,053.776 kg. The unrounded residual was −0.000218 kg. On a 15-OFE hillslope over six years, residuals were +0.000008 kg N, +0.002856 kg P and −0.00000028 kg for the tested pesticide. The budgets include soil and plant stocks, external additions and losses, and internal transfers. These tests establish accounting for those cases. Predictive accuracy requires comparison with field observations. [Single-OFE budget](wepp_261201_wqbeta2_validation/legume-budget.json) · [Multi-OFE budget](wepp_261201_wqbeta2_validation/multiple-ofe-budget.json)

With chemistry **off**, beta 2 reproduced the pre-WQ Forest event files byte for byte on all 134 USDA plot projects using the full-capacity executable in hillslope mode. Across 8,225 observed plot-dates, mean runoff was **8.54 mm modeled and 9.44 mm measured** (RMSE 7.51 mm). Dates without observations were excluded. A measured plot-day with no modeled runoff event contributed zero modeled runoff. Enabling chemistry can affect plant growth through nutrient stress, so use the same executable and document treatment inputs when comparing scenarios. [USDA plot archive](https://www.ars.usda.gov/midwest-area/west-lafayette-in/national-soil-erosion-research/docs/wepp/research/) · [Full-cohort results](../docs/work-packages/20261201_wepp_wq_integration/artifacts/field-investigation/usle-full-role-summary.json)

![Left, two archived La Crosse plots assign different intensity histories to the same July 1951 storm. The reconstructed file reproduces the gauge’s four intensity windows. Right, runoff bias is modeled minus observed. The middle group repeats the breakpoint calculation on the daily file’s exact storm and plot selection.](wepp_261201_wqbeta2_validation/rainfall-runoff.png)

**Figure 2.** Left, two archived La Crosse plots assign different intensity histories to the same July 1951 storm. The reconstructed file reproduces the gauge’s four intensity windows. Right, runoff bias is modeled minus observed. The middle group repeats the breakpoint calculation on the daily file’s exact storm and plot selection.

**There is no consistent wet-period runoff deficit across the tested sites.** After at least 15 mm of rain in the preceding five days, the daily-format candidates averaged **1.81 mm high** on 16 storms. The gauge-constrained breakpoint files averaged **1.45 mm high on those same storms**, but **1.02 mm low** on the larger set of 30 eligible wet storms. Across all 81 eligible breakpoint storms, wet and dry combined, mean bias was −0.76 mm and RMSE was 10.46 mm. A small mean error can conceal large errors on individual storms.

On July 21, 1951, six La Crosse plots produced a mean **54.95 mm of runoff** from 83.57 mm of rain. Forest produced **17.88 mm** with a shared gauge-constrained storm and **26.32 mm** with the archived storm shapes converted to the same breakpoint format. Holding the storm fixed and changing only the preceding climate history altered mean runoff by **0.07 mm**. The station data constrain rainfall depth, duration and intensity; the exact minute-by-minute rainfall and the field soil-water profiles remain uncertain.

![La Crosse runoff responds to redistribution of existing profile water into the upper 200 mm. Thin lines show six plots. The upper limit illustrates an imposed redistribution of water.](wepp_261201_wqbeta2_validation/lacrosse-storage.png)

**Figure 3.** La Crosse runoff responds to redistribution of existing profile water into the upper 200 mm. Thin lines show six plots. The upper limit illustrates an imposed redistribution of water.

The upper-soil experiment kept total profile water fixed. Moving a mean **10.90 mm** from deeper soil into the upper two layers raised mean runoff to **28.28 mm**. Moving **21.80 mm** raised it to **39.18 mm**. The strongest trial raised it to **59.46 mm**, but required **42.05 mm** of redistribution on average and exhausted the available donor water on three plots. That is a sensitivity limit, with no field evidence for imposing it as an initial condition.

![Ratio of modeled to measured cohort means. A value of one is agreement; the horizontal scale is logarithmic. Flow, soil loss and nutrient loads use their own measured units before division.](wepp_261201_wqbeta2_validation/field-comparison.png)

**Figure 4.** Ratio of modeled to measured cohort means. A value of one is agreement; the horizontal scale is logarithmic. Flow, soil loss and nutrient loads use their own measured units before division.

**Indiana.** Mean runoff was 31.41 mm against 2.56 mm observed. Mean nitrate export was **11.256 kg N/ha** against **0.0565 kg N/ha**. Excess water and a high modeled nitrate concentration both contribute. Inputs with particular leverage include fertilizer mixing depth and the nitrate available in the surface layer.

**Nebraska.** Mean flow was **2.871 kg/min** against **2.883 kg/min** measured, yet individual flow errors had an RMSE of 0.684 kg/min. Nitrate averaged **53.94 g N/ha/min** against **3.13** measured. Particulate phosphorus averaged **32.16 g P/ha/min** against **7.88**, while dissolved phosphorus averaged **1.36** against **4.91**. Check sediment yield and enrichment separately from soluble soil pools. Agreement in mean flow alone gives little assurance about either export pathway.

## Output schema and downstream compatibility

Open `wepp/runs/p<ID>.wq.dailyChemicals.txt` in the run browser. Each day has a record for each OFE and active soil layer. Read surface runoff, sediment yield, dissolved export and sediment-bound export from the **surface-layer record**. Deeper records report layer stocks and transfers in a shorter layout. The units line distinguishes water depth (mm), sediment yield (kg) and chemical loads (kg/ha). For example, `RUNOFF-N` is nitrate-N exported in runoff. Multiply a load in kg/ha by the applicable OFE area in hectares to obtain kg. For a single OFE with positive runoff, its flow-weighted nitrate concentration in mg N/L is 100 times the daily nitrate load in kg N/ha divided by runoff in mm. Adding vertical transfers across all layers would count material moving within the profile as exported mass.

## Legacy parity and rollback

The 134-project disabled-mode comparison is summarized above. Disabling WEPP-WQ preserves the saved hillslope inputs. When switching executable generations, regenerate the hillslope passes using the selected pair.

## Known limitations and follow-up work

**Scope.** Each overland flow element (OFE) is a segment of the hillslope with its own soil and management. All OFEs on an enabled hillslope must share a stable active-layer count, up to Forest’s ten-layer cap, with stable layer depths. This release supports scheduled fertilizer and pesticide operations. Single-storm chemistry, automatic fertilizer operation 11, surface chemical runon between OFEs and channel chemical routing are outside the supported use cases. A hillslope nutrient export cannot be interpreted as a watershed outlet load.

**Implication for a local study.** Before reducing conductivity or changing a nutrient transport coefficient to match a load, check the storm intensity and measured runoff, then the antecedent water distribution, tillage and surface roughness. Only four distinct station storms in this investigation had both constrained storm intensities and a preceding five-day period in which every recorded wet day was also constrained. Those observations are too few to establish a general soil adjustment. [La Crosse per-plot results](../docs/work-packages/20261201_usle_runoff_calibration/runoff/surface.csv)

The released and published daily chemistry drivers gave identical first-event nitrate export on these 19 plots when supplied the same water fluxes and nutrient pools. Matching field loads remains a separate challenge. Neither cohort supplies a measured pesticide-export series, so pesticide evidence in this release covers functional transport and mass conservation only. [Indiana plot results](wepp_261201_wqbeta2_validation/f1986-pairs.csv) · [Nebraska plot results](wepp_261201_wqbeta2_validation/g2008-pairs.csv)

In native first-storm replays, McGehee's Windows WEPPWQ.exe exported more surface nitrate than Forest beta 2 on all 19 plots. Across four Indiana plots the means were 14.553 and 11.256 kg N/ha, respectively, compared with 0.0565 observed. Across fifteen Nebraska plots the means were 70.62 and 53.94 g N/ha/min, compared with 3.13 observed. On Indiana plot 8 both hosts produced 28.33 mm of runoff. Windows used 29.07 mm of saturation storage for nitrate dilution and Forest used 45.11 mm. The difference equals the wilting-point water store. Substituting Forest's saturation storage, initial surface-layer density and vertical flow into the running Windows executable reproduced Forest's first-event nitrate export within 0.0001 kg N/ha on every plot. Both hosts overpredicted the observed cohort means. [Per-plot evidence](../docs/ablation/20261201_windows_nitrate_host/plot-loads.csv)

## Operational guidance

**Set up a hillslope.** With internal-beta access, open **Mods → WEPP-WQ**. In the **WEPP** panel, find **WEPP-WQ** above **Run WEPP**.

1. Confirm the run or Omni scenario. Choose **New hillslope input** and enter the **WEPP hillslope ID** shown for that hillslope. The TOPAZ numbering system uses different IDs.
2. Stage the crop, fertilizer, pesticide, atmospheric deposition, soil chemistry and management files. Include `cropReferenceNumbers.dat` to map Forest crop names to the chemistry database. Paste the prepared control text and choose **Save hillslope input**.
3. In **WEPP Advanced Options → WEPP Exec**, select `wepp_261201_wqbeta2` and run WEPP. The runner selects its paired hillslope executable. When changing builds, regenerate the hillslope passes before running a watershed or contrast.

**Preparing a .wq input.** The control file is a list of filenames for one hillslope. First identify the shared crop, pesticide and fertilizer databases and the atmospheric deposition file. Enter the number of OFEs, then give each OFE its own chemical management file, soil chemistry file and buried-residue fractions. Keep the descriptive lines in the example: the reader finds values by line position. Put the referenced files and the crop-name lookup beside the manifest, using exactly the filenames entered. Saving selects the text; the simulation opens the files and checks the hillslope layout.

For example, use `0.25 0.75 0` when one-quarter of the buried material belongs in layer 1, three-quarters in layer 2, and none in layer 3. This describes incorporation of residue. Fertilizer amount, placement and timing belong in the chemical management input. [WEPPcloud instructions and example](https://github.com/rogerlew/wepppy/blob/a9a6a6f4d/wepppy/weppcloud/routes/usersum/weppcloud/wepp-wq.md) · [Developer contract and complete working example](https://github.com/wepp-in-the-woods/wepp-forest/blob/66313bb90/docs/contracts/wepp-wq-input.md)

**Selection is per hillslope.** The runner creates and selects `p<ID>.wq` for each saved entry while the mod is enabled. Other hillslopes run ordinary WEPP. Disabling the mod preserves saved entries for reuse. Omni scenarios write their own results. A contrast reuses its source hillslope passes; inspect the source scenario for daily chemistry. The executable is also available for ordinary WEPP runs. [WEPPcloud input guide and example control file](https://github.com/rogerlew/wepppy/blob/a9a6a6f4d/wepppy/weppcloud/routes/usersum/weppcloud/wepp-wq.md)

Use a daily-format climate for cross-year comparisons when it represents the measured storm adequately. For a breakpoint experiment, compare the gauge reconstruction with its supplied breakpoint-format control. Changing formats can alter winter timing and the soil water present before a summer storm. The USLE observations measure runoff and soil loss. Nutrient calibration requires chemical observations from the same events. [Climate files and selection guide](https://github.com/wepp-in-the-woods/wepp-forest/blob/58f267edf/docs/work-packages/20261201_usle_runoff_calibration/climate/README.md) · [Paired runoff results](https://github.com/wepp-in-the-woods/wepp-forest/blob/58f267edf/docs/work-packages/20261201_usle_runoff_calibration/runoff/report.md)

## Provenance and references

Document revision 2.5, December 3, 2026. Beta 2 uses Forest source `a74428608` and published WEPP-WQ source `d9f5097`. The immediate predecessor is `15cc7b461` and the pre-integration behavioral baseline is `e63e66400`. [Scientific and engineering report (PDF)](../docs/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.5.pdf) · [Release evidence](wepp_261201_wqbeta2_validation)

[Scientific and engineering release report, revision 2.6 (PDF)](https://github.com/wepp-in-the-woods/wepp-forest/blob/ed33e2dcbb5dca335f899a83add076e43d9d7d6f/docs/release-notes/wepp_261201_wqbeta2/wepp_261201_wqbeta2_release-notes-r2.6.pdf) extends the beta series report through beta 5 revision 4.
