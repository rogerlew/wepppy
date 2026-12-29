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
