# Palouse fallow-frequency qualification

This review records the original crop decks. The [corrected qualification](corrected-qualification/results.md) and [agronomy re-review](implementation-agronomy-review.md#re-review-of-the-corrections) cover the revised drill spacing, pulse sequence and fertilizer schedules.

Eight private beta projects ran the same Pullman climate and Palouse soil through the production RQ and native WEPP-WQ paths. The annual report and daily chemistry contained all 30 years. Both fertilizer programs gave the expected harvest years. Each pair shared physical input files and Reduced N supplied half the Reference N in every application year. Top-layer residue, available water, nitrate and ammonium were finite across the year 10 and 20 joins. [Per-run receipts](frequency-results.json)

| Fallow years per ten | Harvests per 30 years at each N level |
| --- | --- |
| 0 | 30 |
| 2 | 24 |
| 3 | 21 |
| 5 | 15 |

A separate new project had 32 eligible annual pixels. Its generic cropland hillslope received 222, pasture retained its source assignment, and a manual change to 232 survived reload alongside the original vote. Synthetic raster tests cover mixed families, holes, explicit classes, ties and empty votes.

Independent architecture review confirmed the real pixel count and identified a missing fingerprint for the boundary polygon. The source identity now includes the consumed boundary digest for classified projects. The review also found obsolete MVP and tracker statements, updated to match the active mapping. These runs verify model behavior at one site. Regional fertilizer calibration and browser acceptance on Forest remain unverified.
