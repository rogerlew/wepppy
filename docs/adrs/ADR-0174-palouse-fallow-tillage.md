# ADR-0174: Tillage choices for the Palouse fallow rotations

Date: 2026-12-06

## Decision and provenance

The project owner requested conventional and mulch-till choices for grain and lentil and grain cropping with both fertilizer levels. The operating model uses the following matched groups. Entries are Reference N / Reduced N.

| Fallow years per decade | No-till | Mulch till | Conventional till |
| --- | --- | --- | --- |
| 2 | 231 / 232 | 241 / 242 | 243 / 244 |
| 3 | 233 / 234 | 245 / 246 | 247 / 248 |
| 5 | 235 / 236 | 249 / 250 | 251 / 252 |

Preserve the crop calendars, pulse credit, paired fertilizer schedules and drilled stands from [ADR-0171](ADR-0171-palouse-fallow-frequency-defaults.md). Register uniform tillage on each catalog row to invoke the surveyed, midpoint or WEPP-estimated conductivity under [ADR-0170](ADR-0170-palouse-tillage-conductivity.md). Source map-unit classifications and existing user selections keep their keys. The twelve additive keys fit the existing byte-valued upload contract.

Use the regional WEPP equipment records and the existing cropped-year patterns. After cereal harvest, mulch till uses a chisel with sweeps in October. Conventional uses the existing chisel pass after wheat and spring seedbed harrowing on day 114 before double-disk drilling on day 115. WEPP advances the tillage schedule to a strictly later day, so putting the two passes on day 115 would skip the drill pass. Crop sowing and N remain on day 115. The spring lentil phase uses the spring crop drill, keeps its August 25 harvest, and carries pulse residue to the succeeding barley year. Both fallow systems represent early vegetation controlled in spring, followed by autumn winter-wheat establishment. Mulch fallow uses a shallow spring sweep with residue retention and an autumn drill. Conventional fallow uses a spring field cultivator, harrow, three summer rodweedings and an autumn double-disk drill. Use the drill at planting instead of the donor's September anhydrous disk because fertilizer is already represented in the separate common urea schedule. All tillage passes use the donor treatment depth of 0.05 m. These are representative model treatments; farms vary implements, pass dates, depths and weed control. [USDA fallow comparison](https://www.ars.usda.gov/ARSUserFiles/6233/comparisonOfFallow.pdf) · [WSU conservation tillage and fallow](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/minimum-and-delayed-conservation-tillage-for-wheat-fallow-farming/) · [WSU reduced-tillage lentil study](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/small-red-lentil-as-a-fallow-substitute/)

Validate field-year succession across cycle boundaries, the executed fertilizer and tillage calendars, residue and harvest behavior, the actual assigned conductivity, and the model outputs. Compare treatments on identical forcing and soil sources. Field calibration requires independent observations.

## Spring volunteer control and autumn wheat

For all nine fallow rotations, the volunteer phase carries the April 25 termination (`resmgt=1`, `jdherb=115`). The following winter wheat phase uses `resmgt=6` and day-274 seeding. WEPP evaluates herbicide dates within the active crop phase. Repeating day 115 on the winter wheat phase caused the native model to skip wheat growth after sowing until the calendar year changed. The field still appeared planted in the model log. Keep volunteer control, equipment, autumn fertilizer and the grain harvest dates independent of this phase correction. [Native annual crop routine](https://github.com/wepp-in-the-woods/wepp-forest/blob/5e0e9702e012ca0b2f92590c3e41fbda172c6a76/src/ptgra.for#L156-L205)

Read the two phases back from the prepared management across the ten-year loop. Qualify summer fallow using the absence of live crop growth and qualify autumn establishment using live canopy, leaf area and biomass under the study weather after sowing. Winter wheat should contribute ground cover and take up nutrients before spring when weather permits establishment. A four-run ablation of the duplicated herbicide field restored measurable autumn wheat in all 60 tested autumns across three station climates. [Agronomy review and paired native evidence](../work-packages/20261206_palouse_fallow_tillage/artifacts/agronomy-review.md#autumn-wheat-establishment-after-fallow)

## December 9 annual cropping amendment

The project owner requested the wheat-first PCW rotation across three tillages and two fertilizer programs and identified conventional Reference N as the preferred annual default. Use the three single-OFE managements from the supplied PCW archive. Their spring and autumn dates follow the individual decks. The three-year harvest sequence is winter wheat, spring barley and field pea. Carry the PCW field operations and plant parameters through each repeat. Stage the SWAT2012 FPEA record (source crop 62) at local native record 33 alongside the existing lentil record.

Use a provisional 90 lb N/ac wheat-after-pea comparison dose, transferred from the existing annual wheat-after-pulse scenario, and 60 lb N/ac for barley after wheat. Reduced N halves both. Apply surface urea at sowing. Pea receives zero direct N. These rates define a modeled comparison pending field calibration. Preserve the Hangman pair for explicit landuse assignments and saved scenarios. Existing stored votes retain their recorded management. The new default applies on subsequent source builds. Reverting the annual family mapping restores the previous default.

In the December 9, 2026 implementation conversation (Pacific time), Codex selected the trial rates and mapped SWAT crop 62 to native row 33. The owner chose the rotation and preferred tillage/N default. The [regional rotation report](../work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md) gives the modeled yields. PCW cropped rows are 0.8–1.2 m wide across the three decks. Retaining these values reproduces the supplied managements. Their suitability for field prediction, particularly the low barley yield, needs independent agronomic evidence.
