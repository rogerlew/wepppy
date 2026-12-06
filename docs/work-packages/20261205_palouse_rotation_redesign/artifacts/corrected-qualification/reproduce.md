# Reproduce the corrected Palouse qualification

Use the private run volume, Redis, donor delineation, soil cache and paired native runtime described in the [regional study procedure](../../../20261205_palouse_tillage_validation/artifacts/reproduce.md). Each command needs the checkout containing the corrected Agriculture management files. Fresh run prefixes avoid overwriting earlier records.

## Fallow frequency

Submit eight cases at Pullman using soil map unit 68563. Each case calls the ordinary Climate, Soils and Landuse controllers and submits the normal WEPP queue graph. The donor's existing footprint keeps the treated TOPAZ hillslope 22 (WEPP 2) comparable with the regional study. The separate mixed-upload and Agriculture scenario check exercises new-project classification and scenario targeting.

```bash
python -m tools.palouse_tillage_validation --frequency-matrix --runid pf-fixed \
    --donor /study/donor --soil-cache /study/regional.sqlite --revision "$(git rev-parse HEAD)"
```

After the final completion jobs, run the physical and nutrient checks. The verifier confirms the expected planted crops and harvested dates, readback of the executed fertilizer schedule, matched physical inputs and the treatment-specific crop geometry. It replays the identical prepared hillslope with the same native binary in a temporary directory to enable its optional daily nutrient ledger. Daily chemistry, WAT and element outputs must match the original native run byte for byte. Native N applications must match the exact staged dates and amounts, and positive N and P exports must coincide with every actual harvest. The command saves annual values and residue/cover observations in CSV, and ledger and physical-input digests in JSON. The official native budget checker checks every day and the full period separately for N and P. A closure failure returns a nonzero exit code after writing the results. Use the checker from the exact WEPP Forest source release paired to the executable.

```bash
git -C /workdir/wepp-forest show 288f15e2b:tools/check_wepp_wq_budget.py > /study/check_wepp_wq_budget.py
python -m tools.palouse_frequency_report --output /study/check-frequency \
    --budget-checker /study/check_wepp_wq_budget.py --ledgers /study/check-frequency-ledgers \
    --projects /wc1/runs/pf/pf-fixed-*
```

## Regional tillage

Submit the three regional tillage treatments and the independent repeated case with the same commands as the regional study. Use a fresh prefix, for example `pr-fixed`, and a distinct witness ID, for example `pr-witness`. After completion, regenerate the corrected report and compare the results with the original study. Both sets of sharded projects must be available under the same runs root for the matched comparison.

```bash
python -m tools.palouse_tillage_report --output /study/check-regional \
    --witness /wc1/runs/pr/pr-witness --projects /wc1/runs/pr/pr-fixed-*
python -m tools.palouse_geometry_comparison --baseline /study/qualification \
    --corrected /study/check-regional --runs-root /wc1/runs \
    --output /study/check-regional/geometry-changes.csv
```

The comparison scores years 4–30. It checks shared weather, slope, soil, conductivity, area and fertilizer identity for each original/corrected pair. Surface residue is the average daily upper-layer WEPP-WQ surface pool. Interrill cover is the mean physical ground cover on common element observation dates. These metrics have different units and sampling. Climate generation can log a failed optional NOAA Atlas lookup in the offline worker. Qualification uses the staged CLIGEN forcing and checks the climate digest.

## Mixed upload, override and Omni Agriculture

Run both a default and a batch RQ worker on the private instance. The script allocates a fresh project in the mounted private run root, generates an upload from the three donor hillslopes, and submits it through the production Build Landuse worker. After the manual override, it runs the baseline and an Agriculture child through WEPP and reads the comparison report data. This worker-level check covers the physical inputs, fertilizer schedules and crop footprint.

