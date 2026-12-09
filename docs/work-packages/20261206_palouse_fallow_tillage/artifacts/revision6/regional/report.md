# Palouse Agriculture crop rotation study

## Annual cropping · winter wheat, spring barley and field pea

Each case begins with winter wheat. Means include ten harvests of each crop over 30 years, including the initial wheat. Reference applies 90 lb N/ac to wheat after pea and 60 to barley after wheat. Reduced applies 45 and 30. Pea receives zero direct N. The wheat rates are provisional.

### Regional means across twelve climate–soil combinations

| Key | Tillage | N | Wheat (t/ha) | Barley (t/ha) | Pea (t/ha) | Runoff (mm/yr) | Sediment (t/ha/yr) |
|---:|---|---|---:|---:|---:|---:|---:|
| 223 | conventional | Reference | 3.72 | 1.25 | 1.48 | 70.2 | 0.796 |
| 224 | conventional | Reduced | 2.91 | 0.73 | 1.52 | 74.0 | 0.978 |
| 225 | mulch | Reference | 4.14 | 1.13 | 1.52 | 51.2 | 0.090 |
| 226 | mulch | Reduced | 3.32 | 0.63 | 1.57 | 54.8 | 0.179 |
| 227 | no-till | Reference | 3.98 | 1.28 | 2.77 | 24.0 | 0.003 |
| 228 | no-till | Reduced | 3.12 | 0.72 | 2.80 | 28.8 | 0.003 |

### Pullman on SSURGO map unit 68563

| Key | Tillage | N | Wheat (t/ha) | Barley (t/ha) | Pea (t/ha) | Runoff (mm/yr) | Sediment (t/ha/yr) |
|---:|---|---|---:|---:|---:|---:|---:|
| 223 | conventional | Reference | 4.04 | 0.85 | 0.86 | 86.3 | 0.462 |
| 224 | conventional | Reduced | 3.21 | 0.53 | 0.88 | 89.1 | 0.571 |
| 225 | mulch | Reference | 4.60 | 0.72 | 0.88 | 62.2 | 0.192 |
| 226 | mulch | Reduced | 3.71 | 0.43 | 0.89 | 65.8 | 0.269 |
| 227 | no-till | Reference | 4.53 | 0.87 | 1.91 | 29.0 | 0.005 |
| 228 | no-till | Reduced | 3.59 | 0.51 | 1.91 | 34.4 | 0.005 |

Of 2,160 harvests, 2,160 produced measurable grain and exported N and P. 144 of 144 nutrient checks passed both daily and full-period tolerances. After pea harvest, wheat showed autumn growth in 720 of 720 seasons. Runoff and sediment are 30-year means from event output at the hillslope outlet. PCW cropped rows are 0.8–1.2 m wide. The regional fallow decks use narrower drills. Sowing dates and geometry vary with tillage, and the modeled yields lack field calibration. [Annual harvests](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/pcw-annual.csv) · [Native receipts](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/pcw-receipts.json)

## Annual cropping · spring lentil and winter wheat

The Hangman mixed-tillage pair remains a separate annual option (222 Reference, 221 Reduced). The earlier yield investigation found that the original calendar planted and harvested wheat on the same simulated day. Correcting the calendar restored wheat yield. The regional PCW comparison above uses the supplied three-crop sequence.

## Regional study of cropping with managed fallow

**wepp_261204_wqbeta5, revision 6.** Each case replays the regional project's prepared inputs with the vendored hillslope and watershed binaries. Climate and soil come from the archived project. Crop management and fertilizer schedules were regenerated from the selected catalog and checked against the prepared inputs.

The study crosses three station climates, four SSURGO soils, three fallow frequencies, three tillage systems and two fertilizer rates. 216 of 216 thirty-year runs supplied usable production outputs, yielding 72 of 72 matched tillage comparisons. All regional runs completed. Results below use years 11–30, two complete ten-year cycles after a ten-year warm-up. The native field operations and production surface conductivities vary together across tillage systems.

| Outcome | Window | Strict order | Ordered with ties | Reversals |
|---|---|---:|---:|---:|
| Runoff (mm) | 20-year mean | 72 | 0 | 0 |
| Runoff (mm) | Annual | 1190 | 39 | 211 |
| Sediment (t/ha) | 20-year mean | 72 | 0 | 0 |
| Sediment (t/ha) | Annual | 496 | 616 | 328 |

## Treatment means by crop rotation

