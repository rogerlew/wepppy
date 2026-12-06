# ADR-0171: Palouse cropping defaults by fallow frequency

Date: 2026-12-05

Status: Implemented for beta validation.

## Decision and provenance

In the December 5, 2026 Palouse Agriculture implementation conversation (Pacific time), the interface owner prioritized fallow occurrence and paired Reference N and Reduced N treatments. After reviewing the implementation the owner requested corrections and native validation. Codex selected and implemented the three-in-ten transition default, the representative crop sequences, fixed rates and drill dimensions documented here. The owner and Codex participated. Erin Brooks's and Mariana Dobre's earlier agronomic input informed the fallow classes. The numeric settings are implementation assumptions and await regional field calibration.

Classify the delineated watershed at Build Landuse using native CAF pixel centers on generic cultivated cropland. Assign the result only to original code 82 hillslopes. Persist counts, reason, LFS source digest and default treatment beside the original landcover classes in the same Landuse write. Using the existing Landuse lock keeps the classification and assignments consistent. The transition class starts with three fallows. Two is available through the existing treatment catalog. Tied or empty eligible votes select annual cropping. The satellite classification identifies a regional fallow-frequency class. Exact field sequences come from the management catalog. [Contract](../schemas/palouse-agriculture-rotations.md)

| Fallow harvest years in ten | Physical management | Reference / Reduced key |
| --- | --- | --- |
| 0 | Spring lentil, winter wheat, repeat | 222 / 221 |
| 2 | Winter wheat, spring barley, spring lentil, spring barley, fallow, repeat | 231 / 232 |
| 3 | Winter wheat, spring barley, fallow; winter wheat, spring barley, fallow; winter wheat, spring barley, spring barley, fallow | 233 / 234 |
| 5 | Winter wheat alternating with fallow | 235 / 236 |

## Field geometry

