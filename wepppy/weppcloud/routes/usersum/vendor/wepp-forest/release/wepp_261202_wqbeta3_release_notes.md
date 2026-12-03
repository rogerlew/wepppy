# Forest WEPP-WQ beta 3

## Executive summary

Forest beta 3 carries the annual grain harvest into the daily nutrient calculation. Positive grain yield can now remove nitrogen and phosphorus on the physical harvest date.

## Highlights

The previous host could read zero live biomass after harvest or read the harvest date of the following fallow phase. The new host records dry grain and crop phase when Forest computes yield. It passes both to chemistry for that OFE and day, then clears the event. For each nutrient the removal is the lesser of grain mass times the crop concentration and 80 percent of stored plant nutrient. The existing physical routine handles crop residues.

## Validation

The native regression compares harvest date, dry mass and crop-specific nutrient removal in an alternating wheat and pulse fixture. Palouse trials cover six calendar years, three cereal tillage choices at two nitrogen rates and a wheat--lentil rotation at two rates. A manually assigned agricultural hillslope and pasture provide controls in the mixed watershed. On the original Hangman test hillslope, all six cereal treatments exported N and P at four harvests. Both wheat--lentil treatments exported both nutrients at six harvests. In that comparison wheat--lentil harvest N totaled 1,155 and 1,285 kg per hillslope at the lower and higher fertilizer rates. Areas and weather determine the absolute totals. Mixed-watershed harvest N at the lower and higher wheat–lentil rates was 566.11 and 616.74 kg on the target hillslope.

The direct binary-pass watershed reader now binds areas by hillslope ID. Beta 2 reported 12.1, 16.6 and 0.0 ha for three slopes measuring 2.9, 12.1 and 16.6 ha. Beta 3 reports the correct sequence and a 31.66 ha outlet contributing area including the channel. Two- and three-hillslope Disturbed geometries independently verify the fix. Re-run affected HBP watersheds before using contributing areas or comparing area-normalized results across versions.

## Legacy parity and rollback

Chemistry-disabled physical outputs matched beta 2 in the original Hangman comparison. To reproduce an older result, retain the previous matched pair and the saved project inputs.

## Operational guidance

Use the matched Linux watershed and hillslope executables. Hillslope chemistry is selected by its manifest. A crop reference must match the plant name consumed by the model. Manage comparisons with identical climate, soil, geometry and initial conditions. These trials test model execution and nutrient accounting. They do not establish predictive accuracy for field yields or nutrient loads. The adjustment specifically covers annual grain harvest. Outlet nutrient routing and calibration remain outside this beta.

The independent Fortitude, PS-05 reader and native routing regressions passed. The aggregate Fortran package test command reaches a pre-existing compile error in the WBK08 storage-reconciliation fixture on both sides of the routing fix.

## Provenance and references

Forest commit 24a069700 includes the harvest fix at eb6f3db88 and couples to upstream WEPP-WQ d9f50977. Build with GNU Fortran and the dated release script with HBP and WQ enabled. Run the annual harvest, field and native release validation suites with the candidate hillslope binary selected. The Palouse work package retains the per-treatment results.

The WEPPpy Palouse Agriculture work package records the mixed-watershed outputs.
