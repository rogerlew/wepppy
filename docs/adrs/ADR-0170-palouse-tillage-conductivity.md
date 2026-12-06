# ADR-0170: Palouse tillage and effective surface hydraulic conductivity

Date: 2026-12-05

Status: Beta parameterization, pending field review.

## Decision and provenance

The project owner relayed Erin Brooks's practice on December 5, 2026 (Pacific time). For a generated SSURGO cropland profile, no-till uses the surveyed conductivity, conventional till uses the WEPP cropland surface estimate, and mulch till uses an intermediate value. Use the arithmetic midpoint in mm/h as a provisional implementation choice. Mixed-phase rotations retain the source profile pending a whole-rotation rule. The decision venue was the project implementation thread. The owner requested the treatment endpoints and a Rust implementation. Codex selected the provisional depth and midpoint. The earlier meeting with Erin Brooks and Mariana Dobre was reported by the owner.

Williams, Dun, Robertson, Wu, Brooks, Flanagan and McCool (2010) calibrated effective surface conductivity and rill erodibility for conventional and no-till drainages in northeastern Oregon. Default Walla Walla silt loam parameters yielded no simulated runoff. They used 10% of the WEPP database default for conventional tillage and 30% for no-till. These are site-calibrated values. [Full paper, results and Table 1](https://www.academia.edu/86049416/WEPP_simulations_of_dryland_cropping_systems_in_small_drainages_of_northeastern_Oregon)

This supports local calibration. The published record does not establish the three treatment endpoints or midpoint coefficient. [USDA publication](https://www.ars.usda.gov/research/publications/publication/?seqNo115=220575)

## Calculation and scope

Use the generated 7778 file's first horizon conductivity as the SSURGO endpoint (the writer already converted µm/s to mm/h). Compute depth-weighted sand and clay percentages and CEC across the first 200 mm. For clay up to 40%, estimate −0.265 + 0.0086 × sand^1.80 + 11.46 × max(CEC, 1)^−0.75. Above 40% clay use 0.0066 × exp(244 / clay). Apply a 0.2 mm/h floor to the estimate. Replace surface horizon conductivities through the generated 200 mm boundary only. Surface depth is a regional modeling choice. WEPP itself aggregates profile characteristics over the management's primary tillage depth, which can extend below its first 200 mm grid cell. [Native conductivity](https://github.com/wepp-in-the-woods/wepp-forest/blob/e63e664004b0eed96d1da833ffb255c7f0ddce0d/src/scon.for#L394-L505) · [Tillage-depth averaging](https://github.com/wepp-in-the-woods/wepp-forest/blob/e63e664004b0eed96d1da833ffb255c7f0ddce0d/src/tilage.for#L544-L597)

The equations are also published in the [WEPP technical documentation, section 7.9.1](https://www.ars.usda.gov/ARSUserFiles/50201000/WEPP/chap7.pdf#page=9). Modern WEPP inputs at or below 1.0801e-7 mm/h trigger estimation. That path also enables ksflag for cropland. A positive precomputed baseline honors the project's saved ksflag for subsequent internal adjustments under ADR-0160. Subsurface estimation uses a separate EPIC equation.

## Compatibility, verification and reversal

Resolve the current hillslope management after landuse and soil builds during single-OFE soil preparation, including Omni children. Use an immutable map-unit source so shared soils can serve different tillage histories and repeated preparation starts from surveyed values. Require the original generated SSURGO profile and its 200 mm boundary. Exercise a multilayer soil, the clay and CEC branches, lower bound, and mixed and noncrop entries. Inspect the prepared p*.sol and compare deeper conductivities, header flag and restrictive layer. Removing the catalog treatment tags restores the prior behavior on preparation. Field calibration and whole-project validation remain open.


## Executable evidence

[Paired Rust source](https://github.com/wepp-in-the-woods/wepppyo3/blob/5ebbaf7aa47c3e521361f9d1b01e1f628e4b7122/wepp_interchange/src/palouse_conductivity.rs)

A generated SSURGO fixture (Fairpoint map unit 3294461) with the Hangman Creek p962 weather and slope was run for 2008 with the beta 5 hillslope executable. The prepared surface conductivities were 0.3600 mm/h for no-till, 1.957226 for mulch and 3.554452 for conventional till. The lower horizon retained 0.36 mm/h. Repeating preparation produced identical decks. Pasture and the mixed lentil/wheat rotation retained their source values. The WEPP estimate can exceed the surveyed value for a particular soil.

In a fourth run the conventional deck used zero in the surface conductivity column to request native estimation. Its water balance (394 lines), soil (372 lines), and loss (166 lines) outputs matched the precomputed run exactly. This is an executable parity check on one soil and management year. It does not establish predictive performance for Palouse soils.

As a regional example, the archived Hangman Creek p962 soil (map unit 1389858) has a 200 mm surface horizon with 11% sand, 20% clay, CEC 17.3 and conductivity 9.72 mm/h. Passing those values to the Rust kernel gives 1.73016 mm/h conventional and 5.72508 mm/h mulch. This calculation uses the archived material properties as reference inputs. The run-file integration targets the generated 7778 format. [Hangman Creek profile](https://github.com/wepp-in-the-woods/wepp-forest/blob/e63e664004b0eed96d1da833ffb255c7f0ddce0d/tests/fixtures/dumbfounded_patentee_p962/runs/p962.sol)
