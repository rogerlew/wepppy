# Correctness review of Multiple climate preparation

Codex, 2026-12-26 UTC. Reviewed fix/prism-p25 against WEPPpy base `43e2081d7654e1611847945c013cbfe1904d8017`. The independent numerical comparison below uses decimal arithmetic on the source and rasters. No second human review is claimed.

## User outcome and failure class

WEPP must consume the ordered, spatially adjusted climate for the selected hillslope. Two failures have distinct causes.

1. In January 2026, separate monthly offsets could reverse narrow temperature ranges. The accepted [midpoint rule](../../../schemas/prism-spatialization-temperature-contract.md#numerical-rule) shipped later in native commit `d3e51c2badd2cb30a6bcb2e2f7a3881a8b3b908c`. Applying it after reading rounded output would give different values.
2. On current master, the archived project reproduced a separate selection defect. An integer TOPAZ key from Parquet missed the string lookup in the same process. Preparation silently selected the station for all 61 hillslopes. The historical p25 file contains the actual revision, so this selection defect did not cause the four historical inversions.

## State and variant checks

| State or path | Expected behavior and evidence |
| --- | --- |
| Single, no maps | Station path unchanged. Builders only change per-hillslope map insertion. |
| Empty or incomplete | Existing readiness and missing-input errors remain. No fallback or validation added. |
| Populated, integer IDs | Before patch the regression returned id105708.cli. After patch the real project selected _143.cli and all 61 maps matched after detached reload. |
| Legacy string IDs | Same file and parameter lookup. String case already passed before patch. |
| Equal source extrema or negative temperatures | Year 8 December and three subzero cases below. |
| Inverted or nonfinite source | Existing native OSError and EDDE data quality errors remain. A failed partial write is never a successful revision. |
| DEP NEXRAD, modified station, Daymet and gridMET | Same assumption at map creation. Explicit peer test covers both maps without changing numerical worker arguments. |
| Observed PRISM and stochastic daily or breakpoint | Share revision submission. Existing daily, breakpoint, public and EDDE writer tests cover the unchanged formula. |
| Uploaded, nearest PRISM and EDDE | Already publish string keys. Scaling preserves incoming keys. |

## Artifact evidence

[Replay](replay.py) uses a private copy of project state and watershed data. Only raster acquisition is replaced with the original project tiles. Climate._prism_revision, GDAL sampling, the installed extension, NoDb persistence, WEPP preparation and WEPP itself execute normally. Forest isolated container UID 1000, GID 993. Receipt `62e341657f784017a8290abba9095b6a`.

The 10-year station file had 3,652 ordered pairs. The archived _143.cli, prepared p25.cli and wepp-forest-rs diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs/p25.cli matched SHA-256 `b111e25b572dd2ce58bcbed008f830307276f53588d27c692b8a980d773afa69`. The archived log identifies _prism_revision but retains an earlier project name. File identities and replay establish the comparison.

For an independent check, sample tmax.tif and tmin.tif at the watershed centroid and the centroid of TOPAZ 143 with gdallocationinfo -wgs84 -valonly. Subtract the watershed normal from each source extreme and add the hillslope normal in decimal arithmetic. The rounded uncorrected pairs matched the archive on all 3,652 days. Applying ADR-0092 before rounding matched all regenerated pairs.

| Simulation date | Archived Tmax / Tmin (°C) | Unrounded midpoint (°C, shown to 6 places) | Written Tmax = Tmin (°C) |
| --- | --- | --- | --- |
| 1 Dec 3 | −1.4 / −1.3 | −1.311899 | −1.3 |
| 7 Jan 17 | 1.2 / 1.2 | 1.153693 | 1.2 |
| 7 Apr 29 | −3.4 / −3.4 | −3.391456 | −3.4 |
| 8 Dec 15 | 1.9 / 2.1 | 2.038101 | 2.0 |
| 9 Apr 2 | −4.3 / −4.2 | −4.241456 | −4.2 |
| 9 May 27 | −7.0 / −6.9 | −6.965403 | −7.0 |

All 61 revised files matched their prepared copies byte for byte. Among 222,772 rows the writer repaired 760 crossings before rounding. The archive had 690 visible inversions on 35 hillslopes. The new files had zero. Dates, non-temperature fields and previously ordered serialized pairs were unchanged. For hillslope 25 the maximum absolute change to either written calendar-month mean over ten years was 0.2/310 °C in December.

| Artifact | SHA-256 |
| --- | --- |
| Installed cli_revision_rust.so | `45e8071962a54e11cfdd397c129fb4830964da69335bc313de24a1fca43d8212` |
| Generated _143.cli and prepared p25.cli | `a9f0f5bd88ecc3dfd12672e87d4a9fae0065f417b2feac7d98af130386a449e8` |
| Project WEPP executable wepp_dcc52a6 | `365d44d643f70c5eee54e0ea81e74a125003799df8c912bab9ff267c476308a8` |
| Fresh H25.wat.dat | `ce2686298494ca5ddf8ab4e3bb3d0cd3a115e6b8d83c309bc4ec642a6407220a` |

The project run control named p25.cli. WEPP reported successful completion. All 3,652 water-balance records had 20 finite values and matched the daily calendar and precipitation within 0.011 mm. The climate file itself is the reported user artifact. No web report, other hillslope simulation, production rollout or in-place archive recovery is claimed. No outstanding medium or high findings in the tested scope.
