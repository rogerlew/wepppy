# Actual rebuilt Forest watershed on revision 4

The second production rebuild of `fractious-injustice` passed both the daily and the full-period N and P budget checks for all **144 agricultural hillslopes** over 1986–2024. The 145th hillslope retained its noncrop land use and contributed to watershed routing. Among the same 144 agricultural hillslopes revision 3 had passed 64 full-period N budgets. The inputs cover the same fields, weather, fertilizer and management choices in both releases. [Per-hillslope budget comparison](baseline-nutrient-budgets.csv)

Each farm's native chemistry, water and element output matched an independently replayed copy of its prepared inputs byte for byte. All 432 hashes and all 5,616 printed harvests matched. In all 144 comparisons, only the commented build timestamp differed in the soil input. Every other input checked, including each climate, slope, management, fertilizer program and chemistry file, matched as bytes. The 144 N and P ledgers cover 2,051,280 OFE-days per constituent. The native soil-layer output contains 19,914,510 rows, reflecting different numbers of layers among soils. [Production file hashes](production-baseline-files.csv) · [Native totals and source digests](production-baseline.json)

| Production quantity, mean per year | Revision 3 | Revision 4 |
| --- | ---: | ---: |
| Agricultural field runoff, mm | 18.0591 | 18.0574 |
| Agricultural field sediment, kg/ha | 434.3541 | 434.4092 |
| Routed watershed discharge, m³ | 781,260.92 | 781,251.23 |
| Routed watershed sediment, tonnes | 210.9282 | 210.9718 |

The baseline run used the annual no-till reference-N treatment on every agricultural hillslope. The area-weighted winter wheat harvest moved from 2,283.75 to 2,283.70 kg/ha and spring lentil remained 2,100.50 kg/ha at the same displayed precision. The nine aggregate cells and crop-phase coverage on the new public base report matched the independent inputs and output within 1.42 × 10⁻¹⁴ in the reported units. The modeled sensitivity of gaseous N losses persists on the paired hill 48 inputs. [Fertilizer contrast and moisture conditions](candidate-site-review.md)
