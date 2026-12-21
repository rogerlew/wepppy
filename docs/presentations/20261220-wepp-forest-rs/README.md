# WEPP-Forest in Rust

A 16-slide, 16:9 WEPPcloud briefing for soil scientists and hydrologists. Open [the PDF](wepp-forest-rs.pdf) in full-screen mode to present it. The underlined text on each slide opens the relevant model, study or user documentation.

The [WEPPcloud model guide](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/weppcloud/routes/usersum/weppcloud/wepp-forest-rs-model.md) supplies the outline and the December 20, 2026 support snapshot. Slides 5–14 follow its ten expectations in order. The workflow uses Rust 1.3.3. The case studies identify earlier releases where applicable.

## Rebuild

Run `./build.sh` here with Bash, Python 3, LuaLaTeX, the Lato font family, Poppler tools and ImageMagick 7 installed. The source includes all data needed to compile offline. LuaLaTeX runs twice with shell escape disabled.

- Edit `cover.tex` and `slides.tex` for the text and individual figures. Use `layout.tex` for typography, colors and branding.
- `draw.py` writes the original landscape illustration and data curves as TikZ paths. Bar lengths and case labels are in `slides.tex`.
- `check.py` verifies page size, text boundaries, WEPPcloud branding, concentration units, selected values and PNG dimensions.
- The build writes `wepp-forest-rs.pdf`, a preview sheet in `build/overview.png` and 1920 × 1080 captures in `build/screens/`.

## Figure data

The plots use archived results. No new model simulations were run.

- Slide 6 uses the December 1998 rows from [Cedar Creek frozen water](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261214_cedar_calibration/frost/on.csv). The series is the area-weighted mean water depth frozen in the soil.
- Slide 7 uses the 12 monthly rows from [Blackwood Creek](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/wepp_forest_rs_261222/docs/work-packages/20261216_blackwood_cedar_110/black-plot.csv). The gauge, reference and recalibrated curves use `q`, `new-ref_q` and `new-t15p120_q`. KGE uses daily mean discharge.
- Slide 10 plots the first eight hours of [Grand Lake outlet discharge](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/docs/technical-briefs/20261215-hourly-routing/outlet_flow.csv) at 600-second intervals. The `matched` series reconstructs the hydrograph from a double exponential using the same hillslope runoff volume and peak as the hourly case.
- Slides 11 and 13 are conceptual illustrations. Slide 12 uses an illustrative constituent concentration. Other numerical comparisons use the study tables linked on each slide.

This is an AI-assisted presentation for review. It has no publication or institutional approval attached.
