# Agroecological classes (2017) on Palouse Agriculture maps

Use this overlay to see where growers in the inland Pacific Northwest typically planted a crop every year and where they regularly left land fallow. **2017 is the last year in the record.** The USDA Agricultural Research Service’s Cook Agronomy Farm Long-Term Agroecosystem Research site combined annual USDA Cropland Data Layers from **2007 through 2017**. Each color summarizes a historical cropping pattern. [Cook Agronomy Farm map and description](https://www.cafltar.org/tools/agroecological-classes/)

## Read the legend

**Fallow** is a period when a grower leaves cropland unplanted. In the drier parts of the region, a fallow period can conserve soil moisture for the next crop. Researchers describe the three dryland classes by the share of cropland in fallow. The percentages below describe a cropping area. An individual field can follow a different rotation. [USDA regional overview](https://ltar.ars.usda.gov/sites/caf/) · [Washington State University guide to fallow](https://csanr.wsu.edu/climate-change-and-fallow/)

| Legend entry | What it tells you |
| --- | --- |
| Stable or Dynamic **Annual Crop** | Less than 10% fallow. Cropping every year is typical. |
| Stable or Dynamic **Annual Crop Fallow Transition** | 10–40% fallow. Cropping and fallow both occur. A rotation with two crop years followed by a fallow year is one example. |
| Stable or Dynamic **Grain Fallow** | More than 40% fallow. Alternating a grain crop with a fallow year is a common example. |
| **Irrigated** | The map identifies irrigated agriculture. The color alone gives no irrigation rate or schedule. |
| Stable or Dynamic **Orchard** | The map identifies an orchard pattern. The label gives no tree species or planting date. |
| **Unstable** | The publisher uses this separate category without specifying a cutoff in the map legend. Check field records before assigning a rotation here. |

**Stable** and **Dynamic** describe how consistently the area fell into a class across years. For example, a **Stable Annual Crop** area could rotate wheat and lentils. The crop changes, but both years count as cropped. **Dynamic Grain Fallow** indicates that the area changed class during the record. It does not tell you which years a particular field was fallow. The research paper explains the distinction using the earlier 2007–2014 record. [Kaur and colleagues’ classification study](https://doi.org/10.3389/fevo.2017.00074) · [Publisher’s map legend](https://tiles.arcgis.com/tiles/SyUSN23vOoYdfLC8/arcgis/rest/services/dynamicAec_mapTiles_20180309/MapServer/legend)

## Use it in WEPPcloud

On the Palouse Agriculture run map, open the stacked **Layers** button on the map and select **Overlays → Agroecological classes (2017)**. The **Layers** tab beside the map shows the legend. On the GL dashboard, use **Layers → Reference overlays**.

New Palouse Agriculture projects use the watershed’s most frequent eligible class on cultivated cropland to select a starting rotation. Annual cropping starts with winter wheat, spring barley and field pea under conventional tillage and Reference N, the transition class starts with three fallows in ten years, and grain–fallow starts with five. Ties and areas without eligible pixels start with annual cropping. Choose two fallows in ten as an alternative. For the annual wheat/barley/pea rotation and each fallow rotation, choose no-till, mulch till or conventional till and either Reference N or Reduced N. The wheat–lentil rotation is also available. For a project built with an older catalog, rebuild Landuse before creating Agriculture scenarios and review the new assignments. The overlay identifies cropping frequency. Use the field’s management history to choose tillage.

Use the colors to decide where to look more closely. For example, if a hillslope overlaps a grain-fallow area, check the field’s planting and fallow history when choosing a rotation for that hillslope. Switching on the overlay changes only the map display. WEPP uses the land cover and management assigned to the project.

**Comparing fertilizer treatments.** Reduced N applies half the cereal nitrogen on the same dates as Reference N. Use the pair to compare how the model responds. Earlier Forest runs through beta 5 revision 4 could count nutrients in buried straw twice. Rerun older fertilizer comparisons with revision 5 or later. Modeled straw cover and grain yield also depend on how well the crop's maturity and harvest date match local conditions. Use field observations before choosing an N rate.

For a comparison of these treatments on the same modeled hillslope, see the regional study. It reports runoff and soil loss for each fallow frequency, tillage system and fertilizer level, and explains where modeled yields differ from regional observations. [Palouse fallow, tillage and fertilizer study](https://github.com/rogerlew/wepppy/blob/master/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/interpretation.md)
