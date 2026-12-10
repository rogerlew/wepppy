# Palouse grass filter strips, runoff, and erosion

On a 135.9 m Palouse hillslope, converting the cropped toe to established perennial grass reduced modeled outlet runoff by **11–12%**, soil loss in eroding areas by **87–95%**, and sediment leaving the field by **more than 99.9%**. Each comparison used the same upslope crop treatment, weather, and hillslope segmentation. The 20 m strip delivered less sediment than the 10 m strip, but slightly more runoff at both nitrogen rates.

## What changed when the toe became grass?

The table gives mean annual results for a three-year winter wheat → spring barley → field pea rotation under conventional tillage. Each arrow reads from the **cropped toe to the grass toe**. Length is the distance runoff travels through the toe. Runoff and sediment delivery are expressed per unit of the **whole hillslope area**, including the toe.

| Nitrogen treatment | Toe length | Outlet runoff (mm/year) | Runoff reduction | Soil loss in eroding areas (t/ha/year) | Sediment leaving field (kg/ha/year) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference N | 10 m | 127.58 → 111.80 | 12.4% | 2.36 → 0.30 | 850.13 → 0.779 |
| Reference N | 20 m | 128.22 → 113.65 | 11.4% | 2.61 → 0.16 | 812.20 → 0.040 |
| Reduced N | 10 m | 140.12 → 123.35 | 12.0% | 4.13 → 0.36 | 1,117.30 → 0.779 |
| Reduced N | 20 m | 140.78 → 124.26 | 11.7% | 4.17 → 0.22 | 1,057.15 → 0.040 |

**Soil loss and sediment delivery answer different questions.** Soil loss is WEPP’s average net detachment within the parts of the profile that eroded. Sediment delivery is the mass crossing the downslope edge after deposition along the flow path. For example, under Reference N with a 10 m grass strip, the eroding areas lost 0.30 t/ha/year, while only 0.779 kg/ha/year left the field. Soil still moved within the hillslope.

## How does this compare with the ordinary single-OFE project?

| Fully cropped, single-OFE baseline | Outlet runoff (mm/year) | Soil loss in eroding areas (t/ha/year) | Sediment leaving field (kg/ha/year) |
| --- | ---: | ---: | ---: |
| Reference N | 111.98 | 2.49 | 1,534.91 |
| Reduced N | 125.39 | 4.09 | 2,055.63 |

Simply splitting the fully cropped hillslope into two overland flow elements (OFEs) raised simulated runoff and lowered sediment delivery in this example. Against the single-OFE Reference N baseline, runoff with grass changed by **−0.19 mm/year** at 10 m and **+1.67 mm/year** at 20 m. Under Reduced N, the changes were **−2.03** and **−1.13 mm/year**. Those comparisons combine the effect of segmentation with the conversion to grass. The paired, two-OFE comparisons above isolate the modeled change in toe management on each geometry.

## Study design and checks

The ten simulations used the same three weather years from station 106152, SSURGO map unit 2487278, and a 135.9 m profile with a modeled width of 894 m. Mean annual precipitation was 734.57 mm. At each nitrogen rate we ran a single fully cropped OFE, then paired 10 m and 20 m toe configurations. Each pair used identical slope files. Only toe management and its associated soil and fertilizer settings changed within a pair. The grass represented established bromegrass, retained the soil survey’s surface conductivity, and received no tillage, harvest, or fertilizer.

All ten cases completed 1,095 days and passed the native nitrogen and phosphorus budget checks. The cropped elements received 168.13 kg N/ha at Reference N and 84.06 kg N/ha at Reduced N over the rotation. The grass received zero in every case. A separate 39-year parent and Omni replay confirmed that changing to Reduced N preserved all five OFE lengths and the 10 m grass toe. In that replay, each of the four cropped elements received half the parent’s applied N and the toe again received zero.

Runoff includes rainfall, snowmelt, and winter events. We summed the two runoff totals in the WEPP hillslope loss report and divided by three years. For sediment delivery we divided WEPP’s mean annual outlet mass by the full 12.14946 ha profile area. This retains small deliveries that round to zero in the native tonnes-per-hectare display.

These runs validate how WEPP-Forest-WQ represents a buffer on one modeled hillslope. They provide no field observations, regional estimate of trapping efficiency, or optimum strip width. To compare widths for a project, use separate parents with matching weather, soils, and crop treatment. Within each parent, Omni holds the buffer cover and geometry fixed when comparing agricultural treatments.
