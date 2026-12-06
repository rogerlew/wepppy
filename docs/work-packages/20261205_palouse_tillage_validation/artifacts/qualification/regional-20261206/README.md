# Regional Palouse qualification, December 6, 2026 UTC

[Study results](report.md) · [Case means and conductivities](cases.csv) · [Annual readings](annual.csv) · [Signed comparisons](comparisons.csv) · [Reproduction instructions](../../reproduce.md)

The 36 runs cross three station climates, four SSURGO profiles and three shipped tillage treatments for winter wheat, spring barley and fallow with reference nitrogen. An independent 37th run repeated the Pullman, Palouse soil, mulch-till case. All 37 projects completed the ordinary staged run-Wepp queue through its final job. [Per-stage job IDs](jobs.json) · [Independent repeat](witness.json)

| Station | Station ID | Mean annual precipitation across 30 generated years |
|---|---|---:|
| LaCrosse 3 ESE, WA | 454338 | 367.8 mm |
| Pullman 2 NW, WA | 456789 | 511.1 mm |
| Moscow U of I, ID | 106152 | 668.0 mm |

CLIGEN 5.323 generated years 1–30 with seed 26109, including 10,957 daily records per station. Its logs recorded five precipitation quality warnings at LaCrosse, four at Pullman and one at Moscow. Each triplet consumed identical weather. The optional NOAA Atlas 14 lookup could not reach the network in the isolated worker. The WEPP daily forcing and chemistry calendars were complete. The station series are synthetic realizations.

TOPAZ 22 maps to WEPP hillslope 2. The prepared flow path is 135.9 m long and 894.0 m wide. Slopes decrease from 14.92% through 10.69% to 1.53%, with an aspect of 131.3°. The LOSS table reports 12.149 ha. The remaining two pasture hillslopes went through watershed execution and were excluded from the crop comparisons.

The no-till Naff–Palouse soil retains independent horizon values, including 10.152 mm/h in the 180–200 mm horizon. The applied conductivity column in the case table shows the uppermost horizon. The collector verifies each horizon, the 200 mm boundary and the restrictive layer. The effective mulch and conventional values are uniform across the surface interval.

## Retrieve the evidence

The controlled archive is named by its SHA-256 digest. Forest retains it under `/workdir/palouse-tillage-qualification/`. Resolve the basename in any copy of the evidence store. Each manifest path is relative to `runs/pv/{runid}/` in that archive. The archive also contains the upstream delineation/landcover fixture, release-bound SSURGO SQLite, native binaries, kernel build sources, submitted harness source and worker logs. Verify the archive digest before extracting. [Archive identity and software hashes](qualification.json) · [Per-case artifact manifest](manifest.json)

The preset source revision precedes the beta 5 WQ guard fix. The archive retains the executed guard source and its digest. The paired kernel applies the conductivity change on top of the daily chemistry interchange revision. This study exercised both symbols in one binary. Browser and HTTP rendering were outside the worker-level qualification.

The scoped tests passed in the paired image. The full worktree test suite stopped in preflight on missing browser assets, parser release manifests and the Python package `joserfc`. The archive retains that preflight output.

## Annual ties

At native reported precision, all three treatments had zero runoff in 4 matched years and zero sediment in 102. In the remaining 8 runoff ties and 95 sediment ties, no-till and mulch till both had zero and conventional tillage had positive delivery. Across the four profiles the conventional surface conductivities ranged from 1.668 to 2.479 mm/h. All four uppermost no-till horizons retained 32.4 mm/h.
