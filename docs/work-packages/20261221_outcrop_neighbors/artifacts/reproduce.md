# Reproduce the matched outcrop study

## Sampling and coordinates

Start with the [pilot table](../../../../wepppy/nodb/mods/disturbed/data/ssurgo_outcrop_20261001.csv) of 193 map units. Of 157 with an exact match in [the earlier build audit](../../20261215_armored_bare_validation/artifacts/builds.csv), 151 are in the contiguous US. Include the Blackwood MUKEY, then sort by a stable hash of each key. Fill one per state first and then one per remaining survey until reaching 48. The sample targets buildable pilot units. It is neither random acreage nor a census of every unit containing rock.

For each key use its largest polygon part by geodesic area. Use the same survey and a different MUKEY with a major, non-miscellaneous largest component and no component named with “outcrop”. Rank candidates by longest continuous shared boundary, excluding point contacts. Ten selected outcrops had no such contact on that part. See [all 48 attempts](pairs.csv). The 38 retained pairs cover 18 states. No other component was substituted. Each freshly built soil selected the intended component. This does not test actual Bare land cover or automatic eligibility at a project footprint.

In [sites.csv](sites.csv) and [sites.geojson](sites.geojson), site_lon and site_lat are the selected edge midpoint by normalized planar arc length, longitude first in WGS84 decimal degrees. The CSV also supplies rock_lon/lat and soil_lon/lat as separate interior points in the two touching polygon parts. Those interior points may be far from the contact. The station columns give the nearest station to the midpoint in WEPPpy’s 2,765-entry 2015 station database by great-circle distance. Across 35 stations, median distance was 24.1 km, range 5.2–56.0 km. Temperature and precipitation are unadjusted station simulations. No local elevation correction was applied.

## Artifacts and checks

The original host scratch directory is `/home/workdir/outcrop.oF8F0czv`. Its `outcrop-climates.zip` contains both site tables and each outcrop MUKEY's wepp.cli and source parameter file. The original ZIP SHA-256 is `1c26b6c9b06f741fd8ec6a3465c291d6a54f5260ee8b0d7a183b09eaf1f7c11b`. The site CSV contains individual file digests. Regenerating the ZIP changes timestamps. Use the individual digests for comparison.

The pinned Soil Data Access release is forest-us-ssurgo-20261001-statsgo2-20161013-v1. Soil and management generation used WEPPpy b5038e14f, the disturbed map, management keys 31 and 998, base initial saturation 0.75, standard lookup overrides and 9002 migration. Source and restriction fields are in [survey.csv](survey.csv). Missing values remain blank. Inputs use the actual selected component, with no area mixing. A 100 m long by 10 m wide single plane faces south at station elevation. CLIGEN 5.32300 (seed 12345) provides 36,524 days, years 1–100. WEPP uses hourly balance with snow. The engine was copied from /workdir/wepp-forest-rs/target/release/wepp-forest-rs reporting version 1.2.2, checkout b24cc87199477cc120722b73690288a4e069376e. The binary digest below identifies the actual executable.

[Metrics](metrics.csv) reports each of 408 runs. The slope_case field indicates fixed (152), reported (108), or a fixed-grade pilot diagnostic. The 148 diagnostics restore Bare cover (cover), maximum leaf area (lai), both (both), or shorten the deeper decks to 400 mm (short). Each diagnostic changes only the corresponding numeric fields. The diagnostic headers inherit the pilot description. q, et, plant, lateral, deep and p are mm/year. q_after2 excludes years 1–2. paw_mm is field capacity storage minus wilting storage. The final soil record is a modeled restriction parameter, independent of surveyed restriction depth. [Annual series](annual.csv) columns encode outcrop MUKEY, soil side, management and optional grade or diagnostic. [Contrasts](contrasts.csv) use equal site weights. Positive values indicate greater runoff in the first case. mean_pp is the mean difference in runoff as a percentage of precipitation, in percentage points.

The maximum absolute annualized water residual was 0.073 mm/year after subtracting surface runoff, ET, lateral flow, deep drainage and storage change from precipitation, excluding the first day with no previous storage. All 408 daily water files agreed with their native pass volumes. Independent checks confirm station selection, archived climate dates and the fixed-grade annual results. This checks the calculations, without field validation.

## Commands

Use a clean study worktree, a fresh scratch directory, and the local read-only Soil Data Access service. The final publication step rewrites generated research tables in the study worktree. The engine in scratch is the preserved binary. A newer binary is a separate experiment.

```bash
set -euo pipefail
export D=$(mktemp -d /home/workdir/outcrop.XXXXXXXX)
export DB=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
export A="$PWD/docs/work-packages/20261221_outcrop_neighbors/artifacts"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$D" MPLCONFIGDIR="$D/mpl"
V=/workdir/wepppy/.venv/bin/python
cp /home/workdir/outcrop.oF8F0czv/engine "$D/engine"
echo "622c4e511b047cd33cf7ed80e88becfc0bf798de00d538c1d0e46ed14327c731  $D/engine" | sha256sum -c -
echo "b971fea0a1a40cad85a28b24b33eaeef1a850723cb993a2260a7f37548df11a2  $DB" | sha256sum -c -
ip=$(docker inspect -f '{{(index .NetworkSettings.Networks "wepppy-net").IPAddress}}' docker-soil-api-1)
"$V" "$A/match.py"
"$V" "$A/build.py" "http://$ip:8080/Tabular/post.rest"
for step in weather survey simulate grades metrics diagnostics metrics compare plot publish verify
do
    "$V" "$A/$step.py"
done
```