The earlier cereal decks described 0.8 m wheat rows and 1.2 m barley rows with 0.005 m between plants along a row. WEPP reads both lengths in meters and derives plant population and basal area from their product. The review found those widths implausible for regional grain drills. Changing only the width would raise the modeled population to about 98 plants/ft². Set both dimensions using the stand assumptions below. In-row spacing equals 0.09290304 m² per ft² divided by row width and plants per ft². Existing unenrolled plain Palouse projects share their older three-year catalog files. The Agriculture preset uses dedicated corrected three-year assets so that the change stays within the requested preset. [Native calculation](https://github.com/wepp-in-the-woods/wepp-forest/blob/e63e664004b0eed96d1da833ffb255c7f0ddce0d/src/resup.for#L232-L242)

| Management | Crop | Row width (m) | Within-row spacing (m) | Target plants/ft² |
| --- | --- | ---: | ---: | ---: |
| Cereal/fallow and two-fallow lentil break | Winter wheat | 0.1905 | 0.02438 | 20 |
| Same | Spring feed barley | 0.1905 | 0.02709 | 18 |
| Same | Spring lentil | 0.1905 | 0.04064 | 12 |
| Annual wheat/lentil | Winter wheat | 0.2540 | 0.01829 | 20 |
| Annual wheat/lentil | Spring lentil | 0.2540 | 0.03048 | 12 |

Wilke's 2022–23 direct-seed operation used a 7.5-inch drill and seeded winter wheat after fallow at 23 seeds/ft² on Field 5. A stand of 20 plants/ft² assumes approximately 87% establishment. Spring barley and lentil stands use Pacific Northwest Farmers Cooperative's regional seed-rate studies. The previously qualified annual Hangman input retains its 10-inch drill and sowing and harvest dates. Its old within-row settings implied about 4.9 wheat and 2.6 lentil plants/ft². [Wilke drill and Table 2](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4774-sku-TB100E.pdf#page=2) · [PNW Farmers Cooperative stand targets](https://www.pnw.coop/customer/651/10a207be.pdf#page=6)

## Crop and fertilizer programs

The two-fallow calendar originally used three consecutive barley crops in each five-year block. Insert a harvested spring lentil between the barley crops. This creates a broadleaf break and retains the two autumn wheat plantings following fallow. Wilke documents broadleaf breaks in the intensified transition system. Eastern Washington trials also grew lentils near Davenport in the intermediate rainfall zone. This schedule represents those practices without claiming a historically observed field decade. Lentil is sown on model day 115 and harvested on day 237, using the beta's existing WEPP chickpea plant-growth proxy for spring lentil and native WQ LENT record 32. Retain pulse stubble through the following spring and apply zero routine N to the pulse. Field yield, residue and fixation remain dependent on the proxy and site. [Wilke histories](../work-packages/20261205_palouse_rotation_redesign/artifacts/field-year-sequences.md) · [Davenport lentil trial](https://pnwsteep.wsu.edu/pnw-conservation-tillage-handbook/small-red-lentil-as-a-fallow-substitute/) · [Pulse source and dates](ADR-0162-palouse-wheat-lentil-calendar.md)

For the cereal/fallow programs use 65 lb N/ac on winter wheat after fallow and 60 on spring barley after wheat. For the single barley-after-barley year in the three-fallow decade, carry the same 2,500 lb/ac yield assumption and 40 lb/ac net available-N credit used for barley after wheat. Both preceding cereal crops retain surface straw under no-till. This budget holds the cereal-predecessor assumption constant across both comparison doses. It is a simplified fixed treatment.

For barley after lentil, assume the same background soil supply and 1 ton/ac of lentil residue. Idaho's spring barley fertilizer guide credits 6 lb N/ac for that quantity of legume straw, assuming about 1,000 lb/ac of harvested lentil. This lowers Reference N from 60 to 54 lb/ac in years 4 and 9. Reduced N halves the corresponding rates to 32.5, 30 and 27 lb/ac. This credit determines the fertilizer dose only. Native WQ calculates fixation and decomposition from the modeled crop. Each pair uses the same urea, application date and surface-broadcast placement at seeding. Growers may band or split fertilizer and use soil testing. The modeled dose comparison assumes the chosen placement. Autumn N belongs to the next wheat harvest. Annual cropping retains the existing 90/45 lb N/ac wheat comparison with zero routine N applied to lentil. [Idaho spring barley guide, Tables 1–3](https://www.uidaho.edu/extension/publications/cis-0920) · [Cereal treatment basis](ADR-0161-palouse-class-82-rotation.md) · [Annual fertilizer program](ADR-0162-palouse-wheat-lentil-calendar.md)

## Managed fallow

A fallow harvest year has no harvested crop. The fallow deck sets the barley phase's planting, termination and herbicide dates to day 115. In WEPP's annual crop logic, equal planting and harvest days activate the overwinter growth window before day 115. This produces modest early cover, transpiration and N uptake before spring termination. We interpret it as a proxy for volunteers and weeds before spring control. The corrected Pullman runs show a clear summer before autumn wheat planting. Wilke documented fall, spring and summer weed control, and a regional no-till study reported volunteers after fall treatment. These records support the timing. The model's spring cover and uptake are simulated values, and the deck represents summer weed control without reproducing each spray pass. [Wilke, Tables 1 and 6](https://wpcdn.web.wsu.edu/wp-ecommerce/uploads/sites/2/product-4774-sku-TB100E.pdf#page=2) · [Eastern Oregon and Washington no-till fallow study](https://extension.oregonstate.edu/catalog/pub/pnw-631-phosphorus-fertilization-late-planted-winter-wheat-no-till-fallow)

## Verification and rollback

The corrected 30-year 231/232 native cases each produced six lentil harvests on day 237 with yields of 0.187–0.242 kg/m² across both cases. Prepared crop references mapped the pulse to LENT. Model daily records showed positive May–August upper-layer N fixation in every pulse year and zero in the adjacent barley years. These runs confirm that the pulse is harvested and participates in chemistry. Check native geometry, summer fallow, residue, and dated applications across cycle boundaries whenever a deck changes. Exercise the corrected reference and reduced schedules and repeat the regional tillage comparisons. Field calibration remains open. Revert catalog and physical assets together if repeated cases disagree with the intended crop sequence or N schedule. Removing the preset module restores the original class-82 behavior for new snapshots. [Review findings](../work-packages/20261205_palouse_rotation_redesign/artifacts/implementation-agronomy-review.md) · [Implementation and verification tracker](../work-packages/20261205_palouse_rotation_redesign/tracker.md)
