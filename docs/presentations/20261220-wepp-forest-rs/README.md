# WEPP-Forest in Rust

A 19-slide, 16:9 WEPPcloud briefing for soil scientists and hydrologists. Open [the PDF](wepp-forest-rs.pdf) in full-screen mode to present it. The underlined text on each slide opens the relevant model, study or user documentation.

The [WEPPcloud model guide](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/weppcloud/routes/usersum/weppcloud/wepp-forest-rs-model.md) supplies the outline and the December 20, 2026 support snapshot. Slides 5–17 follow its ten expectations in order. The workflow uses Rust 1.3.3. The case studies identify earlier releases where applicable.

## Rebuild

Run `./build.sh` here with Bash, Python 3, LuaLaTeX, the Lato font family, Poppler tools and ImageMagick 7 installed. The source includes all data needed to compile offline. LuaLaTeX runs twice with shell escape disabled.

- Edit `cover.tex` and `slides.tex` for the text and individual figures. Use `layout.tex` for typography, colors and branding.
- `draw.py` writes the original landscape illustration and data curves as TikZ paths. The McKenzie and Fuhrberg plots read the CSVs in `data/`. Other bar lengths and labels are in `slides.tex`.
- `check.py` verifies page size, text boundaries, WEPPcloud branding, concentration units, selected values and PNG dimensions.
- The build writes `wepp-forest-rs.pdf`, a preview sheet in `build/overview.png` and 1920 × 1080 captures in `build/screens/`.

## Figure data

Slide 9 uses a new paired replay. The other comparisons use archived results.

- Slide 6 uses the December 1998 rows from [Cedar Creek frozen water](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_cedar_calibration/frost/on.csv). The series is the area-weighted mean water depth frozen in the soil.
- Slide 7 uses the 12 monthly rows from [Blackwood Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_blackwood_cedar_110/black-plot.csv). The gauge, reference and recalibrated curves use `q`, `new-ref_q` and `new-t15p120_q`. KGE uses daily mean discharge.
- Slide 9 compares Fortran 260430 and Rust 1.3.3 on the same young forest and silt loam profile. The table in `data/mckenzie.csv` retains the full output precision for the simulated storm on February 10, 2088.
- Slide 10 plots the first eight hours of [Grand Lake outlet discharge](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/docs/technical-briefs/20261215-hourly-routing/outlet_flow.csv) at 600-second intervals. The `matched` series reconstructs the hydrograph from a double exponential using the same hillslope runoff volume and peak as the hourly case.
- Slides 11 and 13 are conceptual illustrations. Slide 12 uses an illustrative constituent concentration. Other numerical comparisons use the study tables linked on each slide.

## McKenzie Bridge replay

Use [Disturbed case 93](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_disturbed_equifinality/cases.csv) from the [input generator](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_disturbed_equifinality/stage.py). The climate, management, slope and soil input digest matched the archive after normalizing the source path in a soil comment and excluding build timestamps as in the study. The digest was `3602e141f7670503d5f699d5e474112d224a03f00ae2f2a653fd7553f0fd96af`.

Run the complete 2000–2099 history with hourly water balance. Both models used the same snow parameters (0 °C rain–snow threshold and 100 and 250 kg/m³ snow densities). The WEPPpy release at ef5fa09bc supplied the executables.

| Executable | SHA-256 |
| --- | --- |
| wepp_260430_hill | `3b2fdd2b7a9e264b84f1e7b161dfb0730d49d3cb652218139efeb3ba17d7a160` |
| wepp_forest_rs_261222_hill | `b148cfc7defb2c74573d360687cbb044a57fc1f727230af7b16ccef270c7772c` |

Select simulation year 89, day 41. Compare the Fortran ELEMENT instantaneous peak with the Rust ELEMENT maximum hourly mean. Rust H.peak reports zero five-minute direct runoff, consistent with zero storm runoff in the daily CSV. PASS total detachment is in kg for the 0.900096 ha hillslope. Both runs had zero deposition. The Rust EBE average detachment multiplied by the detachment length and the 102.4 m width reproduces 31.8657 kg. The difference in detachment compares the complete model runs and does not isolate a single equation.

## WEPP-WQ figures

Slide 14 uses the [coupled soil defaults](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/src/continuous/wq/coupled.rs) used by the [Fuhrberg reaction tests](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/tools/straw_core.rs). The 100 kg of processed carbon is an arithmetic example. Potential microbial N demand equals processed carbon times growth efficiency divided by microbial C:N. The 5% daily turnover at full activity applies to incorporated residue. The optional surface litter model has its own turnover rate. The denitrification coefficient of 0.08 scales the exponent in the daily loss equation.

Slides 15 and 16 use the Fuhrberg incubation measurements from Senbayram et al. (2018) as tabulated in the [experiment description](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261212_wq_hunt/straw.md). The original series is the Rust implementation of the original WEPP-WQ stock equations at rate 0.8. The revised series uses the experimental coupled microbial nitrogen model. Both are archived soil reaction tests.

The paired rows in `data/fuhrberg.csv` come from [original results](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261212_wq_hunt/straw-comparisons.csv) and [revised results](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261212_coupled_n/competition.csv). Use `setup=crop`, `immobilize_n=true`, `opening_mg_kg=92` and `sampled=true` in both. The two archives agree on all 12 observed values. Both runs used the usual soil reaction order and the same reconstructed initial nitrate and day-13 sample withdrawal. Gas is nitrogen lost as N₂ and N₂O, expressed per hectare of core surface area. The nitrate graph connects treatment means at four straw doses.

This is an AI-assisted presentation for review. It has no publication or institutional approval attached.