Entries average the same eligible station–soil combinations across the three tillage treatments within each frequency and N rate. Annual N applications are grouped by calendar year. Water and sediment refer to hillslope delivery. Surface N export combines dissolved runoff and sediment-associated N, and vertical N is flux across the bottom soil layer.

### Wheat, barley, lentil, barley and fallow · two fallows in ten

| Fallows per decade | N level | Matched sites (of 12) | Tillage | N applied (kg/ha/yr) | Runoff (mm/yr) | Sediment (t/ha/yr) | Plant N uptake (kg/ha/yr) | Surface N (kg/ha/yr) | Vertical N (kg/ha/yr) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | Reference | 12 | No-till | 40.13 | 29.83 | 0.0146 | 20.89 | 0.112 | 0.048 |
| 2 | Reference | 12 | Mulch | 40.13 | 42.76 | 0.0647 | 21.25 | 0.285 | 0.034 |
| 2 | Reference | 12 | Conventional | 40.13 | 55.15 | 0.4234 | 20.84 | 1.231 | 0.022 |
| 2 | Reduced | 12 | No-till | 20.06 | 38.43 | 0.0393 | 11.30 | 0.202 | 0.072 |
| 2 | Reduced | 12 | Mulch | 20.06 | 53.18 | 0.1120 | 11.48 | 0.459 | 0.050 |
| 2 | Reduced | 12 | Conventional | 20.06 | 61.19 | 0.5806 | 11.47 | 1.570 | 0.035 |

### Wheat and barley · three fallows in ten

| Fallows per decade | N level | Matched sites (of 12) | Tillage | N applied (kg/ha/yr) | Runoff (mm/yr) | Sediment (t/ha/yr) | Plant N uptake (kg/ha/yr) | Surface N (kg/ha/yr) | Vertical N (kg/ha/yr) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 3 | Reference | 12 | No-till | 48.76 | 28.10 | 0.0080 | 26.05 | 0.081 | 0.031 |
| 3 | Reference | 12 | Mulch | 48.76 | 41.26 | 0.0527 | 26.20 | 0.247 | 0.022 |
| 3 | Reference | 12 | Conventional | 48.76 | 59.22 | 0.4775 | 25.39 | 1.516 | 0.012 |
| 3 | Reduced | 12 | No-till | 24.38 | 38.24 | 0.0309 | 13.71 | 0.176 | 0.049 |
| 3 | Reduced | 12 | Mulch | 24.38 | 51.46 | 0.1129 | 13.83 | 0.470 | 0.035 |
| 3 | Reduced | 12 | Conventional | 24.38 | 64.62 | 0.6836 | 13.61 | 1.990 | 0.022 |

### Winter wheat alternating with fallow · five fallows in ten

| Fallows per decade | N level | Matched sites (of 12) | Tillage | N applied (kg/ha/yr) | Runoff (mm/yr) | Sediment (t/ha/yr) | Plant N uptake (kg/ha/yr) | Surface N (kg/ha/yr) | Vertical N (kg/ha/yr) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 5 | Reference | 12 | No-till | 36.43 | 34.85 | 0.0274 | 22.34 | 0.169 | 0.023 |
| 5 | Reference | 12 | Mulch | 36.43 | 47.85 | 0.1218 | 22.76 | 0.489 | 0.017 |
| 5 | Reference | 12 | Conventional | 36.43 | 70.28 | 0.7802 | 21.84 | 2.289 | 0.009 |
| 5 | Reduced | 12 | No-till | 18.21 | 43.44 | 0.0550 | 12.40 | 0.266 | 0.027 |
| 5 | Reduced | 12 | Mulch | 18.21 | 56.39 | 0.1832 | 12.63 | 0.712 | 0.020 |
| 5 | Reduced | 12 | Conventional | 18.21 | 72.41 | 0.9915 | 12.31 | 2.752 | 0.011 |

### Largest annual reversals

- Mulch minus no-till was -44.369 mm at station 456789, map unit 68563, year 15 (summer fallow, 2 fallows in ten, Reduced N).
- Conventional minus mulch was -0.19039 t/ha at station 106152, map unit 68563, year 15 (summer fallow, 2 fallows in ten, Reduced N).

Strict order means no-till < mulch till < conventional till. Ordered ties include equal zeroes. Runoff is delivered event volume normalized by modeled area. Daily WAT also records runoff on days below the delivery threshold.

