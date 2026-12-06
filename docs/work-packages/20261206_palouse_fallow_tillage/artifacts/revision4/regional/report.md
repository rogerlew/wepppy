# Palouse fallow rotation tillage study

The study crosses three station climates, four SSURGO soils, three fallow frequencies, three tillage systems and two fertilizer rates. 215 of 216 thirty-year runs supplied usable production outputs, yielding 71 of 72 matched tillage comparisons. 1 runs failed. Regional qualification is incomplete. Each comparison uses only station–soil combinations with all three tillage systems. The failed-case register identifies every excluded run and its failed stage. Results below use years 11–30, two complete ten-year cycles after a ten-year warm-up. The native field operations and production surface conductivities vary together across tillage systems.

| Outcome | Window | Strict order | Ordered with ties | Reversals |
|---|---|---:|---:|---:|
| Runoff (mm) | 20-year mean | 71 | 0 | 0 |
| Runoff (mm) | Annual | 1262 | 60 | 98 |
| Sediment (t/ha) | 20-year mean | 71 | 0 | 0 |
| Sediment (t/ha) | Annual | 448 | 743 | 229 |

## Treatment means

Entries average the same eligible station–soil combinations across the three tillage treatments within each frequency and N rate. Annual N applications are grouped by calendar year. Water and sediment refer to hillslope delivery. Surface N export combines dissolved runoff and sediment-associated N, and vertical N is flux across the bottom soil layer.

| Fallows per decade | N level | Matched sites (of 12) | Tillage | N applied (kg/ha/yr) | Runoff (mm/yr) | Sediment (t/ha/yr) | Plant N uptake (kg/ha/yr) | Surface N (kg/ha/yr) | Vertical N (kg/ha/yr) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | Reference | 12 | No-till | 40.13 | 14.54 | 0.0034 | 59.28 | 0.103 | 0.065 |
| 2 | Reference | 12 | Mulch | 40.13 | 33.60 | 0.0320 | 53.11 | 0.992 | 0.048 |
| 2 | Reference | 12 | Conventional | 40.13 | 48.63 | 0.2798 | 56.78 | 2.510 | 0.026 |
| 2 | Reduced | 12 | No-till | 20.06 | 18.62 | 0.0042 | 39.42 | 0.104 | 0.058 |
| 2 | Reduced | 12 | Mulch | 20.06 | 37.07 | 0.0382 | 34.25 | 0.782 | 0.046 |
| 2 | Reduced | 12 | Conventional | 20.06 | 51.33 | 0.3507 | 37.73 | 2.271 | 0.025 |
| 3 | Reference | 11 | No-till | 48.76 | 12.57 | 0.0036 | 62.52 | 0.103 | 0.074 |
| 3 | Reference | 11 | Mulch | 48.76 | 32.97 | 0.0242 | 60.81 | 0.825 | 0.045 |
| 3 | Reference | 11 | Conventional | 48.76 | 44.54 | 0.3208 | 65.21 | 2.626 | 0.031 |
| 3 | Reduced | 12 | No-till | 24.38 | 21.58 | 0.0048 | 34.14 | 0.111 | 0.055 |
| 3 | Reduced | 12 | Mulch | 24.38 | 36.98 | 0.0292 | 34.81 | 0.611 | 0.042 |
| 3 | Reduced | 12 | Conventional | 24.38 | 53.45 | 0.4395 | 38.89 | 2.507 | 0.025 |
| 5 | Reference | 12 | No-till | 36.43 | 29.08 | 0.0276 | 25.44 | 0.231 | 0.081 |
| 5 | Reference | 12 | Mulch | 36.43 | 45.32 | 0.1200 | 29.84 | 0.823 | 0.065 |
| 5 | Reference | 12 | Conventional | 36.43 | 68.50 | 0.8404 | 31.00 | 3.495 | 0.035 |
| 5 | Reduced | 12 | No-till | 18.21 | 38.49 | 0.0535 | 14.43 | 0.301 | 0.088 |
| 5 | Reduced | 12 | Mulch | 18.21 | 52.90 | 0.2271 | 17.33 | 1.086 | 0.075 |
| 5 | Reduced | 12 | Conventional | 18.21 | 70.12 | 1.0407 | 18.18 | 3.580 | 0.042 |

### Largest annual reversals

- Conventional minus mulch was -20.921 mm at station 106152, map unit 2487278, year 24 (winter wheat, 3 fallows in ten, Reference N).
- Conventional minus mulch was -4.11 t/ha at station 106152, map unit 2487278, year 14 (summer fallow, 5 fallows in ten, Reduced N).

Strict order means no-till < mulch till < conventional till. Ordered ties include equal zeroes. Runoff is delivered event volume normalized by modeled area. Daily WAT also records runoff on days below the delivery threshold.

See [case means](cases.csv), [annual records including warm-up](annual.csv), [signed comparisons and crop phases](comparisons.csv) and the [artifact manifest](manifest.json).

The three station realizations share a fixed delineated hillslope. The comparison tests modeled treatment direction. Absolute field accuracy and the separate contribution of conductivity require independent observations.

## Cases with incomplete production outputs

| Run | Failed stage | Reason |
|---|---|---|
| ft-456789-68497-247 | Hillslope chemistry interchange | SOIL-RESIDUE overflow in layer 1 (63 records) |

The [failed-case register](failed-cases.json) retains individual receipts, including any independent checks possible on completed raw hillslope outputs.