```bash
python docs/work-packages/20261205_palouse_rotation_redesign/artifacts/verify_mixed_upload.py \
    --donor /study/donor --soil-cache /study/regional.sqlite \
    --revision "$(git rev-parse HEAD)" --output /study/check-mixed-upload-omni.json
```

Both the parent and child recorded WEPP-WQ beta 5 revision 3 in the executed hillslope and watershed binary digests. The watershed vote assigned annual cropping to the generic cropland hillslope. The uploaded reduced-N assignment and pasture also survived Build Landuse. After changing the generic cropland hillslope to pasture, the baseline wrote one fertilizer schedule. Omni recovered both original crop hillslopes and wrote two Reference N schedules. The comparison covered the 12.149 ha shared cropland hillslope in each of ten years and reported 25.219 and 50.438 kg N/ha/year. [RQ jobs, source digests, generated inputs and report values](mixed-upload-omni.json)

## Compare two WEPP release revisions

Run the same 44 distinct treatments and one independent regional repeat at each release. Give each release a separate report directory containing `frequency-results.json` and the regional subdirectory `regional/manifest.json`. Verify both releases against the actual consumed artifacts before computing differences. The comparison below uses only production model input readback and the Agriculture report's physical and nutrient totals. Each case's rows retain both 30-year arithmetic means and the maximum absolute change over the individual 30 years.

```bash
python docs/work-packages/20261205_palouse_rotation_redesign/artifacts/corrected-qualification/compare_native.py \
    --rev2 /study/rev2-reports --rev3 /study/rev3-reports --runs-root /wc1/runs \
    --rev2-binaries "$REV2_HILL_SHA256" "$REV2_WATERSHED_SHA256" \
    --rev3-binaries "$REV3_HILL_SHA256" "$REV3_WATERSHED_SHA256" \
    --output /study/rev3-reports/native-impact.csv
```

For the retained evidence, extract the revision 2 projects first and the revision 3 projects alongside them in the private study directory. Mount the combined `runs/` at `/wc1/runs`. The new IDs are `f3-frequency-*`, `r3-regional-*` and `r3-witness`. Regenerate the full revision 3 regional manifest using the regional report command above. The qualification receipt records the exact hashes of the matched tables and both raw archives. [Revision 3 results](beta5-revision3/results.md) · [Archive and executable identities](beta5-revision3/qualification.json)

## Rerun after vendoring

Mount the WEPPpy checkout read-only at `/workdir/wepppy` and expose the native extension required by the preset. Resolve the hillslope and watershed executables from `wepp_runner/bin` in that checkout. Record the source revision, submitted job IDs and the worker's UTC logs. The fresh submission prefixes in the retained rerun were `vf-frequency`, `vg-regional` and `vg-witness`. Run the frequency and regional report commands above on these projects. Keep the official budget checker paired to source commit `012b046940bfc80fb3465aa97d5135b56df88df1`.

After the queue completes, use the following two checks. The first compares both daily constituents and both 30-year budgets on every regional treated hillslope. It also verifies that enabling the optional ledger reproduces the queued water, element and chemistry output bytes. The second checks all four actual executable traces per project and matches the native outputs from the fresh queue against the previous candidate.

```bash
P=docs/work-packages/20261205_palouse_rotation_redesign/artifacts/corrected-qualification/postvendor
python "$P/regional_budgets.py" --projects /wc1/runs/vg/vg-regional-* \
  --checker /study/check_wepp_wq_budget.py --ledgers /study/postvendor/ledgers \
  --output /study/postvendor/regional-budgets.csv
python "$P/verify_run_readback.py" --utc-date 2026-12-06 \
  --candidate-projects /wc1/runs/r3/r3-* /wc1/runs/f3/f3-* \
  --vendored-projects /wc1/runs/vg/vg-* /wc1/runs/vf/vf-* \
  --vendor-dir /workdir/wepppy/wepp_runner/bin --worker-logs /study/postvendor/worker-*.log \
  --output /study/postvendor/jobs.csv
```
