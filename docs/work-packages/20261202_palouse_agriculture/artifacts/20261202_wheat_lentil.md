# Hangman wheat–lentil yield diagnosis

The Hangman winter-wheat management schedules sowing and harvest on day 288. The 2017.1 source comments assign these events to different years. With the original 98.4 annual scenario, the beta 2 executable logs planting immediately before harvest on the same simulated day. The planting branch in `src/ptgra.for` resets dry biomass, live biomass and harvest index. The original wheat management also reproduces zero on its own.

## Controlled comparison

Used the Hangman p962 climate, slope and soil with ksflag 1 and the physical hillslope executable `wepp_261201_wqbeta2_hill` (SHA-256 `f9346f1ad37e813ed6544148763c162ac29822d61b45666042ac8689f69a13f4`). Each comparison held the crop parameters, climate and field operations fixed and varied the wheat harvest day. These runs used no WQ manifest.

| Wheat harvest day | Wheat-first stack | Lentil-first stack |
| --- | ---: | ---: |
| 287 | 0.503 | 0.842 |
| 288 (source) | 0.000 | 0.000 |
| 289 | 0.000 | 0.000 |
| 227 | 0.607 | 1.008 |

Values are modeled wheat yield in kg/m² at the native output precision. Day 287 isolates the reset with a one-day change. Day 289 leaves only one day of regrowth. Day 227 comes from the checked-in intermediate-precipitation wheat–barley–fallow management. The Hangman field history establishes the crop sequence but supplies no observed wheat harvest day or yield.

## Repeated rotation

The lentil-first stack loses the autumn wheat growth phase after lentils. Changing only the harvest date produces grain, yet the first summer harvest precedes the first logged wheat sowing. The candidate adds an autumn wheat phase after lentil harvest, carries wheat into the following year, enters fallow after wheat harvest and orders the original field operations by day within each year. It uses the source day 288 for sowing and regional proxy day 227 for harvest.

Repeated the two-year calendar through `read_management(...).build_multiple_year_man(6)` with bulk density after tillage set to 1.2. The 2008–2013 native log records three repetitions of lentil planting on day 115, lentil harvest on 258, wheat planting on 288, then wheat harvest the following summer on 227. The lentil source uses shared pulse growth parameters. All six modeled harvests are positive. Paired wheat yields for the original and corrected calendars are 0.000/1.049, 0.000/0.659 and 0.000/0.845 kg/m². These trials establish the calendar behavior. Field calibration and validation of the 45/90 lb N/ac WQ comparison remain open.

The candidate is retained as a work-package experiment. The class-82 rotation remains winter wheat–spring barley–summer fallow. [Two-year input](20261202_wheat_lentil_candidate.man) · [Native harvests for all three calendars](20261202_wheat_lentil_yields.csv)