See [case means](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/cases.csv), [annual records including warm-up](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/annual.csv), [signed comparisons and crop phases](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/comparisons.csv) and the [artifact manifest](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/manifest.json).

The three station realizations share a fixed delineated hillslope. The comparison tests modeled treatment direction. Absolute field accuracy and the separate contribution of conductivity require independent observations.

## Summer fallow cover

Mean May–August interrill cover was 51.5% for no-till, 27.0% for mulch till and 19.7% for conventional till. These are observations from the model's element output on sampled days, averaged within fallow year and then across years and cases. Live aboveground biomass was zero at those observations. Surface residue protects soil from raindrop detachment. The upper 200 mm also uses a treatment-specific conductivity, so these results measure the combined response.

## Variation across climates and soils

Each small dot is a 20-year mean for one of the twelve climate–soil combinations. Diamonds show their arithmetic mean at each tillage and N level.

![Runoff and delivered sediment by fallow frequency, tillage and fertilizer rate](https://raw.githubusercontent.com/rogerlew/wepppy/80a18894a21414b004b6cc13b3470a83b22f936a/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/tillage-comparisons.png)

## Response to halving cereal nitrogen

Each pair shares climate, soil, crop sequence and tillage. Means weight all paired cases equally. The last column counts pairs with a higher 20-year mean under Reduced N.

| Annual measure | Reference N | Reduced N | Higher under Reduced N |
| --- | ---: | ---: | ---: |
| Runoff (mm/yr) | 45.479 | 53.262 | 107 / 108 |
| Delivered sediment (t/ha/yr) | 0.219 | 0.310 | 108 / 108 |
| Crop N uptake (kg/ha/yr) | 23.062 | 12.528 | 0 / 108 |
| Dissolved N in runoff (kg/ha/yr) | 0.026 | 0.025 | 68 / 108 |
| Sediment-associated N (kg/ha/yr) | 0.688 | 0.930 | 108 / 108 |
| N crossing the bottom soil layer (kg/ha/yr) | 0.024 | 0.036 | 67 / 108 |
| Dissolved P in runoff (kg/ha/yr) | 0.069 | 0.080 | 104 / 108 |
| Sediment-associated P (kg/ha/yr) | 0.653 | 0.880 | 108 / 108 |

Sediment-associated nutrients move with eroded soil. A lower fertilizer dose can coincide with more sediment loss when modeled crop growth and ground cover decline. Dissolved runoff and deep drainage follow different pathways. These paired outcomes include the model's crop and water responses over two full decades.

## Harvested grain and pulse yields

Entries give the mean and range in metric tonnes per harvested hectare for years 11–30. Each simulated harvest counts once. Comparisons span the same soils, tillage treatments and crop years at both N levels. Fallow years contribute zero harvests.

| Climate | Crop | Harvests per N level | Reference N, mean (range) | Reduced N, mean (range) |
| --- | --- | ---: | --- | --- |
| LaCrosse | Winter wheat | 240 | 1.80 (0.32–3.60) | 1.06 (0.30–2.01) |
| LaCrosse | Spring barley | 192 | 1.04 (0.21–3.14) | 0.56 (0.16–1.47) |
| LaCrosse | Spring lentil | 48 | 1.88 (1.59–2.49) | 1.88 (1.56–2.49) |
| Pullman | Winter wheat | 240 | 1.80 (0.51–3.32) | 1.04 (0.41–1.99) |
| Pullman | Spring barley | 192 | 1.37 (0.15–3.74) | 0.75 (0.13–2.20) |
| Pullman | Spring lentil | 48 | 2.13 (1.87–2.51) | 2.13 (1.88–2.51) |
| Moscow | Winter wheat | 240 | 2.77 (0.96–3.79) | 1.55 (0.57–2.36) |
| Moscow | Spring barley | 192 | 1.86 (0.74–2.74) | 0.92 (0.42–1.46) |
| Moscow | Spring lentil | 48 | 2.19 (1.85–2.56) | 2.18 (1.83–2.56) |

Pacific Northwest Extension reports regional average winter wheat yields of about 3.0–6.1 t/ha in the intermediate rainfall zone and 6.4–7.1 t/ha in the high rainfall zone. For spring barley the corresponding ranges are about 1.9–4.0 and 2.7–4.0 t/ha. These regional averages give context for the fixed simulated crop calendars and fertilizer rates. Individual harvests can fall outside them. [Pacific Northwest Extension, Table 1](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4475-sku-PNW730.pdf#page=6)
