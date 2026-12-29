# GW3 evidence

**2026-12-28 22:30 UTC · Closed for isolated testing**

- Forest-RS GW2 manifest at `6dcb3050` and wepppyo3 `7c888775` passed
  the Forest-RS `docs/work-packages/20261228_groundwater/gw3/qualify.py`
  harness. Both installed reader entry points and historical reporting
  agreed on all 48 pass files. Six network scenarios included all-dry,
  missing, swapped, duplicate and mixed final passes. Changed inputs,
  calendars, digests and stale profile receipts failed validation.
- All 131 tests passed with
  `wctl run-pytest --profile python -- tests/wepp_runner -q`.
  The broad preflight could not start tests. The donor Node manifest
  differed, the shape and GeoParquet parser provenance was unavailable,
  and the image lacked comrak. Recheck on a matching image before release.
- GW7 owns the eventual runner integration, production capabilities and
  rollback rehearsal. Keep the shipped runner disabled for HBP 3.0.

## GW7 prepared projects

**29 December 2026 UTC · Isolated integration on merged GW3 `f9c205229`**

The [staging guide](gw7.md) uses Forest-RS `a800d3e4` with the three
experimental patches and the Linux Python 3.12 interchange library from
wepppyo3 `190f86a`. The sibling Forest-RS package
`docs/work-packages/20261228_groundwater/gw7` records artifact hashes,
instructions and the complete replay. Only trusted prepared projects
and a single writer were tested. Deployment, normal project selection
and scheduling remain unchanged.

- Both reader APIs passed 48 files and six network scenarios. The staged
  pair regenerated eight hill histories over 1,095 days. Clean and
  migrated projects produced identical passes and reports. Replacing
  the final pass with a genuine legacy pass blocked publication.
- Resetting regional storage from 6 to 0 mm ran only the watershed. The
  same eight pass files supplied both runs. Gauge delivery fell from
  146,615.471 to 142,166.363 m³ at unchanged sediment export. All four
  routed tables reproduced each corresponding GW6 control.
- The original project stayed intact. Rollback rejected a damaged backup.
  The approved 261222 pair reproduced all 82 original files after rollback.
- Run `wctl run-pytest --profile python -- tests/wepp_runner tests/soils/test_direct_writer_boundaries.py -q`
  for the runner and channel writer checks. All 148 passed.
- The additional native capacity, SSURGO retention and Roads matrix
  checks passed 610 tests. To repeat the matrix review, retain the
  `roads_matrix0` directory from the [516-case Roads suite](../../../tests/roads/README.md)
  and run `python -m tests.roads.roads_analysis PATH_TO_ROADS_MATRIX0`
  in the same runtime. Compare the resulting `analysis.json` by profile
  name with the published cases and artifact hashes.
- The first broad run to reach Roads flagged four GW7 runner files in
  the source inventory. All 516 summaries and management readbacks,
  3,612 native outputs and 1,032 template hashes matched. The 372
  differing input hashes were all soils. Every soil file matched the
  [retained soil study](../20261226_forest_rs_soils/artifacts/matrix.md).
  The [review record](../../../tests/roads/analysis_staleness_current.json)
  retains the stale full-project routing warning. All three publication
  tests passed after review.
- The final broad check used `wctl run-pytest --runtime-root RUNTIME -- tests --maxfail=1`
  with the matching browser and parser assets, the published 190f86a
  package and a private Redis instance using the usual test secret path.
  Earlier attempts encountered insufficient temporary space, a lock from
  a different test process and a mismatched Redis credential path.
  The final worktree receipt `a12fe5f2f7514977b0726d05d69e932a` passed
  with 14,910 tests passed, 585 skipped and 1,154 deselected. This was
  the ordinary sampled broad check. The full affected Roads matrix and
  soil checks above ran separately.
